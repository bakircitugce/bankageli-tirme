"""
Öneri ve kural uçları (bayrak KAYIT_ONERISI; kapalıyken 404):
  POST /api/mukellefler/{id}/belgeler/{belge_id}/oneri   → öneriyi (yeniden) üretir ve döner
  GET  /api/mukellefler/{id}/belgeler/{belge_id}/oneri   → kayıtlı öneri (yoksa 404 oneri_yok)
  GET  /api/mukellefler/{id}/oneriler?durum=bekliyor     → öneri listesi (belge özetiyle)
  GET  /api/mukellefler/{id}/oneriler/ozet               → ölçüm sayıları (kaynak, seviye, gölge)
  GET/POST /api/mukellefler/{id}/kurallar                → kurallar; elle açılan kural ETKİN başlar (müşavirin talimatı)
  POST /api/mukellefler/{id}/kurallar/{kural_id}/geri-bildirim {dogru}  → sayım ve durum (gölge → etkin, etkin → gölge, kapalı)
  POST /api/mukellefler/{id}/kurallar/{kural_id}/kapat
  POST /api/mukellefler/{id}/belgeler/{belge_id}/kur {oran, tarih?} → T-16 c: faturada kullanılabilir kur yoksa müşavirin girdiği kur;
       öneri yeniden üretilir (yalnız DOVIZLI_ONERI açıkken; faturanın kuru varsa 409 kur_var, TL faturada 400 doviz_degil)
Her yazma denetim kaydına. Nedenler ve kontroller kodludur; ekran sözlükten yazar.
"""

from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from .. import denetim
from ..efatura import depo as belge_depo
from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef, json_uyumlu
from ..onay import depo as onay_depo
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, kurallar, servis
from .doviz import gecerli_kur

gunluk = logging.getLogger("constat.oneri")
yonlendirici = APIRouter()
DURUMLAR = ("bekliyor", "onaylandi", "duzeltildi", "reddedildi", "uygulanamaz")


class YeniKural(BaseModel):
    karsi_taraf_kimlik: str = Field(min_length=10, max_length=11)
    yon: str
    kelime: str = Field(default="", max_length=60)
    hesap_kodu: str = Field(min_length=3, max_length=30)
    hesap_adi: str = Field(default="", max_length=120)
    golgede: bool = False  # true: elle açılan kural da gölgede başlasın


class GeriBildirim(BaseModel):
    dogru: bool


class KurGirisi(BaseModel):
    oran: str = Field(min_length=1, max_length=20)  # 1 döviz = oran TL ("35.1234")
    tarih: str | None = Field(default=None, max_length=10)  # kurun tarihi (YYYY-AA-GG)


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.kayit_onerisi:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _belge(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_id: UUID) -> dict[str, object]:
    satir = belge_depo.belge(bag, buro_id, mukellef_id, belge_id)
    if satir is None:
        raise UygulamaHatasi(404, "bulunamadi", "Belge bulunamadı")
    return satir


