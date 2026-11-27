"""
Uygulama fabrikası — FastAPI örneğini kurar: ayarlar, açılış denetimi, tek hata biçimi, yönlendiriciler.

Çalıştırma (geliştirme; önce `python -m uygulama.kurulum` şemayı kurmuş olmalı):
    uvicorn uygulama.ana:uygulama_olustur --factory --host 127.0.0.1 --port 8190

Açılışta sırayla: lisans zorunluyken (T-31: teslim paketi ya da LISANS_ZORUNLU) açık anahtarın sağlam olduğuna bakılır, şemanın
eksiksiz ve değişmemiş olduğu denetlenir (goc.denetle — uygulama şemayı KENDİSİ KURMAZ), bağlantı havuzu açılır, veritabanı hesabının
sınırlı olduğuna bakılır (T-12 b: SINIRLI_HESAP_ZORUNLU açıkken sınırsız hesapla açılmaz, kapalıyken uyarı). Biri olmazsa uygulama
AÇILMAZ (fail-closed) ve hata şifreden ayıklanmış olarak yazılır.
API belge sayfaları kapalıdır. Kapı 8190: 8000 bu makinede başka projenin, 8180 Parity'nin.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI

from . import __version__, goc, hesap, ortam, oturum, saglik, uygulama_hesabi, veritabani, yonetim
from .ayarlar import Ayarlar, ayarlari_oku
from .gizlilik import gizli_ayikla
from .hatalar import hata_isleyicileri_kur
from .istek_korumasi import IstekKorumasi
from .aktarim import api as aktarim_api  # T-8: Luca fiş aktarım dosyası (LUCA_AKTARIM kapalıyken 404)
from .defter import api as defter_api  # T-20: geçmiş yevmiye defteri ve cari öğrenme (DEFTER_ICE_AKTARMA kapalıyken 404)
from .donem import api as donem_api  # T-17: dönem kilidi — kapanmış ay (KAYIT_DONEMI kapalıyken 404)
from .efatura import api as belge_api  # T-4: mükellefe e-fatura / e-arşiv yükleme ve listeleme (EFATURA_OKUMA kapalıyken 404)
from .ekstre import api as ekstre_api  # T-5: banka ekstresi yükleme ve hareketler (EKSTRE_OKUMA kapalıyken 404)
from .eslestirme import api as eslestirme_api  # T-9: ekstre hareketi ↔ belge eşleştirme (BANKA_ESLESTIRME kapalıyken 404)
from .eslestirme import cariler as eslestirme_cariler  # T-9 c: elle cari bağlamanın carileri (BANKA_ELLE_CARI kapalıyken 404)
from .mizan import api as mizan_api  # T-2: POST /api/mizan/cozumle (MIZAN_ICE_AKTARMA kapalıyken 404)
from .mukellef import api as mukellef_api  # T-3: mükellef kartı, hesaplar, araçlar
from .mukellef import mizan_kaydi  # T-3: mükellefe mizan yükleme ve düzen (bayrak MIZAN_ICE_AKTARMA)
from .nace import api as nace_api  # T-3: GET /api/nace
from .onay import api as onay_api  # T-7: onay kuyruğu — onayla / düzelt / ertele, kayıtlar (ONAY_KUYRUGU kapalıyken 404)
from .onay import gec_api  # T-17 b: geç gelen fatura önizlemesi (GEC_FATURA kapalıyken 404)
from .oneri import api as oneri_api  # T-6: kayıt önerisi ve kurallar (KAYIT_ONERISI kapalıyken 404)
from .zraporu import api as zraporu_api  # iş listesi 6: Z raporu fotoğraftan (Z_RAPORU_OKUMA kapalıyken 404)
from .rapor import api as rapor_api  # T-19: yevmiye, mizan, muavin görünümleri (DEFTER_RAPORLARI kapalıyken 404)
from .olcum import api as olcum_api  # T-11: ölçüm panosu (OLCUM_PANOSU kapalıyken 404)
from .kdv import api as kdv_api  # T-30 ilk kısım: ay sonu KDV durumu (KDV_DURUMU kapalıyken 404)
from .yedek import api as yedek_api  # T-12 c: Yedekler sayfası (YEDEKLER kapalıyken 404; yalnız yönetici)
from . import sozlesme  # T-31: açılış sözleşmesi (SOZLESME kapalıyken 404)
from .lisans import api as lisans_api  # T-31 2. parça: lisans anahtarı (paket dışında LISANS_ZORUNLU kapalıyken 404)
from .lisans import kapi as lisans_kapisi
from .yukleme import api as yukleme_api  # T-32 deneme: tek yükleme kutusu — dosya tanıma (TEK_YUKLEME kapalıyken 404)
from .bugun import api as bugun_api  # T-34 deneme: Bugün sayfasının yapılacaklar listesi (BUGUN_YAPILACAKLAR kapalıyken 404)
from .ogrenilen import api as ogrenilen_api  # T-35 deneme: Öğrenilenler ekranı (OGRENILENLER kapalıyken 404)
from .pano import api as pano_api  # T-54: Bugün panosu — kartlar, eğilim, sıradaki belge, son işlemler (PANO kapalıyken 404)
from .arama import api as arama_api  # T-55: üst çubukta genel arama (PANO kapalıyken 404)
from .bildirim import api as bildirim_api  # T-55: bildirim zili (PANO kapalıyken 404)
from .onay import benzer as benzer_api  # T-56: onay ekranında benzer faturalar (PANO ya da ONAY_KUYRUGU kapalıyken 404)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
gunluk = logging.getLogger("constat.ana")


class AcilisHatasi(RuntimeError):
    """Uygulama açılamadı (şema eksik/değişmiş, veritabanına ulaşılamıyor…). Metni şifreden ayıklanmıştır."""


def _sifre(ayar: Ayarlar) -> str:
    try:
        return urlsplit(ayar.veritabani_url).password or ""
    except ValueError:
        return ""


def uygulama_olustur(
    ayarlar: Ayarlar | None = None,
    baglanti_dene: Callable[[str], bool] | None = None,
    veritabani_hazirla: bool = True,
    goc_dizini: Path | None = None,
) -> FastAPI:
    """Uygulamayı kurar.

    `ayarlar` verilmezse .env ve ortamdan okunur; `baglanti_dene` testlerde sahtesiyle değiştirilir;
    `veritabani_hazirla=False` açılış denetimini ve havuzu atlar (veritabanısız birim testleri için);
    `goc_dizini` testlerde geçici göç klasörü verir.
    """
    if ayarlar is None:
        ortam.env_dosyasini_yukle()
    ayar = ayarlar or ayarlari_oku()

    def _acilis(uyg: FastAPI) -> None:
        lisans_kapisi.acilis_denetimi(ayar)
        uyg.state.sema_surumu = goc.denetle(ayar.veritabani_url, goc_dizini or goc.GOC_DIZINI)
        uyg.state.havuz = veritabani.havuz_ac(ayar.veritabani_url)
        with uyg.state.havuz.connection() as bag:
            neden = uygulama_hesabi.sinirsiz_nedeni(bag)
        if neden and ayar.sinirli_hesap_zorunlu:
            raise RuntimeError(f"veritabanı hesabı sınırlı değil ({neden}); SINIRLI_HESAP_ZORUNLU açık")
        if neden:
            gunluk.warning("veritabanı hesabı sınırlı değil (%s): yalıtım politikaları bu hesapta atlanır; pakette bu açılmaz", neden)

    @asynccontextmanager
    async def yasam_dongusu(uyg: FastAPI) -> AsyncIterator[None]:
        if veritabani_hazirla:
            try:
                _acilis(uyg)
            except Exception as hata:
                if uyg.state.havuz is not None:
                    uyg.state.havuz.close()
                    uyg.state.havuz = None
                # Özgün hata zincire eklenmez: metni ayıklanır, açılış günlüğüne şifre düşmez
                raise AcilisHatasi(f"uygulama açılamadı: {type(hata).__name__}: {gizli_ayikla(str(hata), ayar.veritabani_url)[:400]}") from None
        try:
            yield
        finally:
            if uyg.state.havuz is not None:
                uyg.state.havuz.close()
                uyg.state.havuz = None

    uygulama = FastAPI(title="Constat", version=__version__, docs_url=None, redoc_url=None, openapi_url=None, lifespan=yasam_dongusu)
    uygulama.state.ayarlar = ayar
    uygulama.state.baglanti_dene = baglanti_dene or veritabani.baglanti_dene
    uygulama.state.sema_surumu = None
    uygulama.state.havuz = None
    hata_isleyicileri_kur(uygulama)
    uygulama.add_middleware(IstekKorumasi)
    uygulama.include_router(saglik.yonlendirici)
    uygulama.include_router(oturum.yonlendirici)  # T-13: giriş/çıkış, GET /api/oturum
    uygulama.include_router(yonetim.yonlendirici)  # T-13: kullanıcılar (yalnız yönetici); T-14: şifre sıfırlama
    uygulama.include_router(hesap.yonlendirici)  # T-14: kendi şifresini değiştirme
    uygulama.include_router(mizan_api.yonlendirici)
    uygulama.include_router(nace_api.yonlendirici)
    uygulama.include_router(mukellef_api.yonlendirici)
    uygulama.include_router(mizan_kaydi.yonlendirici)
    uygulama.include_router(belge_api.yonlendirici)  # T-4
    uygulama.include_router(oneri_api.yonlendirici)  # T-6
    uygulama.include_router(onay_api.yonlendirici)  # T-7
    uygulama.include_router(gec_api.yonlendirici)  # T-17 b
    uygulama.include_router(ekstre_api.yonlendirici)  # T-5
    uygulama.include_router(eslestirme_api.yonlendirici)  # T-9
    uygulama.include_router(eslestirme_cariler.yonlendirici)  # T-9 c ikinci kısım (K-28 a)
    uygulama.include_router(defter_api.yonlendirici)  # T-20
    uygulama.include_router(donem_api.yonlendirici)  # T-17
    uygulama.include_router(aktarim_api.yonlendirici)  # T-8
    uygulama.include_router(zraporu_api.yonlendirici)  # iş listesi 6
    uygulama.include_router(rapor_api.yonlendirici)  # T-19
    uygulama.include_router(olcum_api.yonlendirici)  # T-11
    uygulama.include_router(kdv_api.yonlendirici)  # T-30
    uygulama.include_router(yedek_api.yonlendirici)  # T-12 c
    uygulama.include_router(sozlesme.yonlendirici)  # T-31
    uygulama.include_router(lisans_api.yonlendirici)  # T-31 2. parça
    uygulama.include_router(yukleme_api.yonlendirici)  # T-32 deneme
    uygulama.include_router(bugun_api.yonlendirici)  # T-34 deneme
    uygulama.include_router(ogrenilen_api.yonlendirici)  # T-35 deneme
    uygulama.include_router(pano_api.yonlendirici)  # T-54
    uygulama.include_router(arama_api.yonlendirici)  # T-55
    uygulama.include_router(bildirim_api.yonlendirici)  # T-55
    uygulama.include_router(benzer_api.yonlendirici)  # T-56
    return uygulama
