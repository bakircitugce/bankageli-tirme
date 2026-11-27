"""
Şifre — bcrypt özeti ve doğrulama; zayıf şifre kuralları.

Maliyet (tur sayısı) ayardan gelir (SIFRE_MALIYETI, varsayılan 12; testlerde 4 ki hızlı koşsun). bcrypt 72 bayttan uzun
şifreyi kabul etmez; uzun şifre sessizce kesilmez, reddedilir. Düz şifre hiçbir günlüğe, denetim kaydına ya da hata metnine yazılmaz.
"""

from __future__ import annotations

import bcrypt

EN_AZ_UZUNLUK = 8
EN_COK_BAYT = 72
# Kullanıcı yokken de aynı sürede cevap vermek için (zamanlama sızıntısı) karşılaştırılan sahte özet
_SAHTE_OZET = bcrypt.hashpw(b"sahte-sifre-zamanlama", bcrypt.gensalt(rounds=4))


def ozetle(sifre: str, maliyet: int) -> str:
    return bcrypt.hashpw(sifre.encode("utf-8"), bcrypt.gensalt(rounds=maliyet)).decode("ascii")


def dogru_mu(sifre: str, ozet: str | None) -> bool:
    """Özet yoksa da bir karşılaştırma yapılır (sahte özetle), böylece var olmayan kullanıcı daha hızlı cevap almaz."""
    try:
        if ozet is None:
            bcrypt.checkpw(sifre.encode("utf-8"), _SAHTE_OZET)
            return False
        return bcrypt.checkpw(sifre.encode("utf-8"), ozet.encode("ascii"))
    except ValueError:
        return False


def zayiflik(sifre: str, kullanici_adi: str) -> str | None:
    """Şifre kabul edilemezse nedeni ('kisa', 'uzun', 'kullanici_adi', 'tek_tur'); kabul edilirse None."""
    if len(sifre) < EN_AZ_UZUNLUK:
        return "kisa"
    if len(sifre.encode("utf-8")) > EN_COK_BAYT:
        return "uzun"
    if sifre.lower() == kullanici_adi.lower():
        return "kullanici_adi"
    if sifre.isdigit() or sifre.isalpha():
        return "tek_tur"
    return None
