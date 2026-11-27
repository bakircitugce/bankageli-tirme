"""
Onay kuyruğu deposu (göç 0006) — bekleyen öneriler (kayit_onerileri + belge + mükellef özeti), karar yazımı, erteleme,
onaylanan kayıtlar (kayitlar; T-8 aktarım buradan okur) ve ölçüm sayıları (K-8). Çift emniyet: yalıtım politikası VE her
sorguda açık buro_id süzgeci (K-13).
Kuyruk sırası: ertelenmemişler önce (güven yüksekten düşüğe — hızlı onaylar başta —, sonra belge tarihi), ertelenenler en
sonda, erteleme sırasıyla. "Bugün" sayıları Türkiye saatine göre (karar damgası UTC tutulur).
T-17 (K-20): onaylanan kayıt yerinde DEĞİŞTİRİLMEZ — belge başına tek geçerli olağan kayıt; varken yenisi yazılmaz (None →
çağıran 409 kayit_var). Düzeltme ters kayıtla: asıl "ters_cevrildi", ters kayıt aslına bağlı (ters_kayit.py).
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

_ONERI = ("o.id, o.mukellef_id, o.belge_id, o.durum, o.uygulanabilir, o.guven, o.seviye, o.kaynak, o.satirlar, o.nedenler, o.kontroller, "
          "o.kural_id, o.golge_kural_id, o.golge_hesap, o.motor_surumu, o.olusturuldu, o.karar_veren, o.karar_zamani, o.karar_satirlari, o.ertelendi")
_BELGE = ("b.numara, b.yon, b.tur, b.tarih, b.karsi_taraf_unvan, b.karsi_taraf_kimlik, b.odenecek, b.para_birimi, b.tutarli, m.unvan AS mukellef_unvan, m.kapanmis_ay, "
          "z.id AS z_raporu_id, "  # iş listesi 6: Z raporu belgesinde fotoğraf ve alanlar için
          # T-53: onay ekranının özetinde KDV toplamı ve vade (faturanın ödeme bilgisinden; yoksa NULL). Bayrak kapalıyken api atar.
          "b.kdv, NULLIF(b.icerik->'odeme'->>'vade', '') AS vade, "
          # #17: mükellefin mizanı (hesap planı) yüklü mü — değilse onay ekranı uyarır (hesaplar standart plandan eşlendi)
          "EXISTS (SELECT 1 FROM mukellef_hesaplari h WHERE h.buro_id = o.buro_id AND h.mukellef_id = o.mukellef_id) AS mizan_yuklu")
_KAYNAK = ("FROM kayit_onerileri o JOIN belgeler b ON b.id = o.belge_id JOIN mukellefler m ON m.id = o.mukellef_id "
           "LEFT JOIN z_raporlari z ON z.belge_id = b.id")
_SIRA = "ORDER BY (o.ertelendi IS NOT NULL), o.ertelendi, o.guven DESC, b.tarih, b.numara"
_KAYIT = ("id, mukellef_id, belge_id, oneri_id, karar, satirlar, onaylayan, olusturuldu, aktarim_durumu, fis_tarihi, kdv_donemi, tur, asil_kayit_id, "
          "durum, ters_ceviren, ters_cevrilme, gerekce, kdv_duzeltmesi")
T17_ALANLARI = ("fis_tarihi", "kdv_donemi", "tur", "asil_kayit_id", "durum", "ters_ceviren", "ters_cevrilme", "gerekce", "kdv_duzeltmesi")
SEVIYELER = ("yuksek", "orta", "dusuk")


def kuyruk(bag: psycopg.Connection, buro_id: UUID, durum: str = "bekliyor", mukellef_id: UUID | None = None, seviye: str | None = None,
           sinir: int = 500) -> list[dict[str, object]]:
    kosullar, degerler = ["o.buro_id = %s", "o.durum = %s"], [str(buro_id), durum]
    if mukellef_id is not None:
        kosullar.append("o.mukellef_id = %s")
        degerler.append(str(mukellef_id))
    if seviye:
        kosullar.append("o.seviye = %s")
        degerler.append(seviye)
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_ONERI}, {_BELGE} {_KAYNAK} WHERE {' AND '.join(kosullar)} {_SIRA} LIMIT %s", [*degerler, sinir]).fetchall()


def oneri(bag: psycopg.Connection, buro_id: UUID, oneri_id: UUID) -> dict[str, object] | None:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_ONERI}, {_BELGE} {_KAYNAK} WHERE o.buro_id = %s AND o.id = %s", (str(buro_id), str(oneri_id))).fetchone()


def karar_yaz(bag: psycopg.Connection, buro_id: UUID, oneri_id: UUID, durum: str, kim: str, satirlar: list[dict[str, object]]) -> bool:
    """Yalnız bekleyen öneri karara bağlanır; ikinci karar (yarış dahil) False döner, çağıran 409 verir."""
    satir = bag.execute(
        "UPDATE kayit_onerileri SET durum = %s, karar_veren = %s, karar_zamani = now(), karar_satirlari = %s "
        "WHERE id = %s AND buro_id = %s AND durum = 'bekliyor' RETURNING id", (durum, kim, Json(satirlar), str(oneri_id), str(buro_id))).fetchone()
    return satir is not None


def ertele(bag: psycopg.Connection, buro_id: UUID, oneri_id: UUID) -> bool:
    satir = bag.execute("UPDATE kayit_onerileri SET ertelendi = now() WHERE id = %s AND buro_id = %s AND durum = 'bekliyor' RETURNING id",
                        (str(oneri_id), str(buro_id))).fetchone()
    return satir is not None


def gecerli_kayit_var(bag: psycopg.Connection, buro_id: UUID, belge_id: UUID) -> bool:
    satir = bag.execute("SELECT 1 FROM kayitlar WHERE buro_id = %s AND belge_id = %s AND tur = 'olagan' AND durum = 'gecerli'",
                        (str(buro_id), str(belge_id))).fetchone()
    return satir is not None


def kayit_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_id: UUID, oneri_id: UUID, karar: str,
              satirlar: list[dict[str, object]], kim: str, fis_tarihi: date | None = None, kdv_donemi: date | None = None) -> UUID | None:
    """Belgenin geçerli olağan kaydı; zaten varsa None (çağıran 409 kayit_var). 🔴 T-17 öncesi burada yerine koyma (upsert)
    vardı: yeniden üretilip yeniden onaylanan öneri onaylı kaydın üstüne yazıyor, aktarılmışı "bekliyor"a çeviriyordu (K-20).
    Yarışta ikinci yazım kısmi tekil dizine çarpar; istisna işlemi bozar, çağıran hata verir, hiçbir şey yazılmaz."""
    if gecerli_kayit_var(bag, buro_id, belge_id):
        return None
    satir = bag.execute(
        "INSERT INTO kayitlar (buro_id, mukellef_id, belge_id, oneri_id, karar, satirlar, onaylayan, fis_tarihi, kdv_donemi) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (str(buro_id), str(mukellef_id), str(belge_id), str(oneri_id), karar, Json(satirlar), kim, fis_tarihi, kdv_donemi)).fetchone()
    assert satir is not None
    return satir[0]


def kayit(bag: psycopg.Connection, buro_id: UUID, kayit_id: UUID, kilitle: bool = False) -> dict[str, object] | None:
    """Tek kayıt + belge tarihi; kilitle=True → FOR UPDATE (ters çevirmede iki istek aynı kaydı çeviremez)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            f"SELECT {', '.join('k.' + a for a in _KAYIT.split(', '))}, b.tarih AS belge_tarihi FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id "
            "WHERE k.buro_id = %s AND k.id = %s" + (" FOR UPDATE OF k" if kilitle else ""), (str(buro_id), str(kayit_id))).fetchone()


