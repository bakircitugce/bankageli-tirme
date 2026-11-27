"""
Son işlemler (T-54; K-86): büronun son 30 gündeki işlerinden en yeni 8'i — kayıt onayı / düzeltmeyle onay / ters kayıt, fatura
yükleme (aynı mükellefe 5 dakikadan kısa aralıklarla yüklenenler tek satır: toplu yükleme ve paket), banka ekstresi, Z raporu, banka
fişi önerileri, Luca dosyası (hazırlandı / Luca'ya alındı / iptal), mizan, geçmiş defter.
🔴 Kaynak denetim kaydı DEĞİL: uygulamanın veritabanı hesabı denetim kaydına yalnız ekler, okuyamaz (uygulama_hesabi.YALNIZ_EKLENIR);
her işin kendi tablosundaki zaman damgası okunur. Yapanı tutulmayan işlerde (fatura, ekstre, banka fişi, mizan, defter) "kim" boştur —
uydurulmaz; tutulanda kullanıcı adı ad soyada çevrilir (kullanıcı silinmişse ad olduğu gibi). Mizan mükellef başına tek satırdır: yalnız
son yüklemesi görünür. Özelliği kapalı türün sorgusu çalışmaz (kural 8). Yalnız okur; her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

GUN = 30  # son kaç günün işleri
SAYI = 8  # kaç satır
TOPLU_ARALIK = "5 minutes"  # aynı mükellefe bundan kısa aralıklarla yüklenen faturalar tek satır


@dataclass(frozen=True)
class Acik:
    kayit: bool
    fatura: bool
    ekstre: bool
    z_raporu: bool
    banka_fisi: bool
    aktarim: bool
    mizan: bool
    defter: bool


_SON = f"now() - interval '{GUN} days'"
_MUKELLEF = "JOIN mukellefler m ON m.id = x.mukellef_id"
_SIRA = "ORDER BY zaman DESC LIMIT %(sayi)s"

# Her sorgu aynı adları verir: zaman, tur, kim, mukellef_id, mukellef, sayi (+ ayrinti; kayıtta belge_*)
_KAYIT = (
    "SELECT x.olusturuldu AS zaman, CASE WHEN x.tur = 'ters' THEN 'ters_kayit' WHEN x.karar = 'duzeltme' THEN 'kayit_duzeltme' "
    "ELSE 'kayit_onay' END AS tur, x.onaylayan AS kim, x.mukellef_id, m.unvan AS mukellef, NULL::int AS sayi, "
    "b.tur AS belge_turu, b.yon AS belge_yon, b.numara AS belge_numara, b.karsi_taraf_unvan AS belge_karsi_taraf, b.tarih AS belge_tarihi "
    f"FROM kayitlar x {_MUKELLEF} JOIN belgeler b ON b.id = x.belge_id WHERE x.buro_id = %(buro)s AND x.olusturuldu >= {_SON} {_SIRA}")
# Fatura: aynı mükellefe TOPLU_ARALIK'tan kısa aralıklarla yüklenenler bir öbek. Öbekler bir gün geriden hesaplanır: 30 günün sınırında
# yarıda kesilen öbek yanlış sayı vermesin (öbek yalnız son yüklemesi 30 gün içindeyse görünür).
_FATURA = (
    "WITH s AS (SELECT mukellef_id, yuklendi, "
    f"CASE WHEN yuklendi - lag(yuklendi) OVER w < interval '{TOPLU_ARALIK}' THEN 0 ELSE 1 END AS yeni FROM belgeler "
    f"WHERE buro_id = %(buro)s AND tur IN ('efatura', 'earsiv') AND yuklendi >= now() - interval '{GUN + 1} days' "
    "WINDOW w AS (PARTITION BY mukellef_id ORDER BY yuklendi)), "
    "g AS (SELECT mukellef_id, yuklendi, sum(yeni) OVER (PARTITION BY mukellef_id ORDER BY yuklendi) AS obek FROM s) "
    "SELECT max(x.yuklendi) AS zaman, 'fatura_yukleme' AS tur, '' AS kim, x.mukellef_id, m.unvan AS mukellef, count(*)::int AS sayi "
    f"FROM g x {_MUKELLEF} GROUP BY x.mukellef_id, m.unvan, x.obek HAVING max(x.yuklendi) >= {_SON} {_SIRA}")
# Tek istekte yazılanlar aynı zaman damgasını taşır (işlemin başlangıcı): ekstre dosyası, Z PDF'inin sayfaları, banka günü fişleri
_EKSTRE = (
    "SELECT x.yuklendi AS zaman, 'ekstre_yukleme' AS tur, '' AS kim, x.mukellef_id, m.unvan AS mukellef, count(*)::int AS sayi, "
    f"string_agg(DISTINCT NULLIF(x.banka, ''), ', ') AS ayrinti FROM ekstreler x {_MUKELLEF} "
    f"WHERE x.buro_id = %(buro)s AND x.yuklendi >= {_SON} GROUP BY x.yuklendi, x.mukellef_id, m.unvan {_SIRA}")
_Z = (
    "SELECT x.yuklendi AS zaman, 'z_yukleme' AS tur, max(x.yukleyen) AS kim, x.mukellef_id, m.unvan AS mukellef, count(*)::int AS sayi "
    f"FROM z_raporlari x {_MUKELLEF} WHERE x.buro_id = %(buro)s AND x.yuklendi >= {_SON} GROUP BY x.yuklendi, x.mukellef_id, m.unvan {_SIRA}")
_BANKA = (
    "SELECT x.yuklendi AS zaman, 'banka_fisi' AS tur, '' AS kim, x.mukellef_id, m.unvan AS mukellef, count(*)::int AS sayi "
    f"FROM belgeler x {_MUKELLEF} WHERE x.buro_id = %(buro)s AND x.tur = 'banka' AND x.yuklendi >= {_SON} "
    f"GROUP BY x.yuklendi, x.mukellef_id, m.unvan {_SIRA}")
_AKTARIM = (
    "SELECT * FROM (SELECT x.hazirlandi AS zaman, 'luca_hazir' AS tur, x.hazirlayan AS kim, x.mukellef_id, m.unvan AS mukellef, "
    f"x.kayit_sayisi AS sayi FROM aktarimlar x {_MUKELLEF} WHERE x.buro_id = %(buro)s AND x.hazirlandi >= {_SON} "
    "UNION ALL SELECT x.karar_zamani, CASE WHEN x.durum = 'iptal' THEN 'luca_iptal' ELSE 'luca_aktarildi' END, x.karar_veren, "
    f"x.mukellef_id, m.unvan, x.kayit_sayisi FROM aktarimlar x {_MUKELLEF} WHERE x.buro_id = %(buro)s AND x.karar_zamani >= {_SON}) a "
    f"{_SIRA}")
_MIZAN = (
    "SELECT x.yuklendi AS zaman, 'mizan_yukleme' AS tur, '' AS kim, x.mukellef_id, m.unvan AS mukellef, NULL::int AS sayi "
    f"FROM mukellef_duzenleri x {_MUKELLEF} WHERE x.buro_id = %(buro)s AND x.yuklendi >= {_SON} {_SIRA}")
_DEFTER = (
    "SELECT x.yuklendi AS zaman, 'defter_yukleme' AS tur, '' AS kim, x.mukellef_id, m.unvan AS mukellef, x.fis_sayisi AS sayi "
    f"FROM defter_yuklemeleri x {_MUKELLEF} WHERE x.buro_id = %(buro)s AND x.yuklendi >= {_SON} {_SIRA}")


def liste(bag: psycopg.Connection, buro_id: UUID, acik: Acik) -> list[dict[str, object]]:
    """En yeni SAYI iş, yeniden eskiye. Her kaynaktan en çok SAYI satır okunur, sonra birleşik sıra."""
    sorgular = [s for ac, s in ((acik.kayit, _KAYIT), (acik.fatura, _FATURA), (acik.ekstre, _EKSTRE), (acik.z_raporu, _Z),
                                (acik.banka_fisi, _BANKA), (acik.aktarim, _AKTARIM), (acik.mizan, _MIZAN), (acik.defter, _DEFTER)) if ac]
    satirlar: list[dict[str, object]] = []
    with bag.cursor(row_factory=dict_row) as imlec:
        for sorgu in sorgular:
            satirlar += imlec.execute(sorgu, {"buro": str(buro_id), "sayi": SAYI}).fetchall()
        adlar = {str(k["kullanici_adi"]): str(k["ad_soyad"]) for k in
                 imlec.execute("SELECT kullanici_adi, ad_soyad FROM kullanicilar WHERE buro_id = %s", (str(buro_id),)).fetchall()}
    # Aynı anda iki iş: sıra türüne ve mükellefine göre sabit (yenilemede satırlar yer değiştirmesin)
    satirlar.sort(key=lambda s: (s["zaman"], str(s["tur"]), str(s["mukellef_id"])), reverse=True)
    return [_govde(s, adlar) for s in satirlar[:SAYI]]


def _govde(s: dict[str, object], adlar: dict[str, str]) -> dict[str, object]:
    kim = str(s["kim"] or "")
    govde: dict[str, object] = {"tur": s["tur"], "zaman": s["zaman"].isoformat(), "kim": adlar.get(kim, kim),  # type: ignore[attr-defined]
                                "mukellef_id": str(s["mukellef_id"]), "mukellef": s["mukellef"], "sayi": s["sayi"]}
    if s.get("ayrinti"):
        govde["ayrinti"] = s["ayrinti"]
    if s.get("belge_turu"):
        govde["belge"] = {"tur": s["belge_turu"], "yon": s["belge_yon"], "numara": s["belge_numara"], "karsi_taraf": s["belge_karsi_taraf"],
                          "tarih": s["belge_tarihi"].isoformat()}  # type: ignore[attr-defined]
    return govde
