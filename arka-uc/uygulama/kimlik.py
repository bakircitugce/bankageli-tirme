"""
Kimlik numaraları — VKN (10 hane, vergi kimlik) ve TCKN (11 hane) sağlama algoritmaları; mükellef kartı ve e-fatura
tarafları bununla doğrulanır. Yanlış numara sessizce kaydedilmez (kural 9).
"""

from __future__ import annotations


def vkn_gecerli(metin: str) -> bool:
    """10 haneli vergi kimlik numarası sağlaması (GİB algoritması)."""
    v = metin.strip()
    if len(v) != 10 or not v.isdigit():
        return False
    haneler = [int(k) for k in v]
    toplam = 0
    for i in range(9):
        gecici = (haneler[i] + 10 - (i + 1)) % 10
        toplam += 9 if gecici == 9 else (gecici * (2 ** (10 - (i + 1)))) % 9
    kontrol = (10 - toplam % 10) % 10
    return kontrol == haneler[9]


def tckn_gecerli(metin: str) -> bool:
    """11 haneli T.C. kimlik numarası sağlaması."""
    t = metin.strip()
    if len(t) != 11 or not t.isdigit() or t[0] == "0":
        return False
    h = [int(k) for k in t]
    onuncu = ((h[0] + h[2] + h[4] + h[6] + h[8]) * 7 - (h[1] + h[3] + h[5] + h[7])) % 10
    onbirinci = sum(h[:10]) % 10
    return h[9] == onuncu and h[10] == onbirinci


def kimlik_turu(metin: str) -> str | None:
    """'vkn', 'tckn' ya da None (geçersiz)."""
    if vkn_gecerli(metin):
        return "vkn"
    if tckn_gecerli(metin):
        return "tckn"
    return None


def vkn_kontrol_hanesi(ilk_dokuz: str) -> str:
    """Testler ve örnek üretimi için: 9 haneden onuncu haneyi üretir."""
    if len(ilk_dokuz) != 9 or not ilk_dokuz.isdigit():
        raise ValueError("9 rakam olmalı")
    for aday in range(10):
        if vkn_gecerli(ilk_dokuz + str(aday)):
            return str(aday)
    raise ValueError("kontrol hanesi bulunamadı")
