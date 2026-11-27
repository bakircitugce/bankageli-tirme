"""
Mizan çözümleme adresi — POST /api/mizan/cozumle: gövde ham Excel baytları (Content-Type application/octet-stream),
dosya adı isteğe bağlı X-Dosya-Adi başlığında. Çok parçalı form kullanılmaz (ek bağımlılık istemez; Parity deseni).

Bayrak MIZAN_ICE_AKTARMA kapalıyken adres yok (404 bulunamadi; kural 8). Okunamayan dosya 400 mizan_okunamadi,
büyük dosya 413 cok_buyuk. Bu adres veritabanına yazmaz; kalıcı kayıt T-3 ile mükellef kartına gelir. T-33: yevmiye defteri
mizan diye çözümlenmez (400 mizan_yevmiye_defteri; defter_reddi.py).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Request

from ..dosya_adi import yuklenen_dosya_adi
from ..hatalar import UygulamaHatasi
from ..kullanicilar import Kullanici
from ..oturum import gecerli_kullanici
from .cozumle import cozumle
from .defter_reddi import defterse_reddet
from .excel_okuyucu import MizanOkumaHatasi, oku

gunluk = logging.getLogger("constat.mizan")
yonlendirici = APIRouter()


@yonlendirici.post("/api/mizan/cozumle")
async def mizan_cozumle(istek: Request, _kullanici: Kullanici = Depends(gecerli_kullanici)) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not ayar.mizan_ice_aktarma:
        raise UygulamaHatasi(404, "bulunamadi", "")
    veri = await istek.body()
    if not veri:
        raise UygulamaHatasi(400, "dosya_bos", "Dosya gövdesi boş")
    if len(veri) > ayar.dosya_en_cok_mb * 1024 * 1024:
        raise UygulamaHatasi(413, "cok_buyuk", f"Dosya {ayar.dosya_en_cok_mb} MB'den büyük")
    try:
        belge = oku(veri)
    except MizanOkumaHatasi as hata:
        raise UygulamaHatasi(400, "mizan_okunamadi", str(hata)) from None
    defterse_reddet(istek, veri, "cozumle")  # 🔴 T-33: mizan okuyucusu yevmiye defterini de kabul ediyor
    sonuc = cozumle(belge)
    gunluk.info("mizan çözümlendi: %s satır, %s bulgu (%s)", sonuc["kayit_sayisi"], len(sonuc["bulgular"]),  # type: ignore[arg-type]
                yuklenen_dosya_adi(istek, "ad yok"))
    return sonuc
