"""
Ölçüm panosu ucu (T-11; bayrak OLCUM_PANOSU, kapalıyken 404) — K-8 ölçütleri büro geneli ya da tek mükellef için:
  GET /api/olcum?mukellef_id=&bas=YYYY-AA-GG&bit=YYYY-AA-GG
    → hedefler (K-8), öneri (değişmeden onay = otomatik oranı, düzeltme, yüksek güvende düzeltme, kalibrasyon hatası, seviye ve kaynak
      başına isabet, bekleyen, uygulanamaz, belge başına süre medyanı), ters (sonradan ters çevrilen kayıt), eşleşme (banka önerilerinin
      seviyeye göre isabeti), mükellefler (yalnız büro görünümünde), pdf_taninmayan (T-5 c: okunamayan PDF ekstreler bankaya göre;
      yalnız EKSTRE_OKUMA ve EKSTRE_PDF açıkken — kapalıyken alan yok).
Yalnız okur (denetim kaydı yazmalar içindir). Oranlar metin ("0.750"), karar yoksa null; ekran yüzdeye çevirir. Metne çeviri çift
emniyetli (kural 5): json_uyumlu açıkça çevirir, dönüş türü açıklaması da pydantic'le metin yazar; ikisi birden kalkarsa FastAPI Decimal'i
kayan noktaya çevirir (test yakalar).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..hatalar import UygulamaHatasi
from ..mizan.cozumle import json_uyumlu
from ..mukellef.api import _mukellef
from ..rapor.api import _donem
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, hesap

yonlendirici = APIRouter()


@yonlendirici.get("/api/olcum")
def olcum(istek: Request, mukellef_id: UUID | None = None, bas: str | None = None, bit: str | None = None,
          bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    if not istek.app.state.ayarlar.olcum_panosu:
        raise UygulamaHatasi(404, "bulunamadi", "")
    b, s = _donem(bas, bit)
    buro_id: UUID = istek.state.buro_id
    if mukellef_id is not None:
        _mukellef(bag, buro_id, mukellef_id)
    ham = depo.oneri(bag, buro_id, mukellef_id, b, s)
    oneri = hesap.oneri_ozeti(hesap.seviye_satirlari(ham["seviyeler"]), ham["kaynaklar"], ham["durum"], ham["sure"])  # type: ignore[arg-type]
    ters = depo.ters(bag, buro_id, mukellef_id, b, s)
    eslesme = hesap.seviye_satirlari(depo.eslesme(bag, buro_id, mukellef_id, b, s))
    ek, eo = sum(int(str(x["karar"])) for x in eslesme), sum(int(str(x["onay"])) for x in eslesme)
    mukellefler = [] if mukellef_id is not None else [
        {"id": str(m["id"]), "unvan": m["unvan"], "karar": int(m["karar"]), "onay": int(m["onay"]), "otomatik_oran": hesap.oran(int(m["onay"]), int(m["karar"])),
         "bekleyen": int(m["bekleyen"]), "sure_medyan_saniye": int(m["sure"]) if m["sure"] is not None else None}
        for m in depo.mukellefler(bag, buro_id, b, s)]
    ayar = istek.app.state.ayarlar
    pdf: dict[str, object] = {}
    if ayar.ekstre_okuma and ayar.ekstre_pdf:
        pdf["pdf_taninmayan"] = [{"banka": str(x["banka"]) or None, "neden": x["neden"], "belge": int(x["belge"]), "deneme": int(x["deneme"])}
                                for x in depo.taninmayan_pdf(bag, buro_id, mukellef_id, b, s)]
    return json_uyumlu({
        "donem": {"bas": b.isoformat() if b else None, "bit": s.isoformat() if s else None},
        "hedefler": {"otomatik": hesap.HEDEF_OTOMATIK, "yuksek_duzeltme": hesap.HEDEF_YUKSEK_DUZELTME},
        "oneri": oneri, "ters": {**ters, "oran": hesap.oran(ters["ters"], ters["kayit"])},
        "eslesme": {"karar": ek, "onay": eo, "oran": hesap.oran(eo, ek), "seviyeler": eslesme}, "mukellefler": mukellefler, **pdf,
    })
