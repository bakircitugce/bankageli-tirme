"""
Kutunun sırları (T-12 a; b: iki birim) — ilk çalıştırmada şifreler rastgele üretilir ve birimlerde saklanır; sonraki çalıştırmalarda
dokunulmaz. Şifreler ne depoya ne imaja girer; birimler silinmedikçe (docker compose down -v) kalır.
  /sirlar/db_sifresi                 veritabanının süper şifresi (arka uç kutusuna bağlanmaz)
  /uygulama-sirri/uygulama_sifresi   sınırlı uygulama hesabının şifresi
  /uygulama-sirri/yonetici_sifresi   ilk yönetici şifresi
T-12 a düzeninde ilk yönetici şifresi /sirlar'daydı: oradaysa yeni yerine taşınır (şifre değişmez, giriş bozulmaz).
compose.yaml'daki `sirlar` hizmeti çalıştırır; veritabanı, kurulum ve arka uç ondan sonra açılır.
"""

from __future__ import annotations

import secrets
import string
import sys
from pathlib import Path

SIRLAR, UYGULAMA_SIRRI = Path("/sirlar"), Path("/uygulama-sirri")
HARF, RAKAM = string.ascii_letters, string.digits


def uret(uzunluk: int) -> str:
    """Harf ve rakam karışık rastgele şifre (ilk yönetici kuralı: en az bir harf ve bir rakam)."""
    while True:
        sifre = "".join(secrets.choice(HARF + RAKAM) for _ in range(uzunluk))
        if any(k in HARF for k in sifre) and any(k in RAKAM for k in sifre):
            return sifre


def _dolu(yol: Path) -> bool:
    return yol.is_file() and bool(yol.read_text(encoding="utf-8").strip())


def hazirla(sirlar: Path = SIRLAR, uygulama_sirri: Path = UYGULAMA_SIRRI) -> None:
    eski, yeni = sirlar / "yonetici_sifresi", uygulama_sirri / "yonetici_sifresi"
    if _dolu(eski) and not _dolu(yeni):
        yeni.write_text(eski.read_text(encoding="utf-8").strip(), encoding="utf-8")
        yeni.chmod(0o644)
        print("yonetici_sifresi: yeni birime taşındı")
    if _dolu(yeni) and eski.exists():
        eski.unlink()  # süper şifrenin biriminde başka sır kalmasın
    for yol, uzunluk in ((sirlar / "db_sifresi", 32), (uygulama_sirri / "uygulama_sifresi", 32), (yeni, 14)):
        if _dolu(yol):
            print(f"{yol.name}: zaten var")
            continue
        yol.write_text(uret(uzunluk), encoding="utf-8")
        yol.chmod(0o644)  # veritabanı kutusu başka kullanıcıyla okur; birimler yalnız bu kutuların
        print(f"{yol.name}: üretildi")


def main() -> int:
    hazirla()
    return 0


if __name__ == "__main__":
    sys.exit(main())
