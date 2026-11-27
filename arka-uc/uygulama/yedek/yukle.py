"""
Geri yükleme (T-12 b) — yedek her zaman YENİ, boş bir veritabanına yüklenir; canlı veriye dokunulmaz. Sıra:
  1. arşiv denetlenir (dosya özetleri); yedeğin şema sürümü bu kurulumun bildiğinden yeniyse ya da göç özetleri tutmuyorsa durulur
  2. yeni veritabanı açılır, şema yedeğin sürümüne kadar AYNI göçlerden kurulur
  3. tablolar boşaltılıp arşivden doldurulur, diziler eski değerine getirilir (tek işlem)
  4. her tablonun satır sayısı ve içerik özeti yedekteki kayıtla karşılaştırılır (iki bağımsız yol: dosyadan yüklendi, sunucuda
     yeniden özetlendi); tek tablo tutmazsa işlem geri alınır, yeni veritabanı silinir, açık hata
  5. yedek eski sürümdeyse kalan göçler uygulanır (canlı veritabanı o sürümden nasıl yükseldiyse öyle); bu adım tutmazsa yedek
     sağlamdır ama göç bu veride çalışmıyordur (IleriGocHatasi) — güncelleme öncesi prova bekleyen göçü böyle canlıdan ÖNCE dener
`prova` aynı şeyi geçici bir veritabanında yapar ve sonunda siler: yedek dosyasının gerçekten geri yüklenebildiğinin kanıtı.
Yükleme sırasında yabancı anahtar tetikleyicileri kapalıdır (tablolar herhangi bir sırayla dolsun); veri tutarlı bir anlık görüntüden
geldiği ve içerik özetiyle doğrulandığı için bağlar kaynağınkiyle aynıdır.
"""

from __future__ import annotations

import uuid
import zipfile
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from .. import goc
from . import icerik
from .arsiv import PARCA, Bilgi, IleriGocHatasi, YedekHatasi, arsivi_denetle, tablo_dosyasi


def veritabani_adi(url: str) -> str:
    return str(conninfo_to_dict(url).get("dbname") or "")


def baska_veritabani(url: str, ad: str) -> str:
    """Aynı sunucu ve hesapla başka veritabanının adresi (adres biçimi korunur: postgresql://… ise yine öyle)."""
    if "://" in url:
        parca = urlsplit(url)
        return urlunsplit(parca._replace(path="/" + quote(ad, safe="")))
    return make_conninfo(url, dbname=ad)


def veritabani_sil(goc_url: str, ad: str) -> None:
    with psycopg.connect(goc_url, autocommit=True) as bag:
        bag.execute(sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(ad)))


def _surumu_denetle(bilgi: Bilgi, goc_dizini: Path) -> None:
    goclar = {g.surum: g for g in goc.goclari_oku(goc_dizini)}
    son = max(goclar, default=0)
    if bilgi.sema_surumu > son:
        raise YedekHatasi(f"yedek daha yeni bir sürümde alınmış (şema {bilgi.sema_surumu}); bu kurulum {son} sürümünü biliyor: önce Constat'ı güncelle")
    for surum, ad, ozet in bilgi.gocler:
        if surum not in goclar or goclar[surum].ozet != ozet:
            raise YedekHatasi(f"yedeğin {surum:04d}_{ad} göçü bu kurulumun göç dosyasıyla aynı değil: yedek başka bir sürüm soyundan")


def _doldur(bag: psycopg.Connection, dosya: Path, bilgi: Bilgi) -> None:
    mevcut, beklenen = set(icerik.tablolar(bag)), set(bilgi.tablolar)
    if mevcut != beklenen:
        raise YedekHatasi(f"tablolar yedekle tutmuyor (yedekte olup şemada olmayan: {sorted(beklenen - mevcut)}, şemada olup yedekte olmayan: {sorted(mevcut - beklenen)})")
    bag.execute("SET session_replication_role = replica")
    if beklenen:
        bag.execute(sql.SQL("TRUNCATE {}").format(sql.SQL(", ").join(sql.Identifier(t) for t in sorted(beklenen))))
    with zipfile.ZipFile(dosya) as zf:
        for tablo, t in bilgi.tablolar.items():
            if icerik.sutunlar(bag, tablo) != t.sutunlar:
                raise YedekHatasi(f"{tablo} tablosunun sütunları yedekle tutmuyor")
            komut = sql.SQL("COPY {} ({}) FROM STDIN").format(sql.Identifier(tablo), sql.SQL(", ").join(map(sql.Identifier, t.sutunlar)))
            with zf.open(tablo_dosyasi(tablo)) as akis, bag.cursor() as imlec, imlec.copy(komut) as kopya:
                while parca := akis.read(PARCA):
                    kopya.write(parca)
    for dizi, deger in bilgi.diziler.items():
        bag.execute("SELECT setval(%s::regclass, %s, true)", (f"public.{sql.Identifier(dizi).as_string(bag)}", deger))
    bag.execute("SET session_replication_role = origin")


