"""
Ekstre deposu (göç 0007) — ekstreler ve hareketleri. Çift emniyet: yalıtım politikası VE her sorguda açık buro_id (K-13).
Aynı döküm ikinci kez eklenmez (içerik parmak izi, ON CONFLICT DO NOTHING → None). Aynı hareket iki dökümde de varsa ikincisi
eklenmez ve sayılır: hareket parmak izi = hesap kimliği + tarih + tutar + bakiye + referans + açıklama (iki ayrı ama birebir aynı
hareketin yalnız bakiye ile ayrışabildiği bilinir; T-9 eşleştirmede görünür).
"""

from __future__ import annotations

import hashlib
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

from .model import Ekstre

_OZET = ("id, hesap_kodu, hesap_adi, eslesme_yolu, banka, iban, hesap_no, para_birimi, donem_basi, donem_sonu, acilis, kapanis, hareket_sayisi, "
         "borc_toplami, alacak_toplami, tutarli, uyarilar, okuyucu, bicim, kaynak_dosya, yuklendi")


def hareket_parmak_izi(kimlik: str, tarih: str, tutar: str, bakiye: str, referans: str, aciklama: str) -> str:
    return hashlib.sha256("|".join((kimlik, tarih, tutar, bakiye, referans, aciklama[:120])).encode("utf-8")).hexdigest()


def hesap_kimligi(e: Ekstre) -> str:
    return e.iban or e.hesap_no or f"{e.banka}/{e.para_birimi}"


def icerik_parmak_izi(e: Ekstre) -> str:
    """Ekstrenin İÇERİĞİNİN parmak izi (dosya baytının değil): aynı dökümün ikinci indirilişi de mükerrerdir (bankanın Excel'i her
    indirmede başka bayt verir). Hesap kimliği + dönem + açılış/kapanış + hareketlerin parmak izleri."""
    kimlik = hesap_kimligi(e)
    hareketler = "|".join(hareket_parmak_izi(kimlik, h.islem_tarihi.isoformat(), str(h.tutar), str(h.bakiye) if h.bakiye is not None else "", h.referans, h.aciklama)
                          for h in e.hareketler)
    govde = "|".join((kimlik, e.para_birimi, e.donem_basi.isoformat(), e.donem_sonu.isoformat(), str(e.acilis), str(e.kapanis), hareketler))
    return hashlib.sha256(govde.encode("utf-8")).hexdigest()


def ekstre_ekle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, e: Ekstre, hesap: tuple[str, str, str] | None, kaynak_dosya: str,
                parmak_izi: str) -> UUID | None:
    """Ekler ve id döner; aynı dosya (parmak izi) zaten yüklendiyse None."""
    kod, ad, yol = hesap or ("", "", "")
    satir = bag.execute(
        "INSERT INTO ekstreler (buro_id, mukellef_id, hesap_kodu, hesap_adi, eslesme_yolu, banka, iban, hesap_no, para_birimi, donem_basi, donem_sonu, "
        "acilis, kapanis, hareket_sayisi, borc_toplami, alacak_toplami, tutarli, uyarilar, okuyucu, bicim, kaynak_dosya, parmak_izi) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (mukellef_id, parmak_izi) DO NOTHING RETURNING id",
        (str(buro_id), str(mukellef_id), kod, ad, yol, e.banka, e.iban, e.hesap_no, e.para_birimi, e.donem_basi, e.donem_sonu, e.acilis, e.kapanis,
         len(e.hareketler), e.borc_toplami, e.alacak_toplami, e.tutarli, Json([u.sozluk() for u in e.uyarilar]), e.okuyucu, e.bicim, kaynak_dosya[:200], parmak_izi),
    ).fetchone()
    return satir[0] if satir else None


def hareketleri_ekle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, ekstre_id: UUID, e: Ekstre) -> tuple[int, int]:
    """(eklenen, mükerrer). Kimlik: IBAN, yoksa hesap no, yoksa banka + para birimi (aynı dosyanın yeniden yüklenmesi zaten dosya düzeyinde durur)."""
    kimlik = hesap_kimligi(e)
    eklenen = mukerrer = 0
    for h in e.hareketler:
        izi = hareket_parmak_izi(kimlik, h.islem_tarihi.isoformat(), str(h.tutar), str(h.bakiye) if h.bakiye is not None else "", h.referans, h.aciklama)
        satir = bag.execute(
            "INSERT INTO ekstre_hareketleri (buro_id, mukellef_id, ekstre_id, sira, islem_tarihi, valor, aciklama, referans, tutar, bakiye, parmak_izi, detay) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (mukellef_id, parmak_izi) DO NOTHING RETURNING id",
            (str(buro_id), str(mukellef_id), str(ekstre_id), h.sira, h.islem_tarihi, h.valor, h.aciklama, h.referans, h.tutar, h.bakiye, izi, h.detay)).fetchone()
        if satir:
            eklenen += 1
        else:
            mukerrer += 1
    return eklenen, mukerrer


