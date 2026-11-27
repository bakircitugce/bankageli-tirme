"""
Canlı veritabanını yedekle değiştirme (T-12 b) — geri yüklemenin son adımı. Yedek önce yeni bir veritabanına yüklenip doğrulanır
(yukle.py); ancak ondan sonra adlar yer değiştirir:
    canlı  → <ad>_eski_<zaman>   (SİLİNMEZ; bağlantıya kapalı durur — geri dönüş yolu)
    yüklenen → <ad>
Yer değiştirme tek işlemdir: ya ikisi de olur ya hiçbiri. Önce canlı veritabanı yeni bağlantıya kapatılır ve açık bağlantılar
kesilir (çalışan uygulama varsa istekleri hata alır; önce uygulamayı durdurmak temizdir). Yüklenen veritabanında oturumlar silinir
(herkes yeniden giriş yapar: yedekten sonra kapatılmış bir oturum geri gelmesin), uygulama hesabının yetkileri yeniden verilir ve
denetim kaydına yazılır. Bir adım tutmazsa canlı veritabanı yeniden bağlantıya açılır ve eski hâliyle kalır.
T-31: lisans satırı yedekte yoktur; canlı veritabanındaki satır (kurulum kimliği, anahtar) yüklenen veritabanına aktarılır — aynı
kurulumda geri yükleme lisansı düşürmez, başka bilgisayarın yedeği o bilgisayarın lisansını getirmez.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import psycopg
from psycopg import sql

from .. import denetim, goc, uygulama_hesabi
from ..lisans import durum as lisans_durumu
from ..donem.servis import TURKIYE
from .arsiv import Bilgi, YedekHatasi
from .yukle import baska_veritabani, veritabani_adi, veritabani_sil, yukle

YONETIM_VERITABANLARI = ("postgres", "template1")


def _yonetim_baglantisi(goc_url: str) -> psycopg.Connection:
    """Ne canlı ne yüklenen veritabanına bağlı bir bağlantı (ad değiştirirken ikisine de bağlı olunamaz)."""
    for ad in YONETIM_VERITABANLARI:
        try:
            return psycopg.connect(baska_veritabani(goc_url, ad), autocommit=True, connect_timeout=10)
        except psycopg.Error:
            continue
    raise YedekHatasi("yönetim veritabanına bağlanılamadı (postgres / template1)")


def geri_yukle(goc_url: str, dosya: Path, uygulama_url: str = "", goc_dizini: Path = goc.GOC_DIZINI,
               simdi: datetime | None = None) -> tuple[Bilgi, str]:
    """Yedeği yükler, doğrular ve canlı veritabanının yerine koyar. (içindekiler, eski veritabanının adı) döner."""
    canli = veritabani_adi(goc_url)
    if not canli:
        raise YedekHatasi("canlı veritabanının adı adresten okunamadı")
    damga = f"{simdi or datetime.now(TURKIYE):%Y%m%d_%H%M%S}"
    yeni, eski = f"{canli}_geri_{damga}", f"{canli}_eski_{damga}"
    bilgi = yukle(goc_url, dosya, yeni, goc_dizini)
    try:
        with psycopg.connect(goc_url) as canli_bag:
            lisans = lisans_durumu.satir(canli_bag)
        with psycopg.connect(baska_veritabani(goc_url, yeni)) as bag:
            bag.execute("TRUNCATE oturumlar")
            lisans_durumu.aktar(bag, lisans)
            denetim.yaz(bag, "geri_yukleme", dosya.name, {"yedek_zamani": bilgi.olusturuldu, "sema_surumu": bilgi.sema_surumu,
                                                         "tablo": len(bilgi.tablolar), "satir": bilgi.satir_toplami, "eski_veritabani": eski}, kim="sistem")
        with _yonetim_baglantisi(goc_url) as yonetim:
            yonetim.execute(sql.SQL("ALTER DATABASE {} WITH ALLOW_CONNECTIONS false").format(sql.Identifier(canli)))
            try:
                yonetim.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname IN (%s, %s) AND pid <> pg_backend_pid()", (canli, yeni))
                with yonetim.transaction():
                    yonetim.execute(sql.SQL("ALTER DATABASE {} RENAME TO {}").format(sql.Identifier(canli), sql.Identifier(eski)))
                    yonetim.execute(sql.SQL("ALTER DATABASE {} RENAME TO {}").format(sql.Identifier(yeni), sql.Identifier(canli)))
            except psycopg.Error:
                yonetim.execute(sql.SQL("ALTER DATABASE {} WITH ALLOW_CONNECTIONS true").format(sql.Identifier(canli)))
                raise
    except psycopg.Error as hata:
        veritabani_sil(goc_url, yeni)
        raise YedekHatasi(f"veritabanı değiştirilemedi ({type(hata).__name__}); canlı veri eski hâliyle duruyor") from None
    if uygulama_url:
        uygulama_hesabi.kur(goc_url, uygulama_url)  # yetkiler veritabanına özeldir: yeni canlıda yeniden verilir
    return bilgi, eski
