"""
Elle cari bağlamanın carileri (T-9 c ikinci kısım; K-28 a; bayrak BANKA_ELLE_CARI, BANKA_ESLESTIRME de ister; kapalıyken 404):
  GET  /api/mukellefler/{id}/banka-carileri            → seçilebilecek cariler (kod, ad, kaynak)
  POST /api/mukellefler/{id}/banka-carileri/yeni-kod   {ad, kok} → yeni cari için önerilen kod (YAZMAZ); benzer adlı bilinen cariler
Bilinen cari = Constat'ın bildiği her 120 / 320 cari, kaynağıyla: plan (mizan, defterden tamamlanmış dahil) → defter (geçmiş defterde
görülen) → onayli (onaylanmış faturadan öğrenilen, programda henüz yok) → bekleyen (onay bekleyen faturada önerilmiş yeni cari) → banka
(banka kararlarında kullanılmış). Aynı kod ilk kaynağıyla bir kez.
🔴 Yeni cari kodu bilinen BÜTÜN kodların üstünden verilir (K-35): banka hareketine açılan cari ile faturaya açılan cari aynı kodu almaz.
Bağlamada (api.py elle_esle → dogrula) fail-closed: listeden seçilen kod bilinen bir cari olmalı; yeni cari kodu hiçbir bilinen kodla ve
planla çakışmamalı (409 cari_kodu_baskasinda) — iki pencere aynı kodu verirse ikincisi yazılmaz.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from ..defter import depo as defter_depo
from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef
from ..oneri import depo as oneri_depo
from ..oneri import plan_secici
from ..oneri.cari_kodu import kod_belirsizligi, yeni_cari_kodu
from ..oneri.metin import benzerlik, buyut
from ..oneri.plan_secici import BENZER_ESIGI, Plan
from ..yalitim import YALITIMLI_BAGLANTI

yonlendirici = APIRouter()
KOKLER = ("120", "320")
KOD_DESENI = re.compile(r"(120|320)(\.\d{1,6}){1,3}")
BENZER_SAYISI = 3


@dataclass(frozen=True)
class BilinenCari:
    kod: str
    ad: str
    kaynak: str  # plan · defter · onayli · bekleyen · banka

    def sozluk(self) -> dict[str, str]:
        return {"kod": self.kod, "ad": self.ad, "kaynak": self.kaynak}


class YeniKodIstegi(BaseModel):
    ad: str = Field(min_length=1, max_length=120)
    kok: str


def _bayrak(istek: Request) -> None:
    ayar = istek.app.state.ayarlar
    if not (ayar.banka_eslestirme and ayar.banka_elle_cari):
        raise UygulamaHatasi(404, "bulunamadi", "")


def bilinen_cariler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, plan: Plan | None, defter_acik: bool) -> list[BilinenCari]:
    """Kod sırasıyla; aynı kod ilk kaynağıyla (plan → defter → onayli → bekleyen → banka)."""
    sonuc: dict[str, BilinenCari] = {}

    def ekle(kod: str, ad: str, kaynak: str) -> None:
        if kod.startswith(tuple(k + "." for k in KOKLER)) and kod not in sonuc:
            sonuc[kod] = BilinenCari(kod, ad, kaynak)

    for kok in KOKLER:
        for h in plan.yapraklar_altinda(kok) if plan is not None else []:
            ekle(h.kod, h.ad, "plan")
    for s in defter_depo.cari_gecmisi(bag, buro_id, mukellef_id) if defter_acik else []:
        if s["hesap_adi"]:
            ekle(str(s["hesap_kodu"]), str(s["hesap_adi"]), "defter")
    for kaynak, eslemeler in (("onayli", oneri_depo.cari_eslesmeleri(bag, buro_id, mukellef_id)),
                              ("bekleyen", oneri_depo.bekleyen_yeni_cariler(bag, buro_id, mukellef_id))):
        for kod, ad in eslemeler.values():
            ekle(kod, ad, kaynak)
    for kod, (ad, _) in oneri_depo.banka_carileri(bag, buro_id, mukellef_id).items():
        ekle(kod, ad, "banka")
    return [sonuc[k] for k in sorted(sonuc)]


def dogrula(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kod: str, ad: str, yeni: bool, defter_acik: bool) -> tuple[str, str]:
    """Elle bağlamanın carisi → (kod, ad). Listeden seçilen: bilinen bir cari olmalı (ad sunucudan). Yeni: planda ve bilinenlerde
    olmayan, 120 / 320 altında bir kod ve boş olmayan ad (Türkçe büyük harfe çevrilir). Mizan yoksa yeni kod doğrulanamaz: 409 duzen_yok."""
    kod = kod.strip()
    if not KOD_DESENI.fullmatch(kod):
        raise UygulamaHatasi(400, "gecersiz_istek", "Cari kodu 120 ya da 320 altında olmalı", alan="cari_kodu")
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    bilinen = {c.kod: c for c in bilinen_cariler(bag, buro_id, mukellef_id, plan, defter_acik)}
    if not yeni:
        cari = bilinen.get(kod)
        if cari is None:
            raise UygulamaHatasi(400, "gecersiz_istek", "Cari listede yok", alan="cari_kodu")
        return cari.kod, cari.ad
    temiz = " ".join(ad.split())
    if not temiz:
        raise UygulamaHatasi(400, "gecersiz_istek", "Yeni carinin adı boş", alan="cari_adi")
    if plan is None:
        raise UygulamaHatasi(409, "duzen_yok", "Bu mükellef için henüz mizan yüklenmedi")
    if kod in bilinen or plan.var(kod):
        sahibi = bilinen[kod].ad if kod in bilinen else plan.hesaplar[kod].ad
        raise UygulamaHatasi(409, "cari_kodu_baskasinda", "Bu cari kodu başka bir cariye verilmiş", hesap_kodu=kod, hesap_adi=sahibi)
    return kod, buyut(temiz)


@yonlendirici.get("/api/mukellefler/{mukellef_id}/banka-carileri")
def banka_carileri(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    liste = bilinen_cariler(bag, buro_id, mukellef_id, plan, istek.app.state.ayarlar.defter_ice_aktarma)
    return {"cariler": [c.sozluk() for c in liste], "plan_var": plan is not None}


@yonlendirici.post("/api/mukellefler/{mukellef_id}/banka-carileri/yeni-kod")
def yeni_kod(mukellef_id: UUID, govde: YeniKodIstegi, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    """Yeni cari için mükellefin düzeniyle kod; bilinen bütün kodların üstünden (K-35). Kayıt yazmaz: kod bağlanınca kullanılmış olur."""
    _bayrak(istek)
    if govde.kok not in KOKLER:
        raise UygulamaHatasi(400, "gecersiz_istek", "kök 120 ya da 320 olmalı", alan="kok")
    ad = " ".join(govde.ad.split())
    if not ad:
        raise UygulamaHatasi(400, "gecersiz_istek", "Yeni carinin adı boş", alan="ad")
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    if plan is None or not plan.var(govde.kok):
        raise UygulamaHatasi(409, "duzen_yok", "Bu mükellef için henüz mizan yüklenmedi")
    bilinen = bilinen_cariler(bag, buro_id, mukellef_id, plan, istek.app.state.ayarlar.defter_ice_aktarma)
    kod, grup_yeni = yeni_cari_kodu(plan, govde.kok, ad, {c.kod: c.ad for c in bilinen if c.kaynak != "plan"})
    benzerler = sorted(((benzerlik(ad, c.ad), c) for c in bilinen), key=lambda p: (-p[0], p[1].kod))
    return {"kod": kod, "ad": buyut(ad), "grup_yeni": grup_yeni, "belirsiz": kod_belirsizligi(plan, date.today()),
            "benzerler": [{**c.sozluk(), "benzerlik": str(p)} for p, c in benzerler[:BENZER_SAYISI] if p >= BENZER_ESIGI]}