def ters_kayit_yaz(bag: psycopg.Connection, buro_id: UUID, asil: dict[str, object], satirlar: list[dict[str, object]], fis_tarihi: date,
                   kdv_donemi: date | None, kdv_duzeltmesi: bool, kim: str, gerekce: str) -> UUID:
    """Ters kayıt: aslına bağlı, aynı belgeye; karar "onay" (müşavirin onayladığı ters kayıt), aktarım "bekliyor"."""
    satir = bag.execute(
        "INSERT INTO kayitlar (buro_id, mukellef_id, belge_id, oneri_id, karar, satirlar, onaylayan, fis_tarihi, kdv_donemi, tur, asil_kayit_id, "
        "gerekce, kdv_duzeltmesi) VALUES (%s, %s, %s, %s, 'onay', %s, %s, %s, %s, 'ters', %s, %s, %s) RETURNING id",
        (str(buro_id), str(asil["mukellef_id"]), str(asil["belge_id"]), str(asil["oneri_id"]) if asil["oneri_id"] else None, Json(satirlar), kim,
         fis_tarihi, kdv_donemi, str(asil["id"]), gerekce, kdv_duzeltmesi)).fetchone()
    assert satir is not None
    return satir[0]


def ters_cevrildi(bag: psycopg.Connection, buro_id: UUID, kayit_id: UUID, kim: str) -> bool:
    """Aslı işaretler (satırları değişmez); yalnız geçerli olağan kayıt — ikinci çevirme False."""
    satir = bag.execute("UPDATE kayitlar SET durum = 'ters_cevrildi', ters_ceviren = %s, ters_cevrilme = now() WHERE buro_id = %s AND id = %s "
                        "AND tur = 'olagan' AND durum = 'gecerli' RETURNING id", (kim, str(buro_id), str(kayit_id))).fetchone()
    return satir is not None


