"""
Kurulum hizmeti (T-12 b) — tek seferlik, her `docker compose up`ta çalışır: göçler, büro, ilk yönetici, sınırlı uygulama hesabı
(açılır ya da şifresi ve yetkileri güncellenir) ve NACE listesi. Veritabanının süper şifresini gören hizmet budur; arka uç kutusu
görmez. Herhangi bir adım başarısızsa çıkış kodu sıfır değildir ve arka uç açılmaz (compose: service_completed_successfully; fail-closed).
🔴 Güncelleme (T-12 b): veritabanında bekleyen göç varsa ÖNCE yedek alınır (bilgisayarın ./yedekler klasörüne) ve geri yükleme provası
yapılır; prova bekleyen göçleri verinin KOPYASINDA dener. Yedek alınamaz ya da prova tutmazsa göç canlı veriye uygulanmaz, kurulum
durur, arka uç açılmaz: canlı veri eski hâliyle kalır. İlk kurulumda (şema yok) yedeklenecek veri yoktur, adım atlanır.
Ortamda ILK_YONETICI_SIFRE verilmişse üretilen şifrenin yerine o kullanılır (deneme ve kabul testleri için).
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path[:0] = ["/kutu", "/uygulama"]
import adresler  # noqa: E402

NACE_LISTESI = sorted(Path("/veri/referans").glob("*.xlsx"))
YEDEK_KLASORU = "/yedekler"
CALISTIRICI = "/kutu/calistir.py"  # T-40: pakette uygulama derlenmiş; derlenmiş modül `python -m` ile çalışmaz


def calistir(komut: list[str], ad: str) -> None:
    if subprocess.run(komut).returncode != 0:
        sys.exit(f"kurulum tamamlanmadı: {ad} başarısız (arka uç açılmayacak)")


def bekleyen_gocler() -> list[str] | None:
    from uygulama import goc  # noqa: PLC0415

    return goc.bekleyenler(os.environ["VERITABANI_GOC_URL"])


def guncelleme_oncesi_yedek() -> None:
    bekleyen = bekleyen_gocler()
    if not bekleyen:  # None: ilk kurulum · []: şema güncel
        return
    print(f"güncelleme: {len(bekleyen)} göç bekliyor ({', '.join(bekleyen)}); önce yedek alınıyor ve verinin kopyasında deneniyor", flush=True)
    calistir([sys.executable, CALISTIRICI, "uygulama.yedek", "al", "--klasor", YEDEK_KLASORU, "--etiket", "guncelleme-oncesi"],
             "güncelleme öncesi yedek ve göç provası (canlı veriye dokunulmadı)")


def main() -> None:
    os.environ.setdefault("VERITABANI_GOC_URL", adresler.goc_adresi())
    os.environ.setdefault("VERITABANI_URL", adresler.uygulama_adresi())
    if not os.environ.get("ILK_YONETICI_SIFRE"):
        os.environ["ILK_YONETICI_SIFRE"] = adresler.ilk_yonetici_sifresi()
    guncelleme_oncesi_yedek()
    calistir([sys.executable, CALISTIRICI, "uygulama.kurulum"], "kurulum (göçler, büro, ilk yönetici, uygulama hesabı)")
    if not NACE_LISTESI:
        sys.exit("kurulum tamamlanmadı: NACE listesi imajda yok (veri/referans)")
    calistir([sys.executable, CALISTIRICI, "uygulama.nace.yukleyici", str(NACE_LISTESI[0]), "--surum", "2026.03"], "NACE listesi")
    print("kurulum tamam: şema güncel, uygulama hesabı hazır", flush=True)


if __name__ == "__main__":
    main()
