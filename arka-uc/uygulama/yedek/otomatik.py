"""
Günlük otomatik yedek (T-12 c; K-25) — ayrı parça: kutuda "yedekci" hizmeti, süper hesapla (yedek bütün büroların bütün satırlarını okur;
uygulama sınırlı hesapla bunu yapamaz ve yapmamalı — K-31). `python -m uygulama.yedek otomatik` döngüsü; her tur:
1. yedekcinin son bakışı yazılır (Yedekler sayfası "yedekci çalışmıyor" diye uyarabilsin);
2. bugün (Türkiye saati) doğrulanmış yedek yoksa — bilgisayar o gün kapalıydıysa açılınca ilk turda — ya da bekleyen "Şimdi yedek al"
   isteği varsa: ortak yol (islem.al: al → prova → parola belirlendiyse şifrele ve doğrula) → ikinci yere kopya, YALNIZ şifreliyse
   (dışarı çıkan dosya açık olmamalı, K-24; kopya da baştan sona okunup özetle karşılaştırılır);
3. saklama kuralı, yedek klasöründe ve ikinci yerde: son 14 günün yedekleri; daha eskiden her ayın en yeni yedeği, 12 ay; gerisi silinir.
   Adı yedek adına uymayan dosyaya (".dogrulanamadi", ".yarim", başka dosyalar) dokunulmaz.
Bir turun hatası döngüyü durdurmaz: yedek_calisma'ya ve isteğe yazılır, günlüğe düşer (kural 9).
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import shutil
import time
from collections.abc import Iterable
from datetime import date, datetime
from pathlib import Path

import psycopg

from ..donem.servis import TURKIYE
from . import durum, islem
from .arsiv import YedekHatasi

gunluk = logging.getLogger("constat.yedek")
_AD = re.compile(r"^constat-yedek-(\d{4})(\d{2})(\d{2})-\d{6}(?:-[^.]*)?\.(?:zip|sifreli)$")
GUNLUK, AYLIK_GUN = 14, 366


def yedek_tarihi(ad: str) -> date | None:
    e = _AD.match(ad)
    return date(int(e.group(1)), int(e.group(2)), int(e.group(3))) if e else None


def silinecekler(adlar: Iterable[str], bugun: date) -> list[str]:
    """Saklama kuralı (saf): son 14 gün hepsi; daha eskiden ayın en yeni yedeği, 366 güne kadar; gerisi silinir. Adı uymayan dosya sayılmaz."""
    tarihli = sorted((ad, d) for ad in adlar if (d := yedek_tarihi(ad)) is not None)
    tut = {ad for ad, d in tarihli if (bugun - d).days < GUNLUK}
    aylik: dict[tuple[int, int], str] = {}
    for ad, d in tarihli:  # ada göre sıralı: aynı ayın en yeni yedeği sona yazılır
        if (bugun - d).days < AYLIK_GUN:
            aylik[(d.year, d.month)] = ad
    tut |= set(aylik.values())
    return [ad for ad, _ in tarihli if ad not in tut]


def _ozet(dosya: Path) -> str:
    ozet = hashlib.sha256()
    with dosya.open("rb") as gir:
        while parca := gir.read(1 << 20):
            ozet.update(parca)
    return ozet.hexdigest()


def kopyala(dosya: Path, ikinci: Path) -> Path:
    """İkinci yere kopya: önce ".yarim", baştan sona okunup özet tutarsa asıl ad (yarım kopya asla yedek adını taşımaz)."""
    ikinci.mkdir(parents=True, exist_ok=True)
    hedef, yarim = ikinci / dosya.name, ikinci / (dosya.name + ".yarim")
    shutil.copyfile(dosya, yarim)
    if _ozet(yarim) != _ozet(dosya):
        yarim.unlink(missing_ok=True)
        raise YedekHatasi(f"ikinci yere kopya kaynakla tutmuyor: {dosya.name}")
    os.replace(yarim, hedef)
    return hedef


def saklama(klasor: Path, bugun: date) -> list[str]:
    if not klasor.is_dir():
        return []
    silinen = silinecekler((d.name for d in klasor.iterdir() if d.is_file()), bugun)
    for ad in silinen:
        (klasor / ad).unlink(missing_ok=True)
    return silinen


def tur(url: str, klasor: Path, ikinci: Path | None, simdi: datetime | None = None) -> str | None:
    """Bir tur; alınan yedeğin adını (alınmadıysa None) döner. Hata yedek_calisma'ya ve isteğe yazılır, döngü sürer."""
    bugun = (simdi or datetime.now(TURKIYE)).date()
    with psycopg.connect(url) as bag:
        durum.calisma_yaz(bag, ikinci is not None)
        istekler, alindi = durum.bekleyen_istekler(bag), durum.bugun_alindi_mi(bag, bugun)
    ad = None
    if istekler or not alindi:
        try:
            a = islem.al(url, klasor, neden="istek" if istekler else "otomatik")
            ad = a.dosya.name
            kopya = ikinci is not None and a.sifreli
            if kopya:
                kopyala(a.dosya, ikinci)  # type: ignore[arg-type]
            with psycopg.connect(url) as bag:
                if kopya:
                    durum.ikinci_yere_kopyalandi(bag, ad)
                durum.istekleri_kapat(bag, istekler, "alindi", ad)
                durum.calisma_yaz(bag, ikinci is not None, "")
        except (YedekHatasi, psycopg.Error, OSError) as hata:
            gunluk.warning("otomatik yedek alınamadı: %s", hata)
            with psycopg.connect(url) as bag:
                durum.istekleri_kapat(bag, istekler, "hata", str(hata))
                durum.calisma_yaz(bag, ikinci is not None, str(hata)[:300] or type(hata).__name__)
    silinen = saklama(klasor, bugun) + (saklama(ikinci, bugun) if ikinci is not None else [])
    if silinen:
        with psycopg.connect(url) as bag:
            durum.silindi(bag, silinen)
    return ad


def calis(url: str, klasor: Path, ikinci: Path | None, aralik: int) -> None:
    """Döngü: her `aralik` saniyede bir tur. Beklenmeyen hata da döngüyü durdurmaz (yedekci sessizce ölmesin), günlüğe yazılır."""
    while True:
        try:
            tur(url, klasor, ikinci)
        except Exception:  # noqa: BLE001 — yedekci süreci her durumda yaşamalı; ayrıntı günlükte
            gunluk.exception("otomatik yedek turu beklenmeyen hatayla bitti")
        time.sleep(aralik)
