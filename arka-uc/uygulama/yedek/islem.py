"""
Yedeğin tek yolu (T-12 b + T-12 c) — elle komut (`al`), güncelleme öncesi yedek ve otomatik yedek aynı adımlardan geçer: al → geri yükleme
provası (açık arşivle) → yedek parolası belirlendiyse şifrele ve geri açarak doğrula (açık arşiv silinir) → denetim kaydı ve yedek kaydı.
Prova tutmazsa dosya ".dogrulanamadi" adını alır (doğrulanmamış dosya geçerli yedek adını taşımaz) ve DogrulanamadiHatasi; kusur bekleyen
göçteyse (IleriGocHatasi) dosya sağlamdır, adı değişmez. Şifreleme tutmazsa açık arşiv yerinde kalır, YedekHatasi.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import psycopg

from .. import denetim
from . import anahtar, durum, sifreli
from .al import yedek_al
from .arsiv import Bilgi, IleriGocHatasi, YedekHatasi
from .yukle import prova


class DogrulanamadiHatasi(YedekHatasi):
    def __init__(self, mesaj: str, dosya: Path) -> None:
        super().__init__(mesaj)
        self.dosya = dosya


@dataclass(frozen=True)
class Alinan:
    dosya: Path
    bilgi: Bilgi
    dogrulandi: bool
    sifreli: bool


def al(url: str, klasor: Path, etiket: str = "", provasiz: bool = False, neden: str = "elle") -> Alinan:
    dosya, bilgi = yedek_al(url, klasor, etiket)
    if not provasiz:
        try:
            prova(url, dosya)
        except IleriGocHatasi as hata:
            raise IleriGocHatasi(f"{hata}\nyedek: {dosya}") from None
        except YedekHatasi as hata:
            bozuk = dosya.with_name(dosya.name + ".dogrulanamadi")
            dosya.rename(bozuk)
            raise DogrulanamadiHatasi(str(hata), bozuk) from None
    with psycopg.connect(url) as bag:
        kayit = anahtar.oku(bag)
    if kayit is not None:
        dosya = sifreli.sifrele_ve_dogrula(dosya, kayit)
    with psycopg.connect(url) as bag:
        denetim.yaz(bag, "yedek_alindi", dosya.name, {"tablo": len(bilgi.tablolar), "satir": bilgi.satir_toplami, "dogrulandi": not provasiz,
                                                    "sifreli": kayit is not None, "neden": neden}, kim="sistem")
        durum.kayit_ekle(bag, dosya, not provasiz, kayit is not None, neden)
    return Alinan(dosya, bilgi, not provasiz, kayit is not None)
