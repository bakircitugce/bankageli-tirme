"""
Teslim paketi (T-42, K-73): müşteri denemeleri için korumalı hazır paketi yapar, denetler ve tek zip'e koyar (constat-calistir deposunun
sürüm dosyası). Sırayla: (1) ağaç temiz mi — teslim edilen paket kaydedilmiş koddan yapılır (--deneme: kirli ağaçtan; sürümün adında
"-deneme", teslim edilmez); (2) imajlar sürümlü adlarla: arka uç teslim paketi olarak (lisans açık anahtarı + gizli paket izi: lisans hep
zorunlu, mühürlü) ve ekran; (3) imajın İÇİNDE ikinci denetim: derlenmiş, teslim paketi, gömülü anahtar ve iz verilenle aynı, mühür tutuyor,
uygulamanın .py dosyası yok, iz imajın geçmişinde yok; (4) paket dosyası geliştirme dosyasından (paket_dosyasi.py), bayrakları iki yoldan
karşılaştırılır; (5) üçüncü taraf lisansları paketin içinden (lisans_toplama.py, lisans_metinleri.py); (6) üç imaj tek tar (docker save),
içindeki imaj adları denetlenir; (7) zip: tar + compose.yaml + kur.cmd + kur.ps1 + README.md + LICENSE + lisanslar + surum.txt; zip geri
okunup denetlenir.
🔴 Gizli paket izi zip'teki hiçbir metne yazılmaz (paketin kime verildiği belli olmasın); geçerse paket yapılmaz.
🔴 Gizli anahtar burada yok ve istenmez: paket yalnız açık anahtarla yapılır (lisans aracı: `acik`, `paket-izi`).
🔴 Kullanım sözleşmesi ekranı müşteri paketinde hep açık (K-77): metin taslakken teslim paketi yapılmaz; sözleşmesiz yalnız deneme paketi.
Kullanım (depo kökünden):  <python> teslim/paketle.py --acik-anahtar <açık anahtar> --iz <paket izi> [--deneme [--sozlesmesiz]]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

BURASI = Path(__file__).resolve().parent
KOK = BURASI.parent
sys.path[:0] = [str(BURASI), str(KOK / "arka-uc")]

import lisans_metinleri  # noqa: E402
import lisans_toplama  # noqa: E402
import paket_dosyasi  # noqa: E402
from uygulama.lisans import iz as paket_izi  # noqa: E402
from uygulama.lisans.imza import acik_anahtar_gecerli  # noqa: E402

TURKIYE = timezone(timedelta(hours=3))
CIKTI = BURASI / "cikti"
CALISTIR = BURASI / "calistir"
LISANS_DOSYASI = "UCUNCU-TARAF-LISANSLARI.txt"
ZIP_METINLERI = ("kur.cmd", "kur.ps1", "README.md", "LICENSE", "compose.yaml", "surum.txt", LISANS_DOSYASI)  # kur.ps1 bunları kurulum klasörüne koyar
KARSILASTIRILAN = ("db", "kurulum", "yedekci", "arka-uc")
DENETIM = """
import json, os, sys
sys.path[:0] = ["/kutu", "/uygulama"]
import uygulama
from uygulama.lisans import muhur, muhur_listesi, paket
try:
    muhur.acilis_denetimi()
    hata = ""
except Exception as e:
    hata = f"{type(e).__name__}: {e}"
kaynak = sorted(os.path.join(k, d) for k, _, ds in os.walk("/uygulama") for d in ds if d.endswith(".py"))
print(json.dumps({"derlenmis": hasattr(uygulama, "__compiled__"), "paket": paket.PAKET, "acik": paket.ACIK_ANAHTAR, "iz": paket.IZ,
                  "muhur": hata, "muhur_klasor": len(muhur_listesi.KLASORLER), "kaynak": kaynak[:5]}))
