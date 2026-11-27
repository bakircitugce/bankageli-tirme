"""
Hesabım — kullanıcının kendi şifresini değiştirmesi: POST /api/hesap/sifre {mevcut_sifre, yeni_sifre}.

Mevcut şifre doğrulanır (yanlışsa giriş denemesi gibi sayılır; kilit aynı eşikle işler — çalınan bir oturumla şifre denenemesin),
yeni şifre zayıflık kuralından geçer, eskisiyle aynı olamaz. Değişince kullanıcının ÖTEKİ oturumları kapanır (bu oturum kalır);
denetim kaydına düşer. Şifre düz metin olarak hiçbir günlüğe ve cevaba girmez.
"""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from . import denetim, giris_denemesi, kullanicilar, sifre
from .hatalar import UygulamaHatasi
from .kullanicilar import Kullanici
from .oturum import CEREZ_ADI, belirtec_ozeti, gecerli_kullanici
from .veritabani import BAGLANTI

yonlendirici = APIRouter()


class SifreGovdesi(BaseModel):
    mevcut_sifre: str = Field(min_length=1, max_length=200)
    yeni_sifre: str = Field(min_length=1, max_length=200)


@yonlendirici.post("/api/hesap/sifre")
def sifre_degistir(govde: SifreGovdesi, istek: Request, kullanici: Kullanici = Depends(gecerli_kullanici),
                   bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    kaynak = istek.client.host if istek.client else ""
    kalan = giris_denemesi.kilit_kalan_dk(bag, kullanici.kullanici_adi, ayar.kilit_esigi, ayar.kilit_suresi_dk)
    if kalan:
        raise UygulamaHatasi(429, "hesap_kilitli", "Çok fazla başarısız deneme; hesap geçici olarak kilitli", kalan_dk=kalan)
    if not sifre.dogru_mu(govde.mevcut_sifre, kullanicilar.sifre_ozeti(bag, kullanici.id)):
        giris_denemesi.kaydet(bag, kullanici.kullanici_adi, False, f"sifre {kaynak}")
        bag.commit()  # hata fırlatılınca bağlantı geri alınır; deneme kaydı kalmalı
        raise UygulamaHatasi(400, "sifre_yanlis", "Mevcut şifre yanlış", alan="mevcut_sifre")
    neden = sifre.zayiflik(govde.yeni_sifre, kullanici.kullanici_adi)
    if neden:
        raise UygulamaHatasi(400, "sifre_zayif", "Şifre en az 8 karakter, harf ve rakam karışık, kullanıcı adından farklı olmalı", alan="yeni_sifre", neden=neden)
    if govde.yeni_sifre == govde.mevcut_sifre:
        raise UygulamaHatasi(400, "sifre_ayni", "Yeni şifre eskisiyle aynı olamaz", alan="yeni_sifre")
    kullanicilar.sifre_degistir(bag, kullanici.id, govde.yeni_sifre, ayar.sifre_maliyeti)
    bu_oturum = belirtec_ozeti(istek.cookies.get(CEREZ_ADI, ""))
    kapatilan = kullanicilar.oturumlari_kapat(bag, kullanici.id, haric_belirtec_ozeti=bu_oturum)
    giris_denemesi.kaydet(bag, kullanici.kullanici_adi, True, f"sifre {kaynak}")  # doğru şifre kanıtlandı, zincir sıfırlanır
    denetim.yaz(bag, "sifre_degistir", kullanici.kullanici_adi, {"kapatilan_oturum": kapatilan}, kim=kullanici.kullanici_adi, buro_id=kullanici.buro_id)
    return {"degisti": True, "kapatilan_oturum": kapatilan}
