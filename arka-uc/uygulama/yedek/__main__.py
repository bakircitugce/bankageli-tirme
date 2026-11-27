"""
Yedek komutları (T-12 b) — `python -m uygulama.yedek <komut>`:
  al [--klasor K] [--etiket E] [--provasiz]   yedek alır, ardından geri yükleme provası yapar: yedek geçici bir veritabanına yüklenir,
                                              satır satır doğrulanır, geçici veritabanı silinir ("yedek aldım" = geri yüklenebildiği görüldü)
  dogrula DOSYA                               var olan bir yedeğin provası
  liste [--klasor K]                          klasördeki yedekler
  geri-yukle DOSYA --onayla                   yedeği canlı veritabanının yerine koyar; eski veritabanı SİLİNMEZ, adı değişir
  otomatik [--bir-tur] [--aralik SN] [--ikinci-yer K]   günlük otomatik yedek döngüsü (T-12 c; kutuda "yedekci" hizmeti): bugün yedek
                                              yoksa ya da "Şimdi yedek al" isteği varsa alır, ikinci yere kopyalar, saklama kuralını uygular
DOSYA tam yol ya da yalnız dosya adıdır (ad verilirse yedek klasöründe aranır).
Adres: VERITABANI_GOC_URL (şema sahibi hesabı; yoksa VERITABANI_URL); geliştirmede depo kökündeki .env okunur. Çıkış kodu 0 = başarılı;
hata = açık mesaj (şifre ayıklanmış), çıkış kodu 1. Prova tutmazsa dosya "….dogrulanamadi" adını alır: doğrulanmamış dosya geçerli
yedek adını taşımaz (kusur yedekte değil bekleyen göçteyse dosya sağlamdır, adı değişmez; komut yine 1 döner). Yedek alma ve geri yükleme denetim kaydına yazılır.
T-12 c (K-24): yedek parolası belirlendiyse (yedek_anahtari) yedek prova tuttuktan sonra şifrelenir (".sifreli"; açık arşiv silinir), şifreli
dosya geri açılarak doğrulanır; dogrula ve geri-yukle şifreli dosyayı parola YA DA kurtarma koduyla açar (YEDEK_PAROLASI /
YEDEK_KURTARMA_KODU ya da sorulur). Parola belirlenmediyse yedek açık kalır ve araç bunu söyler.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import psycopg

from .. import ortam
from ..gizlilik import gizli_ayikla
from . import anahtar, islem, otomatik, sifreli
from .arsiv import Bilgi, IleriGocHatasi, YedekHatasi, bilgi_oku
from .degistir import geri_yukle
from .yukle import prova, veritabani_adi

VARSAYILAN_KLASOR = Path(__file__).resolve().parents[3] / "yedekler"  # depo kökü/yedekler (git dışı); kutuda /yedekler


def _boyut(bayt: int) -> str:
    return f"{bayt / 1024 / 1024:.1f} MB" if bayt >= 1024 * 1024 else f"{max(1, bayt // 1024)} KB"


def _ozet(bilgi: Bilgi) -> str:
    return f"{len(bilgi.tablolar)} tablo, {bilgi.satir_toplami} satır, şema sürümü {bilgi.sema_surumu}"


def _al(url: str, klasor: Path, etiket: str, provasiz: bool) -> int:
    try:
        a = islem.al(url, klasor, etiket, provasiz)
    except IleriGocHatasi as hata:  # dosya sağlam: adı değişmez; kusur bekleyen göçte (güncelleme durur, canlı veri eski hâliyle kalır)
        print(f"YEDEK ALINDI, GÖÇ PROVASI TUTMADI: {hata}", file=sys.stderr)
        return 1
    except islem.DogrulanamadiHatasi as hata:
        print(f"YEDEK DOĞRULANAMADI: {hata}\ndosya geçerli yedek sayılmaz: {hata.dosya}", file=sys.stderr)
        return 1
    durum = "alındı (prova yapılmadı)" if provasiz else "alındı ve geri yüklenerek doğrulandı"
    print(f"yedek {durum}: {a.dosya}\n  {_ozet(a.bilgi)}, {_boyut(a.dosya.stat().st_size)}")
    if a.sifreli:
        print("  Şifreli: yalnız yedek parolasıyla ya da kurtarma koduyla açılır (ikisi birden kaybolursa açılamaz).")
    else:
        print("  🔴 Yedek parolası belirlenmedi: bu dosya bütün mükellef verisini içerir ve şifreli DEĞİLDİR (Yedekler sayfasında parola belirle).")
    return 0


def _liste(klasor: Path) -> int:
    dosyalar = sorted([*klasor.glob("constat-yedek-*.zip"), *klasor.glob(f"constat-yedek-*{sifreli.UZANTI}")]) if klasor.is_dir() else []
    if not dosyalar:
        print(f"{klasor} klasöründe yedek yok")
        return 0
    for dosya in dosyalar:
        if dosya.suffix == sifreli.UZANTI:
            print(f"{dosya.name}  ·  şifreli (içi parolayla görülür)  ·  {_boyut(dosya.stat().st_size)}")
            continue
        try:
            bilgi = bilgi_oku(dosya)
            print(f"{dosya.name}  ·  {bilgi.olusturuldu}  ·  {_ozet(bilgi)}  ·  {_boyut(dosya.stat().st_size)}")
        except YedekHatasi as hata:
            print(f"{dosya.name}  ·  OKUNAMADI: {hata}")
    return 0


def _guncel_anahtar(url: str) -> anahtar.AnahtarKaydi | None:
    with psycopg.connect(url) as bag:
        return anahtar.oku(bag)


def _geri_yukle(url: str, uygulama_url: str, dosya: Path, onayla: bool) -> int:
    if not onayla:
        print("Bu işlem canlı veritabanının yerine yedeği koyar; yedekten sonra girilen her şey görünmez olur (eski veritabanı silinmez, adı "
              "değişir).\nOnay verilmedi: hiçbir şey değişmedi. Yapmak için komutu --onayla ile yinele.", file=sys.stderr)
        return 1
    with sifreli.acik_arsiv(dosya, _guncel_anahtar(url)) as acik:
        return _geri_yukle_acik(url, uygulama_url, acik, dosya.name)


def _geri_yukle_acik(url: str, uygulama_url: str, dosya: Path, ad: str) -> int:
    bilgi = bilgi_oku(dosya)
    canli = veritabani_adi(url)
    print(f"yedek: {ad}  ·  {bilgi.olusturuldu}  ·  {_ozet(bilgi)}")
    _, eski = geri_yukle(url, dosya, uygulama_url if uygulama_url != url else "")
    print(f"geri yüklendi ve doğrulandı: \"{canli}\" artık yedekteki veri.\n  Eski veritabanı duruyor: \"{eski}\" (bağlantıya kapalı). "
          f"Emin olunca silinir: DROP DATABASE \"{eski}\";\n  Herkes yeniden giriş yapar (oturumlar silindi).")
    return 0


def _dosya(verilen: str, klasor: Path) -> Path:
    """Yedek dosyası: tam yol ya da yalnız dosya adı (o zaman yedek klasöründe aranır). Yoksa açık hata."""
    yol = Path(verilen)
    if not yol.is_file() and yol.name == verilen:
        yol = klasor / verilen
    if not yol.is_file():
        raise YedekHatasi(f"yedek dosyası bulunamadı: {verilen} ({klasor} klasöründe de yok; `liste` komutu olanları gösterir)")
    return yol


def main(argumanlar: list[str] | None = None) -> int:
    cozucu = argparse.ArgumentParser(prog="python -m uygulama.yedek", description="Constat yedek ve geri yükleme")
    alt = cozucu.add_subparsers(dest="komut", required=True)
    for ad in ("al", "liste", "dogrula", "geri-yukle", "otomatik"):
        a = alt.add_parser(ad)
        a.add_argument("--klasor", default=os.environ.get("YEDEK_KLASORU", "") or str(VARSAYILAN_KLASOR))
    alt.choices["al"].add_argument("--etiket", default="")
    alt.choices["al"].add_argument("--provasiz", action="store_true")
    alt.choices["dogrula"].add_argument("dosya")
    alt.choices["geri-yukle"].add_argument("dosya")
    alt.choices["geri-yukle"].add_argument("--onayla", action="store_true")
    alt.choices["otomatik"].add_argument("--bir-tur", action="store_true")
    alt.choices["otomatik"].add_argument("--aralik", type=int, default=120)  # iki dakikada bir bakış: "Şimdi yedek al" birkaç dakikada alınır
    alt.choices["otomatik"].add_argument("--ikinci-yer", default=os.environ.get("YEDEK_IKINCI_YER", ""))
    secim = cozucu.parse_args(argumanlar)

    ortam.env_dosyasini_yukle()
    uygulama_url = os.environ.get("VERITABANI_URL", "").strip()
    url = os.environ.get("VERITABANI_GOC_URL", "").strip() or uygulama_url
    try:
        if secim.komut == "liste":
            return _liste(Path(secim.klasor))
        if not url:
            raise YedekHatasi("VERITABANI_GOC_URL ya da VERITABANI_URL tanımlı değil")
        if secim.komut == "al":
            return _al(url, Path(secim.klasor), secim.etiket, secim.provasiz)
        if secim.komut == "otomatik":
            logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
            ikinci = Path(secim.ikinci_yer) if secim.ikinci_yer else None
            if secim.bir_tur:
                ad = otomatik.tur(url, Path(secim.klasor), ikinci)
                print(f"tur bitti: {'yedek alındı: ' + ad if ad else 'yedek gerekmedi ya da alınamadı (Yedekler sayfasındaki son hata)'}")
                return 0
            otomatik.calis(url, Path(secim.klasor), ikinci, secim.aralik)
        dosya = _dosya(secim.dosya, Path(secim.klasor))
        if secim.komut == "dogrula":
            with sifreli.acik_arsiv(dosya, _guncel_anahtar(url)) as acik:
                bilgi = prova(url, acik)
            print(f"yedek geri yüklenerek doğrulandı: {dosya.name}\n  {_ozet(bilgi)} (geçici veritabanı silindi, canlı veriye dokunulmadı)")
            return 0
        return _geri_yukle(url, uygulama_url, dosya, secim.onayla)
    except YedekHatasi as hata:
        print(f"başarısız: {hata}", file=sys.stderr)
    except (psycopg.Error, OSError) as hata:
        print(f"başarısız: {type(hata).__name__}: {gizli_ayikla(gizli_ayikla(str(hata), url), uygulama_url)[:300]}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
