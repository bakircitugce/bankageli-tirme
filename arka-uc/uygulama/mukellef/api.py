"""
Mükellef kartı uçları — POST/GET /api/mukellefler, GET /api/mukellefler/{id}, GET …/hesaplar, POST/GET …/araclar,
POST …/faaliyet (T-28: ana ve yan NACE kodları; yalnız SEKTOR_SINIFLANDIRMA açıkken, kapalıyken 404 ve kartta yan kod alanı yok).

Oturum şart (yalitimli_baglanti → gecerli_kullanici); büro oturumdan gelir ve her sorguya açıkça geçer (depo.py).
Kimlik numarası sağlaması (kimlik.py), NACE kodu listede olmalı (nace/etiket.py), aynı büroda aynı VKN bir kez (409).
Her yazma denetim kaydına, kim = oturumdaki kullanıcı. Hata gövdeleri tek biçim {kod, mesaj, alan?}.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from .. import denetim
from ..hatalar import UygulamaHatasi
from ..kimlik import kimlik_turu
from ..nace.etiket import etiket, kod_var_mi
from ..oneri.yenile import bekleyenleri_yenile
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo

yonlendirici = APIRouter()
DEFTER_TIPLERI = ("bilanco", "isletme", "serbest_meslek")
ARAC_TURLERI = ("binek", "ticari")
PLAKA = re.compile(r"^\d{2}[A-Z]{1,3}\d{2,5}$")
YAN_KOD_SINIRI = 10  # göç 0016'daki kısıtla aynı


class MukellefGovdesi(BaseModel):
    unvan: str = Field(min_length=2, max_length=200)
    vkn: str = Field(min_length=10, max_length=11)
    nace_kodu: str | None = Field(default=None, max_length=12)
    yan_nace_kodlari: list[str] = Field(default_factory=list, max_length=YAN_KOD_SINIRI)  # T-28: yalnız SEKTOR_SINIFLANDIRMA açıkken işlenir
    defter_tipi: str | None = None
    program: str = Field(default="", max_length=60)
    notlar: str = Field(default="", max_length=2000)


class FaaliyetGovdesi(BaseModel):
    nace_kodu: str | None = Field(default=None, max_length=12)
    yan_nace_kodlari: list[str] = Field(default_factory=list, max_length=YAN_KOD_SINIRI)


class AracGovdesi(BaseModel):
    plaka: str = Field(min_length=5, max_length=12)
    tur: str
    aciklama: str = Field(default="", max_length=200)


def json_uyumlu(satir: dict[str, object]) -> dict[str, object]:
    return {k: (str(v) if isinstance(v, (Decimal, UUID)) else v.isoformat() if isinstance(v, (date, datetime)) else v) for k, v in satir.items()}


def _mukellef(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object]:
    kart = depo.mukellef(bag, buro_id, mukellef_id)
    if kart is None:
        raise UygulamaHatasi(404, "bulunamadi", "Mükellef bulunamadı")
    return kart


def _kart(bag: psycopg.Connection, kart: dict[str, object], sektor_acik: bool) -> dict[str, object]:
    govde = json_uyumlu(kart)
    govde["etiket"] = etiket(bag, kart["nace_kodu"])  # type: ignore[arg-type]
    govde["kimlik_turu"] = kimlik_turu(str(kart["vkn"]))
    if sektor_acik:  # T-28: yan faaliyet kodları ve tanımları; kapalıyken gövdede alan yok (kural 8)
        govde["yan_etiketler"] = [etiket(bag, k) for k in kart.get("yan_nace_kodlari") or []]  # type: ignore[union-attr]
    else:
        govde.pop("yan_nace_kodlari", None)
    return govde


def _nace(bag: psycopg.Connection, kod: str | None, alan: str) -> str | None:
    """Boşsa None; değilse listede olmalı (400 nace_bulunamadi)."""
    kod = kod.strip() if kod else None
    if kod and not kod_var_mi(bag, kod):
        raise UygulamaHatasi(400, "nace_bulunamadi", "NACE kodu listede yok", alan=alan)
    return kod or None


def _yan_kodlar(bag: psycopg.Connection, ana: str | None, kodlar: list[str]) -> list[str]:
    """Yan faaliyet kodları: her biri listede; tekrar ve ana kodun kendisi atılır (sıra korunur)."""
    sonuc: list[str] = []
    for ham in kodlar:
        kod = _nace(bag, ham, "yan_nace_kodlari")
        if kod and kod != ana and kod not in sonuc:
            sonuc.append(kod)
    return sonuc


@yonlendirici.post("/api/mukellefler", status_code=201)
def mukellef_olustur(govde: MukellefGovdesi, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    buro_id: UUID = istek.state.buro_id
    vkn = govde.vkn.strip()
    if kimlik_turu(vkn) is None:
        raise UygulamaHatasi(400, "kimlik_gecersiz", "Vergi ya da T.C. kimlik numarası sağlaması tutmuyor", alan="vkn")
    if govde.defter_tipi is not None and govde.defter_tipi not in DEFTER_TIPLERI:
        raise UygulamaHatasi(400, "gecersiz_istek", "Defter tipi bilanco, isletme ya da serbest_meslek olmalı", alan="defter_tipi")
    nace = _nace(bag, govde.nace_kodu, "nace_kodu")
    sektor_acik = istek.app.state.ayarlar.sektor_siniflandirma
    yanlar = _yan_kodlar(bag, nace, govde.yan_nace_kodlari) if sektor_acik else []  # kapalıyken alan işlenmez (T-17 deseni)
    if depo.vkn_var_mi(bag, buro_id, vkn):
        raise UygulamaHatasi(409, "cakisma", "Bu kimlik numarasıyla mükellef zaten var", alan="vkn")
    mukellef_id = depo.mukellef_ekle(bag, buro_id, govde.unvan.strip(), vkn, nace, govde.defter_tipi, govde.program.strip(), govde.notlar.strip())
    if yanlar:
        depo.faaliyet_guncelle(bag, buro_id, mukellef_id, nace, yanlar)
    denetim.yaz(bag, "mukellef_olustur", str(mukellef_id), {"unvan": govde.unvan.strip(), "nace_kodu": nace, **({"yan_nace_kodlari": yanlar} if yanlar else {})},
                kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return _kart(bag, _mukellef(bag, buro_id, mukellef_id), sektor_acik)


@yonlendirici.get("/api/mukellefler")
def mukellef_listesi(istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    sektor_acik = istek.app.state.ayarlar.sektor_siniflandirma
    return {"mukellefler": [_kart(bag, k, sektor_acik) for k in depo.mukellefler(bag, istek.state.buro_id)]}


@yonlendirici.get("/api/mukellefler/{mukellef_id}")
def mukellef_karti(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    kart = _kart(bag, _mukellef(bag, istek.state.buro_id, mukellef_id), istek.app.state.ayarlar.sektor_siniflandirma)
    kart["araclar"] = [json_uyumlu(a) for a in depo.araclar(bag, istek.state.buro_id, mukellef_id)]
    return kart


@yonlendirici.post("/api/mukellefler/{mukellef_id}/faaliyet")
def faaliyet_guncelle(mukellef_id: UUID, govde: FaaliyetGovdesi, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    """T-28: ana NACE kodu ve yan faaliyet kodları; değiştiyse onay bekleyen öneriler yeni faaliyet bilgisiyle yeniden üretilir."""
    ayar = istek.app.state.ayarlar
    if not ayar.sektor_siniflandirma:
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    eski = _mukellef(bag, buro_id, mukellef_id)
    nace = _nace(bag, govde.nace_kodu, "nace_kodu")
    yanlar = _yan_kodlar(bag, nace, govde.yan_nace_kodlari)
    onceki = {"nace_kodu": eski["nace_kodu"], "yan_nace_kodlari": list(eski.get("yan_nace_kodlari") or [])}  # type: ignore[call-overload]
    yenilenen = 0
    if onceki != {"nace_kodu": nace, "yan_nace_kodlari": yanlar}:
        depo.faaliyet_guncelle(bag, buro_id, mukellef_id, nace, yanlar)
        yenilenen = bekleyenleri_yenile(bag, ayar, buro_id, mukellef_id)
        denetim.yaz(bag, "mukellef_faaliyet", str(mukellef_id), {"onceki": onceki, "nace_kodu": nace, "yan_nace_kodlari": yanlar,
                                                                  "yenilenen_oneri": yenilenen}, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return {**_kart(bag, _mukellef(bag, buro_id, mukellef_id), True), "yenilenen_oneri": yenilenen}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/hesaplar")
def hesap_listesi(mukellef_id: UUID, istek: Request, yaprak: bool | None = None, kok: str | None = None,
                  bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    hesaplar = depo.hesaplar(bag, istek.state.buro_id, mukellef_id, yaprak, kok)
    if not istek.app.state.ayarlar.hesap_plani_defterden:  # T-24: kaynak (mizan / defter) yalnız bayrak açıkken gövdede (kural 8)
        hesaplar = [{k: v for k, v in h.items() if k != "kaynak"} for h in hesaplar]
    return {"hesaplar": [json_uyumlu(h) for h in hesaplar]}


@yonlendirici.post("/api/mukellefler/{mukellef_id}/araclar", status_code=201)
def arac_ekle(mukellef_id: UUID, govde: AracGovdesi, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    plaka = re.sub(r"\s+", "", govde.plaka).upper().replace("İ", "I")
    if not PLAKA.match(plaka):
        raise UygulamaHatasi(400, "plaka_gecersiz", "Plaka 34ABC123 biçiminde olmalı", alan="plaka")
    if govde.tur not in ARAC_TURLERI:
        raise UygulamaHatasi(400, "gecersiz_istek", "Araç türü binek ya da ticari olmalı", alan="tur")
    if depo.arac_var_mi(bag, buro_id, mukellef_id, plaka):
        raise UygulamaHatasi(409, "cakisma", "Bu plaka zaten kayıtlı", alan="plaka")
    arac_id = depo.arac_ekle(bag, buro_id, mukellef_id, plaka, govde.tur, govde.aciklama.strip())
    denetim.yaz(bag, "arac_ekle", str(mukellef_id), {"plaka": plaka, "tur": govde.tur}, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return {"id": str(arac_id), "plaka": plaka, "tur": govde.tur, "aciklama": govde.aciklama.strip()}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/araclar")
def arac_listesi(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return {"araclar": [json_uyumlu(a) for a in depo.araclar(bag, istek.state.buro_id, mukellef_id)]}
