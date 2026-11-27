"""
Eşleştirme deposu (göç 0008) — açık hareketler ve açık belgeler (motorun girdisi), öneri yazımı (hareket başına bir satır;
yeniden çalıştırma eski önerileri siler, kararları korur), karar (onayla / reddet / elle), liste ve ölçüm sayıları.
Çift emniyet: yalıtım politikası VE her sorguda açık buro_id (K-13). Onaylanmış ya da elle bağlanmış eşleşmedeki belge yeniden
aday olmaz; reddedilen hareket yeniden önerilmez (müşavir "yok" dedi), elle bağlanmak için bekler. Motorun önerisine verilen
hüküm (oneri_seviye, oneri_karari) satır elle değişse de kalır: kalibrasyon ondan sayılır.
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

from ..defter import depo as defter_depo
from . import fis
from .model import Belge, Eslesme, Hareket
from .ogrenme import Ogrenilen, bellek_satiri

_ESLESME = ("e.id, e.hareket_id, e.tur, e.belge_ids, e.guven, e.seviye, e.nedenler, e.durum, e.motor_surumu, e.olusturuldu, e.karar_veren, e.karar_zamani, "
            "h.islem_tarihi, h.aciklama, h.detay, h.referans, h.tutar, h.bakiye, h.ekstre_id, k.banka, k.hesap_kodu, k.iban, e.cari_kodu, e.cari_adi")
_KAYNAK = "FROM banka_eslesmeleri e JOIN ekstre_hareketleri h ON h.id = e.hareket_id JOIN ekstreler k ON k.id = h.ekstre_id"
_BELGE = "id, numara, tarih, yon, odenecek, karsi_taraf_unvan, karsi_taraf_kimlik, tutarli"


def acik_hareketler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[Hareket]:
    """Karara bağlanmamış hareketler (bekliyor); reddedilen ve eşleşmiş olanlar dışarıda."""
    satirlar = bag.execute(
        "SELECT h.id, h.islem_tarihi, h.tutar, h.aciklama, h.detay FROM ekstre_hareketleri h LEFT JOIN banka_eslesmeleri e ON e.hareket_id = h.id "
        "WHERE h.buro_id = %s AND h.mukellef_id = %s AND h.eslesme_durumu = 'bekliyor' AND (e.id IS NULL OR e.durum = 'oneri') ORDER BY h.islem_tarihi, h.sira",
        (str(buro_id), str(mukellef_id))).fetchall()
    return [Hareket(str(i), t, Decimal(tutar), str(a), str(d)) for i, t, tutar, a, d in satirlar]


def kilitli_belgeler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, haric_hareket: str | None = None) -> set[str]:
    """Onaylanmış ya da elle bağlanmış eşleşmelerdeki belgeler. haric_hareket: o hareketin kendi satırı sayılmaz (elle bağlamada
    müşavir aynı harekete belge ekleyebilsin ya da bağı değiştirebilsin)."""
    satirlar = bag.execute("SELECT belge_ids FROM banka_eslesmeleri WHERE buro_id = %s AND mukellef_id = %s AND durum IN ('onaylandi', 'elle') "
                           "AND (%s::uuid IS NULL OR hareket_id <> %s::uuid)", (str(buro_id), str(mukellef_id), haric_hareket, haric_hareket)).fetchall()
    return {str(b) for (ids,) in satirlar for b in ids}


def acik_belgeler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[Belge]:
    kilitli = kilitli_belgeler(bag, buro_id, mukellef_id)
    # Z raporu fatura değildir: fatura adayı olmaz (POS ↔ Z raporu eşleşmesi ayrı iş)
    satirlar = bag.execute(f"SELECT {_BELGE} FROM belgeler WHERE buro_id = %s AND mukellef_id = %s AND tur IN ('efatura', 'earsiv') ORDER BY tarih",
                           (str(buro_id), str(mukellef_id))).fetchall()
    return [Belge(str(i), str(n), t, str(y), Decimal(o), str(u), str(k)) for i, n, t, y, o, u, k, _ in satirlar if str(i) not in kilitli]


def onerileri_sil(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> int:
    return bag.execute("DELETE FROM banka_eslesmeleri WHERE buro_id = %s AND mukellef_id = %s AND durum = 'oneri'", (str(buro_id), str(mukellef_id))).rowcount


def eslesme_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, e: Eslesme, durum: str = "oneri", kim: str = "",
                oneri_seviye: str | None = None, oneri_karari: str | None = None) -> UUID:
    """Hareket başına tek satır (upsert). Öneri yazılırken hüküm sıfırdan başlar: oneri_seviye = önerinin seviyesi ("yok" önerisinde
    NULL), oneri_karari = NULL. Elle bağlamada ikisini çağıran verir (önceki öneriye verilen hüküm korunur)."""
    if durum == "oneri":
        oneri_seviye, oneri_karari = (e.seviye if e.tur != "yok" else None), None
    satir = bag.execute(
        "INSERT INTO banka_eslesmeleri (buro_id, mukellef_id, hareket_id, tur, belge_ids, guven, seviye, nedenler, durum, motor_surumu, karar_veren, "
        "karar_zamani, oneri_seviye, oneri_karari, cari_kodu, cari_adi) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, CASE WHEN %s = 'oneri' THEN NULL ELSE now() END, %s, %s, %s, %s) "
        "ON CONFLICT (hareket_id) DO UPDATE SET tur = EXCLUDED.tur, belge_ids = EXCLUDED.belge_ids, guven = EXCLUDED.guven, seviye = EXCLUDED.seviye, "
        "nedenler = EXCLUDED.nedenler, durum = EXCLUDED.durum, motor_surumu = EXCLUDED.motor_surumu, karar_veren = EXCLUDED.karar_veren, "
        "karar_zamani = EXCLUDED.karar_zamani, oneri_seviye = EXCLUDED.oneri_seviye, oneri_karari = EXCLUDED.oneri_karari, "
        "cari_kodu = EXCLUDED.cari_kodu, cari_adi = EXCLUDED.cari_adi, olusturuldu = now() RETURNING id",
        (str(buro_id), str(mukellef_id), e.hareket_id, e.tur, Json(e.belge_ids), e.guven, e.seviye, Json([n.sozluk() for n in e.nedenler]), durum,
         "elle" if durum == "elle" else e.sozluk()["motor_surumu"], kim, durum, oneri_seviye, oneri_karari, e.cari_kodu, e.cari_adi)).fetchone()
    assert satir is not None
    return satir[0]


def belge_ozetleri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, ids: set[str]) -> dict[str, dict[str, object]]:
    if not ids:
        return {}
    with bag.cursor(row_factory=dict_row) as imlec:
        satirlar = imlec.execute(f"SELECT {_BELGE} FROM belgeler WHERE buro_id = %s AND mukellef_id = %s AND id = ANY(%s::uuid[])",
                                 (str(buro_id), str(mukellef_id), list(ids))).fetchall()
    return {str(s["id"]): s for s in satirlar}


def eslesmeler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, durum: str | None = None, tur: str | None = None) -> list[dict[str, object]]:
    kosullar, degerler = ["e.buro_id = %s", "e.mukellef_id = %s"], [str(buro_id), str(mukellef_id)]
    if durum:
        kosullar.append("e.durum = %s")
        degerler.append(durum)
    if tur:
        kosullar.append("e.tur = %s")
        degerler.append(tur)
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_ESLESME} {_KAYNAK} WHERE {' AND '.join(kosullar)} ORDER BY h.islem_tarihi, h.sira LIMIT 1000", degerler).fetchall()


def eslesme(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, eslesme_id: UUID) -> dict[str, object] | None:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_ESLESME} {_KAYNAK} WHERE e.buro_id = %s AND e.mukellef_id = %s AND e.id = %s",
                             (str(buro_id), str(mukellef_id), str(eslesme_id))).fetchone()


def karar_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, eslesme_id: UUID, durum: str, kim: str) -> dict[str, object] | None:
    """onaylandi → hareket 'eslesti'; reddedildi → hareket 'yok'. Yalnız öneri karara bağlanır; ikincisi None.
    Hüküm (oneri_karari) kalibrasyon için yazılır; "yok" önerisinde (oneri_seviye NULL) hüküm olmaz."""
    satir = bag.execute("UPDATE banka_eslesmeleri SET durum = %s, karar_veren = %s, karar_zamani = now(), "
                        "oneri_karari = CASE WHEN oneri_seviye IS NULL THEN NULL WHEN %s = 'onaylandi' THEN 'onay' ELSE 'red' END "
                        "WHERE id = %s AND buro_id = %s AND mukellef_id = %s AND durum = 'oneri' RETURNING hareket_id",
                        (durum, kim, durum, str(eslesme_id), str(buro_id), str(mukellef_id))).fetchone()
    if satir is None:
        return None
    bag.execute("UPDATE ekstre_hareketleri SET eslesme_durumu = %s WHERE id = %s AND buro_id = %s", ("eslesti" if durum == "onaylandi" else "yok", str(satir[0]), str(buro_id)))
    return eslesme(bag, buro_id, mukellef_id, eslesme_id)


def hareket(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, hareket_id: UUID) -> Hareket | None:
    satir = bag.execute("SELECT id, islem_tarihi, tutar, aciklama FROM ekstre_hareketleri WHERE buro_id = %s AND mukellef_id = %s AND id = %s",
                        (str(buro_id), str(mukellef_id), str(hareket_id))).fetchone()
    return Hareket(str(satir[0]), satir[1], Decimal(satir[2]), str(satir[3])) if satir else None


def hareket_eslesmesi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, hareket_id: UUID) -> dict[str, object] | None:
    """Hareketin şimdiki satırı (elle bağlamadan önce): önerinin ne olduğu ve ona verilmiş hüküm."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT tur, belge_ids, cari_kodu, durum, oneri_seviye, oneri_karari FROM banka_eslesmeleri "
                             "WHERE buro_id = %s AND mukellef_id = %s AND hareket_id = %s",
                             (str(buro_id), str(mukellef_id), str(hareket_id))).fetchone()


