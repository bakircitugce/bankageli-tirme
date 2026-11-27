"""
Otomatik yedek (T-12 c; K-25) — kutuda "yedekci" hizmeti: `docker compose up` ile başlar ve hep çalışır. Günde bir yedek (o gün bilgisayar
kapalıysa açılınca ilk turda), "Şimdi yedek al" istekleri, ikinci yere kopya, saklama kuralı (uygulama/yedek/otomatik.py). İkinci yer
kurulumda bir kez gösterilir (CONSTAT_IKINCI_YER; compose.yaml); gösterilmediyse yedekler yalnız ./yedekler'de durur, Yedekler sayfası uyarır.
Bu hizmet veritabanının süper şifresini görür (/sirlar): yedek bütün büroların bütün satırlarını okur; arka uç bunu yapamaz ve yapmamalı
(sınırlı hesap, K-31). Burası yalnız adresleri ve klasörleri verir.
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, "/kutu")
import adresler  # noqa: E402


def main() -> None:
    os.environ.setdefault("VERITABANI_GOC_URL", adresler.goc_adresi())
    os.environ.setdefault("VERITABANI_URL", adresler.uygulama_adresi())
    os.environ.setdefault("YEDEK_KLASORU", "/yedekler")
    ikinci = "/ikinci-yer" if os.environ.get("IKINCI_YER_GOSTERILDI") else ""
    os.execv(sys.executable, [sys.executable, "/kutu/calistir.py", "uygulama.yedek", "otomatik", "--ikinci-yer", ikinci])  # T-40


if __name__ == "__main__":
    main()