"""


class PaketHatasi(RuntimeError):
    """Paket yapılamadı ya da denetim tutmadı: zip üretilmez."""


def _git(*argumanlar: str) -> str:
    return subprocess.run(["git", *argumanlar], cwd=KOK, capture_output=True, encoding="utf-8", check=True).stdout.strip()


def surum_adi(arayuz_surumu: str, an: datetime, deneme: bool) -> str:
    """Ör. 0.1.0-20261123.0215 (Türkiye saati); deneme paketinde sonuna -deneme. İmaj etiketi olarak da geçerli."""
    return f"{arayuz_surumu}-{an.astimezone(TURKIYE):%Y%m%d.%H%M}" + ("-deneme" if deneme else "")


def girdi_denetimi(acik: str, iz: str, sozlesme: bool, sozlesme_surumu: str) -> None:
    if not acik_anahtar_gecerli(acik):
        raise PaketHatasi("lisans açık anahtarı geçersiz (lisans aracı: acik <gizli.pem>)")
    if not paket_izi.gecerli(iz):
        raise PaketHatasi("gizli paket izi geçersiz (lisans aracı: paket-izi <gizli.pem> --buro …)")
    if sozlesme and sozlesme_surumu.lower().startswith("taslak"):
        raise PaketHatasi(f"sözleşme metni taslak ({sozlesme_surumu}): kesinleşmeden pakette açılmaz (T-31)")


def denetim_sorunlari(sonuc: dict, acik: str, iz: str) -> list[str]:
    """İmajın içinden gelen denetim sonucu → sorunlar (boş: tutuyor)."""
    sorunlar = []
    if not sonuc.get("derlenmis"):
        sorunlar.append("uygulama derlenmiş değil")
    if sonuc.get("paket") is not True:
        sorunlar.append("teslim paketi değil (PAKET)")
    if sonuc.get("acik") != acik:
        sorunlar.append("gömülü açık anahtar verilenle aynı değil")
    if sonuc.get("iz") != iz:
        sorunlar.append("gömülü paket izi verilenle aynı değil")
    if sonuc.get("muhur"):
        sorunlar.append(f"mühür tutmuyor: {sonuc['muhur']}")
    if sonuc.get("muhur_klasor") != 5:
        sorunlar.append(f"mühürde 5 klasör olmalı, {sonuc.get('muhur_klasor')} var")
    if sonuc.get("kaynak"):
        sorunlar.append(f"imajda uygulamanın kaynak kodu var: {sonuc['kaynak']}")
    return sorunlar


def izi_tasiyan_metinler(zip_yolu: Path, iz: str) -> list[str]:
    """Zip'teki metin dosyalarından gizli paket izini taşıyanlar (tar hariç: iz derlenmiş modülde gömülü, olması gereken yer orası)."""
    with zipfile.ZipFile(zip_yolu) as z:
        return [ad for ad in z.namelist() if not ad.endswith(".tar") and iz in z.read(ad).decode("utf-8", errors="replace")]


def tar_imajlari(tar_yolu: Path) -> set[str]:
    with tarfile.open(tar_yolu) as tar:
        dosya = tar.extractfile("manifest.json")
        assert dosya is not None
        return {etiket for imaj in json.load(dosya) for etiket in imaj.get("RepoTags") or []}


def _temizle(derleme: str, gecici: Path) -> None:
    """Derleme aşamasının geçici imajı (içinde kaynak kod var: bilgisayarda bile tutulmaz) ve geçici klasör (tar) silinir."""
    subprocess.run(["docker", "image", "rm", derleme], capture_output=True)
    shutil.rmtree(gecici, ignore_errors=True)


def _calistir(komut: list[str], gunluk: Path, gizle: str, girdi: str | None = None) -> str:
    with gunluk.open("a", encoding="utf-8") as g:
        g.write("$ " + " ".join(komut).replace(gizle, "*****") + "\n")
    sonuc = subprocess.run(komut, cwd=KOK, input=girdi, capture_output=True, encoding="utf-8", errors="replace")
    with gunluk.open("a", encoding="utf-8") as g:
        g.write(sonuc.stdout.replace(gizle, "*****") + sonuc.stderr.replace(gizle, "*****") + "\n")
    if sonuc.returncode != 0:
        son = "\n".join((sonuc.stdout + sonuc.stderr).replace(gizle, "*****").splitlines()[-25:])
        raise PaketHatasi(f"komut başarısız ({sonuc.returncode}): {komut[:4]} …\n{son}\n(günlük: {gunluk})")
    return sonuc.stdout


