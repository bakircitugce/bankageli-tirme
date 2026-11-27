"""
Aramanın metin katlaması (T-55, saf): Türkçe harflerde büyük-küçük ve noktalı-noktasız fark etmeden eşleşsin — "gıda", "GIDA",
"Gida" aynı (veritabanının lower()'ı Türkçe I / İ'yi bilmez: "GIDA" → "gida", "gıda" ile tutmazdı). Python'daki katla ile SQL'deki
katlama_sql aynı harf tablosunu kullanır (TURKCE → ASCII, sonra küçült); test ikisinin aynı sonucu verdiğini veritabanında denetler.
Aranan metindeki LIKE işaretleri (%, _, \\) kaçırılır: "%" yazan her şeyi bulmasın.
"""

from __future__ import annotations

TURKCE = "İIıŞşĞğÜüÖöÇç"
ASCII = "iiissgguuoocc"
_TABLO = str.maketrans(TURKCE, ASCII)


def katla(metin: str) -> str:
    return metin.translate(_TABLO).lower()


def katlama_sql(sutun: str) -> str:
    """SQL'de aynı katlama; sütun adı koddan gelir (kullanıcıdan değil)."""
    return f"lower(translate({sutun}, '{TURKCE}', '{ASCII}'))"


def _kacir(metin: str) -> str:
    return metin.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def icinde(metin: str) -> str:
    """LIKE deseni: katlanmış metin herhangi bir yerde geçsin."""
    return f"%{_kacir(katla(metin))}%"


def basinda(metin: str) -> str:
    """LIKE deseni: metinle başlasın (hesap kodu, VKN); katlanmaz — kod ve numara rakam ve nokta."""
    return f"{_kacir(metin)}%"
