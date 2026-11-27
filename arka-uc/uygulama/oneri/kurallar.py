"""
Öğrenen kurallar — "bu mükellefte, bu karşı taraftan (VKN), bu yönde, [adında şu kelime geçen] kalem → şu hesap".

Yaşam döngüsü (K-7): elle açılan kural müşavirin açık talimatıdır, ETKİN başlar; onay/düzeltmeden öğrenilen kural GÖLGEDE
başlar: öneri yapmaz, "ben olsam şunu derdim" diye kaydedilir; ardışık `esik` doğru çıkınca etkin olur. Yanlış çıkan etkin kural
gölgeye düşer; yanlışı doğrusunu aşan kural kapanır. Kelimeli kural kelimesiz olandan daha özeldir; önce o seçilir.
Her sayım ölçülebilir (dogru/yanlis sütunları; kural 22).
"""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from .metin import kucult

DURUMLAR = ("golge", "etkin", "kapali")
KAYNAKLAR = ("elle", "onay", "duzeltme")
_ALANLAR = "id, karsi_taraf_kimlik, yon, kelime, hesap_kodu, hesap_adi, durum, kaynak, dogru, yanlis, olusturan, olusturuldu, guncellendi"


@dataclass(frozen=True)
class Kural:
    id: UUID
    karsi_taraf_kimlik: str
    yon: str
    kelime: str
    hesap_kodu: str
    hesap_adi: str
    durum: str
    kaynak: str
    dogru: int
    yanlis: int

    def sozluk(self) -> dict[str, object]:
        return {"id": str(self.id), "karsi_taraf_kimlik": self.karsi_taraf_kimlik, "yon": self.yon, "kelime": self.kelime, "hesap_kodu": self.hesap_kodu,
                "hesap_adi": self.hesap_adi, "durum": self.durum, "kaynak": self.kaynak, "dogru": self.dogru, "yanlis": self.yanlis}


def _kural(s: dict[str, object]) -> Kural:
    return Kural(s["id"], str(s["karsi_taraf_kimlik"]), str(s["yon"]), str(s["kelime"]), str(s["hesap_kodu"]), str(s["hesap_adi"]),  # type: ignore[arg-type]
                 str(s["durum"]), str(s["kaynak"]), int(s["dogru"]), int(s["yanlis"]))  # type: ignore[arg-type]


def kurallar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[Kural]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return [_kural(s) for s in imlec.execute(
            f"SELECT {_ALANLAR} FROM kayit_kurallari WHERE buro_id = %s AND mukellef_id = %s ORDER BY karsi_taraf_kimlik, yon, kelime",
            (str(buro_id), str(mukellef_id))).fetchall()]


