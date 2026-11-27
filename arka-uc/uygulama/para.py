"""
Para — tutar okuma ve yazma. Float yasak (kural 5): her tutar Decimal, kuruş hassasiyetinde.

Kabul edilen biçimler: Türkçe "1.234.567,89" (binlik nokta, ondalık virgül; mizan dışa aktarımları böyle, sonda boşlukla),
İngilizce "1,234,567.89", düz "1234567.89", parantezli ya da eksi işaretli negatif, "TL"/"₺" işaretli.
Excel'den sayı (int/float) gelirse ondalık metninden Decimal'e çevrilir ve kuruşa yuvarlanır: mizanın TOPLAM satırı
9876543210.4599991 gibi (takma değer) geliyor; kaynak zaten iki ondalıklı, kalan fazlalık float gürültüsü.
Çözülemeyen metin sessizce 0 sayılmaz: TutarHatasi (kural 9).
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

KURUS = Decimal("0.01")
_ISARETLER = ("TL", "TRY", "₺")


class TutarHatasi(ValueError):
    """Tutar metni çözülemedi."""


def tutar_oku(deger: object) -> Decimal | None:
    """Hücre değerini kuruş hassasiyetinde Decimal'e çevirir; boş hücre None."""
    if deger is None:
        return None
    if isinstance(deger, bool):
        raise TutarHatasi(f"tutar olamaz: {deger!r}")
    if isinstance(deger, int):
        return Decimal(deger).quantize(KURUS)
    if isinstance(deger, float):
        return Decimal(str(deger)).quantize(KURUS, rounding=ROUND_HALF_UP)
    if isinstance(deger, Decimal):
        return deger.quantize(KURUS, rounding=ROUND_HALF_UP)
    metin = str(deger).strip()
    if not metin:
        return None
    for isaret in _ISARETLER:
        metin = metin.replace(isaret, "")
    metin = metin.replace(" ", "").replace(" ", "")
    negatif = False
    if metin.startswith("(") and metin.endswith(")"):
        negatif, metin = True, metin[1:-1]
    if metin.startswith("-"):
        negatif, metin = not negatif, metin[1:]
    elif metin.endswith("-"):  # bazı dökümler eksiyi sona yazar: "123,45-"
        negatif, metin = not negatif, metin[:-1]
    if metin.startswith("+"):
        metin = metin[1:]
    try:
        sayi = Decimal(_sadelestir(metin))
    except InvalidOperation:
        raise TutarHatasi(f"tutar çözülemedi: {deger!r}") from None
    sayi = sayi.quantize(KURUS, rounding=ROUND_HALF_UP)
    return -sayi if negatif else sayi


def _sadelestir(metin: str) -> str:
    """Binlik ve ondalık ayırıcıyı çözer; noktalı ondalık metin döner."""
    virgul, nokta = metin.rfind(","), metin.rfind(".")
    if virgul >= 0 and nokta >= 0:
        if virgul > nokta:  # Türkçe: 1.234,56
            return metin.replace(".", "").replace(",", ".")
        return metin.replace(",", "")  # İngilizce: 1,234.56
    if virgul >= 0:
        # Tek virgül ondalıktır (1234,56); birden çok virgül İngilizce binliktir (1,234,567)
        return metin.replace(",", ".") if metin.count(",") == 1 else metin.replace(",", "")
    if nokta >= 0:
        parcalar = metin.split(".")
        # "1.234.567" ya da "1.234" (üç haneli grup) Türkçe binliktir; "1234.56" ve "0.5" ondalıktır
        if len(parcalar) > 2 or (len(parcalar[0]) <= 3 and len(parcalar[1]) == 3):
            return metin.replace(".", "")
    return metin


def tutar_yaz(deger: Decimal) -> str:
    """Türkçe biçim: 1.234.567,89 (negatifte başa eksi)."""
    sayi = deger.quantize(KURUS, rounding=ROUND_HALF_UP)
    govde = f"{abs(sayi):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"-{govde}" if sayi < 0 else govde


def toplam(degerler: list[Decimal | None]) -> Decimal:
    """Boşları 0 sayarak toplar; sonuç kuruş hassasiyetinde."""
    return sum((d for d in degerler if d is not None), Decimal("0")).quantize(KURUS)
