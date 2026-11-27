"""
NACE yükleyici — `python -m uygulama.nace.yukleyici <excel> [--surum 2026.03]`.

Dosya tek sayfada yan yana iki tablo taşır (veri/referans, 2026.03): solda A–F sektör kodu/tanımı, meslek kodu/tanımı,
NACE Rev. 2.1 kodu/tanımı (her NACE bir mesleğe); sağda G–H "GÜNCEL" başlığıyla güncel NACE listesi. Yükleme tekrar
çalıştırılabilir (upsert). Başlıklar adından bulunur; bulunamazsa açık hata.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass
from pathlib import Path

import openpyxl
import psycopg

from .. import ortam
from ..mizan.excel_okuyucu import anahtar


class NaceOkumaHatasi(ValueError):
    """Liste okunamadı (başlık yok, sütun eksik)."""


@dataclass
class NaceVerisi:
    meslekler: dict[str, tuple[str, str, str]]  # meslek_kodu → (meslek_tanim, sektor_kodu, sektor_tanim)
    nace_meslek: dict[str, tuple[str, str]]  # nace_kodu → (meslek_kodu, nace_tanim)
    guncel: dict[str, str]  # nace_kodu → tanım


def oku(yol: Path) -> NaceVerisi:
    kitap = openpyxl.load_workbook(yol, read_only=True, data_only=True)
    try:
        sayfa = kitap.worksheets[0]
        satirlar = [list(r) for r in sayfa.iter_rows(values_only=True)]
    finally:
        kitap.close()
    if not satirlar:
        raise NaceOkumaHatasi("sayfa boş")
    basliklar = {anahtar(v): j for j, v in enumerate(satirlar[0]) if v is not None and str(v).strip()}
    sol = {ad: _sutun(basliklar, *adaylar) for ad, adaylar in (
        ("sektor_kodu", ("sektor kodu",)), ("sektor_tanim", ("sektor tanim",)), ("meslek_kodu", ("meslek kodu",)),
        ("meslek_tanim", ("meslek tanim",)), ("nace_kodu", ("nace rev. 2.1 kodu", "nace kodu")), ("nace_tanim", ("nace rev.2.1 tanim", "nace rev. 2.1 tanim", "nace tanim")))}
    guncel_baslik = next((j for k, j in basliklar.items() if k.startswith("guncel")), None)
    if guncel_baslik is None:
        raise NaceOkumaHatasi("GÜNCEL sütunu bulunamadı")
    guncel_kod, guncel_tanim = guncel_baslik - 1, guncel_baslik  # kod GÜNCEL'in solundaki (başlıksız) sütunda, tanım altında
    veri = NaceVerisi({}, {}, {})
    for satir in satirlar[1:]:
        satir = satir + [None] * (guncel_tanim + 1 - len(satir))
        s = {ad: _metin(satir[j]) for ad, j in sol.items()}
        if s["meslek_kodu"] and s["nace_kodu"]:
            veri.meslekler.setdefault(s["meslek_kodu"], (s["meslek_tanim"], s["sektor_kodu"], s["sektor_tanim"]))
            veri.nace_meslek[s["nace_kodu"]] = (s["meslek_kodu"], s["nace_tanim"])
        kod, tanim = _metin(satir[guncel_kod]), _metin(satir[guncel_tanim])
        if kod and tanim:
            veri.guncel[kod] = tanim
    if not veri.guncel:
        raise NaceOkumaHatasi("güncel NACE listesi boş")
    return veri


def _sutun(basliklar: dict[str, int], *adaylar: str) -> int:
    for aday in adaylar:
        if aday in basliklar:
            return basliklar[aday]
    raise NaceOkumaHatasi(f"sütun bulunamadı: {adaylar[0]}")


def _metin(deger: object) -> str:
    return str(deger).strip() if deger is not None else ""


def yukle(bag: psycopg.Connection, veri: NaceVerisi, surum: str) -> dict[str, int]:
    """Tabloları günceller (upsert); sayıları döner. Çağıran işlem (transaction) yönetir."""
    for kod, tanim in veri.guncel.items():
        bag.execute("INSERT INTO nace_kodlari (kod, tanim, surum) VALUES (%s, %s, %s) ON CONFLICT (kod) DO UPDATE SET tanim = EXCLUDED.tanim, surum = EXCLUDED.surum",
                    (kod, tanim, surum))
    for meslek_kodu, (meslek_tanim, sektor_kodu, sektor_tanim) in veri.meslekler.items():
        bag.execute("INSERT INTO meslekler (meslek_kodu, meslek_tanim, sektor_kodu, sektor_tanim) VALUES (%s, %s, %s, %s) "
                    "ON CONFLICT (meslek_kodu) DO UPDATE SET meslek_tanim = EXCLUDED.meslek_tanim, sektor_kodu = EXCLUDED.sektor_kodu, sektor_tanim = EXCLUDED.sektor_tanim",
                    (meslek_kodu, meslek_tanim, sektor_kodu, sektor_tanim))
    for nace_kodu, (meslek_kodu, nace_tanim) in veri.nace_meslek.items():
        bag.execute("INSERT INTO nace_meslek (nace_kodu, meslek_kodu, nace_tanim) VALUES (%s, %s, %s) "
                    "ON CONFLICT (nace_kodu) DO UPDATE SET meslek_kodu = EXCLUDED.meslek_kodu, nace_tanim = EXCLUDED.nace_tanim",
                    (nace_kodu, meslek_kodu, nace_tanim))
    return {"nace": len(veri.guncel), "meslek": len(veri.meslekler), "eslesme": len(veri.nace_meslek)}


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(description="NACE listesini veritabanına yükler")
    ayristirici.add_argument("dosya", type=Path)
    ayristirici.add_argument("--surum", default="")
    secenek = ayristirici.parse_args(argv)
    ortam.env_dosyasini_yukle()
    url = os.environ.get("VERITABANI_GOC_URL", "").strip() or os.environ.get("VERITABANI_URL", "").strip()
    if not url:
        print("VERITABANI_URL tanımlı değil", file=sys.stderr)
        return 1
    try:
        veri = oku(secenek.dosya)
    except (NaceOkumaHatasi, OSError) as hata:
        print(f"liste okunamadı: {hata}", file=sys.stderr)
        return 1
    with psycopg.connect(url) as bag:
        with bag.transaction():
            sayilar = yukle(bag, veri, secenek.surum or secenek.dosya.stem[-7:])
    print(f"yüklendi: {sayilar['nace']} NACE kodu, {sayilar['meslek']} meslek, {sayilar['eslesme']} eşleşme")
    return 0


if __name__ == "__main__":
    sys.exit(main())
