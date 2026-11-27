"""
Geçmiş defter deposu (göç 0009) — yükleme özetleri ve öğrenilen cari izleri. Çift emniyet: yalıtım politikası VE her sorguda açık
buro_id (K-13). Aynı defter ikinci kez eklenmez (içerik parmak izi; dosya baytı değil, okunan fişler: programın her dışa aktarımı
başka bayt verebilir). İz yazımı tekrarlanabilir: aynı (hesap, metin) yeniden gelirse yalnız ilk / son tarih genişler. T-22 alış izleri
(göç 0013) de tekrarlanabilir: aynı fiş (cari, hesap, tarih, tutar) bir kez. T-24 defterde görülen hesaplar (göç 0015): kod başına
bir satır, tarihler genişler, ad en son görüldüğü fiştekidir. T-9 c (3) banka fişlerinin izleri (göç 0025): hesap + metin başına bir
satır, aynı düzen. T-26 b tevkifat izleri (göç 0026): fiş başına bir satır (rol, anahtar, hesap, fiş tarihi, tevkifat tutarı); okurken
rol + anahtar + hesap başına fiş sayısı.
"""

from __future__ import annotations

import hashlib
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from .alis_ogrenme import AlisIzi
from .banka_ogrenme import BankaIzi
from .hesaplar import DefterHesabi
from .ogrenme import CariIzi
from .okuyucu import Defter
from .tevkifat_ogrenme import TevkifatIzi


def icerik_parmak_izi(defter: Defter) -> str:
    govde = "\n".join(f"{f.madde}|{f.fis_no}|{f.tur}|{f.tarih.isoformat()}|{f.aciklama}|"
                      + "|".join(f"{s.kod}/{s.yon}/{s.tutar}/{s.aciklama}" for s in f.satirlar) for f in defter.fisler)
    return hashlib.sha256(govde.encode("utf-8")).hexdigest()


def yukleme_ekle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, defter: Defter, izler: list[CariIzi], dosya_adi: str,
                 parmak_izi: str) -> UUID | None:
    """Yeni yüklemenin kimliği; aynı defter daha önce yüklendiyse None (hiçbir şey yazılmaz)."""
    satir = bag.execute(
        "INSERT INTO defter_yuklemeleri (buro_id, mukellef_id, icerik_parmak_izi, kaynak_dosya, okuyucu, donem_basi, donem_sonu, fis_sayisi, "
        "tutmayan_fis, cari_hesap, metin) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
        "ON CONFLICT (mukellef_id, icerik_parmak_izi) DO NOTHING RETURNING id",
        (str(buro_id), str(mukellef_id), parmak_izi, dosya_adi, defter.okuyucu, defter.donem_basi, defter.donem_sonu, len(defter.fisler),
         sum(1 for f in defter.fisler if not f.tutarli), len({iz.hesap_kodu for iz in izler}), len(izler))).fetchone()
    return satir[0] if satir else None


def izleri_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, izler: list[CariIzi]) -> int:
    """İzleri ekler ya da tarihlerini genişletir; YENİ eklenen iz sayısı. Hesap adı en son görülen tarihtekidir."""
    once = _iz_sayisi(bag, buro_id, mukellef_id)
    with bag.cursor() as imlec:
        imlec.executemany(
            "INSERT INTO cari_gecmisi (buro_id, mukellef_id, kok, hesap_kodu, hesap_adi, metin, ilk_tarih, son_tarih) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (mukellef_id, hesap_kodu, metin) DO UPDATE SET "
            "ilk_tarih = LEAST(cari_gecmisi.ilk_tarih, EXCLUDED.ilk_tarih), son_tarih = GREATEST(cari_gecmisi.son_tarih, EXCLUDED.son_tarih), "
            "hesap_adi = CASE WHEN EXCLUDED.son_tarih >= cari_gecmisi.son_tarih THEN EXCLUDED.hesap_adi ELSE cari_gecmisi.hesap_adi END",
            [(str(buro_id), str(mukellef_id), iz.kok, iz.hesap_kodu, iz.hesap_adi, iz.metin, iz.ilk_tarih, iz.son_tarih) for iz in izler])
    return _iz_sayisi(bag, buro_id, mukellef_id) - once


