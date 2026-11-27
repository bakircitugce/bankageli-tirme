"""
Arka uç kutusunun açılışı (T-12 a; b: sınırlı hesap) — `docker compose up` ile, kurulum hizmeti başarıyla bittikten sonra çalışır.
Sırayla: sınırlı uygulama hesabının adresi ortama yazılır, giriş bilgisi yazılır, sunucu başlar. Şemayı bu kutu kurmaz (kurulum
hizmeti kurar); şema eksikse ya da hesap sınırlı değilse uygulama açılmaz (fail-closed).
🔴 Bu kutuda veritabanının süper şifresi yoktur (/sirlar bağlı değil) ve SINIRLI_HESAP_ZORUNLU ortamdan kapatılamaz: paket yalıtımı
atlayan hesapla çalışmaz. İlk yönetici şifresi yalnız giriş bilgisini yazan adıma verilir, sunucunun ortamına geçmez.
Giriş bilgisi yazılamazsa açılış sürer (bilgidir).
"""

from __future__ import annotations

import os
import subprocess
import sys

sys.path.insert(0, "/kutu")
import adresler  # noqa: E402


def main() -> None:
    os.environ.setdefault("VERITABANI_URL", adresler.uygulama_adresi())
    os.environ.pop("VERITABANI_GOC_URL", None)
    os.environ["SINIRLI_HESAP_ZORUNLU"] = "true"
    ilk_sifre = os.environ.pop("ILK_YONETICI_SIFRE", "") or adresler.ilk_yonetici_sifresi()
    subprocess.run([sys.executable, "/kutu/giris_bilgisi.py"], env={**os.environ, "ILK_YONETICI_SIFRE": ilk_sifre})
    os.execv(sys.executable, [sys.executable, "-m", "uvicorn", "uygulama.ana:uygulama_olustur", "--factory", "--host", "0.0.0.0",
                              "--port", "8190", "--proxy-headers", "--forwarded-allow-ips", "*"])


if __name__ == "__main__":
    main()
