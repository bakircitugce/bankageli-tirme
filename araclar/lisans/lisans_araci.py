"""
Lisans aracı (T-31 2. parça, K-52) — YALNIZ Geliştirici'nin bilgisayarında. Hiçbir imaja girmez (.dockerignore). Gizli anahtar depoya
girmez: parolayla şifreli PEM dosyası olarak depo DIŞINDA durur (ör. C:\\Users\\<ad>\\constat-lisans\\gizli.pem); bir kopyası ayrı bir
yerde (USB) saklanmalı — kaybolursa yeni anahtar üretilemez, mevcut paketler yeni anahtarla yeniden yapılmak zorunda kalır.
Parola LISANS_PAROLASI ortam değişkeninden ya da sorularak (en az 12 harf).

Kullanım (depo kökünden):
  arka-uc/.venv/Scripts/python araclar/lisans/lisans_araci.py anahtar-olustur <gizli.pem>
        → gizli anahtarı üretir; çıktıdaki AÇIK anahtar paketin yapımına verilir (LISANS_ACIK_ANAHTAR)
  … lisans_araci.py acik <gizli.pem>                       → açık anahtar yazısını yeniden gösterir
  … lisans_araci.py paket-izi <gizli.pem> --buro "Büro adı" [--dagitim]  → büronun gizli paket izi (T-41; yoksa yeni iz, deftere
        yazılır); teslim paketi bu izle yapılır: --build-arg PAKET_IZI=…; aynı büronun güncelleme paketi de aynı izle. --dagitim (T-44):
        deneme dağıtımı — tek paket herkese verilir, anahtar her müşterinin adıyla (ör. --buro "Tuğçe — müşteri denemeleri" --dagitim)
  … lisans_araci.py numara <gizli.pem> <kurulum numarası>   → numaradaki gizli iz hangi büroya verilen paketin (T-41)
  … lisans_araci.py uret <gizli.pem> --kurulum XXXX-XXXX-XXXX-XXXX-XXXX --buro "Büro adı" (--bitis 2027-01-31 | --gun 30)
        [--baslangic 2026-12-01] [--no L-…] [--iz …] [--izsiz] [--yine-de]   → lisans anahtarı (tek satır; büroya gönderilir)
  … lisans_araci.py yenile <gizli.pem> "<eski anahtar>" (--bitis 2027-01-31 | --gun 30) [--baslangic …] [--no L-…]
        [--izsiz] [--yine-de]   → yeni anahtar; kurulum numarası, büro adı ve iz eski anahtardan (aylık yenileme, K-54)
  … lisans_araci.py incele <anahtar> [--acik <açık anahtar>] → anahtarın içindekiler (açık anahtar verilirse imza da denetlenir)
🔴 Gizli paket izi (T-41, K-72): teslim paketinin kurulum numarası paketin izini örtülü taşır. uret ve yenile anahtar üretmeden ÖNCE
numaradaki izi defterde (gizli anahtarın yanındaki paket-izleri.json) arar: izsiz numara (geliştirme paketi, eski sürüm ya da yanlış
yazılmış) yalnız --izsiz ile; defterde olmayan iz ya da başka büroya verilen paketin izi yalnız --yine-de ile (paket kopyalanmış
olabilir). Anahtardaki `iz` alanı (--iz) yalnız serbest nottur; gizli paket izi değildir (o numarada).
Kurulum numarası büronun ekranındaki "Kurulum numarası"dır (lisans ekranında, kopyala düğmesiyle).
Kısa süreli anahtar (K-54): anahtar bir aylık verilir, her ay "yenile" ile yenisi gönderilir; gönderilmezse program süre sonunda kapanır.
Yeni anahtar bugünden başlar (yoksa büro kaydedemez: "henüz başlamadı"); eski anahtar bitmeden gönderilebilir, kaydedilince yerine geçer.
"""

from __future__ import annotations

import argparse
import getpass
import os
import secrets
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "arka-uc"))
sys.path.insert(0, str(Path(__file__).resolve().parent))  # paket_izleri.py (araç dosyadan yüklense de bulunsun)

from cryptography.hazmat.primitives import serialization  # noqa: E402
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

from uygulama.donem.servis import TURKIYE  # noqa: E402
import paket_izleri  # noqa: E402
from uygulama.lisans import imza, iz, kontrol  # noqa: E402

PAROLA_EN_AZ = 12


class AracHatasi(RuntimeError):
    """Açık hata: dosya, parola, tarih ya da numara tutmuyor."""


def _yaz(dosya: Path, veri: bytes) -> None:
    if dosya.exists():
        raise AracHatasi(f"{dosya} zaten var: üzerine yazılmaz (gizli anahtar kaybolurdu)")
    dosya.parent.mkdir(parents=True, exist_ok=True)
    with dosya.open("xb") as f:
        f.write(veri)


