"""
Değişiklik kilidi: mühür (T-43, K-74) — teslim paketinde başlatma betiklerinin (/kutu), veritabanı adımlarının (/uygulama/gocler),
referans listesinin (/veri/referans), Python'un ve kurulu kitaplıkların (/usr/local/lib/python3.12, /usr/local/bin) her dosyasının
SHA-256 özeti yapımda çıkarılır (kutu/arka-uc.Dockerfile, mühür aşaması) ve derlenmiş koda gömülür (muhur_listesi.py). Program
açılırken ve kurulum adımında dosyalar yeniden özetlenir: değişen, eklenen (ör. kitaplık klasörüne konan .pth dosyası her Python
açılışında kod çalıştırırdı) ya da silinen dosya varsa açılmaz ve hangi dosyalar olduğunu söyler (fail-closed). Kutular ayrıca salt
okunur çalışır (compose.yaml): program çalışırken dosyalar değiştirilemez.
🔴 Sınır: derlenmiş modül kendini özetleyemez (mühür onun içinde); sistem kitaplıkları (Debian) ve ekran kutusu (nginx) mühürde değil.
Amaç kolay değişikliği (betik, göç, kitaplık) yakalamak; makine kodunu çözüp değiştireni tek başına durdurmaz (derlenmiş kodla birlikte
korur, K-71). Yedek mühürden bağımsızdır: mühür bozulsa da büronun verisinin yedeği alınır (yedekci ve yedek aracı denetlemez).
🔴 LGPL bileşenler mühürde değil (K-74 g, K-76 b; K-85): psycopg kitaplığının klasörleri (site-packages/psycopg*, LGPL-3.0) ve lxml'in
klasörleri (site-packages/lxml*: resmî ikili paketi GNU libiconv'u — LGPL-2.1 — statik bağlı taşır) özetlenmez — LGPL, kullanıcının
kitaplığı değiştirip programla kullanabilmesini ister. İstisna yalnız KLASÖRLERİN içidir: kitaplık klasörüne konan dosyalar (ör.
psycopg ya da lxml ile başlayan bir .pth) yine yakalanır; lisans kontrolü bu kitaplıklara dayanmaz. Hangi kitaplığın mühür dışı olacağı
teslim/lisans_incelemesi.py'deki incelemeyle belirlenir (MUHUR_DISI; test ikisini tutturur).
Mühür aşamasında bu dosya tek başına çalışır (paket içi içe aktarma yalnız acilis_denetimi'nin içinde): `python muhur.py yaz <çıkış>
<klasör>...`. Geliştirme paketinde (PAKET False) mühür boştur ve denetlenmez.
"""

from __future__ import annotations

import fnmatch
import hashlib
import os
import sys
from pathlib import Path

KLASORLER = ("/kutu", "/uygulama/gocler", "/veri/referans", "/usr/local/lib/python3.12", "/usr/local/bin")
EN_COK = 10  # açılış hatasında sayılan farklar (hepsinin sayısı ayrıca yazılır)
# Klasör (göreli) desenleri: içi özetlenmez (LGPL; K-74 g, K-85). Yeni desen yalnız lisans incelemesiyle (teslim/lisans_incelemesi.py).
HARIC = {"/usr/local/lib/python3.12": ("site-packages/psycopg*", "site-packages/lxml*")}


class MuhurHatasi(RuntimeError):
    """Teslim paketinde mühür yok ya da tutmuyor: program açılmaz, kurulum adımı çalışmaz."""


