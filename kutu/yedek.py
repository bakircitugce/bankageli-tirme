"""
Yedek aracı (T-12 b) — `docker compose run --rm yedek <komut>`:
    al                                      yedek alır (bilgisayarın ./yedekler klasörüne) ve geri yükleyerek doğrular
    liste                                   klasördeki yedekler
    dogrula DOSYA                           var olan bir yedeğin geri yükleme provası (DOSYA: listedeki dosya adı)
    geri-yukle DOSYA --onayla               yedeği canlı verinin yerine koyar (önce: docker compose stop arka-uc; sonra: docker compose up -d)
Bu araç veritabanının süper şifresini görür (/sirlar): yedek bütün satırları okur, geri yükleme veritabanı açar; arka uç kutusu
bunları yapamaz (sınırlı hesap). Yedekler kutuların dışında, bilgisayarın ./yedekler klasöründe durur: `docker compose down -v`
onları silmez. Komutların kendisi uygulama/yedek/ içinde; burası yalnız adresleri verir.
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
    os.execv(sys.executable, [sys.executable, "/kutu/calistir.py", "uygulama.yedek", *sys.argv[1:]])  # T-40: -m derlenmiş kodda çalışmaz


if __name__ == "__main__":
    main()