def anahtar_olustur(dosya: Path, parola: str) -> str:
    """Yeni gizli anahtarı parolayla şifreleyip yazar; açık anahtar yazısını döner."""
    if len(parola) < PAROLA_EN_AZ:
        raise AracHatasi(f"parola en az {PAROLA_EN_AZ} harf olmalı")
    gizli = Ed25519PrivateKey.generate()
    _yaz(dosya, gizli.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                    serialization.BestAvailableEncryption(parola.encode("utf-8"))))
    return imza.acik_anahtar_yazisi(gizli)


def gizli_anahtar(dosya: Path, parola: str) -> Ed25519PrivateKey:
    try:
        anahtar = serialization.load_pem_private_key(dosya.read_bytes(), password=parola.encode("utf-8"))
    except FileNotFoundError:
        raise AracHatasi(f"{dosya} bulunamadı") from None
    except (ValueError, TypeError):
        raise AracHatasi("gizli anahtar açılamadı: parola yanlış ya da dosya bozuk") from None
    if not isinstance(anahtar, Ed25519PrivateKey):
        raise AracHatasi("dosya bir lisans gizli anahtarı değil")
    return anahtar


def tarih(metin: str) -> date:
    """2027-01-31 ya da 31.01.2027."""
    for bicim in ("%Y-%m-%d", "%d.%m.%Y"):
        try:
            return datetime.strptime(metin.strip(), bicim).date()
        except ValueError:
            continue
    raise AracHatasi(f"tarih anlaşılmadı: {metin} (2027-01-31 ya da 31.01.2027)")


def uret(gizli: Ed25519PrivateKey, kurulum: str, buro: str, bitis: date, baslangic: date | None = None,
         no: str | None = None, iz: str = "") -> tuple[str, imza.Lisans]:
    """Lisans anahtarını üretir ve açık anahtarla geri çözerek doğrular (tutmazsa anahtar verilmez)."""
    numara = kontrol.numara_duzelt(kurulum)
    if numara is None:
        raise AracHatasi(f"kurulum numarası tanınmadı: {kurulum} (ekrandaki 20 harflik numara, ör. 7K2M-Q9XD-…)")
    if not buro.strip():
        raise AracHatasi("büro adı boş olamaz")
    bugun = datetime.now(TURKIYE).date()
    baslangic = baslangic or bugun
    if bitis < baslangic:
        raise AracHatasi(f"bitiş ({bitis}) başlangıçtan ({baslangic}) önce olamaz")
    lisans = imza.Lisans(no or f"L-{bugun:%Y%m%d}-{secrets.token_hex(2).upper()}", buro.strip(), numara, baslangic, bitis, iz.strip())
    metin = imza.imzala(lisans, gizli)
    if imza.coz(metin, imza.acik_anahtar_yazisi(gizli)) != lisans:
        raise AracHatasi("üretilen anahtar geri çözülünce tutmadı; anahtar verilmedi")
    return metin, lisans


def yenile(gizli: Ed25519PrivateKey, eski: str, bitis: date, baslangic: date | None = None,
           no: str | None = None) -> tuple[str, imza.Lisans]:
    """Eski anahtarın kurulum numarası, büro adı ve iziyle yeni anahtar. Eski anahtarın imzası bu gizli anahtarla denetlenir: elle
    değiştirilmiş (ör. büro adı) ya da başka anahtarla imzalanmış metinden yeni anahtar üretilmez. Süresi dolmuş eski anahtar olur."""
    try:
        onceki = imza.coz(eski, imza.acik_anahtar_yazisi(gizli))
    except imza.LisansHatasi as hata:
        raise AracHatasi(f"eski anahtar bu gizli anahtarla üretilmemiş ya da bozuk ({hata})") from None
    return uret(gizli, onceki.kurulum, onceki.buro, bitis, baslangic, no, onceki.iz)