def detay_tamamla(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, e: Ekstre) -> int:
    """Daha önce detaysız yazılmış hareketlerin detayını tamamlar (okuyucu sürüm 1 ikinci açıklama sütununu atıyordu); kaç satır.
    Tekrarlanabilir: yalnız detayı boş satıra, parmak iziyle aynı harekete yazar."""
    kimlik = hesap_kimligi(e)
    sayi = 0
    for h in e.hareketler:
        if not h.detay:
            continue
        izi = hareket_parmak_izi(kimlik, h.islem_tarihi.isoformat(), str(h.tutar), str(h.bakiye) if h.bakiye is not None else "", h.referans, h.aciklama)
        imlec = bag.execute("UPDATE ekstre_hareketleri SET detay = %s WHERE buro_id = %s AND mukellef_id = %s AND parmak_izi = %s AND detay = ''",
                            (h.detay, str(buro_id), str(mukellef_id), izi))
        sayi += imlec.rowcount
    return sayi


def ekstreler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_OZET} FROM ekstreler WHERE buro_id = %s AND mukellef_id = %s ORDER BY donem_sonu DESC, yuklendi DESC",
                             (str(buro_id), str(mukellef_id))).fetchall()


def ekstre(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, ekstre_id: UUID) -> dict[str, object] | None:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_OZET} FROM ekstreler WHERE buro_id = %s AND mukellef_id = %s AND id = %s",
                             (str(buro_id), str(mukellef_id), str(ekstre_id))).fetchone()


def hareketler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, ekstre_id: UUID) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT id, sira, islem_tarihi, valor, aciklama, referans, tutar, bakiye, eslesme_durumu FROM ekstre_hareketleri "
                             "WHERE buro_id = %s AND mukellef_id = %s AND ekstre_id = %s ORDER BY sira", (str(buro_id), str(mukellef_id), str(ekstre_id))).fetchall()


def hesap_ata(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, ekstre_id: UUID, kod: str, ad: str) -> bool:
    satir = bag.execute("UPDATE ekstreler SET hesap_kodu = %s, hesap_adi = %s, eslesme_yolu = 'elle' WHERE id = %s AND buro_id = %s AND mukellef_id = %s RETURNING id",
                        (kod, ad, str(ekstre_id), str(buro_id), str(mukellef_id))).fetchone()
    return satir is not None


def sayilar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object]:
    with bag.cursor(row_factory=dict_row) as imlec:
        satir = imlec.execute(
            "SELECT count(*) AS toplam, count(DISTINCT hesap_kodu) FILTER (WHERE hesap_kodu <> '') AS hesap, count(*) FILTER (WHERE hesap_kodu = '') AS eslesmemis, "
            "count(*) FILTER (WHERE NOT tutarli) AS tutarsiz, coalesce(sum(hareket_sayisi), 0) AS hareket, min(donem_basi) AS ilk_gun, max(donem_sonu) AS son_gun "
            "FROM ekstreler WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()
    assert satir is not None
    return dict(satir)


def taninmayan_pdf_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, icerik: bytes, neden: str, banka: str | None,
                       dosya_adi: str) -> bool:
    """Tanınmayan PDF'i sayar (T-5 c, göç 0019): aynı dosya bir kez (içerik parmak izi), yeniden yüklenince deneme artar. Yeniyse True."""
    satir = bag.execute(
        "INSERT INTO ekstre_pdf_taninmayan (buro_id, mukellef_id, parmak_izi, neden, banka, dosya_adi) VALUES (%s, %s, %s, %s, %s, %s) "
        "ON CONFLICT (mukellef_id, parmak_izi) DO UPDATE SET deneme = ekstre_pdf_taninmayan.deneme + 1, son_zaman = now() "
        "RETURNING (xmax = 0)",
        (str(buro_id), str(mukellef_id), hashlib.sha256(icerik).hexdigest(), neden, banka or "", dosya_adi)).fetchone()
    assert satir is not None
    return bool(satir[0])
