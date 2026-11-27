"""
Yedek alma (T-12 b) — bütün tablolar TEK anlık görüntüden (REPEATABLE READ, salt okunur işlem) tek zip dosyasına yazılır: yedek
alınırken uygulama çalışmaya devam edebilir, dosya o anın tutarlı hâlidir (yarısı eski yarısı yeni olmaz). Her tablo için aynı anlık
görüntüde satır sayısı ve içerik özeti de kaydedilir (icerik.py); geri yükleme bunlarla doğrular.
Dosya önce ".yarim" adıyla yazılır, bitince asıl adını alır: yarım kalmış yedek asla geçerli yedek adını taşımaz. Hata olursa yarım
dosya silinir. Hesap yalıtımı atlayamıyorsa yedek alınmaz (satırlar eksik kalırdı; açık hata).
"""

from __future__ import annotations

import hashlib
import os
import zipfile
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import psycopg
from psycopg import sql

from .. import __version__
from ..donem.servis import TURKIYE
from . import icerik
from .arsiv import BILGI_DOSYASI, Bilgi, TabloBilgisi, YedekHatasi, bilgi_metni, tablo_dosyasi


def dosya_adi(zaman: datetime, etiket: str = "") -> str:
    return f"constat-yedek-{zaman:%Y%m%d-%H%M%S}{'-' + etiket if etiket else ''}.zip"


def yedek_al(goc_url: str, klasor: Path, etiket: str = "", simdi: datetime | None = None,
             ara_adim: Callable[[str], None] | None = None) -> tuple[Path, Bilgi]:
    """Yedeği alır; (dosya, içindekiler) döner. `ara_adim` her tablodan sonra çağrılır (testler: anlık görüntünün tutarlılığı).
    Klasör yoksa açılır; aynı adda dosya varsa üstüne yazılmaz (YedekHatasi)."""
    zaman = simdi or datetime.now(TURKIYE)  # dosya adı ve kayıt Türkiye saatiyle (kutunun saati UTC'dir)
    klasor.mkdir(parents=True, exist_ok=True)
    hedef = klasor / dosya_adi(zaman, etiket)
    yarim = hedef.with_name(hedef.name + ".yarim")
    if hedef.exists():
        raise YedekHatasi(f"{hedef.name} zaten var; üstüne yazılmaz")
    try:
        with psycopg.connect(goc_url, autocommit=True) as bag:
            if not icerik.yalitimi_atlar_mi(bag):
                raise YedekHatasi("yedek hesabı satır bazlı yalıtımı atlayamıyor: satırlar eksik kalırdı (VERITABANI_GOC_URL'deki süper hesapla alın)")
            icerik.oturumu_sabitle(bag)
            bag.autocommit = False
            bag.isolation_level = psycopg.IsolationLevel.REPEATABLE_READ
            bag.read_only = True
            gocler = icerik.goc_kayitlari(bag)  # işlemin ilk sorgusu: anlık görüntü burada alınır
            tablolar: dict[str, TabloBilgisi] = {}
            with zipfile.ZipFile(yarim, "w", zipfile.ZIP_DEFLATED) as zf:
                for tablo in icerik.tablolar(bag):
                    sutunlar = icerik.sutunlar(bag, tablo)
                    satir, ozet = icerik.icerik_ozeti(bag, tablo)
                    dosya_ozeti, bayt = hashlib.sha256(), 0
                    komut = sql.SQL("COPY {} ({}) TO STDOUT").format(sql.Identifier(tablo), sql.SQL(", ").join(map(sql.Identifier, sutunlar)))
                    with zf.open(tablo_dosyasi(tablo), "w", force_zip64=True) as cikti, bag.cursor() as imlec, imlec.copy(komut) as kopya:
                        for parca in kopya:
                            veri = bytes(parca)
                            cikti.write(veri)
                            dosya_ozeti.update(veri)
                            bayt += len(veri)
                    tablolar[tablo] = TabloBilgisi(sutunlar, satir, ozet, dosya_ozeti.hexdigest(), bayt)
                    if ara_adim is not None:
                        ara_adim(tablo)
                bilgi = Bilgi(zaman.isoformat(timespec="seconds"), __version__, gocler[-1][0] if gocler else 0, gocler, tablolar, icerik.diziler(bag))
                zf.writestr(BILGI_DOSYASI, bilgi_metni(bilgi))
            bag.rollback()  # salt okunur işlem: kapatılır
        os.replace(yarim, hedef)
    except psycopg.Error as hata:
        yarim.unlink(missing_ok=True)
        raise YedekHatasi(f"yedek alınamadı: veritabanı hatası ({type(hata).__name__})") from None
    except BaseException:
        yarim.unlink(missing_ok=True)
        raise
    return hedef, bilgi
