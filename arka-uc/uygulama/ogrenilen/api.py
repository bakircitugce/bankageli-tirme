"""
Öğrenilenler ekranının ucu (T-35 deneme; bayrak OGRENILENLER, kapalıyken 404):
  GET /api/mukellefler/{id}/ogrenilenler → {cariler?, tevkifat?, vergi?, banka?}
Yalnız okur. Her bölüm kendi özelliği açıkken gövdede (kural 8): cariler (onay kuyruğu: müşavirin onayından öğrenilen karşı taraf →
cari), tevkifat (TEVKIFAT_TABLOSU: motorun kullandığı tablo — hesap adlarından; TEVKIFAT_OGRENME açıksa üstüne geçmiş defter ve onaylar,
oneri/servis.py ile aynı kural), vergi (VERGI_OGRENME: KDV dışı vergi türü → hesap; türün adı faturadan), banka (BANKA_KARSI_HESAP: müşavirin kararlarından
açıklama kalıbı → hesap, ilk 100 kalıp ve sayısı; geçmiş defter açıksa defterin kalıp sayısı). Kayıt kuralları kendi ucundan (…/kurallar).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..defter import depo as defter_depo
from ..eslestirme import depo as eslestirme_depo
from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef, json_uyumlu
from ..oneri import plan_secici, tevkifat, tevkifat_ogrenme, vergi_ogrenme
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, derle

yonlendirici = APIRouter()
BANKA_SINIRI = 100


@yonlendirici.get("/api/mukellefler/{mukellef_id}/ogrenilenler")
def ogrenilenler(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not ayar.ogrenilenler:
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    govde: dict[str, object] = {}
    if ayar.onay_kuyrugu:
        govde["cariler"] = [json_uyumlu(s) for s in depo.cari_eslesmeleri(bag, buro_id, mukellef_id)]
    if ayar.tevkifat_tablosu:
        plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
        ogrenilen = tevkifat_ogrenme.yukle(bag, buro_id, mukellef_id, plan).tablo if ayar.tevkifat_ogrenme else None
        govde["tevkifat"] = derle.tevkifat_satirlari(tevkifat.tablo_kur(plan, True, ogrenilen))
    if ayar.vergi_ogrenme:
        vergi = vergi_ogrenme.yukle(bag, buro_id, mukellef_id).tablo
        govde["vergi"] = derle.vergi_satirlari(vergi, depo.vergi_adlari(bag, buro_id, mukellef_id, sorted(vergi)))
    if ayar.banka_karsi_hesap:
        kararlar, sayi = derle.banka_satirlari(eslestirme_depo.ogrenme_bellegi(bag, buro_id, mukellef_id, defter_acik=False), BANKA_SINIRI)
        govde["banka"] = {"kararlar": kararlar, "karar_sayisi": sayi,
                          "defter_kalibi": len(defter_depo.banka_izleri(bag, buro_id, mukellef_id)) if ayar.defter_ice_aktarma else 0}
    return govde