def _iz_sayisi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> int:
    satir = bag.execute("SELECT count(*) FROM cari_gecmisi WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()
    return int(satir[0]) if satir else 0


def alis_izlerini_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, izler: list[AlisIzi]) -> int:
    """Alış izlerini ekler (aynı fiş ikinci kez eklenmez); YENİ eklenen iz sayısı."""
    once = _alis_iz_sayisi(bag, buro_id, mukellef_id)
    with bag.cursor() as imlec:
        imlec.executemany(
            "INSERT INTO alis_izleri (buro_id, mukellef_id, cari_kodu, hesap_kodu, hesap_adi, fis_tarihi, tutar) VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (mukellef_id, cari_kodu, hesap_kodu, fis_tarihi, tutar) DO NOTHING",
            [(str(buro_id), str(mukellef_id), iz.cari_kodu, iz.hesap_kodu, iz.hesap_adi, iz.fis_tarihi, iz.tutar) for iz in izler])
    return _alis_iz_sayisi(bag, buro_id, mukellef_id) - once


def hesaplari_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, hesaplar: list[DefterHesabi]) -> int:
    """Defterde görülen hesapları yazar (tekrarlanabilir: tarihler genişler, ad daha yeni fiştekiyse güncellenir); YENİ hesap sayısı."""
    once = len(defter_hesaplari(bag, buro_id, mukellef_id))
    with bag.cursor() as imlec:
        imlec.executemany(
            "INSERT INTO defter_hesaplari (buro_id, mukellef_id, kod, ad, ilk_tarih, son_tarih) VALUES (%s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (mukellef_id, kod) DO UPDATE SET ad = CASE WHEN EXCLUDED.son_tarih >= defter_hesaplari.son_tarih "
            "THEN EXCLUDED.ad ELSE defter_hesaplari.ad END, ilk_tarih = LEAST(defter_hesaplari.ilk_tarih, EXCLUDED.ilk_tarih), "
            "son_tarih = GREATEST(defter_hesaplari.son_tarih, EXCLUDED.son_tarih)",
            [(str(buro_id), str(mukellef_id), h.kod, h.ad, h.ilk_tarih, h.son_tarih) for h in hesaplar])
    return len(defter_hesaplari(bag, buro_id, mukellef_id)) - once


def banka_izlerini_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, izler: list[BankaIzi]) -> int:
    """T-9 c (3): banka fişlerinin izlerini yazar (tekrarlanabilir: tarihler genişler, ad daha yeni fiştekiyse güncellenir); YENİ iz sayısı."""
    once = len(banka_izleri(bag, buro_id, mukellef_id))
    with bag.cursor() as imlec:
        imlec.executemany(
            "INSERT INTO defter_banka_izleri (buro_id, mukellef_id, hesap_kodu, hesap_adi, metin, ilk_tarih, son_tarih) VALUES (%s, %s, %s, %s, %s, %s, %s) "
            "ON CONFLICT (mukellef_id, hesap_kodu, metin) DO UPDATE SET hesap_adi = CASE WHEN EXCLUDED.son_tarih >= defter_banka_izleri.son_tarih "
            "THEN EXCLUDED.hesap_adi ELSE defter_banka_izleri.hesap_adi END, ilk_tarih = LEAST(defter_banka_izleri.ilk_tarih, EXCLUDED.ilk_tarih), "
            "son_tarih = GREATEST(defter_banka_izleri.son_tarih, EXCLUDED.son_tarih)",
            [(str(buro_id), str(mukellef_id), iz.hesap_kodu, iz.hesap_adi, iz.metin, iz.ilk_tarih, iz.son_tarih) for iz in izler])
    return len(banka_izleri(bag, buro_id, mukellef_id)) - once