def paketle(acik: str, iz: str, sozlesme: bool, deneme: bool, an: datetime) -> Path:
    arayuz_surumu = json.loads((KOK / "arayuz" / "package.json").read_text(encoding="utf-8"))["version"]
    sozlesme_surumu = next(s.split('"')[1] for s in (KOK / "arka-uc/uygulama/sozlesme_metni.py").read_text(encoding="utf-8").splitlines()
                           if s.startswith("SURUM = "))
    acik, iz = acik.strip(), iz.strip().upper()
    girdi_denetimi(acik, iz, sozlesme, sozlesme_surumu)
    kirli = _git("status", "--porcelain")
    if kirli and not deneme:
        raise PaketHatasi("ağaçta kaydedilmemiş değişiklik var: teslim paketi kaydedilmiş koddan yapılır (deneme için --deneme)\n" + kirli)
    if not deneme and "KARAR BEKLİYOR" in (CALISTIR / "README.md").read_text(encoding="utf-8"):
        raise PaketHatasi("müşteri rehberinde karar bekleyen yer var (README.md, \"KARAR BEKLİYOR\"): karar verilmeden teslim paketi yapılmaz")
    surum, commit = surum_adi(arayuz_surumu, an, deneme), _git("rev-parse", "--short", "HEAD")
    CIKTI.mkdir(exist_ok=True)
    gunluk = CIKTI / f"constat-{surum}-yapim.log"
    arka, kapi, derleme = f"constat-arka-uc:{surum}", f"constat-kapi:{surum}", f"constat-derleme-gecici:{surum}"
    argumanlar = ["--build-arg", f"LISANS_ACIK_ANAHTAR={acik}", "--build-arg", f"PAKET_IZI={iz}"]
    print(f"[1/7] sürüm {surum} · kaynak {commit}{' (kaydedilmemiş değişikliklerle: DENEME)' if kirli else ''}", flush=True)
    gecici = Path(tempfile.mkdtemp(prefix="constat-paket-"))
    try:
        print("[2/7] imajlar yapılıyor (ilk yapım birkaç dakika sürer)", flush=True)
        _calistir(["docker", "build", "-f", "kutu/arka-uc.Dockerfile", "--target", "calisma", *argumanlar, "-t", arka, "."], gunluk, iz)
        _calistir(["docker", "build", "-f", "kutu/arka-uc.Dockerfile", "--target", "derleme", *argumanlar, "-t", derleme, "."], gunluk, iz)
        _calistir(["docker", "build", "-f", "kutu/arayuz.Dockerfile", "-t", kapi, "."], gunluk, iz)
        print("[3/7] imajın içinde denetim", flush=True)
        sonuc = json.loads(_calistir(["docker", "run", "--rm", "-i", "--read-only", "--network", "none", "--entrypoint", "python", arka, "-"],
                                     gunluk, iz, girdi=DENETIM))
        sorunlar = denetim_sorunlari(sonuc, acik, iz)
        gecmis = _calistir(["docker", "history", "--no-trunc", "--format", "{{.CreatedBy}}", arka], gunluk, "\0")
        ayar = _calistir(["docker", "image", "inspect", "--format", "{{json .Config}}", arka], gunluk, "\0")
        if iz in gecmis or iz in ayar:
            sorunlar.append("gizli paket izi imajın geçmişinde ya da ayarında görünüyor")
        if sorunlar:
            raise PaketHatasi("imaj denetimi tutmadı: " + "; ".join(sorunlar))
        print("[4/7] paket dosyası", flush=True)
        gelistirme = (KOK / "compose.yaml").read_text(encoding="utf-8")
        compose = paket_dosyasi.paket_dosyasi(gelistirme, surum, sozlesme)
        for hizmet in KARSILASTIRILAN:
            if paket_dosyasi.ortam_anahtarlari(compose, hizmet) != paket_dosyasi.ortam_anahtarlari(gelistirme, hizmet):
                raise PaketHatasi(f"paket dosyasında {hizmet} hizmetinin ayarları geliştirme dosyasından farklı")
        imajlar = paket_dosyasi.imajlar(compose)
        veritabani = next(i for i in imajlar if not i.startswith("constat-"))
        if subprocess.run(["docker", "image", "inspect", veritabani], capture_output=True).returncode != 0:
            _calistir(["docker", "pull", veritabani], gunluk, iz)
        print("[5/7] üçüncü taraf lisansları", flush=True)
        lisanslar = lisans_metinleri.metin(lisans_toplama.topla(arka, derleme, kapi, veritabani, KOK / "arayuz"), surum)
        print("[6/7] imajlar tek dosyaya", flush=True)
        tar = gecici / f"constat-{surum}.tar"
        _calistir(["docker", "save", "-o", str(tar), *imajlar], gunluk, iz)
        if tar_imajlari(tar) != set(imajlar):
            raise PaketHatasi(f"tar'daki imajlar beklenenden farklı: {sorted(tar_imajlari(tar))}")
        kimlikler = {i: _calistir(["docker", "image", "inspect", "--format", "{{.Id}}", i], gunluk, iz).strip()[7:19] for i in imajlar}
        print("[7/7] zip", flush=True)
        bilgi = (f"SURUM={surum}\nConstat {surum} — korumalı paket (müşteri denemeleri)\n"
                 f"Yapıldı: {an.astimezone(TURKIYE):%Y-%m-%d %H:%M} (Türkiye saati) · kaynak: {commit}"
                 + (" — kaydedilmemiş değişikliklerle: DENEME PAKETİ, TESLİM EDİLMEZ" if kirli else "") + "\n"
                 + "İmajlar: " + ", ".join(f"{i} ({k})" for i, k in kimlikler.items()) + "\n"
                 + f"Kullanım sözleşmesi ekranı: {'açık' if sozlesme else 'kapalı'}\n")
        zip_yolu = CIKTI / f"constat-{surum}.zip"
        metinler = {"compose.yaml": compose, "surum.txt": bilgi, LISANS_DOSYASI: lisanslar}
        with zipfile.ZipFile(zip_yolu, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
            for ad in ("kur.cmd", "kur.ps1", "README.md"):
                z.write(CALISTIR / ad, ad)
            z.write(KOK / "LICENSE", "LICENSE")
            for ad, icerik in metinler.items():
                z.writestr(ad, icerik)
            z.write(tar, tar.name)
        with zipfile.ZipFile(zip_yolu) as z:
            beklenen = {*ZIP_METINLERI, tar.name}
            if set(z.namelist()) != beklenen or z.testzip() is not None:
                raise PaketHatasi(f"zip geri okunamadı ya da içeriği eksik: {sorted(z.namelist())}")
        if izi_tasiyan_metinler(zip_yolu, iz):
            raise PaketHatasi(f"gizli paket izi zip'teki metinlerde: {izi_tasiyan_metinler(zip_yolu, iz)}")
    except Exception:
        for yol in CIKTI.glob(f"constat-{surum}.zip"):
            yol.unlink()  # yarım ya da denetimi tutmayan zip kalmaz
        raise
    finally:
        _temizle(derleme, gecici)
    ozet = hashlib.sha256(zip_yolu.read_bytes()).hexdigest()
    print(f"\nPAKET HAZIR: {zip_yolu} ({zip_yolu.stat().st_size / 2**20:.0f} MB)\nSHA-256: {ozet}\nİmajlar: {kimlikler}")
    return zip_yolu


def main(argv: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(description="Constat teslim paketi (korumalı, müşteri denemeleri)")
    ayristirici.add_argument("--acik-anahtar", required=True, help="lisans aracının `acik` komutunun yazdığı açık anahtar")
    ayristirici.add_argument("--iz", required=True, help="lisans aracının `paket-izi` komutunun verdiği gizli paket izi")
    ayristirici.add_argument("--deneme", action="store_true", help="kaydedilmemiş değişikliklerle deneme paketi (teslim edilmez)")
    ayristirici.add_argument("--sozlesmesiz", action="store_true", help="kullanım sözleşmesi ekranı kapalı — yalnız --deneme ile (K-77)")
    a = ayristirici.parse_args(argv)
    try:
        # 🔴 K-77 (Mehmet 23.11): müşteri paketinde kullanım sözleşmesi ekranı HEP açık — unutulan bir seçenekle sözleşmesiz paket
        # çıkmasın. Metin taslakken girdi_denetimi teslim paketini durdurur (önce metin kesinleşir); sözleşmesiz yalnız deneme paketi.
        if a.sozlesmesiz and not a.deneme:
            raise PaketHatasi("müşteri paketinde kullanım sözleşmesi ekranı açık olmalı (K-77): --sozlesmesiz yalnız --deneme ile")
        paketle(a.acik_anahtar, a.iz, not a.sozlesmesiz, a.deneme, datetime.now(TURKIYE))
    except (PaketHatasi, lisans_toplama.LisansHatasi, paket_dosyasi.PaketDosyasiHatasi) as hata:
        print(f"PAKET YAPILAMADI: {hata}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