def defter_izleri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[Ogrenilen]:
    """Geçmiş defterin banka izleri (defter/banka_ogrenme.py) bellek satırı olarak: hesap, ad, temizlenmiş açıklama."""
    return [Ogrenilen(str(s["hesap_kodu"]), str(s["hesap_adi"]), str(s["metin"])) for s in defter_depo.banka_izleri(bag, buro_id, mukellef_id)]


def ogrenme_bellegi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, defter_acik: bool = False) -> list[Ogrenilen]:
    """K-28 a, K-43: öğrenme belleği → (hesap, temizlenmiş açıklama). Müşavirin karar verdiği hareketler (açıklama + detay): elle
    bağlanan ya da onaylanan "cari" ve "hesap"ın kodu, T-49: hesabı seçilmiş banka giderinin hesabı; onaylanan ya da elle bağlanan faturanın
    carisi (faturanın onaylı kaydından, yoksa önerisinden — banka fişiyle aynı kaynak, fis.faturanin_carisi). Hesabı bulunamayan ya da
    yalnız üst hesap (120 / 320 gibi noktasız kod) olan satır girmez. Geçmiş defter açıksa defterin banka izleri de (defter/banka_ogrenme.py)."""
    satirlar = bag.execute(
        "SELECT e.tur, e.cari_kodu, e.cari_adi, e.belge_ids, h.aciklama, h.detay FROM banka_eslesmeleri e JOIN ekstre_hareketleri h ON h.id = e.hareket_id "
        "WHERE e.buro_id = %s AND e.mukellef_id = %s AND e.durum IN ('onaylandi', 'elle') AND e.tur IN ('cari', 'fatura', 'hesap', 'banka_gideri') "
        "ORDER BY h.islem_tarihi, h.sira", (str(buro_id), str(mukellef_id))).fetchall()
    bellek: list[Ogrenilen] = []
    for tur, kod, ad, belge_ids, aciklama, detay in satirlar:
        if tur == "fatura":
            cari = fis.faturanin_carisi(bag, buro_id, [str(b) for b in belge_ids or []])
            kod, ad = (cari["kod"], cari["ad"]) if cari else ("", "")
        if "." not in str(kod or ""):
            continue
        satir = bellek_satiri(str(kod), str(ad or ""), f"{aciklama} {detay}")
        if satir is not None:
            bellek.append(satir)
    if defter_acik:
        bellek += defter_izleri(bag, buro_id, mukellef_id)
    return bellek