def _dogrula(bag: psycopg.Connection, bilgi: Bilgi) -> None:
    tutmayan = [tablo for tablo, t in bilgi.tablolar.items() if icerik.icerik_ozeti(bag, tablo) != (t.satir, t.ozet)]
    if tutmayan:
        raise YedekHatasi(f"geri yüklenen veri yedekteki kayıtla tutmuyor: {', '.join(sorted(tutmayan))}")


def yukle(goc_url: str, dosya: Path, hedef_ad: str, goc_dizini: Path = goc.GOC_DIZINI) -> Bilgi:
    """Yedeği `hedef_ad` adlı YENİ veritabanına yükler ve doğrular; içindekileri döner. Hedef varsa ya da herhangi bir adım tutmazsa
    YedekHatasi ve hedef veritabanı silinir (yarım yüklenmiş veritabanı kalmaz)."""
    bilgi = arsivi_denetle(dosya)
    _surumu_denetle(bilgi, goc_dizini)
    try:
        with psycopg.connect(goc_url, autocommit=True) as yonetim:
            if not icerik.yalitimi_atlar_mi(yonetim):
                raise YedekHatasi("geri yükleme hesabı satır bazlı yalıtımı atlayamıyor (VERITABANI_GOC_URL'deki süper hesapla çalıştırın)")
            if yonetim.execute("SELECT 1 FROM pg_database WHERE datname = %s", (hedef_ad,)).fetchone() is not None:
                raise YedekHatasi(f"{hedef_ad} adlı veritabanı zaten var; üstüne yüklenmez")
            yonetim.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(hedef_ad)))
    except psycopg.Error as hata:
        raise YedekHatasi(f"geri yükleme veritabanı açılamadı ({type(hata).__name__})") from None
    hedef_url = baska_veritabani(goc_url, hedef_ad)
    try:
        goc.uygula(hedef_url, goc_dizini, hedef_surum=bilgi.sema_surumu)
        with psycopg.connect(hedef_url) as bag:
            icerik.oturumu_sabitle(bag)
            _doldur(bag, dosya, bilgi)
            _dogrula(bag, bilgi)
    except (psycopg.Error, goc.GocHatasi) as hata:
        veritabani_sil(goc_url, hedef_ad)
        raise YedekHatasi(f"geri yükleme tamamlanamadı ({type(hata).__name__}); yüklenen veritabanı silindi, canlı veriye dokunulmadı") from None
    except BaseException:
        veritabani_sil(goc_url, hedef_ad)
        raise
    try:
        goc.uygula(hedef_url, goc_dizini)  # yedek eski sürümdeyse kalan göçler; güncelleme öncesi provada bekleyen göçlerin denemesi
    except goc.GocHatasi as hata:
        veritabani_sil(goc_url, hedef_ad)
        raise IleriGocHatasi(f"yedek sağlam ve doğrulandı, ama bu sürümün göçü bu veride uygulanamadı: {hata}") from None
    return bilgi


def prova(goc_url: str, dosya: Path, goc_dizini: Path = goc.GOC_DIZINI) -> Bilgi:
    """Geri yükleme provası: yedek geçici bir veritabanına yüklenir, doğrulanır, veritabanı silinir. Canlı veriye dokunmaz."""
    gecici = f"constat_prova_{uuid.uuid4().hex[:12]}"
    try:
        return yukle(goc_url, dosya, gecici, goc_dizini)
    finally:
        veritabani_sil(goc_url, gecici)
