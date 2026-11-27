"""
Dönem uçları (T-17; bayrak KAYIT_DONEMI, kapalıyken 404):
  GET  /api/mukellefler/{id}/donem                    → kapanmış ay ("YYYY-AA" ya da boş), son olaylar, sayılar: kapanmış aya
       düşen bekleyen belge, ters kayıt, KDV düzeltmesi işaretli ters kayıt
  POST /api/mukellefler/{id}/donem/kapat {ay, bekleyenle} → o ay ve öncesi kapanır (KDV'si beyan edildi). Ay bitmiş olmalı
       (400 donem_bitmedi), kapanmış aydan sonra olmalı (409 donem_zaten_kapali). O aylara düşen bekleyen belge varsa ve
       bekleyenle=false ise 409 donemde_bekleyen_var (sayısıyla): ekran sorar, onaylanırsa bekleyenle=true ile yeniden gelir.
  POST /api/mukellefler/{id}/donem/ac {gerekce}       → YALNIZ YÖNETİCİ; yalnız son kapanan ay açılır (kapanmış ay bir ay geri);
       kapalı ay yoksa 409 donem_acik.
Her yazma denetim kaydına ve dönem olaylarına (kim, ne zaman, gerekçe).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from .. import denetim
from ..hatalar import UygulamaHatasi
from ..kullanicilar import Kullanici
from ..mukellef.api import _mukellef, json_uyumlu
from ..oturum import rol_gerekli
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, kurallar, servis

yonlendirici = APIRouter()


class Kapatma(BaseModel):
    ay: str = Field(min_length=7, max_length=7)
    bekleyenle: bool = False


class Acma(BaseModel):
    gerekce: str = Field(min_length=5, max_length=300)


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.kayit_donemi:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _durum(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object]:
    kapanmis = depo.kapanmis_ay(bag, buro_id, mukellef_id)
    olaylar = [{**json_uyumlu(o), "onceki_ay": kurallar.ay_metni(o["onceki_ay"]), "yeni_ay": kurallar.ay_metni(o["yeni_ay"])}  # type: ignore[arg-type]
               for o in depo.olaylar(bag, buro_id, mukellef_id)]
    return {"kapanmis_ay": kurallar.ay_metni(kapanmis), "olaylar": olaylar, "kapali_ayda_bekleyen": depo.bekleyen_sayisi(bag, buro_id, mukellef_id, kapanmis),
            **depo.sayilar(bag, buro_id, mukellef_id)}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/donem")
def donem(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return _durum(bag, istek.state.buro_id, mukellef_id)


@yonlendirici.post("/api/mukellefler/{mukellef_id}/donem/kapat")
def kapat(mukellef_id: UUID, govde: Kapatma, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    ay = kurallar.ay_coz(govde.ay, "ay")
    onceki = depo.kapanmis_ay(bag, buro_id, mukellef_id)
    kurallar.kapatilabilir(ay, onceki, servis.bugun())
    bekleyen = depo.bekleyen_sayisi(bag, buro_id, mukellef_id, ay)
    if bekleyen and not govde.bekleyenle:
        raise UygulamaHatasi(409, "donemde_bekleyen_var", "Kapanacak aylara düşen onay bekleyen belge var", sayi=bekleyen)
    kim = istek.state.kullanici.kullanici_adi
    if not depo.ay_degistir(bag, buro_id, mukellef_id, "kapat", onceki, ay, kim):
        raise UygulamaHatasi(409, "cakisma", "Dönem bu arada değişti; sayfayı yenile")
    denetim.yaz(bag, "donem_kapat", str(mukellef_id), {"onceki_ay": kurallar.ay_metni(onceki), "ay": govde.ay, "bekleyen": bekleyen}, kim=kim, buro_id=buro_id)
    return _durum(bag, buro_id, mukellef_id)


@yonlendirici.post("/api/mukellefler/{mukellef_id}/donem/ac")
def ac(mukellef_id: UUID, govde: Acma, istek: Request, yonetici: Kullanici = Depends(rol_gerekli("yonetici")),
       bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    onceki = depo.kapanmis_ay(bag, buro_id, mukellef_id)
    if onceki is None:
        raise UygulamaHatasi(409, "donem_acik", "Kapalı ay yok")
    yeni = kurallar.onceki_ay(onceki)
    if not depo.ay_degistir(bag, buro_id, mukellef_id, "ac", onceki, yeni, yonetici.kullanici_adi, govde.gerekce.strip()):
        raise UygulamaHatasi(409, "cakisma", "Dönem bu arada değişti; sayfayı yenile")
    denetim.yaz(bag, "donem_ac", str(mukellef_id), {"acilan_ay": kurallar.ay_metni(onceki), "gerekce": govde.gerekce.strip()},
                kim=yonetici.kullanici_adi, buro_id=buro_id)
    return _durum(bag, buro_id, mukellef_id)