def kaynak_denetimi(defter: Path, kurulum: str, buro: str, izsiz: bool = False, yine_de: bool = False) -> str:
    """🔴 Anahtar üretmeden ÖNCE (T-41): numaradaki gizli iz hangi büroya verilen paketin? Teslim paketinin numarası her zaman iz
    taşır. İzsiz numara yalnız izsiz ile; defterde olmayan iz ya da başka büronun izi yalnız yine_de ile (paket kopyalanmış olabilir).
    Dönen satır anahtarın üstüne yazılır."""
    paket_izi = iz.numaradaki_iz(kurulum)
    if paket_izi is None:
        if izsiz:
            return "kurulum numarası gizli iz taşımıyor (--izsiz: geliştirme anahtarı)"
        raise AracHatasi("kurulum numarası gizli iz taşımıyor: teslim paketinden gelmiyor (geliştirme paketi, eski sürüm ya da yanlış "
                         "yazılmış — numarayı yeniden isteyin); geliştirme anahtarı için --izsiz")
    kayit = paket_izleri.bul(defter, paket_izi)
    if kayit is None:
        if not yine_de:
            raise AracHatasi(f"paket izi {paket_izi} defterde yok ({defter}): bilinmeyen paket; eminseniz --yine-de")
        return f"DİKKAT: paket izi {paket_izi} defterde yok (--yine-de ile üretildi)"
    if kayit.dagitim:  # T-44: deneme dağıtımı — herkese aynı paket, anahtar müşterinin adıyla
        return f"paket izi {paket_izi} · deneme dağıtımı '{kayit.buro}' — anahtar '{buro}' adına (izi {kayit.tarih} tarihinde verildi)"
    if not paket_izleri.ayni_buro(kayit.buro, buro):
        if not yine_de:
            raise AracHatasi(f"DİKKAT: bu kurulum numarası '{kayit.buro}' için yapılan paketten geliyor (iz {paket_izi}, {kayit.tarih}); "
                             f"anahtar '{buro}' adına istendi — paket kopyalanmış olabilir; eminseniz --yine-de")
        return f"DİKKAT: '{kayit.buro}' için yapılan paket, anahtar '{buro}' adına (--yine-de ile üretildi)"
    return f"paket izi {paket_izi} · {kayit.buro} (izi {kayit.tarih} tarihinde verildi)"


def numara_kaynagi(defter: Path, kurulum: str) -> str:
    """Numaradaki gizli iz kimin paketi (yalnız okur, anahtar üretmez); izsiz ya da defterde yoksa AracHatasi."""
    paket_izi = iz.numaradaki_iz(kurulum)
    if paket_izi is None:
        raise AracHatasi("kurulum numarası gizli iz taşımıyor (geliştirme paketi, eski sürüm ya da yanlış yazılmış)")
    kayit = paket_izleri.bul(defter, paket_izi)
    if kayit is None:
        raise AracHatasi(f"paket izi {paket_izi} defterde yok ({defter}): bilinmeyen paket")
    return (f"paket izi {paket_izi} · {kayit.buro} (izi {kayit.tarih} tarihinde verildi)"
            + (" · deneme dağıtımı: anahtarı müşterinin adıyla üretin" if kayit.dagitim else ""))


def _bitis(a: argparse.Namespace, baslangic: date | None) -> date:
    """--bitis verildiyse o; değilse başlangıçtan (verilmediyse bugünden) --gun gün sonra."""
    return tarih(a.bitis) if a.bitis else (baslangic or datetime.now(TURKIYE).date()) + timedelta(days=a.gun)


def _sure_secenekleri(alt_ayristirici: argparse.ArgumentParser) -> None:
    sure = alt_ayristirici.add_mutually_exclusive_group(required=True)
    sure.add_argument("--bitis")
    sure.add_argument("--gun", type=int)
    alt_ayristirici.add_argument("--baslangic")
    alt_ayristirici.add_argument("--no")
    alt_ayristirici.add_argument("--izsiz", action="store_true")  # T-41: izsiz numaraya (geliştirme) anahtar
    alt_ayristirici.add_argument("--yine-de", dest="yine_de", action="store_true")  # T-41: defterde olmayan ya da başka büronun izi


def incele(metin: str, acik: str | None = None) -> dict[str, object]:
    """Anahtarın içindekiler; açık anahtar verilirse imza denetlenir (tutmazsa AracHatasi)."""
    import base64  # noqa: PLC0415
    import json  # noqa: PLC0415

    if acik:
        try:
            lisans = imza.coz(metin, acik)
        except imza.LisansHatasi as hata:
            raise AracHatasi(str(hata)) from None
        return {"no": lisans.no, "buro": lisans.buro, "kurulum": lisans.kurulum, "baslangic": lisans.baslangic.isoformat(),
                "bitis": lisans.bitis.isoformat(), "iz": lisans.iz, "paket_izi": iz.numaradaki_iz(lisans.kurulum) or "yok",
                "imza": "tutuyor"}
    parcalar = "".join(metin.split()).split(".")
    if len(parcalar) != 3 or parcalar[0] != imza.ONEK:
        raise AracHatasi("lisans anahtarı tanınmadı")
    try:
        icerik = json.loads(base64.urlsafe_b64decode(parcalar[1] + "=" * (-len(parcalar[1]) % 4)))
    except ValueError:
        raise AracHatasi("lisans anahtarının içeriği okunamadı") from None
    paket_izi = iz.numaradaki_iz(str(icerik.get("kurulum", ""))) if isinstance(icerik, dict) else None
    return {**icerik, "paket_izi": paket_izi or "yok", "imza": "denetlenmedi (--acik verilmedi)"}


