"""
Üçüncü taraf lisans bilgisini toplar (T-42) — yapılmış imajlardan ve ekranın kilit dosyasından; metni lisans_metinleri.py yazar.
Arka uç imajı: imaj_icinden.py imajdaki Python'a standart girdiden verilir (Python kitaplıkları, Debian paketleri, standart lisans metinleri,
Tesseract). Derleme aşaması: Nuitka'nın sürümü, NOTICE ve çalışma zamanı istisnası (derlenmiş modülde Nuitka'nın çalışma zamanı kodu var).
Ekran ve veritabanı imajları (Alpine): kurulu paketler ve lisans adları (apk), nginx'in telif dosyaları, PostgreSQL'in sürümü. Ekranın
kitaplıkları: package-lock.json'da ürüne giren (geliştirme dışı) paketler ve node_modules'taki lisans dosyaları.
🔴 Eksik bilgi sessizce atlanmaz: lisans dosyası bulunamayan ekran kitaplığı, okunamayan apk satırı, boş çıktı → LisansHatasi (paket yapılmaz).
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

BURASI = Path(__file__).resolve().parent
APK_SATIRI = re.compile(r"^(?P<ad>\S+)-(?P<surum>[^-\s]+-r\d+) \S+ \{(?P<kaynak>[^}]*)\} \((?P<lisans>.*)\) \[installed\]$")
LISANS_DOSYASI = re.compile(r"^(licen[cs]e|copying|notice)", re.I)
NUITKA = "/usr/local/lib/python3.12/site-packages/nuitka-{surum}.dist-info/licenses"


class LisansHatasi(RuntimeError):
    """Lisans bilgisi eksik ya da okunamadı: lisans listesi eksik kalırdı, paket yapılmaz."""


def _calistir(komut: list[str], girdi: str | None = None) -> str:
    sonuc = subprocess.run(komut, input=girdi, capture_output=True, encoding="utf-8")
    if sonuc.returncode != 0 or not sonuc.stdout.strip():
        raise LisansHatasi(f"{' '.join(komut[:6])} … çalışmadı ({sonuc.returncode}): {sonuc.stderr.strip()[-400:]}")
    return sonuc.stdout


def _imajda(imaj: str, *komut: str, girdi: str | None = None, giris: str = "sh") -> str:
    secenek = ["-i"] if girdi is not None else []
    return _calistir(["docker", "run", "--rm", *secenek, "--network", "none", "--entrypoint", giris, imaj, *komut], girdi)


def arka_uc(imaj: str) -> dict:
    """Arka uç imajının içinden: imaj_icinden.py'nin JSON çıktısı."""
    return json.loads(_imajda(imaj, "-", girdi=(BURASI / "imaj_icinden.py").read_text(encoding="utf-8"), giris="python"))


def apk_listesi(cikti: str) -> list[dict]:
    """`apk list -I` çıktısı → [{ad, surum, kaynak, lisans}]; tanınmayan satır açık hata (liste eksik kalmasın). Adı noktayla başlayan
    satırlar yazılım değil, imajı yapanın bağımlılık grubu (`apk add --virtual`, ör. postgres imajının .postgresql-rundeps'i): atlanır."""
    paketler = []
    for satir in cikti.splitlines():
        if not satir.strip() or satir.startswith("WARNING") or satir.startswith("."):
            continue
        eslesme = APK_SATIRI.match(satir.strip())
        if not eslesme:
            raise LisansHatasi(f"apk satırı okunamadı: {satir!r}")
        paketler.append(eslesme.groupdict())
    if not paketler:
        raise LisansHatasi("apk listesi boş")
    return paketler


def alpine(imaj: str) -> list[dict]:
    return apk_listesi(_imajda(imaj, "-c", "apk list -I 2>/dev/null"))


def nginx_telifleri(imaj: str) -> list[dict]:
    """nginx ve modüllerinin telif dosyaları (imajın /usr/share/licenses'ı)."""
    adlar = _imajda(imaj, "-c", "ls /usr/share/licenses").split()
    return [{"ad": ad, "metin": _imajda(imaj, "-c", f"cat /usr/share/licenses/{ad}/COPYRIGHT")} for ad in adlar if ad.startswith("nginx")]


def nuitka(derleme_imaji: str) -> dict:
    surum = _imajda(derleme_imaji, "-c", "import importlib.metadata as m; print(m.version('nuitka'))", giris="python").strip()
    klasor = NUITKA.format(surum=surum)
    return {"surum": surum, "notice": _imajda(derleme_imaji, "-c", f"cat {klasor}/NOTICE.txt"),
            "istisna": _imajda(derleme_imaji, "-c", f"cat {klasor}/LICENSE-RUNTIME.txt")}


def postgres_surumu(imaj: str) -> str:
    return _imajda(imaj, "--version", giris="postgres").strip()


def npm_kitapliklari(arayuz: Path) -> list[dict]:
    """Ekrana (ürüne) giren npm paketleri: kilit dosyasında geliştirme dışı olanlar; lisans metni node_modules'tan. Ekran imajı kilit
    dosyasından kurulur (npm ci): node_modules'taki sürüm kilitteki değilse metin başka sürümün olurdu → açık hata."""
    kilit = json.loads((arayuz / "package-lock.json").read_text(encoding="utf-8"))
    sonuc = []
    for yol, bilgi in sorted(kilit["packages"].items()):
        if not yol or bilgi.get("dev") or bilgi.get("devOptional"):
            continue
        klasor = arayuz / yol
        dosyalar = sorted(p for p in klasor.iterdir() if p.is_file() and LISANS_DOSYASI.match(p.name)) if klasor.is_dir() else []
        if not dosyalar:
            raise LisansHatasi(f"ekran kitaplığının lisans dosyası yok: {yol} (önce arayuz/ içinde npm ci)")
        kurulu = json.loads((klasor / "package.json").read_text(encoding="utf-8")).get("version")
        if kurulu != bilgi["version"]:
            raise LisansHatasi(f"{yol}: node_modules'ta {kurulu}, kilit dosyasında {bilgi['version']} (arayuz/ içinde npm ci)")
        sonuc.append({"ad": yol.split("node_modules/")[-1], "surum": bilgi["version"], "lisans": bilgi.get("license", ""),
                      "metinler": [{"dosya": p.name, "metin": p.read_text(encoding="utf-8", errors="replace")} for p in dosyalar]})
    return sonuc


def topla(arka_uc_imaji: str, derleme_imaji: str, kapi_imaji: str, veritabani_imaji: str, arayuz: Path) -> dict:
    """lisans_metinleri.metin'in beklediği bütün veri."""
    return {
        "arka_uc": arka_uc(arka_uc_imaji),
        "nuitka": nuitka(derleme_imaji),
        "kapi": {"imaj": kapi_imaji, "alpine": alpine(kapi_imaji), "nginx": nginx_telifleri(kapi_imaji), "npm": npm_kitapliklari(arayuz)},
        "veritabani": {"imaj": veritabani_imaji, "alpine": alpine(veritabani_imaji), "surum": postgres_surumu(veritabani_imaji),
                       "telif": (BURASI / "metinler" / "postgresql-COPYRIGHT.txt").read_text(encoding="utf-8")},
    }
