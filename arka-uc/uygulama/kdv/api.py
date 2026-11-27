"""
Ay sonu KDV durumu ucu (T-30 ilk kısım; K-50; bayrak KDV_DURUMU — KAYIT_DONEMI ve ONAY_KUYRUGU da açık olmalı, yoksa 404):
  GET /api/kdv-durumu?ay=YYYY-AA[&mukellef_id=] → ay, kapsam ("yalniz_constat": yalnız Constat'ta onaylanan kayıtlar — muhasebe
  programına doğrudan girilenler yok, K-50 b), satırlar: mükellef başına hesaplanan, indirilecek, sorumlu sıfatıyla indirilecek ve
  ödenecek, önceki aydan devreden (+ kaynağı, kesin mi), fark, ödenecek, sonraki aya devreden, kayıt sayısı, onay bekleyen belge, ay
  kapalı mı. Tutarlar metin. Ayların toplamları iki yoldan (Python satırlardan, veritabanı jsonb'den) tutmazsa 500 rapor_dogrulanamadi:
  yanlış rakam dönmez, ayrıntı günlüğe (kural 5). Yalnız okur. Sayfası arayüz işinde (K-50 d). T-26 b: TEVKIFAT_TABLOSU + TEVKIFAT_OGRENME
  açıkken öğrenilen "sorumlu sıfatıyla" 191 ve KDV tevkifatı 360 hesapları da sayılır (adında yazmasa da; öneriyle aynı tablo).
"""

from __future__ import annotations

import logging
from datetime import date, timedelta
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..donem import kurallar as donem_kurallari
from ..hatalar import UygulamaHatasi
from ..mizan.cozumle import json_uyumlu
from ..mukellef.api import _mukellef
from ..oneri import plan_secici, tevkifat, tevkifat_ogrenme
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, hesap

gunluk = logging.getLogger("constat.kdv")
yonlendirici = APIRouter()


def _siniflar(plan: plan_secici.Plan | None) -> tuple[frozenset[str], frozenset[str]]:
    """(sorumlu sıfatıyla 191 yaprakları, KDV tevkifatı 360 yaprakları) — T-26'nın tevkifat tablosuyla aynı ad kuralları."""
    if plan is None:
        return frozenset(), frozenset()
    sorumlu = frozenset(h.kod for h in plan.yapraklar_altinda("191") if tevkifat.sorumlu_mu(plan, h))
    kesinti = frozenset(h.kod for h in plan.yapraklar_altinda("360") if tevkifat.tevkifatli_ad(h.ad) and tevkifat.onda_oran(h.ad) is not None)
    return sorumlu, kesinti


def _dogrula(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, ay: date, t: hesap.AyToplami, kesinti: frozenset[str]) -> None:
    ikinci = depo.sql_toplamlari(bag, buro_id, mukellef_id, ay, kesinti)
    if ikinci != (t.hesaplanan, t.indirilecek + t.sorumlu_indirilecek, t.sorumlu_odenecek):
        gunluk.error("KDV durumu iki yoldan tutmadı (mükellef %s, ay %s)", mukellef_id, ay)
        raise UygulamaHatasi(500, "rapor_dogrulanamadi", "Toplamlar iki yoldan tutmadı; KDV durumu gösterilmedi")


def _satir(bag: psycopg.Connection, buro_id: UUID, m: dict[str, object], hedef: date, ogrenme: bool = False) -> dict[str, object]:
    mukellef_id = m["id"]
    assert isinstance(mukellef_id, UUID)
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    sorumlu, kesinti = _siniflar(plan)
    if ogrenme:  # T-26 b: öğrenilen hesaplar da (onay, defter)
        bellek = tevkifat_ogrenme.yukle(bag, buro_id, mukellef_id, plan)
        sorumlu, kesinti = sorumlu | bellek.kodlar("sorumlu"), kesinti | bellek.kodlar("kesinti")
    gruplar: dict[date, list[list[dict[str, object]]]] = {}
    for ay, satirlar in depo.kayitlar(bag, buro_id, mukellef_id, hedef):
        gruplar.setdefault(ay, []).append(satirlar)
    toplamlar = {ay: hesap.topla(k, sorumlu, kesinti) for ay, k in gruplar.items()}
    for ay, t in toplamlar.items():
        _dogrula(bag, buro_id, mukellef_id, ay, t, kesinti)
    bas = min(gruplar, default=hedef)
    bitis, bakiye = depo.mizan_190(bag, buro_id, mukellef_id)
    ilk = bakiye if bitis is not None and bitis == bas - timedelta(days=1) else None  # mizan zincirin ilk ayının hemen öncesinde bitiyorsa
    s = hesap.zincir(hesap.aylar(bas, hedef), toplamlar, ilk)[-1]
    kapanmis = m["kapanmis_ay"]
    return {"mukellef_id": str(mukellef_id), "unvan": m["unvan"], "hesaplanan": s.toplam.hesaplanan, "indirilecek": s.toplam.indirilecek,
            "sorumlu_indirilecek": s.toplam.sorumlu_indirilecek, "sorumlu_odenecek": s.toplam.sorumlu_odenecek, "devreden_onceki": s.devreden_onceki,
            "devreden_kaynagi": s.devreden_kaynagi, "devreden_kesin": s.devreden_kesin, "fark": s.fark, "odenecek": s.odenecek,
            "sonraki_devreden": s.sonraki_devreden, "kayit": s.toplam.kayit,
            "bekleyen": depo.bekleyen(bag, buro_id, mukellef_id, hesap.sonraki_ay(hedef) - timedelta(days=1)),
            "kapali": isinstance(kapanmis, date) and hedef <= kapanmis}


@yonlendirici.get("/api/kdv-durumu")
def kdv_durumu(istek: Request, ay: str, mukellef_id: UUID | None = None, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not (ayar.kdv_durumu and ayar.kayit_donemi and ayar.onay_kuyrugu):
        raise UygulamaHatasi(404, "bulunamadi", "")
    hedef = donem_kurallari.ay_coz(ay, "ay")
    buro_id: UUID = istek.state.buro_id
    if mukellef_id is not None:
        _mukellef(bag, buro_id, mukellef_id)
    ogrenme = ayar.tevkifat_tablosu and ayar.tevkifat_ogrenme
    satirlar = [_satir(bag, buro_id, m, hedef, ogrenme) for m in depo.mukellefler(bag, buro_id, mukellef_id)]
    return json_uyumlu({"ay": donem_kurallari.ay_metni(hedef), "kapsam": "yalniz_constat", "satirlar": satirlar})