def _eski_icerik(metin: str) -> dict[str, object]:
    """Yenilemede eski anahtarın içi (imzası yenile'de denetlenir); okunamıyorsa "eski anahtar" hatası."""
    try:
        return incele(metin)
    except AracHatasi as hata:
        raise AracHatasi(f"eski anahtar okunamadı ({hata})") from None


def _parola(yeni: bool) -> str:
    ortam = os.environ.get("LISANS_PAROLASI", "")
    if ortam:
        return ortam
    parola = getpass.getpass("Gizli anahtarın parolası: ")
    if yeni and getpass.getpass("Parola (yeniden): ") != parola:
        raise AracHatasi("iki parola aynı değil")
    return parola


def ana(argumanlar: list[str] | None = None) -> int:
    ayristirici = argparse.ArgumentParser(prog="lisans_araci", description="Constat lisans aracı (yalnız Geliştirici)")
    alt = ayristirici.add_subparsers(dest="komut", required=True)
    alt.add_parser("anahtar-olustur").add_argument("gizli", type=Path)
    alt.add_parser("acik").add_argument("gizli", type=Path)
    p = alt.add_parser("paket-izi")
    p.add_argument("gizli", type=Path)
    p.add_argument("--buro", required=True)
    p.add_argument("--dagitim", action="store_true")  # T-44: deneme dağıtımı
    n = alt.add_parser("numara")
    n.add_argument("gizli", type=Path)
    n.add_argument("kurulum")
    u = alt.add_parser("uret")
    u.add_argument("gizli", type=Path)
    u.add_argument("--kurulum", required=True)
    u.add_argument("--buro", required=True)
    _sure_secenekleri(u)
    u.add_argument("--iz", default="")
    y = alt.add_parser("yenile")
    y.add_argument("gizli", type=Path)
    y.add_argument("eski")
    _sure_secenekleri(y)
    i = alt.add_parser("incele")
    i.add_argument("anahtar")
    i.add_argument("--acik")
    a = ayristirici.parse_args(argumanlar)
    try:
        if a.komut == "anahtar-olustur":
            acik = anahtar_olustur(a.gizli, _parola(yeni=True))
            print(f"Gizli anahtar yazıldı: {a.gizli}\nBir kopyasını ayrı bir yerde (USB) saklayın; parolayı unutmayın.")
            print(f"AÇIK ANAHTAR (paket yapımına verilir, gizli değildir):\n{acik}")
        elif a.komut == "acik":
            print(imza.acik_anahtar_yazisi(gizli_anahtar(a.gizli, _parola(yeni=False))))
        elif a.komut == "paket-izi":
            defter = paket_izleri.defter_yolu(a.gizli)
            kayit, yeni = paket_izleri.iz_al(defter, a.buro, datetime.now(TURKIYE).date(), a.dagitim)
            print(f"Paket izi: {kayit.iz} · {kayit.buro} ({'yeni iz, deftere yazıldı' if yeni else 'defterdeki iz'}: {defter})"
                  + (" · deneme dağıtımı: herkese aynı paket, anahtar müşterinin adıyla" if kayit.dagitim else ""))
            print(f"Teslim paketinin yapımında: --build-arg LISANS_ACIK_ANAHTAR=<açık anahtar> --build-arg PAKET_IZI={kayit.iz}")
        elif a.komut == "numara":
            print(numara_kaynagi(paket_izleri.defter_yolu(a.gizli), a.kurulum))
        elif a.komut in ("uret", "yenile"):
            onceki = _eski_icerik(a.eski) if a.komut == "yenile" else {"kurulum": a.kurulum, "buro": a.buro}
            bilgi = kaynak_denetimi(paket_izleri.defter_yolu(a.gizli), str(onceki.get("kurulum", "")), str(onceki.get("buro", "")),
                                    a.izsiz, a.yine_de)  # 🔴 parola sorulmadan, anahtar üretilmeden önce
            gizli = gizli_anahtar(a.gizli, _parola(yeni=False))
            baslangic = tarih(a.baslangic) if a.baslangic else None
            bitis = _bitis(a, baslangic)
            if a.komut == "uret":
                metin, lisans = uret(gizli, a.kurulum, a.buro, bitis, baslangic, a.no, a.iz)
            else:
                metin, lisans = yenile(gizli, a.eski, bitis, baslangic, a.no)
            print(bilgi)
            print(f"Lisans {lisans.no} · {lisans.buro} · kurulum {lisans.kurulum} · {lisans.baslangic:%d.%m.%Y} – {lisans.bitis:%d.%m.%Y}")
            print(metin)
        else:
            for ad, deger in incele(a.anahtar, a.acik).items():
                print(f"{ad}: {deger}")
    except (AracHatasi, paket_izleri.DefterHatasi) as hata:
        print(f"HATA: {hata}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(ana())
