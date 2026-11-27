"""
IBAN — metinden IBAN çıkarma, geçerlilik (mod 97) ve banka kodu.

Mizanda banka hesabının adı IBAN taşıyor ("VAKIFBANK TR12 0001 5000 …"), bazen yıldızla maskeli
("Halkbank TR56000120000123******4455"). IBAN'ın 5. haneden başlayan beş hanesi bankayı söyler; ad ile IBAN'ın
bankası uyuşmuyorsa bu bir bulgudur (mizan/bankalar.py). Banka kodları TCMB'nin banka kodu listesinden.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

IBAN_DESENI = re.compile(r"TR\s?\d{2}(?:\s?[\d*]{4}){5}\s?[\d*]{2}")

BANKA_KODLARI: dict[str, str] = {
    "00001": "Ziraat Bankası", "00012": "Halkbank", "00015": "VakıfBank", "00032": "TEB", "00046": "Akbank",
    "00059": "Şekerbank", "00062": "Garanti BBVA", "00064": "İş Bankası", "00067": "Yapı Kredi", "00092": "Citibank",
    "00099": "ING", "00103": "Fibabanka", "00109": "ICBC Turkey", "00111": "QNB", "00123": "HSBC",
    "00124": "Alternatif Bank", "00125": "Burgan Bank", "00134": "DenizBank", "00135": "Anadolubank",
    "00143": "Aktif Yatırım Bankası", "00146": "Odeabank", "00203": "Albaraka Türk", "00205": "Kuveyt Türk",
    "00206": "Türkiye Finans", "00209": "Ziraat Katılım", "00210": "Vakıf Katılım", "00211": "Emlak Katılım",
}


@dataclass(frozen=True)
class IbanBulgusu:
    iban: str  # boşluksuz, büyük harf; maskeli ise yıldızlar durur
    maskeli: bool
    gecerli: bool | None  # maskeli IBAN'da bilinemez (None)
    banka_kodu: str | None
    banka: str | None


def duzle(metin: str) -> str:
    return re.sub(r"\s+", "", metin).upper()


def gecerli(iban: str) -> bool:
    """TR IBAN: 26 karakter, TR + 24 rakam, mod 97 sağlaması 1."""
    duz = duzle(iban)
    if len(duz) != 26 or not duz.startswith("TR") or not duz[2:].isdigit():
        return False
    donmus = duz[4:] + duz[:4]
    sayi = int("".join(str(int(karakter, 36)) for karakter in donmus))
    return sayi % 97 == 1


def kontrol_haneleri(govde: str) -> str:
    """Testler ve örnek üretimi için: 22 haneli gövdeden (banka kodu + hesap) TR IBAN'ın iki kontrol hanesi."""
    govde = duzle(govde)
    if len(govde) != 22 or not govde.isdigit():
        raise ValueError("gövde 22 rakam olmalı")
    sayi = int("".join(str(int(k, 36)) for k in govde + "TR00"))
    return f"{98 - sayi % 97:02d}"


def metinden_ibanlar(metin: str) -> list[IbanBulgusu]:
    """Metindeki her IBAN için bulgu: maskeli mi, geçerli mi, hangi banka."""
    bulgular: list[IbanBulgusu] = []
    for eslesme in IBAN_DESENI.finditer(metin.upper()):
        duz = duzle(eslesme.group(0))
        maskeli = "*" in duz
        banka_kodu = duz[4:9] if duz[4:9].isdigit() else None
        bulgular.append(IbanBulgusu(
            iban=duz, maskeli=maskeli, gecerli=None if maskeli else gecerli(duz),
            banka_kodu=banka_kodu, banka=BANKA_KODLARI.get(banka_kodu) if banka_kodu else None,
        ))
    return bulgular