def ozetler(kok: str, haric: tuple[str, ...] = ()) -> dict[str, str]:
    """Klasördeki her dosya ve bağlantı: göreli yol → 'sha256:<özet>' ya da 'bag:<hedef>' (bağlantının içine girilmez). haric: göreli
    yolu bu desenlere uyan KLASÖRLERİN içine girilmez ve kendileri yazılmaz (dosyalar hiçbir zaman hariç tutulmaz)."""
    sonuc: dict[str, str] = {}
    for klasor, altlar, dosyalar in os.walk(kok):
        for ad in list(altlar):
            goreli = os.path.relpath(os.path.join(klasor, ad), kok).replace(os.sep, "/")
            if any(fnmatch.fnmatchcase(goreli, desen) for desen in haric) and not os.path.islink(os.path.join(klasor, ad)):
                altlar.remove(ad)
        for ad in altlar + dosyalar:
            yol = os.path.join(klasor, ad)
            goreli = os.path.relpath(yol, kok).replace(os.sep, "/")
            if os.path.islink(yol):
                sonuc[goreli] = "bag:" + os.readlink(yol)
            elif ad in dosyalar:
                ozet = hashlib.sha256()
                with open(yol, "rb") as dosya:
                    for parca in iter(lambda: dosya.read(1 << 20), b""):
                        ozet.update(parca)
                sonuc[goreli] = "sha256:" + ozet.hexdigest()
    return sonuc


def farklar(beklenen: dict[str, dict[str, str]]) -> list[str]:
    """Mühürle bugünkü dosyalar arasındaki farklar: '<yol> değişmiş / eklenmiş / silinmiş'; klasörün kendisi yoksa '<klasör> yok'."""
    bulunanlar: list[str] = []
    for kok, liste in beklenen.items():
        if not os.path.isdir(kok):
            bulunanlar.append(f"{kok} yok")
            continue
        simdiki = ozetler(kok, HARIC.get(kok, ()))
        for goreli in sorted(set(liste) | set(simdiki)):
            yol = f"{kok.rstrip('/')}/{goreli}"
            if goreli not in simdiki:
                bulunanlar.append(f"{yol} silinmiş")
            elif goreli not in liste:
                bulunanlar.append(f"{yol} eklenmiş")
            elif simdiki[goreli] != liste[goreli]:
                bulunanlar.append(f"{yol} değişmiş")
    return bulunanlar


def acilis_denetimi() -> None:
    """🔴 Teslim paketinde mühür yoksa ya da tutmuyorsa MuhurHatasi (program açılmaz); geliştirmede (PAKET False) denetlenmez."""
    from . import muhur_listesi, paket  # noqa: PLC0415 — mühür aşamasında dosya tek başına çalışır

    if not paket.PAKET:
        return
    if not muhur_listesi.KLASORLER:
        raise MuhurHatasi("teslim paketinde mühür yok (paket yapımı: mühür aşaması)")
    bulunan = farklar(muhur_listesi.KLASORLER)
    if bulunan:
        raise MuhurHatasi(f"paketin dosyaları değiştirilmiş, mühür tutmuyor ({len(bulunan)} fark): " + "; ".join(bulunan[:EN_COK])
                          + (" …" if len(bulunan) > EN_COK else ""))


def yaz(cikis: Path, klasorler: list[str]) -> int:
    """Mühür listesini Python dosyası olarak yazar (mühür aşaması); mühürlenen dosya sayısı. Boş ya da olmayan klasör yapımı durdurur."""
    liste = {kok: ozetler(kok, HARIC.get(kok, ())) for kok in klasorler}
    bos = [kok for kok, ozet in liste.items() if not ozet]
    if bos:
        raise MuhurHatasi(f"mühür yazılamadı: boş ya da olmayan klasör: {', '.join(bos)}")
    cikis.write_text('"""Paketin mühürü (T-43, K-74): yapımda yazıldı (muhur.py yaz). Elle değiştirilmez."""\n\n'
                     f"KLASORLER: dict[str, dict[str, str]] = {liste!r}\n", encoding="utf-8", newline="\n")
    return sum(len(ozet) for ozet in liste.values())


if __name__ == "__main__":
    if len(sys.argv) < 4 or sys.argv[1] != "yaz":
        sys.exit("kullanım: python muhur.py yaz <çıkış dosyası> <klasör>...")
    try:
        sayi = yaz(Path(sys.argv[2]), sys.argv[3:])
    except MuhurHatasi as hata:
        sys.exit(f"PAKET YAPILAMADI: {hata}")
    print(f"mühür: {len(sys.argv) - 3} klasörde {sayi} dosya")