def kayitlar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID | None = None, aktarim_durumu: str | None = None) -> list[dict[str, object]]:
    kosullar, degerler = ["k.buro_id = %s"], [str(buro_id)]
    if mukellef_id is not None:
        kosullar.append("k.mukellef_id = %s")
        degerler.append(str(mukellef_id))
    if aktarim_durumu:
        kosullar.append("k.aktarim_durumu = %s")
        degerler.append(aktarim_durumu)
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            f"SELECT {', '.join('k.' + a for a in _KAYIT.split(', '))}, b.numara, b.yon, b.tarih, b.karsi_taraf_unvan, b.odenecek, b.tur AS belge_turu, "
            "m.unvan AS mukellef_unvan "
            f"FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id JOIN mukellefler m ON m.id = k.mukellef_id WHERE {' AND '.join(kosullar)} "
            "ORDER BY k.olusturuldu DESC, k.tur LIMIT 500", degerler).fetchall()


def sayilar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID | None = None) -> dict[str, object]:
    """Ölçüm (K-8, kural 22): bekleyen (seviyeye göre, ertelenen), bugünkü ve toplam kararlar, kalibrasyon (seviye başına
    kaç karar, kaçı değişmeden onaylandı). Oranları ekran hesaplar; burada yalnız sayılar. mukellef_id verilirse yalnız o mükellefin
    önerileri (T-32: mükellef sayfasının bekleyen işleri — kuyruk listesi 500'de kesildiği için sayı listeden çıkarılmaz)."""
    kosul, degerler = "buro_id = %s", [str(buro_id)]
    if mukellef_id is not None:
        kosul, degerler = kosul + " AND mukellef_id = %s", [*degerler, str(mukellef_id)]
    with bag.cursor(row_factory=dict_row) as imlec:
        ozet = imlec.execute(
            "SELECT count(*) FILTER (WHERE durum = 'bekliyor') AS bekleyen, "
            "count(*) FILTER (WHERE durum = 'bekliyor' AND seviye = 'yuksek') AS bekleyen_yuksek, "
            "count(*) FILTER (WHERE durum = 'bekliyor' AND seviye = 'orta') AS bekleyen_orta, "
            "count(*) FILTER (WHERE durum = 'bekliyor' AND seviye = 'dusuk') AS bekleyen_dusuk, "
            "count(*) FILTER (WHERE durum = 'bekliyor' AND ertelendi IS NOT NULL) AS ertelenen, "
            "count(*) FILTER (WHERE durum = 'uygulanamaz') AS uygulanamaz, "
            "count(*) FILTER (WHERE durum = 'onaylandi') AS onaylanan, count(*) FILTER (WHERE durum = 'duzeltildi') AS duzeltilen, "
            "count(*) FILTER (WHERE durum = 'onaylandi' AND (karar_zamani AT TIME ZONE 'Europe/Istanbul')::date = (now() AT TIME ZONE 'Europe/Istanbul')::date) AS bugun_onaylanan, "
            "count(*) FILTER (WHERE durum = 'duzeltildi' AND (karar_zamani AT TIME ZONE 'Europe/Istanbul')::date = (now() AT TIME ZONE 'Europe/Istanbul')::date) AS bugun_duzeltilen "
            f"FROM kayit_onerileri WHERE {kosul}", degerler).fetchone()
        kalibrasyon = imlec.execute(
            "SELECT seviye, count(*) AS karar, count(*) FILTER (WHERE durum = 'onaylandi') AS onay FROM kayit_onerileri "
            f"WHERE {kosul} AND durum IN ('onaylandi', 'duzeltildi') GROUP BY seviye", degerler).fetchall()
    assert ozet is not None
    sonuc: dict[str, object] = dict(ozet)
    sonuc["kalibrasyon"] = {s: {"karar": 0, "onay": 0} for s in SEVIYELER}
    for k in kalibrasyon:
        sonuc["kalibrasyon"][str(k["seviye"])] = {"karar": int(k["karar"]), "onay": int(k["onay"])}  # type: ignore[index]
    return sonuc


def bekleyen_sayilari(bag: psycopg.Connection, buro_id: UUID) -> dict[UUID, int]:
    """Mükellef başına onay bekleyen öneri (sayilar'daki bekleyen ile aynı tanım, ertelenenler dahil; T-34 Bugün sayfası)."""
    return {s[0]: int(s[1]) for s in bag.execute("SELECT mukellef_id, count(*) FROM kayit_onerileri WHERE buro_id = %s AND durum = 'bekliyor' "
                                                 "GROUP BY mukellef_id", (str(buro_id),)).fetchall()}
