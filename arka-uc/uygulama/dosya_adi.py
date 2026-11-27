"""
Yüklenen dosyanın adı (`X-Dosya-Adi` başlığı) — bütün yükleme uçları adı buradan okur (T-46).

🔴 Tarayıcı istek başlığında ISO-8859-1 dışında harf taşıyamaz: adında ı, İ, ş, ğ olan dosyada fetch isteği HİÇ göndermez, ekran
yalnız "Sunucuya ulaşılamadı" der. Tuğçe'nin kabul denemesinde mizan bu yüzden yüklenemedi (T-46; örnek paketteki 101 dosyadan adında
bu harfler olan ikisi de mizandı, ikisinde de "İ"). Ekran adı yüzde kodlamasıyla gönderir (encodeURIComponent, arayuz/src/api/
istemci.ts `dosyaAdi`); burada geri çözülür. Kodlanmamış ad (eski ekran, curl) olduğu gibi okunur — içinde "%" ve iki onaltılık hane
yoksa değişmez. Bozuk kodlama düşürülmez (yerine "�"): ad yalnız gösterim, saklama ve denetim içindir; okuyucular dosyanın içine bakar.
"""

from __future__ import annotations

from urllib.parse import unquote

from fastapi import Request

BASLIK = "X-Dosya-Adi"
EN_UZUN = 200


def yuklenen_dosya_adi(istek: Request, yoksa: str = "") -> str:
    """İsteğin dosya adı: yüzde kodlaması çözülmüş, en çok 200 harf; başlık yoksa `yoksa`."""
    ham = istek.headers.get(BASLIK)
    if ham is None:
        return yoksa
    return unquote(ham)[:EN_UZUN]