def kesinti_kararlari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[tuple[str, str, str, str, Decimal]]:
    """T-49 tür öğrenmesinin müşavir kararları: hesabı seçilmiş (onaylanan ya da elle bağlanan) banka gideri ve karşı hesap eşleşmeleri,
    karar sırasıyla (son karar kazanır) → (hesap, ad, açıklama, detay, tutar). Türü ve türe uyup uymadığını kesinti.tur_bellegi bulur."""
    satirlar = bag.execute(
        "SELECT e.cari_kodu, e.cari_adi, h.aciklama, h.detay, h.tutar FROM banka_eslesmeleri e JOIN ekstre_hareketleri h ON h.id = e.hareket_id "
        "WHERE e.buro_id = %s AND e.mukellef_id = %s AND e.durum IN ('onaylandi', 'elle') AND e.tur IN ('banka_gideri', 'hesap') "
        "AND e.cari_kodu LIKE '%%.%%' ORDER BY e.karar_zamani, h.islem_tarihi, h.sira", (str(buro_id), str(mukellef_id))).fetchall()
    return [(str(kod), str(ad or ""), str(aciklama), str(detay or ""), Decimal(tutar)) for kod, ad, aciklama, detay, tutar in satirlar]


def elle_bagla(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, e: Eslesme, kim: str, oneri_seviye: str | None = None, oneri_karari: str | None = None) -> UUID:
    eslesme_id = eslesme_yaz(bag, buro_id, mukellef_id, e, "elle", kim, oneri_seviye, oneri_karari)
    bag.execute("UPDATE ekstre_hareketleri SET eslesme_durumu = 'elle' WHERE id = %s AND buro_id = %s", (e.hareket_id, str(buro_id)))
    return eslesme_id


