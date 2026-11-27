"""
Gizli değerleri metinden ayıklar — hata mesajına ve günlüğe şifre düşmesin diye.

Bağlantı adresindeki şifre (postgresql://kullanici:SIFRE@sunucu/...) ve sürücünün ürettiği "password=..." parçaları
*** olur. Parity dersi: bozuk adreste sürücü adresi olduğu gibi hata metnine yazıyordu.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit

_PASSWORD = re.compile(r"(password=)\S+")
_ADRES_SIFRE = re.compile(r"(://[^:/\s@]+:)[^@\s]+@")


def gizli_ayikla(metin: str, url: str = "") -> str:
    """`metin` içindeki şifreleri gizler; `url` verilirse ondaki şifre de bire bir aranıp silinir."""
    sonuc = metin
    if url:
        try:
            sifre = urlsplit(url).password
        except ValueError:
            sifre = None
        if sifre:
            sonuc = sonuc.replace(sifre, "***")
    sonuc = _PASSWORD.sub(r"\1***", sonuc)
    return _ADRES_SIFRE.sub(r"\1***@", sonuc)
