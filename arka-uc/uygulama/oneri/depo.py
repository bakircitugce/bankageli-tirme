"""
Öneri deposu — kayit_onerileri (göç 0005): belge başına bir öneri (yeniden üretim öncekini değiştirir). Çift emniyet:
yalıtım politikası VE açık buro_id süzgeci (K-13). Karar sütunları T-7 (onay kuyruğu) ile dolar.
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

from .model import seviye
from .motor import Oneri

_OZET = ("o.id, o.belge_id, o.durum, o.uygulanabilir, o.guven, o.seviye, o.kaynak, o.satirlar, o.nedenler, o.kontroller, o.kural_id, "
         "o.golge_kural_id, o.golge_hesap, o.motor_surumu, o.olusturuldu, o.karar_veren, o.karar_zamani, o.karar_satirlari")
_BELGE = "b.numara, b.yon, b.tur, b.tarih, b.karsi_taraf_unvan, b.karsi_taraf_kimlik, b.odenecek, b.tutarli"


def neden_ekle(bag: psycopg.Connection, buro_id: UUID, belge_id: UUID, neden: dict[str, object], etki: Decimal) -> bool:
    """Onay bekleyen önerinin nedenlerine (yoksa) neden ekler, güveni etkisi kadar düşürür (seviye yeniden). Karar verilmiş öneriye dokunmaz."""
    satir = bag.execute("SELECT nedenler, guven FROM kayit_onerileri WHERE buro_id = %s AND belge_id = %s AND durum = 'bekliyor'",
                        (str(buro_id), str(belge_id))).fetchone()
    if satir is None or any(n.get("kod") == neden["kod"] for n in satir[0] or []):
        return False
    guven = max(Decimal("0.05"), Decimal(str(satir[1])) + etki).quantize(Decimal("0.001"))
    bag.execute("UPDATE kayit_onerileri SET nedenler = nedenler || %s::jsonb, guven = %s, seviye = %s WHERE buro_id = %s AND belge_id = %s",
                (Json([{**neden, "etki": str(etki)}]), guven, seviye(guven), str(buro_id), str(belge_id)))
    return True


def oneri_kaydet(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_id: UUID, oneri: Oneri) -> UUID:
    """Belgenin önerisini yazar; varsa yerine koyar (karar verilmiş öneri de yeniden üretilince 'bekliyor'a döner — kasıtlı: yeni motor, yeni karar)."""
    s = oneri.sozluk()
    satir = bag.execute(
        "INSERT INTO kayit_onerileri (buro_id, mukellef_id, belge_id, durum, uygulanabilir, guven, seviye, kaynak, satirlar, nedenler, kontroller, "
        "kural_id, golge_kural_id, golge_hesap, motor_surumu) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
        "ON CONFLICT (belge_id) DO UPDATE SET durum = EXCLUDED.durum, uygulanabilir = EXCLUDED.uygulanabilir, guven = EXCLUDED.guven, "
        "seviye = EXCLUDED.seviye, kaynak = EXCLUDED.kaynak, satirlar = EXCLUDED.satirlar, nedenler = EXCLUDED.nedenler, kontroller = EXCLUDED.kontroller, "
        "kural_id = EXCLUDED.kural_id, golge_kural_id = EXCLUDED.golge_kural_id, golge_hesap = EXCLUDED.golge_hesap, motor_surumu = EXCLUDED.motor_surumu, "
        "olusturuldu = now(), karar_veren = '', karar_zamani = NULL, karar_satirlari = NULL, ertelendi = NULL RETURNING id",
        (str(buro_id), str(mukellef_id), str(belge_id), "bekliyor" if oneri.uygulanabilir else "uygulanamaz", oneri.uygulanabilir, oneri.guven,
         oneri.seviye, oneri.kaynak, Json(s["satirlar"]), Json(s["nedenler"]), Json(s["kontroller"]), oneri.kural_id, oneri.golge_kural_id,
         oneri.golge_hesap, oneri.motor_surumu),
    ).fetchone()
    assert satir is not None
    return satir[0]


def oneri_getir(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_id: UUID) -> dict[str, object] | None:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_OZET}, {_BELGE} FROM kayit_onerileri o JOIN belgeler b ON b.id = o.belge_id "
                             "WHERE o.buro_id = %s AND o.mukellef_id = %s AND o.belge_id = %s", (str(buro_id), str(mukellef_id), str(belge_id))).fetchone()


def oneriler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, durum: str | None = None) -> list[dict[str, object]]:
    kosullar, degerler = ["o.buro_id = %s", "o.mukellef_id = %s"], [str(buro_id), str(mukellef_id)]
    if durum:
        kosullar.append("o.durum = %s")
        degerler.append(durum)
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_OZET}, {_BELGE} FROM kayit_onerileri o JOIN belgeler b ON b.id = o.belge_id WHERE {' AND '.join(kosullar)} "
                             "ORDER BY o.guven DESC, b.tarih DESC", degerler).fetchall()


def cari_eslesmeleri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[tuple[str, str], tuple[str, str]]:
    """Onaylanmış kayıtlardan öğrenilen karşı taraf → cari (göç 0006, T-7): (kimlik, kök) → (hesap kodu, ad). Motor yeni cari
    açmadan önce buna bakar; müşavirin bir kez seçtiği cari ikinci belgede yeniden sorulmaz."""
    satirlar = bag.execute("SELECT karsi_taraf_kimlik, kok, hesap_kodu, hesap_adi FROM cari_eslesmeleri WHERE buro_id = %s AND mukellef_id = %s",
                           (str(buro_id), str(mukellef_id))).fetchall()
    return {(str(kimlik), str(kok)): (str(kod), str(ad)) for kimlik, kok, kod, ad in satirlar}


def bekleyen_yeni_cariler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[tuple[str, str], tuple[str, str]]:
    """Onay bekleyen önerilerdeki yeni cari satırları (T-25, K-35): (karşı taraf kimliği, kök) → (kod, ad). Motor bunlara bakar ki
    aynı karşı taraf her belgede aynı kodu alsın, başka karşı taraf o kodu almasın. Aynı karşı tarafın iki kodu varsa ilk önerilen."""
    satirlar = bag.execute(
        "SELECT b.karsi_taraf_kimlik, s->>'hesap_kodu', s->>'hesap_adi' FROM kayit_onerileri o JOIN belgeler b ON b.id = o.belge_id "
        "CROSS JOIN LATERAL jsonb_array_elements(o.satirlar) s WHERE o.buro_id = %s AND o.mukellef_id = %s AND o.durum = 'bekliyor' "
        "AND (s->>'yeni_hesap')::boolean AND left(s->>'hesap_kodu', 4) IN ('120.', '320.') AND b.karsi_taraf_kimlik <> '' "
        "ORDER BY o.olusturuldu, o.id", (str(buro_id), str(mukellef_id))).fetchall()
    sonuc: dict[tuple[str, str], tuple[str, str]] = {}
    for kimlik, kod, ad in satirlar:
        sonuc.setdefault((str(kimlik), str(kod)[:3]), (str(kod), str(ad or "")))
    return sonuc


def banka_carileri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, tuple[str, bool]]:
    """Banka kararlarındaki cariler (T-9 c ikinci kısım, K-28 a): kod → (ad, banka hareketinde ELLE mi bağlandı). Kaynak: karar verilmiş
    (onaylanan ya da elle bağlanan) "cari" eşleşmeleri ve banka fişlerinin onaylanmış (sonradan ters çevrilmiş olsa da) kayıtlarındaki
    120 / 320 yaprakları — eşleşme sonradan değişse de programa gitmiş kod dolu kalır. Yeni cari kodu bunların da üstünden verilir (CariBilgisi.dolu)."""
    satirlar = bag.execute(
        "SELECT e.cari_kodu, e.cari_adi, e.durum = 'elle' FROM banka_eslesmeleri e WHERE e.buro_id = %s AND e.mukellef_id = %s "
        "AND e.durum IN ('onaylandi', 'elle') AND e.tur = 'cari' AND left(e.cari_kodu, 4) IN ('120.', '320.') "
        "UNION ALL SELECT s->>'hesap_kodu', s->>'hesap_adi', false FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id "
        "CROSS JOIN LATERAL jsonb_array_elements(k.satirlar) s WHERE k.buro_id = %s AND k.mukellef_id = %s AND b.tur = 'banka' "
        "AND left(s->>'hesap_kodu', 4) IN ('120.', '320.')",
        (str(buro_id), str(mukellef_id), str(buro_id), str(mukellef_id))).fetchall()
    sonuc: dict[str, tuple[str, bool]] = {}
    for kod, ad, elle in satirlar:
        onceki = sonuc.get(str(kod))
        sonuc[str(kod)] = (onceki[0] if onceki and onceki[0] else str(ad or ""), bool(elle) or bool(onceki and onceki[1]))
    return sonuc


def cari_kodu_sahibi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kok: str, hesap_kodu: str, kimlik: str) -> str | None:
    """Bu cari kodu BAŞKA bir karşı tarafa verilmişse onun adı (T-25: onay kapısı); verilmemişse None."""
    satir = bag.execute("SELECT hesap_adi FROM cari_eslesmeleri WHERE buro_id = %s AND mukellef_id = %s AND kok = %s AND hesap_kodu = %s "
                        "AND karsi_taraf_kimlik <> %s ORDER BY guncellendi LIMIT 1", (str(buro_id), str(mukellef_id), kok, hesap_kodu, kimlik)).fetchone()
    return str(satir[0]) if satir else None


def cari_eslesme_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kimlik: str, kok: str, hesap_kodu: str, hesap_adi: str, kaynak: str) -> None:
    """Son karar kazanır: aynı karşı taraf ve kök için eşleme yerine konur."""
    bag.execute(
        "INSERT INTO cari_eslesmeleri (buro_id, mukellef_id, karsi_taraf_kimlik, kok, hesap_kodu, hesap_adi, kaynak) VALUES (%s, %s, %s, %s, %s, %s, %s) "
        "ON CONFLICT (mukellef_id, karsi_taraf_kimlik, kok) DO UPDATE SET hesap_kodu = EXCLUDED.hesap_kodu, hesap_adi = EXCLUDED.hesap_adi, "
        "kaynak = EXCLUDED.kaynak, guncellendi = now()",
        (str(buro_id), str(mukellef_id), kimlik, kok, hesap_kodu, hesap_adi, kaynak))


def oneri_sayilari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object]:
    """Ölçüm (kural 22): kaynak ve seviye dağılımı, gölge kural devreye girme sayısı."""
    with bag.cursor(row_factory=dict_row) as imlec:
        satir = imlec.execute(
            "SELECT count(*) AS toplam, count(*) FILTER (WHERE kaynak = 'kural') AS kural, count(*) FILTER (WHERE kaynak = 'kelime') AS kelime, "
            "count(*) FILTER (WHERE kaynak = 'gecmis') AS gecmis, count(*) FILTER (WHERE kaynak = 'varsayilan') AS varsayilan, count(*) FILTER (WHERE NOT uygulanabilir) AS uygulanamaz, "
            "count(*) FILTER (WHERE seviye = 'yuksek') AS yuksek, count(*) FILTER (WHERE seviye = 'orta') AS orta, count(*) FILTER (WHERE seviye = 'dusuk') AS dusuk, "
            "count(*) FILTER (WHERE golge_kural_id IS NOT NULL) AS golge FROM kayit_onerileri WHERE buro_id = %s AND mukellef_id = %s",
            (str(buro_id), str(mukellef_id))).fetchone()
    assert satir is not None
    return dict(satir)
