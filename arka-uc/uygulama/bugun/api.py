"""
Bugün sayfasının ucu (T-34 deneme; bayrak BUGUN_YAPILACAKLAR, kapalıyken 404):
  GET /api/bugun → {"mukellefler": [{id, unvan, onay?, banka?, aktarim?, mizan?}], "isi_olmayan": n} (yapilacaklar.py)
Yalnız okur. Sayılar kendi modüllerinin tanımıyla (onay bekleyen öneri, kararı bekleyen banka hareketi, aktarılmayı bekleyen kayıt);
özelliği kapalı türün sorgusu hiç çalışmaz, alanı gövdede yoktur (kural 8). Yalıtımlı bağlantı + her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..aktarim import depo as aktarim_depo
from ..donem.servis import bugun
from ..eslestirme import depo as eslestirme_depo
from ..hatalar import UygulamaHatasi
from ..mukellef import depo as mukellef_depo
from ..onay import depo as onay_depo
from ..yalitim import YALITIMLI_BAGLANTI
from . import yapilacaklar

yonlendirici = APIRouter()


@yonlendirici.get("/api/bugun")
def bugun_listesi(istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not ayar.bugun_yapilacaklar:
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    acik = yapilacaklar.Acik(onay=ayar.onay_kuyrugu, banka=ayar.banka_eslestirme, aktarim=ayar.luca_aktarim, mizan=ayar.mizan_ice_aktarma)
    return yapilacaklar.liste(
        mukellef_depo.mukellefler(bag, buro_id),
        onay_depo.bekleyen_sayilari(bag, buro_id) if acik.onay else {},
        eslestirme_depo.bekleyen_hareket_sayilari(bag, buro_id) if acik.banka else {},
        aktarim_depo.bekleyen_sayilari(bag, buro_id) if acik.aktarim else {},
        acik, bugun())