def sayilar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object]:
    """Ölçüm (K-8, kural 22): bekleyen hareket, tür ve seviye dağılımı, kararlar; seviye başına kalibrasyon (öneri kaç kez onaylandı).
    Kalibrasyon satırın şimdiki durumundan değil önerinin hükmünden sayılır: reddedilip elle bağlanan öneri sayımda "red" olarak durur."""
    with bag.cursor(row_factory=dict_row) as imlec:
        hareket = imlec.execute("SELECT count(*) FILTER (WHERE eslesme_durumu = 'bekliyor') AS bekleyen_hareket, count(*) AS hareket FROM ekstre_hareketleri "
                                "WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()
        ozet = imlec.execute(
            "SELECT count(*) FILTER (WHERE durum = 'oneri') AS oneri, count(*) FILTER (WHERE durum = 'onaylandi') AS onaylanan, "
            "count(*) FILTER (WHERE durum = 'reddedildi') AS reddedilen, count(*) FILTER (WHERE durum = 'elle') AS elle, "
            "count(*) FILTER (WHERE durum = 'oneri' AND tur = 'fatura') AS fatura, count(*) FILTER (WHERE durum = 'oneri' AND tur = 'pos') AS pos, "
            "count(*) FILTER (WHERE durum = 'oneri' AND tur = 'banka_gideri') AS banka_gideri, count(*) FILTER (WHERE durum = 'oneri' AND tur = 'transfer') AS transfer, "
            "count(*) FILTER (WHERE durum = 'oneri' AND tur = 'yok') AS yok "
            "FROM banka_eslesmeleri WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()
        kalibrasyon = imlec.execute(
            "SELECT oneri_seviye AS seviye, count(*) AS karar, count(*) FILTER (WHERE oneri_karari = 'onay') AS onay FROM banka_eslesmeleri "
            "WHERE buro_id = %s AND mukellef_id = %s AND oneri_karari IS NOT NULL GROUP BY oneri_seviye", (str(buro_id), str(mukellef_id))).fetchall()
    assert hareket is not None and ozet is not None
    sonuc: dict[str, object] = {**dict(hareket), **dict(ozet), "kalibrasyon": {s: {"karar": 0, "onay": 0} for s in ("yuksek", "orta", "dusuk")}}
    for k in kalibrasyon:
        sonuc["kalibrasyon"][str(k["seviye"])] = {"karar": int(k["karar"]), "onay": int(k["onay"])}  # type: ignore[index]
    return sonuc


def bekleyen_hareket_sayilari(bag: psycopg.Connection, buro_id: UUID) -> dict[UUID, int]:
    """Mükellef başına kararı bekleyen hareket (sayilar'daki bekleyen_hareket ile aynı tanım; T-34 Bugün sayfası)."""
    return {s[0]: int(s[1]) for s in bag.execute("SELECT mukellef_id, count(*) FROM ekstre_hareketleri WHERE buro_id = %s AND eslesme_durumu = 'bekliyor' "
                                                 "GROUP BY mukellef_id", (str(buro_id),)).fetchall()}
