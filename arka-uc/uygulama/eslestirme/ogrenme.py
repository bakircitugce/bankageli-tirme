"""
Banka hareketinin karşı hesabını öğrenme (T-9 c ikinci kısım (2)(3); K-28 a, K-43, K-59) — saf, veritabanına dokunmaz. Bellek
"açıklama kalıbı → hesap" satırlarıdır (depo.ogrenme_bellegi): müşavirin karar verdiği hareketler (elle bağlanan ya da onaylanan cari
ve hesap; onaylanan faturalının faturadaki carisi) ve geçmiş defterin banka fişleri (defter/banka_ogrenme.py). Faturası, sınıfı ve adı
geçen carisi bulunamayan harekette temizlenmiş açıklama (oneri/metin.py aciklama_temizle: rakamlı parçalar ve işlem kelimeleri atılır;
açıklama + detay) bellektekilerle karşılaştırılır (benzerlik: ortak kelime / birleşim). En iyi puan OGRENME_ESIGI (0,80: "aynı
açıklama kalıbı") ve üstünde ve TEK hesaba aitse o hesap önerilir — kökü 120 / 320 ise cari, değilse karşı hesap; en iyi puanı iki
ayrı hesap paylaşıyorsa öneri yok. 🔴 Bellek bütün hesapları taşır: aynı kalıp bazen ortak / kasa hesabına yazılıyorsa harekete cari
önerilmez (yalnız carili bellek gerçek veride 14 ortak / kasa hareketine cari önerdi, T-9 c (2) ölçümü).
Gerçek döküm ölçümü (22.11, zaman ayrımlı: yalnız önceki günler, defterdeki gerçek kayıtla): motorun tanımadığı ve karşılığı bilinen
210 hareketin 104'üne öneri: 91 doğru · 3 ana hesabı doğru · 10 yanlış; ortak / kasa hareketine cari önerisi 0.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from ..oneri.metin import aciklama_temizle, benzerlik

OGRENME_ESIGI = Decimal("0.80")
CARI_KOKLERI = ("120", "320")
# K-43 e: ortakların hesabı ve kasa önerilir ama hiçbir koşulda kendiliğinden yazılmaz (ileride otomatik onay gelse de dışarıda kalır)
KENDILIGINDEN_YAZILMAZ = ("100", "131", "231", "331", "431")


@dataclass(frozen=True)
class Ogrenilen:
    kod: str
    ad: str
    metin: str  # temizlenmiş açıklama


def kok(kod: str) -> str:
    return kod.split(".")[0]


def bellek_satiri(kod: str, ad: str, aciklama: str) -> Ogrenilen | None:
    """Kararlı bir hareketten bellek satırı; açıklamadan ad kalmazsa (yalnız rakam ve işlem kelimesi) None."""
    metin = aciklama_temizle(aciklama)
    return Ogrenilen(kod, ad, metin) if metin else None


def ogrenilen_hesap(aciklama: str, bellek: Iterable[Ogrenilen]) -> tuple[Ogrenilen, Decimal] | None:
    """Açıklamaya en çok benzeyen bellek satırı ve puanı; eşiğin altındaysa ya da en iyi puanı iki ayrı hesap paylaşıyorsa None."""
    sorgu = aciklama_temizle(aciklama)
    if not sorgu:
        return None
    en, secilen, kodlar = Decimal("0"), None, set()
    for o in bellek:
        puan = benzerlik(sorgu, o.metin)
        if puan > en:
            en, secilen, kodlar = puan, o, {o.kod}
        elif puan == en and puan > 0:
            kodlar.add(o.kod)
    if secilen is None or en < OGRENME_ESIGI or len(kodlar) != 1:
        return None
    return secilen, en
