"""
Yönetim — yalnız büro yöneticisi: kullanıcı listesi, yeni kullanıcı, kullanıcıyı kapatma, şifre sıfırlama.
GET/POST /api/kullanicilar, POST …/{id}/pasif, POST …/{id}/sifre.

Kullanıcı adı küçük harfe çevrilir; zayıf şifre reddedilir (sifre.zayiflik); yönetici kendini kapatamaz ve kendi şifresini buradan
değil hesap.py'den değiştirir (mevcut şifre sorulur). Sıfırlanan kullanıcının bütün oturumları kapanır. Her yazma denetim kaydına.
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from . import denetim, kullanicilar, sifre
from .hatalar import UygulamaHatasi
from .kullanicilar import Kullanici
from .oturum import rol_gerekli
from .veritabani import BAGLANTI

yonlendirici = APIRouter()


class YeniKullanici(BaseModel):
    kullanici_adi: str = Field(min_length=3, max_length=40)
    ad_soyad: str = Field(min_length=2, max_length=120)
    sifre: str = Field(min_length=1, max_length=200)
    rol: str


class YeniSifre(BaseModel):
    yeni_sifre: str = Field(min_length=1, max_length=200)


@yonlendirici.get("/api/kullanicilar")
def liste(yoneten: Kullanici = Depends(rol_gerekli("yonetici")), bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    return {"kullanicilar": [k.sozluk() for k in kullanicilar.kullanicilar(bag, yoneten.buro_id)]}


@yonlendirici.post("/api/kullanicilar", status_code=201)
def ekle(govde: YeniKullanici, istek: Request, yoneten: Kullanici = Depends(rol_gerekli("yonetici")), bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    ad = govde.kullanici_adi.strip().lower()
    if not kullanicilar.kullanici_adi_gecerli(ad):
        raise UygulamaHatasi(400, "gecersiz_istek", "Kullanıcı adı: küçük harf, rakam, nokta, alt çizgi, tire; 3–40 karakter", alan="kullanici_adi")
    if govde.rol not in kullanicilar.ROLLER:
        raise UygulamaHatasi(400, "gecersiz_istek", "Rol yonetici ya da personel olmalı", alan="rol")
    neden = sifre.zayiflik(govde.sifre, ad)
    if neden:
        raise UygulamaHatasi(400, "sifre_zayif", "Şifre en az 8 karakter, harf ve rakam karışık, kullanıcı adından farklı olmalı", alan="sifre", neden=neden)
    if kullanicilar.kullanici_var_mi(bag, ad):
        raise UygulamaHatasi(409, "cakisma", "Bu kullanıcı adı zaten var", alan="kullanici_adi")
    yeni = kullanicilar.kullanici_ekle(bag, yoneten.buro_id, ad, govde.ad_soyad.strip(), govde.sifre, govde.rol, istek.app.state.ayarlar.sifre_maliyeti)
    denetim.yaz(bag, "kullanici_ekle", ad, {"rol": govde.rol}, kim=yoneten.kullanici_adi, buro_id=yoneten.buro_id)
    return yeni.sozluk()


@yonlendirici.post("/api/kullanicilar/{kullanici_id}/pasif")
def pasif(kullanici_id: UUID, yoneten: Kullanici = Depends(rol_gerekli("yonetici")), bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    if kullanici_id == yoneten.id:
        raise UygulamaHatasi(400, "kendi_hesabi", "Kendi hesabınızı kapatamazsınız")
    if not kullanicilar.pasiflestir(bag, yoneten.buro_id, kullanici_id):
        raise UygulamaHatasi(404, "bulunamadi", "Kullanıcı bulunamadı")
    denetim.yaz(bag, "kullanici_pasif", str(kullanici_id), {}, kim=yoneten.kullanici_adi, buro_id=yoneten.buro_id)
    return {"id": str(kullanici_id), "etkin": False}


@yonlendirici.post("/api/kullanicilar/{kullanici_id}/sifre")
def sifre_sifirla(kullanici_id: UUID, govde: YeniSifre, istek: Request, yoneten: Kullanici = Depends(rol_gerekli("yonetici")),
                  bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    """Yönetici bir çalışanın şifresini yeniler (şifresini unutan için); kullanıcının açık oturumları kapanır."""
    if kullanici_id == yoneten.id:
        raise UygulamaHatasi(400, "kendi_hesabi", "Kendi şifrenizi Hesabım sayfasından değiştirin")
    hedef = kullanicilar.kullanici_getir(bag, kullanici_id)
    if hedef is None or hedef.buro_id != yoneten.buro_id:
        raise UygulamaHatasi(404, "bulunamadi", "Kullanıcı bulunamadı")
    neden = sifre.zayiflik(govde.yeni_sifre, hedef.kullanici_adi)
    if neden:
        raise UygulamaHatasi(400, "sifre_zayif", "Şifre en az 8 karakter, harf ve rakam karışık, kullanıcı adından farklı olmalı", alan="yeni_sifre", neden=neden)
    kullanicilar.sifre_degistir(bag, hedef.id, govde.yeni_sifre, istek.app.state.ayarlar.sifre_maliyeti)
    kapatilan = kullanicilar.oturumlari_kapat(bag, hedef.id)
    denetim.yaz(bag, "sifre_sifirla", hedef.kullanici_adi, {"kapatilan_oturum": kapatilan}, kim=yoneten.kullanici_adi, buro_id=yoneten.buro_id)
    return {"id": str(hedef.id), "sifirlandi": True, "kapatilan_oturum": kapatilan}
