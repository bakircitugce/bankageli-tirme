"""
Yedekler uçları (T-12 c; K-24, K-25, K-31; bayrak YEDEKLER — kapalıyken 404; yalnız yönetici, 403 yetki_yok):
  GET  /api/yedekler                       → durum: parola belirlendi mi, son yedek, yedek listesi (silinmemiş, en yeni 30), bekleyen istek,
                                             yedekcinin son bakışı ve son hatası, ikinci yer, uyarı kodları
  POST /api/yedekler/simdi                 → "Şimdi yedek al": yedeği KENDİSİ almaz, yedekciye istek bırakır (bekleyen varsa onu döner)
  POST /api/yedekler/parola {parola, parola_tekrar}  → ilk kez: anahtar çifti + kurtarma kodu (cevapta BİR KEZ; hiçbir yerde saklanmaz)
  POST /api/yedekler/parola/yenile {kurtarma_kodu, yeni_parola, yeni_parola_tekrar} → parola unutulduysa: aynı anahtar yeni parolayla
Uygulama yedeği almaz ve ana (süper) şifreyi görmez (K-31): yedek durumunu yalnız okur, istek bırakır. Parola ve kurtarma kodu ne
günlüğe ne denetim kaydına yazılır. Geri yükleme ekrandan yapılmaz (komutla; sayfa adımları yazar). Her yazma denetim kaydında.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

import psycopg
from fastapi import APIRouter, Depends, Request
from psycopg.rows import dict_row
from pydantic import BaseModel, Field

from .. import denetim, sifre
from ..hatalar import UygulamaHatasi
from ..kullanicilar import Kullanici
from ..mukellef.api import json_uyumlu
from ..oturum import rol_gerekli
from ..veritabani import BAGLANTI
from . import anahtar, sifreleme

gunluk = logging.getLogger("constat.yedek")
yonlendirici = APIRouter()
EN_AZ = 12
ESKI_GUN = 2  # K-25: son yedek iki günden eskiyse kalıcı uyarı
UYKU_DAKIKA = 30  # yedekci bu kadar süredir bakmadıysa "çalışmıyor"


class Parola(BaseModel):
    parola: str = Field(min_length=1, max_length=200)
    parola_tekrar: str = Field(min_length=1, max_length=200)


class Yenile(BaseModel):
    kurtarma_kodu: str = Field(min_length=1, max_length=60)
    yeni_parola: str = Field(min_length=1, max_length=200)
    yeni_parola_tekrar: str = Field(min_length=1, max_length=200)


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.yedekler:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _parola_denetle(parola: str, tekrar: str, alan: str) -> None:
    if parola != tekrar:
        raise UygulamaHatasi(400, "parola_tekrar_tutmuyor", "İki parola aynı değil", alan=alan)
    neden = "kisa" if len(parola) < EN_AZ else sifre.zayiflik(parola, "")
    if neden:
        raise UygulamaHatasi(400, "yedek_parolasi_zayif", f"Yedek parolası en az {EN_AZ} karakter, harf ve rakam karışık olmalı", alan=alan, neden=neden)


def durum_govdesi(bag: psycopg.Connection, simdi: datetime) -> dict[str, object]:
    with bag.cursor(row_factory=dict_row) as imlec:
        yedekler = imlec.execute("SELECT dosya, alindi, bayt, dogrulandi, sifreli, ikinci_yer, neden FROM yedek_kayitlari WHERE silindi IS NULL "
                                 "ORDER BY alindi DESC, id DESC LIMIT 30").fetchall()
        calisma = imlec.execute("SELECT son_bakis, son_hata, hata_zamani, ikinci_yer FROM yedek_calisma WHERE id = 1").fetchone()
        bekleyen = imlec.execute("SELECT istendi FROM yedek_istekleri WHERE durum = 'bekliyor' ORDER BY id LIMIT 1").fetchone()
    son = next((y for y in yedekler if y["dogrulandi"]), None)
    parola_var = anahtar.oku(bag) is not None
    ikinci = bool(calisma and calisma["ikinci_yer"])
    uyarilar = [kod for kod, var in (
        ("parola_yok", not parola_var), ("ikinci_yer_yok", not ikinci), ("yedek_yok", son is None),
        ("eski_yedek", son is not None and simdi - son["alindi"] > timedelta(days=ESKI_GUN)),
        ("yedekci_calismiyor", calisma is None or simdi - calisma["son_bakis"] > timedelta(minutes=UYKU_DAKIKA)),
        ("son_hata", bool(calisma and calisma["son_hata"]))) if var]
    return json_uyumlu({"parola_var": parola_var, "ikinci_yer": ikinci, "son_yedek": son, "yedekler": yedekler,
                        "bekleyen_istek": bekleyen, "yedekci_son_bakis": calisma["son_bakis"] if calisma else None,
                        "son_hata": calisma["son_hata"] if calisma else "", "hata_zamani": calisma["hata_zamani"] if calisma else None,
                        "uyarilar": uyarilar})


@yonlendirici.get("/api/yedekler")
def yedekler(istek: Request, _: Kullanici = Depends(rol_gerekli("yonetici")), bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    return durum_govdesi(bag, datetime.now(timezone.utc))


@yonlendirici.post("/api/yedekler/simdi")
def simdi_al(istek: Request, yoneten: Kullanici = Depends(rol_gerekli("yonetici")), bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    bekleyen = bag.execute("SELECT id FROM yedek_istekleri WHERE durum = 'bekliyor' ORDER BY id LIMIT 1").fetchone()
    if bekleyen is not None:
        return {"istek_id": int(bekleyen[0]), "yeni": False}
    satir = bag.execute("INSERT INTO yedek_istekleri (isteyen) VALUES (%s) RETURNING id", (yoneten.kullanici_adi,)).fetchone()
    assert satir is not None
    denetim.yaz(bag, "yedek_istegi", str(satir[0]), {}, kim=yoneten.kullanici_adi, buro_id=yoneten.buro_id)
    return {"istek_id": int(satir[0]), "yeni": True}


@yonlendirici.post("/api/yedekler/parola")
def parola_belirle(govde: Parola, istek: Request, yoneten: Kullanici = Depends(rol_gerekli("yonetici")),
                   bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    if anahtar.oku(bag) is not None:
        raise UygulamaHatasi(409, "yedek_parolasi_var", "Yedek parolası zaten belirlenmiş; unutulduysa kurtarma koduyla yenilenir")
    _parola_denetle(govde.parola, govde.parola_tekrar, "parola")
    kayit, kod = sifreleme.anahtar_olustur(govde.parola)
    anahtar.yaz(bag, kayit)
    denetim.yaz(bag, "yedek_parolasi", "belirlendi", {}, kim=yoneten.kullanici_adi, buro_id=yoneten.buro_id)
    return {"kurtarma_kodu": kod}


def _yanlis_kodu_say(istek: Request, yoneten: Kullanici) -> None:
    """Yanlış kurtarma kodu denemesi sayılsın: isteğin işlemi geri alınır, satır AYRI bağlantıyla yazılır (onay/api.py _reddi_say deseni)."""
    try:
        with istek.app.state.havuz.connection(timeout=3) as ayri:
            denetim.yaz(ayri, "yedek_parolasi", "kurtarma_kodu_yanlis", {}, kim=yoneten.kullanici_adi, buro_id=yoneten.buro_id)
    except psycopg.Error:
        gunluk.warning("yanlış kurtarma kodu denemesi denetim kaydına yazılamadı", exc_info=True)


@yonlendirici.post("/api/yedekler/parola/yenile")
def parola_yenile(govde: Yenile, istek: Request, yoneten: Kullanici = Depends(rol_gerekli("yonetici")),
                  bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    kayit = anahtar.oku(bag)
    if kayit is None:
        raise UygulamaHatasi(409, "yedek_parolasi_yok", "Yedek parolası henüz belirlenmemiş")
    _parola_denetle(govde.yeni_parola, govde.yeni_parola_tekrar, "yeni_parola")
    try:
        yeni = sifreleme.parolayi_degistir(kayit, govde.yeni_parola, kurtarma=govde.kurtarma_kodu)
    except sifreleme.SifreHatasi:
        _yanlis_kodu_say(istek, yoneten)
        raise UygulamaHatasi(400, "kurtarma_kodu_yanlis", "Kurtarma kodu yanlış", alan="kurtarma_kodu") from None
    anahtar.yaz(bag, yeni)
    denetim.yaz(bag, "yedek_parolasi", "yenilendi", {}, kim=yoneten.kullanici_adi, buro_id=yoneten.buro_id)
    return {"tamam": True}
