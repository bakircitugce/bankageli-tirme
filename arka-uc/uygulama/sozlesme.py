"""
Açılış sözleşmesi uçları (T-31, K-52; bayrak SOZLESME — kapalıyken 404):
  GET  /api/sozlesme                   → {surum, metin, ozet, kabul_edildi}: metin sunucudan (tek kaynak, sozlesme_metni.py)
  POST /api/sozlesme/kabul {surum, okudum} → bu oturum için kabul; ekranın gösterdiği sürüm güncel değilse 409 sozlesme_degisti
Oturum ister ama sözleşme kapısından geçmez (gecerli_kullanici_kapisiz). Kabul oturuma yazılır; hukuki iz denetim kaydında: kim, hangi
sürüm, metnin özeti, hangi bilgisayardan. Kabul edilmeden veri uçları 403 sozlesme_kabul_edilmedi (oturum.gecerli_kullanici).
"""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from . import denetim, sozlesme_metni
from .hatalar import UygulamaHatasi
from .kullanicilar import Kullanici
from .oturum import CEREZ_ADI, gecerli_kullanici_kapisiz, sozlesme_kabul_yaz
from .veritabani import BAGLANTI

yonlendirici = APIRouter()


class Kabul(BaseModel):
    surum: str = Field(min_length=1, max_length=40)
    okudum: bool


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.sozlesme:
        raise UygulamaHatasi(404, "bulunamadi", "")


@yonlendirici.get("/api/sozlesme")
def sozlesme(istek: Request, _: Kullanici = Depends(gecerli_kullanici_kapisiz)) -> dict[str, object]:
    _bayrak(istek)
    return {"surum": sozlesme_metni.SURUM, "metin": sozlesme_metni.METIN, "ozet": sozlesme_metni.ozet(),
            "kabul_edildi": istek.state.sozlesme_surumu == sozlesme_metni.SURUM}


@yonlendirici.post("/api/sozlesme/kabul")
def kabul(govde: Kabul, istek: Request, kullanici: Kullanici = Depends(gecerli_kullanici_kapisiz), bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    if not govde.okudum:
        raise UygulamaHatasi(400, "gecersiz_istek", "Sözleşme okunup anlaşılmadan kabul edilmez", alan="okudum")
    if govde.surum != sozlesme_metni.SURUM:
        raise UygulamaHatasi(409, "sozlesme_degisti", "Sözleşme değişti; güncel metni okuyun", surum=sozlesme_metni.SURUM)
    sozlesme_kabul_yaz(bag, istek.cookies.get(CEREZ_ADI, ""), sozlesme_metni.SURUM)
    denetim.yaz(bag, "sozlesme_kabul", kullanici.kullanici_adi, {"surum": sozlesme_metni.SURUM, "ozet": sozlesme_metni.ozet(),
                                                               "kaynak": istek.client.host if istek.client else "",
                                                               "tarayici": istek.headers.get("user-agent", "")[:200]},
                kim=kullanici.kullanici_adi, buro_id=kullanici.buro_id)
    return {"kabul": True, "surum": sozlesme_metni.SURUM}
