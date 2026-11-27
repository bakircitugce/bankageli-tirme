"""
Luca aktarım uçları (T-8; bayrak LUCA_AKTARIM, kapalıyken 404):
  GET  /api/mukellefler/{id}/aktarim                         → bekleyen kayıt, tarihsiz kayıt (fiş tarihi yok, aktarılmaz), aktarımlar
  POST /api/mukellefler/{id}/aktarim {son_fis_tarihi?}       → bekleyen kayıtlardan Luca fiş aktarım dosyası; iki yoldan doğrulanır
       (tutmazsa 500 aktarim_dogrulanamadi, hiçbir şey yazılmaz); bekleyen yoksa 409 aktarilacak_kayit_yok
  GET  /api/mukellefler/{id}/aktarim/{aktarim_id}/dosya      → xlsx (ek olarak indirilir)
  POST /api/mukellefler/{id}/aktarim/{aktarim_id}/onayla     → müşavir Luca'ya aldığını söyler: kayıtlar "aktarildi"
  POST /api/mukellefler/{id}/aktarim/{aktarim_id}/iptal {gerekce} → hazırken iptal: kayıtlar sonraki dosyaya girer
Onayla / iptal yalnız "hazir"dan (değilse 409 aktarim_kapandi). Her yazma denetim kaydına. Dosya adında kişi / firma adı yok.
Hazır aktarımın gövdesinde `yeni_hesaplar` (T-25): dosyadaki, planda olmayan hesaplar [{kod, ad, cari}] — plan yoksa null.
"""

from __future__ import annotations

import hashlib
import logging
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, Field

from .. import denetim
from ..donem import kurallar as donem_kurallari
from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef, json_uyumlu
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, luca

gunluk = logging.getLogger("constat.aktarim")
yonlendirici = APIRouter()
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class Hazirlama(BaseModel):
    son_fis_tarihi: str | None = Field(default=None, max_length=10)


class Iptal(BaseModel):
    gerekce: str = Field(min_length=3, max_length=300)


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.luca_aktarim:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _durum(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object]:
    aktarimlar = [json_uyumlu(a) for a in depo.aktarimlar(bag, buro_id, mukellef_id)]
    for a in aktarimlar:  # T-25: hazır dosyada planda olmayan hesaplar (yeni cariler) — programa almadan önce açılır
        if a["durum"] == "hazir":
            a["yeni_hesaplar"] = depo.plan_disi_hesaplar(bag, buro_id, mukellef_id, UUID(str(a["id"])))
    return {**depo.sayilar(bag, buro_id, mukellef_id), "aktarimlar": aktarimlar}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/aktarim")
def durum(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return _durum(bag, istek.state.buro_id, mukellef_id)


@yonlendirici.post("/api/mukellefler/{mukellef_id}/aktarim")
def hazirla(mukellef_id: UUID, istek: Request, govde: Hazirlama | None = None, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    son = donem_kurallari.gun_coz(govde.son_fis_tarihi, "son_fis_tarihi") if govde and govde.son_fis_tarihi else None
    kayitlar = depo.bekleyenler(bag, buro_id, mukellef_id, son)
    if not kayitlar:
        raise UygulamaHatasi(409, "aktarilacak_kayit_yok", "Aktarılmayı bekleyen kayıt yok")
    satirlar = luca.satirlar(kayitlar)
    icerik = luca.dosya_yaz(satirlar)
    try:
        luca.dogrula(icerik, satirlar)
    except luca.AktarimHatasi as hata:  # 🔴 fail-closed: yazılan dosya kaynağı tutmuyorsa Luca'ya hiçbir şey gitmez
        gunluk.error("aktarım dosyası doğrulanamadı: %s", hata)
        raise UygulamaHatasi(500, "aktarim_dogrulanamadi", "Aktarım dosyası doğrulanamadı; dosya üretilmedi") from None
    ilk, son_tarih = kayitlar[0]["fis_tarihi"], kayitlar[-1]["fis_tarihi"]
    dosya_adi = f"luca_fis_{ilk}_{son_tarih}_{len(kayitlar)}_kayit.xlsx"
    borc, alacak = sum((s.borc for s in satirlar), luca.SIFIR), sum((s.alacak for s in satirlar), luca.SIFIR)
    kim = istek.state.kullanici.kullanici_adi
    aktarim_id = depo.aktarim_ekle(bag, buro_id, mukellef_id, [str(k["id"]) for k in kayitlar], len(satirlar), borc, alacak, ilk, son_tarih,  # type: ignore[arg-type]
                                   icerik, dosya_adi, hashlib.sha256(icerik).hexdigest(), kim)
    denetim.yaz(bag, "aktarim_hazirla", str(aktarim_id), {"kayit": len(kayitlar), "satir": len(satirlar), "borc": str(borc), "alacak": str(alacak)},
                kim=kim, buro_id=buro_id)
    return {"aktarim_id": str(aktarim_id), **_durum(bag, buro_id, mukellef_id)}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/aktarim/{aktarim_id}/dosya")
def indir(mukellef_id: UUID, aktarim_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> Response:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    bulunan = depo.dosya(bag, istek.state.buro_id, mukellef_id, aktarim_id)
    if bulunan is None:
        raise UygulamaHatasi(404, "bulunamadi", "Aktarım bulunamadı")
    icerik, ad = bulunan
    return Response(content=icerik, media_type=XLSX, headers={"Content-Disposition": f'attachment; filename="{ad}"'})


def _karar(istek: Request, bag: psycopg.Connection, mukellef_id: UUID, aktarim_id: UUID, durum_: str, gerekce: str = "") -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    kim = istek.state.kullanici.kullanici_adi
    if not depo.karar(bag, buro_id, mukellef_id, aktarim_id, durum_, kim, gerekce):
        raise UygulamaHatasi(409, "aktarim_kapandi", "Aktarım hazır durumda değil (aktarılmış, iptal edilmiş ya da yok)")
    denetim.yaz(bag, f"aktarim_{'onayla' if durum_ == 'aktarildi' else 'iptal'}", str(aktarim_id), {"gerekce": gerekce}, kim=kim, buro_id=buro_id)
    return _durum(bag, buro_id, mukellef_id)


@yonlendirici.post("/api/mukellefler/{mukellef_id}/aktarim/{aktarim_id}/onayla")
def onayla(mukellef_id: UUID, aktarim_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    return _karar(istek, bag, mukellef_id, aktarim_id, "aktarildi")


@yonlendirici.post("/api/mukellefler/{mukellef_id}/aktarim/{aktarim_id}/iptal")
def iptal(mukellef_id: UUID, aktarim_id: UUID, govde: Iptal, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    return _karar(istek, bag, mukellef_id, aktarim_id, "iptal", govde.gerekce.strip())
