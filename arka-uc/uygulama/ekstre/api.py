"""
Ekstre uçları (bayrak EKSTRE_OKUMA; kapalıyken 404):
  POST /api/mukellefler/{id}/ekstreler[?hesap_kodu=102.01.001]  ham bayt (xlsx / csv / MT940), ad X-Dosya-Adi → okunan, eklenen,
       mükerrer (aynı dosya), hareket eklenen / mükerrer, ekstre özetleri; 102 hesabı IBAN'dan eşleşir, verilen hesap_kodu önce gelir
  GET  /api/mukellefler/{id}/ekstreler            → özet liste (yeniden eskiye)
  GET  /api/mukellefler/{id}/ekstreler/ozet       → sayılar
  GET  /api/mukellefler/{id}/ekstreler/{ekstre_id} → ekstre + hareketler
  POST /api/mukellefler/{id}/ekstreler/{ekstre_id}/hesap {hesap_kodu} → eşleşmemiş (ya da yanlış eşleşmiş) ekstreye 102 hesabı
Okunamayan dosya 400 ekstre_okunamadi (neden kodu ve satır gövdede); .xls 400 bicim_desteklenmiyor, PDF de öyle — EKSTRE_PDF
açıksa PDF okunur (tanınmayan düzen ya da metinsiz PDF ekstre_okunamadi, neden pdf_taninmadi / pdf_metinsiz). Tanınmayan PDF
bankasıyla sayılır (T-5 c, K-29; ölçüm panosunda). Tutmayan ekstre reddedilmez, "tutarlı değil" diye saklanır. Her yazma denetim kaydına.
"""

from __future__ import annotations

import logging
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from .. import denetim
from ..dosya_adi import yuklenen_dosya_adi
from ..hatalar import UygulamaHatasi
from ..mukellef import depo as mukellef_depo
from ..mukellef.api import _mukellef, json_uyumlu
from ..yalitim import YALITIMLI_BAGLANTI, buro_ayarla
from . import depo, okuyucu
from .eslesme import hesap_eslestir
from .model import OkumaHatasi

gunluk = logging.getLogger("constat.ekstre")
yonlendirici = APIRouter()
_MB = 1024 * 1024
_SAYILAN = ("pdf_taninmadi", "pdf_metinsiz")


class HesapAtama(BaseModel):
    hesap_kodu: str = Field(min_length=3, max_length=30)


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.ekstre_okuma:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _hesap_bul(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kod: str) -> tuple[str, str, str]:
    for h in mukellef_depo.hesaplar(bag, buro_id, mukellef_id, yaprak=True, kok="102"):
        if str(h["kod"]) == kod:
            return kod, str(h["ad"]), "elle"
    raise UygulamaHatasi(400, "hesap_gecersiz", "Hesap kodu mükellefin planında 102 yaprağı değil", alan="hesap_kodu")


