"""
Genel arama ucu (T-55; K-86; bayrak PANO — kapalıyken 404):
  GET /api/ara?q= → q (kırpılmış), mukellefler [{id, unvan, vkn}], faturalar [{id, mukellef_id, mukellef, numara, tarih, karsi_taraf,
  odenecek, para_birimi, yon, tur, oneri_id, oneri_durumu}] (EFATURA_OKUMA açıkken), hesaplar [{mukellef_id, mukellef, kod, ad}]
  (MIZAN_ICE_AKTARMA açıkken). Kapalı özelliğin grubu gövdede yok (kural 8). Aranan en az EN_AZ harf (yoksa 400), en çok EN_COK harf
  (fazlası kırpılır). Yalnız okur (denetim kaydı yazılmaz: veri değişmez); yalıtımlı bağlantı + her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..hatalar import UygulamaHatasi
from ..mukellef.api import json_uyumlu
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo

EN_AZ, EN_COK = 2, 60
yonlendirici = APIRouter()


@yonlendirici.get("/api/ara")
def ara(istek: Request, q: str = "", bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not ayar.pano:
        raise UygulamaHatasi(404, "bulunamadi", "")
    aranan = q.strip()[:EN_COK]
    if len(aranan) < EN_AZ:
        raise UygulamaHatasi(400, "gecersiz_istek", f"En az {EN_AZ} harf yazın", alan="q")
    buro_id: UUID = istek.state.buro_id
    govde: dict[str, object] = {"q": aranan, "mukellefler": [json_uyumlu(m) for m in depo.mukellefler(bag, buro_id, aranan)]}
    if ayar.efatura_okuma:
        govde["faturalar"] = [json_uyumlu(f) for f in depo.faturalar(bag, buro_id, aranan)]
    if ayar.mizan_ice_aktarma:
        govde["hesaplar"] = [json_uyumlu(h) for h in depo.hesaplar(bag, buro_id, aranan)]
    return govde
