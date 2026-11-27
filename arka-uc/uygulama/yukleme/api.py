"""
Tek yükleme kutusu ucu (T-32 deneme; bayrak TEK_YUKLEME, kapalıyken 404):
  POST /api/mukellefler/{id}/dosya-tani   ham bayt, ad X-Dosya-Adi → {sonuc, bicim, tur, adaylar, ozet, neden} (tanima.py)
Dosya KAYDEDİLMEZ; yalnız ne olduğu söylenir. Asıl yükleme seçilen türün kendi ucuna gider (belgeler, mizan, defter, ekstreler,
zraporlari) ve orada yeniden denetlenir. Her tanıma denetim kaydına yazılır (dosya_tani: biçim, sonuç, tür, adaylar, neden — dosyanın
içeriği değil): kaç dosyanın tanındığı, kaçının sorulduğu ölçülür (kural 22).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from starlette.concurrency import run_in_threadpool

from .. import denetim
from ..dosya_adi import yuklenen_dosya_adi
from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef
from ..yalitim import YALITIMLI_BAGLANTI
from . import tanima

yonlendirici = APIRouter()
_MB = 1024 * 1024


@yonlendirici.post("/api/mukellefler/{mukellef_id}/dosya-tani")
async def dosya_tani(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not ayar.tek_yukleme:
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    kart = _mukellef(bag, buro_id, mukellef_id)
    veri = await istek.body()
    if not veri:
        raise UygulamaHatasi(400, "dosya_bos", "Dosya gövdesi boş")
    if len(veri) > ayar.dosya_en_cok_mb * _MB:
        raise UygulamaHatasi(413, "cok_buyuk", f"Dosya {ayar.dosya_en_cok_mb} MB'den büyük")
    acik = tanima.Acik(efatura=ayar.efatura_okuma, mizan=ayar.mizan_ice_aktarma, defter=ayar.defter_ice_aktarma, ekstre=ayar.ekstre_okuma,
                       ekstre_pdf=ayar.ekstre_pdf, z_raporu=ayar.z_raporu_okuma)
    # Okuyucular işlemciyi meşgul eder (büyük Excel, ZIP, PDF): olay döngüsü bloklanmasın
    sonuc = await run_in_threadpool(tanima.tani, veri, acik, str(kart["vkn"]), ayar.dosya_en_cok_mb * _MB)
    govde = sonuc.sozluk()
    denetim.yaz(bag, "dosya_tani", str(mukellef_id), {"dosya": yuklenen_dosya_adi(istek), "bicim": sonuc.bicim,
                                                      "sonuc": sonuc.sonuc, "tur": sonuc.tur, "adaylar": sonuc.adaylar, "neden": sonuc.neden},
                kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return govde
