"""
Lisans uçları (T-31 2. parça, K-52; teslim paketinde hep açık, geliştirmede LISANS_ZORUNLU — kapalıyken 404):
  GET  /api/lisans            → {gecerli, neden, kurulum, lisans: {no, buro, baslangic, bitis} | null, kalan_gun, uyari_gunu}
                                (uyari_gunu: bu anahtarın uyarı eşiği, süresine göre — aylıkta 7, yıllıkta 30; K-54)
  POST /api/lisans {anahtar}  → yalnız yönetici: anahtar bu kurulumun ve şu an geçerliyse kaydedilir (denetim lisans_kaydet); değilse
                                400 lisans_reddedildi {neden} ve eski anahtar yerinde kalır
Oturum ister ama lisans ve sözleşme kapısından geçmez (gecerli_kullanici_kapisiz): anahtar ancak böyle girilir.
"""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field

from .. import denetim
from ..hatalar import UygulamaHatasi
from ..kullanicilar import Kullanici
from ..oturum import gecerli_kullanici_kapisiz
from ..veritabani import BAGLANTI
from . import durum as depo
from . import kapi, kontrol

yonlendirici = APIRouter()


class AnahtarGovdesi(BaseModel):
    anahtar: str = Field(min_length=1, max_length=4000)


def _bayrak(istek: Request) -> None:
    if not kapi.zorunlu(istek.app.state.ayarlar):
        raise UygulamaHatasi(404, "bulunamadi", "")


def _govde(kurulum: str, sonuc: kontrol.Sonuc) -> dict[str, object]:
    lisans = sonuc.lisans
    return {"gecerli": sonuc.gecerli, "neden": sonuc.neden, "kurulum": kurulum, "kalan_gun": sonuc.kalan_gun, "uyari_gunu": sonuc.uyari_gunu,
            "lisans": None if lisans is None else {"no": lisans.no, "buro": lisans.buro, "baslangic": lisans.baslangic.isoformat(),
                                                   "bitis": lisans.bitis.isoformat()}}


@yonlendirici.get("/api/lisans")
def lisans(istek: Request, _: Kullanici = Depends(gecerli_kullanici_kapisiz)) -> dict[str, object]:
    _bayrak(istek)
    durum = kapi.durum(istek.app)
    return _govde(durum.kurulum, durum.sonuc)


@yonlendirici.post("/api/lisans")
def kaydet(govde: AnahtarGovdesi, istek: Request, kullanici: Kullanici = Depends(gecerli_kullanici_kapisiz),
           bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    if kullanici.rol != "yonetici":
        raise UygulamaHatasi(403, "yetki_yok", "Bu işlem için yetkiniz yok")
    kurulum = kapi.durum(istek.app, yenile=True).kurulum
    anahtar = "".join(govde.anahtar.split())
    satir = bag.execute("SELECT now()").fetchone()
    assert satir is not None
    # Saat denetimi kayıtta yapılmaz (kayıt saklanan zamanı sıfırlar); başlangıç ve bitiş bugünün tarihine göre denetlenir
    sonuc = kontrol.degerlendir(anahtar, kapi.acik_anahtar(istek.app.state.ayarlar), kurulum, satir[0], satir[0])
    if sonuc.neden is not None or sonuc.lisans is None:
        raise UygulamaHatasi(400, "lisans_reddedildi", kapi.MESAJ.get(sonuc.neden or "", kapi.MESAJ["gecersiz"]), neden=sonuc.neden)
    depo.anahtari_yaz(bag, anahtar)
    denetim.yaz(bag, "lisans_kaydet", sonuc.lisans.no, {"buro": sonuc.lisans.buro, "baslangic": sonuc.lisans.baslangic.isoformat(),
                                                        "bitis": sonuc.lisans.bitis.isoformat(), "kurulum": kurulum},
                kim=kullanici.kullanici_adi, buro_id=kullanici.buro_id)
    bag.commit()  # saklanan sonuç kayıttan SONRA silinir: arada gelen istek eski durumu 60 sn saklamasın
    kapi.unut(istek.app)
    return _govde(kurulum, sonuc)