@yonlendirici.post("/api/mukellefler/{mukellef_id}/belgeler/{belge_id}/oneri")
def oneri_uret(mukellef_id: UUID, belge_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    kart = _mukellef(bag, buro_id, mukellef_id)
    belge = _belge(bag, buro_id, mukellef_id, belge_id)
    if onay_depo.gecerli_kayit_var(bag, buro_id, belge_id):  # 🔴 K-20: onaylı kaydı olan belgenin önerisi yeniden kuyruğa girmez; önce ters kayıt
        raise UygulamaHatasi(409, "kayit_var", "Bu belgenin onaylanmış kaydı var; değiştirmek için önce ters kayıt yapılır")
    oneri = servis.belge_icin_oneri(bag, buro_id, mukellef_id, belge, kart["nace_kodu"],  # type: ignore[arg-type]
                                    defter_acik=istek.app.state.ayarlar.defter_ice_aktarma,
                                    alis_gecmisi_acik=istek.app.state.ayarlar.alis_hesap_gecmisi,
                                    doviz_acik=istek.app.state.ayarlar.dovizli_oneri, tevkifat_acik=istek.app.state.ayarlar.tevkifat_tablosu,
                                    sektor_acik=istek.app.state.ayarlar.sektor_siniflandirma,
                                    sabit_kiymet_sinirlari=istek.app.state.ayarlar.sabit_kiymet_tablosu,
                                    iade_acik=istek.app.state.ayarlar.iade_onerisi, tevkifat_ogrenme_acik=istek.app.state.ayarlar.tevkifat_ogrenme,
                                    vergi_ogrenme_acik=istek.app.state.ayarlar.vergi_ogrenme)
    denetim.yaz(bag, "oneri_uret", str(belge_id), {"kaynak": oneri.kaynak, "guven": str(oneri.guven), "seviye": oneri.seviye},
                kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    satir = depo.oneri_getir(bag, buro_id, mukellef_id, belge_id)
    assert satir is not None
    return json_uyumlu(satir)


@yonlendirici.get("/api/mukellefler/{mukellef_id}/belgeler/{belge_id}/oneri")
def oneri_getir(mukellef_id: UUID, belge_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    satir = depo.oneri_getir(bag, istek.state.buro_id, mukellef_id, belge_id)
    if satir is None:
        raise UygulamaHatasi(404, "oneri_yok", "Bu belge için öneri üretilmemiş")
    return json_uyumlu(satir)


@yonlendirici.get("/api/mukellefler/{mukellef_id}/oneriler/ozet")
def oneri_ozeti(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return json_uyumlu(depo.oneri_sayilari(bag, istek.state.buro_id, mukellef_id))


@yonlendirici.get("/api/mukellefler/{mukellef_id}/oneriler")
def oneri_listesi(mukellef_id: UUID, istek: Request, durum: str | None = None, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    if durum is not None and durum not in DURUMLAR:
        raise UygulamaHatasi(400, "gecersiz_istek", "durum geçersiz", alan="durum")
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return {"oneriler": [json_uyumlu(o) for o in depo.oneriler(bag, istek.state.buro_id, mukellef_id, durum)]}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/kurallar")
def kural_listesi(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return {"kurallar": [k.sozluk() for k in kurallar.kurallar(bag, istek.state.buro_id, mukellef_id)]}


@yonlendirici.post("/api/mukellefler/{mukellef_id}/kurallar", status_code=201)
def kural_ekle(mukellef_id: UUID, govde: YeniKural, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    if govde.yon not in ("gelen", "giden"):
        raise UygulamaHatasi(400, "gecersiz_istek", "yon gelen ya da giden olmalı", alan="yon")
    kimlik = govde.karsi_taraf_kimlik.strip()
    if not kimlik.isdigit():
        raise UygulamaHatasi(400, "kimlik_gecersiz", "Karşı taraf kimliği rakamlardan oluşmalı", alan="karsi_taraf_kimlik")
    kural = kurallar.kural_ekle(bag, buro_id, mukellef_id, kimlik, govde.yon, govde.kelime, govde.hesap_kodu.strip(), govde.hesap_adi.strip(),
                                "golge" if govde.golgede else "etkin", "elle", istek.state.kullanici.kullanici_adi)
    if kural is None:
        raise UygulamaHatasi(409, "cakisma", "Bu karşı taraf, yön ve kelime için kural zaten var", alan="kelime")
    denetim.yaz(bag, "kural_ekle", str(kural.id), {"kimlik": kimlik, "yon": govde.yon, "kelime": kural.kelime, "hesap": kural.hesap_kodu, "durum": kural.durum},
                kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return kural.sozluk()


@yonlendirici.post("/api/mukellefler/{mukellef_id}/kurallar/{kural_id}/geri-bildirim")
def kural_geri_bildirimi(mukellef_id: UUID, kural_id: UUID, govde: GeriBildirim, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    kural = kurallar.geri_bildir(bag, buro_id, mukellef_id, kural_id, govde.dogru, istek.app.state.ayarlar.kural_etkinlesme_esigi)
    if kural is None:
        raise UygulamaHatasi(404, "bulunamadi", "Kural bulunamadı")
    denetim.yaz(bag, "kural_geri_bildirim", str(kural_id), {"dogru": govde.dogru, "durum": kural.durum}, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return kural.sozluk()


@yonlendirici.post("/api/mukellefler/{mukellef_id}/kurallar/{kural_id}/kapat")
def kural_kapat(mukellef_id: UUID, kural_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    if not kurallar.kural_kapat(bag, buro_id, mukellef_id, kural_id):
        raise UygulamaHatasi(404, "bulunamadi", "Kural bulunamadı")
    denetim.yaz(bag, "kural_kapat", str(kural_id), {}, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return {"id": str(kural_id), "durum": "kapali"}


@yonlendirici.post("/api/mukellefler/{mukellef_id}/belgeler/{belge_id}/kur")
def kur_gir(mukellef_id: UUID, belge_id: UUID, govde: KurGirisi, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    """T-16 c (K-41): faturada kullanılabilir kur yoksa müşavirin girdiği kur saklanır, öneri o kurla (K-37 yoluyla) yeniden üretilir."""
    _bayrak(istek)
    ayar = istek.app.state.ayarlar
    if not ayar.dovizli_oneri:
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    kart = _mukellef(bag, buro_id, mukellef_id)
    belge = _belge(bag, buro_id, mukellef_id, belge_id)
    icerik = belge["icerik"]
    assert isinstance(icerik, dict)
    if (icerik.get("para_birimi") or "TRY") == "TRY":
        raise UygulamaHatasi(400, "doviz_degil", "Belge TL; kur girilmez")
    if gecerli_kur(icerik) is not None:
        raise UygulamaHatasi(409, "kur_var", "Faturada kullanılabilir kur var; müşavirin kuru kullanılmaz")
    if onay_depo.gecerli_kayit_var(bag, buro_id, belge_id):  # K-20: onaylı kayıt yerinde değişmez
        raise UygulamaHatasi(409, "kayit_var", "Bu belgenin onaylanmış kaydı var; değiştirmek için önce ters kayıt yapılır")
    try:
        oran = Decimal(govde.oran.strip().replace(",", "."))
    except InvalidOperation:
        oran = Decimal("0")
    if not oran.is_finite() or not Decimal("0") < oran <= Decimal("100000") or -oran.as_tuple().exponent > 6:  # type: ignore[operator]
        raise UygulamaHatasi(400, "kur_gecersiz", "Kur sıfırdan büyük, en çok altı ondalıklı bir sayı olmalı", alan="oran")
    tarih = govde.tarih.strip() if govde.tarih else ""
    if tarih:
        try:
            date.fromisoformat(tarih)
        except ValueError:
            raise UygulamaHatasi(400, "gecersiz_istek", "Tarih YYYY-AA-GG olmalı", alan="tarih") from None
    kim = istek.state.kullanici.kullanici_adi
    kur = {"oran": str(oran.normalize() if oran == oran.to_integral() else oran), "tarih": tarih, "kim": kim,
           "zaman": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    belge_depo.elle_kur_yaz(bag, buro_id, mukellef_id, belge_id, kur)
    oneri = servis.belge_icin_oneri(bag, buro_id, mukellef_id, {**belge, "elle_kur": kur}, kart["nace_kodu"],  # type: ignore[arg-type]
                                    defter_acik=ayar.defter_ice_aktarma, alis_gecmisi_acik=ayar.alis_hesap_gecmisi, doviz_acik=True,
                                    tevkifat_acik=ayar.tevkifat_tablosu, sektor_acik=ayar.sektor_siniflandirma,
                                    sabit_kiymet_sinirlari=ayar.sabit_kiymet_tablosu, iade_acik=ayar.iade_onerisi,
                                    tevkifat_ogrenme_acik=ayar.tevkifat_ogrenme, vergi_ogrenme_acik=ayar.vergi_ogrenme)
    denetim.yaz(bag, "belge_kur", str(belge_id), {"oran": kur["oran"], "tarih": tarih, "para_birimi": icerik.get("para_birimi"),
                                                  "uygulanabilir": oneri.uygulanabilir}, kim=kim, buro_id=buro_id)
    satir = depo.oneri_getir(bag, buro_id, mukellef_id, belge_id)
    assert satir is not None
    return json_uyumlu(satir)
