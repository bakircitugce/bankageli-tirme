"""
Kutunun giriş bilgisi (T-12 a) — açılışta adres ve ilk yönetici yazılır. İlk şifre yalnız hâlâ geçerliyse (kullanıcı değiştirmediyse)
gösterilir: ilk açılışta pencere kaydırılıp kaçırılsa da sonraki her açılışta yeniden görünür, değiştirildikten sonra bir daha yazılmaz.
"""

from __future__ import annotations

import os
import sys

import psycopg

sys.path.insert(0, "/uygulama")
from uygulama import kullanicilar, sifre  # noqa: E402


def main() -> int:
    adres = os.environ.get("CONSTAT_ADRES", "http://localhost:5290")
    ad = os.environ.get("ILK_YONETICI_KULLANICI", "yonetici")
    ilk = os.environ.get("ILK_YONETICI_SIFRE", "")
    with psycopg.connect(os.environ["VERITABANI_URL"]) as bag:
        bulunan = kullanicilar.kullanici_ve_ozet(bag, ad)
    gecerli = bulunan is not None and bool(ilk) and sifre.dogru_mu(ilk, bulunan[1])
    cizgi = "=" * 66
    satirlar = [cizgi, f"  Constat hazır:   {adres}", f"  Kullanıcı adı:   {ad}",
                f"  Şifre:           {ilk}   (ilk şifre; girdikten sonra Hesabım'dan değiştir)" if gecerli
                else "  Şifre:           ilk şifre değiştirilmiş; kendi şifrenle gir", cizgi]
    print("\n".join(satirlar), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
