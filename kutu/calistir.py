"""
Paketin komut çalıştırıcısı (T-40) — `python /kutu/calistir.py <modül> [argümanlar]`, ör. `python /kutu/calistir.py uygulama.yedek al`.
🔴 Pakette uygulama makine koduna derlenmiş TEK modüldür (K-71): okunur kaynak kodu kutuya girmez. Derlenmiş modül `python -m` ile
çalıştırılamaz: Python'un -m yolu modülün Python kod nesnesini ister, derlenmiş modülde o yok (kutuda denendi: "nuitka_module_loader has
no attribute get_code"). Bu yüzden kutu betikleri uygulamanın komutlarını buradan çağırır: modül içe aktarılır (paketse içindeki
__main__), main()'i çalıştırılır, çıkış kodu aynen döner — `python -m` ile aynı sonuç. Geliştirmede (kaynak kodla) de aynı şekilde çalışır.
"""

from __future__ import annotations

import importlib
import sys

sys.path[:0] = ["/kutu", "/uygulama"]


def calistir(ad: str, argumanlar: list[str]) -> int:
    """`python -m <ad> <argumanlar>`ın derlenmiş kodda da çalışan karşılığı: modülün main()'i, sys.argv modülün kendi adıyla."""
    modul = importlib.import_module(ad)
    if hasattr(modul, "__path__"):  # paket: -m gibi içindeki __main__ çalışır
        modul = importlib.import_module(f"{ad}.__main__")
    sys.argv = [ad, *argumanlar]
    return modul.main()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit("kullanım: python /kutu/calistir.py <modül> [argümanlar]")
    sys.exit(calistir(sys.argv[1], sys.argv[2:]))