def banka_izleri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    """T-9 c (3): geçmiş defterin banka izleri (hesap kodu, ad, temizlenmiş metin) — banka öğrenme belleği okur (eslestirme/depo.py)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT hesap_kodu, hesap_adi, metin FROM defter_banka_izleri WHERE buro_id = %s AND mukellef_id = %s ORDER BY hesap_kodu, metin",
                             (str(buro_id), str(mukellef_id))).fetchall()


def tevkifat_izlerini_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, izler: list[TevkifatIzi]) -> int:
    """T-26 b: defterin tevkifat izlerini yazar (tekrarlanabilir: aynı fiş bir kez); YENİ iz sayısı."""
    once = _tevkifat_iz_sayisi(bag, buro_id, mukellef_id)
    with bag.cursor() as imlec:
        imlec.executemany(
            "INSERT INTO defter_tevkifat_izleri (buro_id, mukellef_id, rol, anahtar, hesap_kodu, hesap_adi, fis_tarihi, tutar) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (mukellef_id, rol, anahtar, hesap_kodu, fis_tarihi, tutar) DO NOTHING",
            [(str(buro_id), str(mukellef_id), iz.rol, iz.anahtar, iz.hesap_kodu, iz.hesap_adi, iz.fis_tarihi, iz.tutar) for iz in izler])
    return _tevkifat_iz_sayisi(bag, buro_id, mukellef_id) - once


def _tevkifat_iz_sayisi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> int:
    satir = bag.execute("SELECT count(*) FROM defter_tevkifat_izleri WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()
    return int(satir[0]) if satir else 0


def tevkifat_izleri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    """T-26 b: rol + anahtar + hesap başına fiş sayısı, ad en son fiştekidir — öğrenilen tevkifat tablosu çoğunluğu seçer
    (oneri/tevkifat_ogrenme.py)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            "SELECT rol, anahtar, hesap_kodu, (array_agg(hesap_adi ORDER BY fis_tarihi DESC))[1] AS hesap_adi, count(*) AS fis "
            "FROM defter_tevkifat_izleri WHERE buro_id = %s AND mukellef_id = %s GROUP BY rol, anahtar, hesap_kodu ORDER BY rol, anahtar, hesap_kodu",
            (str(buro_id), str(mukellef_id))).fetchall()


def defter_hesaplari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    """Geçmiş defterlerde görülen hesaplar (kod sırasıyla): planı tamamlamak için (mukellef/plan_tamamlama.py)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT kod, ad, ilk_tarih, son_tarih FROM defter_hesaplari WHERE buro_id = %s AND mukellef_id = %s ORDER BY kod",
                             (str(buro_id), str(mukellef_id))).fetchall()


def _alis_iz_sayisi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> int:
    satir = bag.execute("SELECT count(*) FROM alis_izleri WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()
    return int(satir[0]) if satir else 0


def alis_gecmisi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    """Öneri motorunun okuduğu alış geçmişi (oneri/hesap_gecmisi.HesapGecmisi): cari ve hesap başına fiş sayısı; hesap adı en son fiştekidir."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            "SELECT cari_kodu, hesap_kodu, (array_agg(hesap_adi ORDER BY fis_tarihi DESC))[1] AS hesap_adi, count(*) AS fis FROM alis_izleri "
            "WHERE buro_id = %s AND mukellef_id = %s GROUP BY cari_kodu, hesap_kodu ORDER BY cari_kodu, hesap_kodu",
            (str(buro_id), str(mukellef_id))).fetchall()


def cari_gecmisi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    """Öneri motorunun okuduğu izler (oneri/cari_bulucu.CariGecmisi)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT kok, hesap_kodu, hesap_adi, metin, son_tarih FROM cari_gecmisi WHERE buro_id = %s AND mukellef_id = %s "
                             "ORDER BY hesap_kodu, metin", (str(buro_id), str(mukellef_id))).fetchall()


def ozet(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object]:
    """Yükleme sayısı, son yükleme, öğrenilen cari hesabı ve metin sayısı, yüklenen defterlerin kapsadığı dönem (ilk fişten son fişe;
    öğrenilen metinlerin tarih aralığı değil — tutmayan ya da carisiz fiş de dönemin içindedir)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        sayilar = imlec.execute(
            "SELECT count(DISTINCT hesap_kodu) AS cari_hesap, count(*) AS metin FROM cari_gecmisi WHERE buro_id = %s AND mukellef_id = %s",
            (str(buro_id), str(mukellef_id))).fetchone() or {}
        donem = imlec.execute("SELECT min(donem_basi) AS donem_basi, max(donem_sonu) AS donem_sonu FROM defter_yuklemeleri "
                              "WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone() or {}
        yuklemeler = imlec.execute(
            "SELECT id, kaynak_dosya, donem_basi, donem_sonu, fis_sayisi, tutmayan_fis, cari_hesap, metin, yuklendi FROM defter_yuklemeleri "
            "WHERE buro_id = %s AND mukellef_id = %s ORDER BY yuklendi DESC", (str(buro_id), str(mukellef_id))).fetchall()
    return {**sayilar, **donem, "yukleme_sayisi": len(yuklemeler), "son_yukleme": yuklemeler[0] if yuklemeler else None}
