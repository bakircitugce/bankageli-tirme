"""
Geç gelen fatura önizlemesi (T-17 b, K-39; bayrak GEC_FATURA — KAYIT_DONEMI ve ONAY_KUYRUGU da açık olmalı, yoksa 404):
  POST /api/onay/{oneri_id}/gec-fatura {fis_tarihi, kdv_donemi} → {uygulanir, satirlar, nedenler}
Seçilen tarihlerle satırların kurala göre yeniden kurulmuş hâli; KAYDETMEZ (K-39 a): onay ekranı satırları düzeltme tablosuna koyar,
müşavir bakıp kaydeder. Kural yalnız alış faturasına (gelen e-fatura / e-arşiv, iade değil) ve bekleyen öneriye; uygulanmıyorsa
önerinin satırları olduğu gibi döner (uygulanir false). Yalnız okur: denetim kaydı kararla birlikte yazılır (onay/api.py).
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..donem import kurallar as donem_kurallari
from ..hatalar import UygulamaHatasi
from ..mukellef import depo as mukellef_depo
from ..oneri import plan_secici
from ..yalitim import YALITIMLI_BAGLANTI
from . import gec_fatura
from .api import Tarihler, _oneri

yonlendirici = APIRouter()


def acik_mi(istek: Request) -> bool:
    ayar = istek.app.state.ayarlar
    return bool(ayar.onay_kuyrugu and ayar.kayit_donemi and ayar.gec_fatura)


@yonlendirici.post("/api/onay/{oneri_id}/gec-fatura")
def gec_fatura_onizle(oneri_id: UUID, govde: Tarihler, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    if not acik_mi(istek):
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    oneri = _oneri(bag, buro_id, oneri_id)
    if oneri["durum"] != "bekliyor":
        raise UygulamaHatasi(409, "karar_verilmis", "Bu öneri için karar verilmiş", oneri_durumu=str(oneri["durum"]))
    fis = donem_kurallari.gun_coz(govde.fis_tarihi or "", "fis_tarihi")
    kdv = donem_kurallari.ay_coz(govde.kdv_donemi or "", "kdv_donemi")
    belge_tarihi, mukellef_id, satirlar = oneri["tarih"], oneri["mukellef_id"], oneri["satirlar"]
    assert isinstance(belge_tarihi, date) and isinstance(mukellef_id, UUID) and isinstance(satirlar, list)
    d = gec_fatura.durum(belge_tarihi, fis, kdv)
    if not (d.var and gec_fatura.alis_mi(oneri)):
        return {"uygulanir": False, "satirlar": satirlar, "nedenler": []}
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    hatirlanan = mukellef_depo.gec_fatura_hesaplari(bag, buro_id, mukellef_id)
    sonuc = gec_fatura.kur(satirlar, d, gec_fatura.hesap_sec(plan, hatirlanan.get("gider"), "gider"),
                           gec_fatura.hesap_sec(plan, hatirlanan.get("kdv"), "kdv"), belge_tarihi.year)
    return {"uygulanir": True, "satirlar": sonuc.satirlar, "nedenler": sonuc.nedenler}
