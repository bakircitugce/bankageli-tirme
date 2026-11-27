"""
Arka uç imajının İÇİNDE çalışır (T-42): paketteki açık kaynak bileşenlerin lisans bilgisini tek JSON olarak yazar — Python kitaplıkları
(ad, sürüm, lisans ifadesi, dağıtımın içindeki lisans dosyalarının metni), Python'un kendi lisansı, Debian paketleri (ad, sürüm), Debian'ın
standart lisans metinleri, görüntüden okuma motorunun (Tesseract) telif dosyaları, psycopg'nin telif satırı ve psycopg-binary'nin içindeki
derlenmiş kitaplıklar. teslim/lisans_toplama.py bu dosyayı imajdaki Python'a standart girdiden verir; yalnız standart kitaplık kullanır.
Bilgi paketin KENDİSİNDEN okunur: listede ne varsa müşteriye giden imajda o vardır.
"""

from __future__ import annotations

import importlib.metadata as md
import json
import os
import re
import subprocess
import sys

LISANS_DOSYASI = re.compile(r"(^|/)(licen[cs]es?|copying|notice|authors)([./_-]|$)", re.I)
STANDART = ("Apache-2.0", "GPL-2", "GPL-3", "LGPL-2.1", "LGPL-3", "MPL-2.0")
TESSERACT = ("tesseract-ocr", "libtesseract5", "liblept5", "tesseract-ocr-tur", "tesseract-ocr-eng", "tesseract-ocr-osd")
SITE = f"/usr/local/lib/python{sys.version_info.major}.{sys.version_info.minor}/site-packages"


def _oku(yol: str) -> str:
    with open(yol, encoding="utf-8", errors="replace") as dosya:
        return dosya.read()


def kitapliklar() -> list[dict]:
    """Kurulu Python dağıtımları: ad, sürüm, lisans (ifade, yoksa License alanı, o da yoksa sınıflandırma) ve lisans dosyalarının metni."""
    sonuc = []
    for dagitim in md.distributions():
        bilgi = dagitim.metadata
        siniflar = [s.split(" :: ")[-1] for s in (bilgi.get_all("Classifier") or []) if s.startswith("License ::")]
        lisans = bilgi.get("License-Expression") or (bilgi.get("License") or "").strip() or ", ".join(siniflar)
        metinler = []
        for dosya in sorted(dagitim.files or [], key=str):
            if LISANS_DOSYASI.search(str(dosya)) and os.path.isfile(dagitim.locate_file(dosya)):
                metinler.append({"dosya": str(dosya).split(".dist-info/", 1)[-1], "metin": _oku(str(dagitim.locate_file(dosya)))})
        sonuc.append({"ad": bilgi["Name"], "surum": bilgi["Version"], "lisans": lisans, "metinler": metinler})
    return sorted(sonuc, key=lambda k: k["ad"].lower())


def debian_paketleri() -> list[dict]:
    """Debian paketleri: ad, sürüm ve kaynak paketi (kaynak kodun yeri kaynak paketin adıyla bulunur)."""
    bicim = "-f=${Package}\t${Version}\t${source:Package}\t${source:Version}\n"
    cikti = subprocess.run(["dpkg-query", "-W", bicim], capture_output=True, text=True, check=True).stdout
    return [dict(zip(("ad", "surum", "kaynak", "kaynak_surum"), satir.split("\t"))) for satir in cikti.splitlines() if satir]


def main() -> int:
    psycopg_basi = _oku(f"{SITE}/psycopg/__init__.py").splitlines()[:20]
    kitaplik_klasoru = f"{SITE}/psycopg_binary.libs"
    veri = {
        "python": {"surum": sys.version.split()[0], "metin": _oku(f"/usr/local/lib/python{sys.version_info.major}.{sys.version_info.minor}/LICENSE.txt")},
        "kitapliklar": kitapliklar(),
        "debian": debian_paketleri(),
        "standart": {ad: _oku(f"/usr/share/common-licenses/{ad}") for ad in STANDART},
        "tesseract": {ad: _oku(f"/usr/share/doc/{ad}/copyright") for ad in TESSERACT},
        "psycopg_telif": [s.lstrip("# ").strip() for s in psycopg_basi if "Copyright" in s],
        "psycopg_kitapliklari": sorted(os.listdir(kitaplik_klasoru)) if os.path.isdir(kitaplik_klasoru) else [],
    }
    json.dump(veri, sys.stdout, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