def _taninmayani_say(istek: Request, hata: OkumaHatasi, icerik: bytes, dosya_adi: str, mukellef_id: UUID) -> None:
    """Tanınmayan PDF bankasıyla sayılsın (T-5 c, K-29; kural 22). Yükleme isteği hata döndürür ve işlemi geri alınır; bu yüzden sayım
    ve denetim satırı AYRI bağlantıda, büro bağlamıyla yazılır. Yazılamazsa hata cevabı yine döner, günlüğe düşer."""
    buro_id: UUID = istek.state.buro_id
    try:
        with istek.app.state.havuz.connection(timeout=3) as ayri, ayri.transaction():
            buro_ayarla(ayri, buro_id)
            yeni = depo.taninmayan_pdf_yaz(ayri, buro_id, mukellef_id, icerik, hata.kod, hata.banka, dosya_adi)
            denetim.yaz(ayri, "ekstre_pdf_taninmadi", str(mukellef_id), {"dosya": dosya_adi, "neden": hata.kod, "banka": hata.banka or "",
                                                                        "yeni": yeni}, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    except psycopg.Error:
        gunluk.warning("tanınmayan PDF sayılamadı (mükellef %s)", mukellef_id, exc_info=True)


@yonlendirici.post("/api/mukellefler/{mukellef_id}/ekstreler")
async def ekstre_yukle(mukellef_id: UUID, istek: Request, hesap_kodu: str | None = None, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    ayar = istek.app.state.ayarlar
    icerik = await istek.body()
    if not icerik:
        raise UygulamaHatasi(400, "dosya_bos", "Dosya gövdesi boş")
    if len(icerik) > ayar.dosya_en_cok_mb * _MB:
        raise UygulamaHatasi(413, "cok_buyuk", f"Dosya {ayar.dosya_en_cok_mb} MB'den büyük")
    dosya_adi = yuklenen_dosya_adi(istek)
    secili = _hesap_bul(bag, buro_id, mukellef_id, hesap_kodu.strip()) if hesap_kodu else None
    try:
        ekstreler = okuyucu.oku(icerik, pdf_acik=ayar.ekstre_pdf)
    except OkumaHatasi as hata:
        if hata.kod in _SAYILAN:
            _taninmayani_say(istek, hata, icerik, dosya_adi, mukellef_id)
        kod = "bicim_desteklenmiyor" if hata.kod == "bicim" else "ekstre_okunamadi"
        raise UygulamaHatasi(400, kod, hata.mesaj, neden=hata.kod, satir=hata.satir, dosya=dosya_adi) from None
    hesaplar = mukellef_depo.hesaplar(bag, buro_id, mukellef_id, yaprak=True, kok="102")
    sonuc: dict[str, object] = {"okunan": len(ekstreler), "eklenen": 0, "mukerrer": 0, "hareket_eklenen": 0, "hareket_mukerrer": 0, "ekstreler": []}
    for e in ekstreler:
        hesap = secili or hesap_eslestir(hesaplar, e)
        if hesap is not None and hesap[2] == "banka":
            e.uyar("hesap_bankadan_varsayildi", "uyari", hesap=hesap[0])
        if hesap is None:
            e.uyar("hesap_eslesmedi", "uyari", iban=e.iban, banka=e.banka)
        ekstre_id = depo.ekstre_ekle(bag, buro_id, mukellef_id, e, hesap, dosya_adi, depo.icerik_parmak_izi(e))
        if ekstre_id is None:
            sonuc["mukerrer"] = int(sonuc["mukerrer"]) + 1  # type: ignore[call-overload]
            # 🔴 Aynı döküm yeniden yüklendi: okuyucu sürüm 1'in attığı ikinci açıklama sütunu (detay) varsa eksik satırlara yazılır
            tamamlanan = depo.detay_tamamla(bag, buro_id, mukellef_id, e)
            if tamamlanan:
                denetim.yaz(bag, "ekstre_detay_tamamla", str(mukellef_id), {"dosya": dosya_adi, "hareket": tamamlanan},
                            kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
            continue
        eklenen, mukerrer = depo.hareketleri_ekle(bag, buro_id, mukellef_id, ekstre_id, e)
        sonuc["eklenen"] = int(sonuc["eklenen"]) + 1  # type: ignore[call-overload]
        sonuc["hareket_eklenen"] = int(sonuc["hareket_eklenen"]) + eklenen  # type: ignore[call-overload]
        sonuc["hareket_mukerrer"] = int(sonuc["hareket_mukerrer"]) + mukerrer  # type: ignore[call-overload]
        satir = depo.ekstre(bag, buro_id, mukellef_id, ekstre_id)
        assert satir is not None
        sonuc["ekstreler"].append(json_uyumlu(satir))  # type: ignore[attr-defined]
        denetim.yaz(bag, "ekstre_yukle", str(ekstre_id), {"dosya": dosya_adi, "banka": e.banka, "iban": e.iban, "hesap": hesap[0] if hesap else "",
                                                          "yol": hesap[2] if hesap else "", "hareket": eklenen, "mukerrer_hareket": mukerrer, "tutarli": e.tutarli},
                    kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return sonuc


@yonlendirici.get("/api/mukellefler/{mukellef_id}/ekstreler/ozet")
def ekstre_sayilari(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return json_uyumlu(depo.sayilar(bag, istek.state.buro_id, mukellef_id))


@yonlendirici.get("/api/mukellefler/{mukellef_id}/ekstreler")
def ekstre_listesi(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return {"ekstreler": [json_uyumlu(e) for e in depo.ekstreler(bag, istek.state.buro_id, mukellef_id)]}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/ekstreler/{ekstre_id}")
def ekstre_getir(mukellef_id: UUID, ekstre_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    satir = depo.ekstre(bag, buro_id, mukellef_id, ekstre_id)
    if satir is None:
        raise UygulamaHatasi(404, "bulunamadi", "Ekstre bulunamadı")
    govde = json_uyumlu(satir)
    govde["hareketler"] = [json_uyumlu(h) for h in depo.hareketler(bag, buro_id, mukellef_id, ekstre_id)]
    return govde


@yonlendirici.post("/api/mukellefler/{mukellef_id}/ekstreler/{ekstre_id}/hesap")
def ekstre_hesabi(mukellef_id: UUID, ekstre_id: UUID, govde: HesapAtama, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    kod, ad, _ = _hesap_bul(bag, buro_id, mukellef_id, govde.hesap_kodu.strip())
    if not depo.hesap_ata(bag, buro_id, mukellef_id, ekstre_id, kod, ad):
        raise UygulamaHatasi(404, "bulunamadi", "Ekstre bulunamadı")
    denetim.yaz(bag, "ekstre_hesap", str(ekstre_id), {"hesap": kod}, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    satir = depo.ekstre(bag, buro_id, mukellef_id, ekstre_id)
    assert satir is not None
    return json_uyumlu(satir)
