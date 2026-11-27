"""
Teslim paketinin lisans sabitlerini yazar (T-31 2. parça; T-41) — yalnız paket yapımında, kök kullanıcıyla çalışır (kutu/arka-uc.Dockerfile,
derleme aşaması, derlemeden ÖNCE): `python -m uygulama.lisans.paket_yaz <açık anahtar> <paket izi>` → paket.py: PAKET = True, açık anahtar
ve gizli paket izi. Anahtar 32 baytlık Ed25519 açık anahtarı değilse ya da iz yoksa / geçersizse yapım AÇIK hata verir (bozuk anahtarla
her lisans reddedilir, paket kimseyi içeri almazdı; izsiz teslim paketi kime verildiği bilinmeden dolaşırdı — T-41, K-72). Dosya kökün
olur; uygulama kullanıcısı okur, değiştiremez. Açık anahtar gizli değildir; gizli anahtar hiçbir zaman imaja girmez (araclar/lisans/).
Paket izini lisans aracı verir (`paket-izi`): aynı büronun güncelleme paketi aynı izle yapılır.
"""

from __future__ import annotations

import sys
from pathlib import Path

from . import iz as paket_izi
from .imza import acik_anahtar_gecerli

PAKET_DOSYASI = Path(__file__).with_name("paket.py")
SABLON = '''"""Teslim paketi (T-31 2. parça, T-41): lisans her zaman zorunlu; açık anahtar ve gizli paket izi yapımda gömüldü (paket_yaz.py). Elle değiştirilmez."""

PAKET = True
ACIK_ANAHTAR = "{anahtar}"
IZ = "{iz}"
'''


def yaz(anahtar: str, iz: str, dosya: Path = PAKET_DOSYASI) -> None:
    anahtar, iz = anahtar.strip(), iz.strip().upper()
    if not acik_anahtar_gecerli(anahtar):  # yalnız base64url harfleri: şablona tırnak ya da kod giremez
        raise ValueError("lisans açık anahtarı geçersiz: lisans aracının verdiği açık anahtar yazısı olmalı")
    if not paket_izi.gecerli(iz):  # yalnız numara alfabesinin harfleri: şablona tırnak ya da kod giremez
        raise ValueError("gizli paket izi yok ya da geçersiz: teslim paketinde zorunlu (lisans aracı: paket-izi)")
    dosya.write_text(SABLON.format(anahtar=anahtar, iz=iz), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("kullanım: python -m uygulama.lisans.paket_yaz <açık anahtar> <paket izi>")
    try:
        yaz(sys.argv[1], sys.argv[2])
    except ValueError as hata:
        sys.exit(f"PAKET YAPILAMADI: {hata}")
    print("lisans: teslim paketi — lisans her zaman zorunlu, gizli paket izi gömülü")
