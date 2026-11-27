"""
Cari eşleştirme (iş listesi 10, T-9 b) — faturası bulunamayan banka hareketinin karşı tarafı: bankanın açıklamasında (ve ikinci açıklama
sütununda, ekstre "detay") bir cari hesabın adının BÜTÜN anlamlı kelimeleri geçiyorsa o cari. Anlamlı kelime: hukuki ve genel ekler (LTD,
ŞTİ, A.Ş., SAN, TİC, VE …) atılır, en az 3 harf, rakam değil; iki taraf da ASCII'ye indirgenir (banka açıklaması çoğunlukla büyük harf ve
Türkçe harfsiz). Tek aday seçilir: en çok kelimesi tutan; eşitse hareketin yönüne uyan kök (giriş → 120, çıkış → 320); yine eşitse
seçilmez (insana). Gerçek döküm ölçümü (18.11, zaman ayrımlı, defterdeki gerçek kayıtla): tahsilatta 88 öneride 87 doğru, ödemede 10'da 10.
Saf: veritabanına dokunmaz.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from decimal import Decimal

from ..mizan.excel_okuyucu import anahtar
from ..oneri.metin import kelimeler

GENEL_EKLER = frozenset({"ltd", "sti", "as", "a", "s", "san", "tic", "ve", "sirketi", "limited", "anonim", "ticaret", "sanayi", "ith", "ihr",
                         "paz", "ins", "tur", "nak", "loj", "dis", "ic", "ltdsti"})
EN_AZ_HARF = 3


@dataclass(frozen=True)
class Cari:
    kod: str
    ad: str


@dataclass(frozen=True)
class CariBulgusu:
    cari: Cari
    kelimeler: tuple[str, ...]  # açıklamada geçen anlamlı ad kelimeleri


def kelime_gecer(a: str, b: str) -> bool:
    """İki kelime aynı mı (bankanın kısalttığı ya da eklediği yazıma pay: 4 harfli önek ya da ilk 6 harf)."""
    if a == b:
        return True
    kisa, uzun = (a, b) if len(a) <= len(b) else (b, a)
    return (len(kisa) >= 4 and uzun.startswith(kisa)) or (len(kisa) >= 6 and a[:6] == b[:6])


def anlamli(ad: str) -> tuple[str, ...]:
    """Adın anlamlı kelimeleri, addaki sırayla (kelimeler() küme döner; neden metni her çalıştırmada aynı yazılsın)."""
    ascii_ad = anahtar(ad)
    kume = kelimeler(ascii_ad)
    sirali: list[str] = []
    for k in re.split(r"[^0-9a-z]+", ascii_ad):
        if k in kume and k not in GENEL_EKLER and len(k) >= EN_AZ_HARF and not k.isdigit() and k not in sirali:
            sirali.append(k)
    return tuple(sirali)


def cari_bul(aciklama: str, tutar: Decimal, cariler: Iterable[Cari]) -> CariBulgusu | None:
    """Açıklamada adı bütünüyle geçen tek cari; yoksa ya da ayırt edilemiyorsa None."""
    metin = kelimeler(anahtar(aciklama))
    if not metin:
        return None
    yon_koku = ("120" if tutar > 0 else "320") + "."
    en_iyi: dict[str, tuple[int, bool, Cari, tuple[str, ...]]] = {}  # kod → aynı hesabın en çok kelime tutan adı
    for c in cariler:
        ak = anlamli(c.ad)
        if ak and all(any(kelime_gecer(k, m) for m in metin) for k in ak):
            aday = (len(ak), c.kod.startswith(yon_koku), c, ak)
            if c.kod not in en_iyi or aday[0] > en_iyi[c.kod][0]:
                en_iyi[c.kod] = aday
    adaylar = sorted(en_iyi.values(), key=lambda a: (a[0], a[1]), reverse=True)
    if not adaylar or (len(adaylar) > 1 and adaylar[0][:2] == adaylar[1][:2]):
        return None
    return CariBulgusu(adaylar[0][2], adaylar[0][3])