def kural_ekle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kimlik: str, yon: str, kelime: str, hesap_kodu: str, hesap_adi: str,
               durum: str, kaynak: str, olusturan: str) -> Kural | None:
    """Ekler; aynı (karşı taraf, yön, kelime) kural varsa None (çağıran 409 verir ya da günceller)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        satir = imlec.execute(
            "INSERT INTO kayit_kurallari (buro_id, mukellef_id, karsi_taraf_kimlik, yon, kelime, hesap_kodu, hesap_adi, durum, kaynak, olusturan) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (mukellef_id, karsi_taraf_kimlik, yon, kelime) DO NOTHING RETURNING " + _ALANLAR,
            (str(buro_id), str(mukellef_id), kimlik, yon, kucult(kelime).strip(), hesap_kodu, hesap_adi, durum, kaynak, olusturan)).fetchone()
    return _kural(satir) if satir else None


def kural_getir(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kural_id: UUID) -> Kural | None:
    with bag.cursor(row_factory=dict_row) as imlec:
        satir = imlec.execute(f"SELECT {_ALANLAR} FROM kayit_kurallari WHERE buro_id = %s AND mukellef_id = %s AND id = %s",
                              (str(buro_id), str(mukellef_id), str(kural_id))).fetchone()
    return _kural(satir) if satir else None


def kural_bul(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kimlik: str, yon: str, kelime: str) -> Kural | None:
    """Anahtarıyla (karşı taraf, yön, kelime) kural; onay kuyruğu aday kural zaten varsa onu günceller."""
    with bag.cursor(row_factory=dict_row) as imlec:
        satir = imlec.execute(f"SELECT {_ALANLAR} FROM kayit_kurallari WHERE buro_id = %s AND mukellef_id = %s AND karsi_taraf_kimlik = %s AND yon = %s AND kelime = %s",
                              (str(buro_id), str(mukellef_id), kimlik, yon, kucult(kelime).strip())).fetchone()
    return _kural(satir) if satir else None


def yeniden_ogret(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kural_id: UUID, hesap_kodu: str, hesap_adi: str, kaynak: str) -> Kural | None:
    """Var olan kuralı müşavirin son kararına göre yeniden kurar: yeni hesap, GÖLGEDE, sayımlar sıfır (K-15: öğrenilen kural gölgede
    başlar). Güçlü geçmişi olan kuralı çağıran korur (bir istisna köklü kuralı yeniden yazmaz); buraya gelen kural zayıftır."""
    bag.execute("UPDATE kayit_kurallari SET hesap_kodu = %s, hesap_adi = %s, durum = 'golge', kaynak = %s, dogru = 0, yanlis = 0, guncellendi = now() "
                "WHERE id = %s AND buro_id = %s AND mukellef_id = %s", (hesap_kodu, hesap_adi, kaynak, str(kural_id), str(buro_id), str(mukellef_id)))
    return kural_getir(bag, buro_id, mukellef_id, kural_id)


def kural_sec(liste: list[Kural], kimlik: str, yon: str, kalem_adlari: list[str]) -> tuple[Kural | None, Kural | None]:
    """(etkin, gölge): karşı taraf ve yön uyan kurallar; kelimeli olan kalem adında geçiyorsa daha özel sayılır."""
    metin = " | ".join(kucult(a) for a in kalem_adlari)
    uyanlar = [k for k in liste if k.karsi_taraf_kimlik == kimlik and k.yon == yon and k.durum != "kapali" and (not k.kelime or k.kelime in metin)]
    anahtar = lambda k: (bool(k.kelime), k.dogru - k.yanlis)  # noqa: E731 — özel ve sağlam olan önce
    etkinler = sorted((k for k in uyanlar if k.durum == "etkin"), key=anahtar, reverse=True)
    golgeler = sorted((k for k in uyanlar if k.durum == "golge"), key=anahtar, reverse=True)
    return (etkinler[0] if etkinler else None), (golgeler[0] if golgeler else None)


def geri_bildir(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kural_id: UUID, dogru: bool, esik: int) -> Kural | None:
    """Sayımı artırır ve durumu günceller: gölge, ardışık `esik` doğruyla etkin olur (yanlışta sayım sıfırlanmaz ama yanlis artar);
    etkin kural yanlışta gölgeye düşer; yanlışı doğrusunu aşan kural kapanır."""
    kural = kural_getir(bag, buro_id, mukellef_id, kural_id)
    if kural is None:
        return None
    dogru_s, yanlis_s = kural.dogru + (1 if dogru else 0), kural.yanlis + (0 if dogru else 1)
    durum = kural.durum
    if yanlis_s > dogru_s and yanlis_s >= 2:
        durum = "kapali"
    elif durum == "etkin" and not dogru:
        durum = "golge"
    elif durum == "golge" and dogru and dogru_s - yanlis_s >= esik:
        durum = "etkin"
    bag.execute("UPDATE kayit_kurallari SET dogru = %s, yanlis = %s, durum = %s, guncellendi = now() WHERE id = %s AND buro_id = %s",
                (dogru_s, yanlis_s, durum, str(kural_id), str(buro_id)))
    return kural_getir(bag, buro_id, mukellef_id, kural_id)


def kural_kapat(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kural_id: UUID) -> bool:
    satir = bag.execute("UPDATE kayit_kurallari SET durum = 'kapali', guncellendi = now() WHERE id = %s AND buro_id = %s AND mukellef_id = %s RETURNING id",
                        (str(kural_id), str(buro_id), str(mukellef_id))).fetchone()
    return satir is not None
