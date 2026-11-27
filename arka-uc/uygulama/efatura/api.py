"""
Belge uçları — POST /api/mukellefler/{id}/belgeler (ham bayt: tek XML ya da ZIP paketi; ad X-Dosya-Adi), GET …/belgeler
(özet liste; ?yon=gelen|giden&tur=efatura|earsiv), GET …/belgeler/{belge_id} (tam içerik), GET …/belgeler/ozet (sayılar).

Bayrak EFATURA_OKUMA kapalıyken uçlar yok (404). Yön mükellefin kimliğinden belirlenir: satıcı mükellefse giden (satış),
alıcı mükellefse gelen (alış); ikisi de değilse belge bu mükellefe EKLENMEZ (ilgisiz_belge; fail-closed). Aynı ETTN ikinci
kez gelirse "mükerrer" sayılır, hata değil. Tutmayan belge kaydedilir ama tutarli=false ve uyarılarla gelir (kural 9).
Tek XML okunamazsa 400 belge_okunamadi; pakette dosya dosya sonuç döner (hatalar listesi). Her yükleme denetim kaydına.
T-51 (K-84; bayrak ISLEME_MERKEZI): yüklemede faturanın aslı saklanır (asil.py; şablonu büro başına bir kez), aslı eksik eski belge aynı
dosya yeniden yüklenince tamamlanır — gövdede ve denetimde "asil" sayısı; GET …/belgeler/{belge_id}/gib-gorunumu faturanın kendi
şablonuyla çizilmiş, temizlenmiş sayfa (gorunum.py; kendi içerik güvenlik kuralıyla), aslı ya da şablonu yoksa 404 gib_gorunumu_yok,
şablon uygulanamazsa 422 gib_gorunumu_uretilemedi; tek belgenin gövdesinde "gib_gorunumu" (var mı). Bayrak kapalıyken uç 404, alan yok.
"""

from __future__ import annotations

import logging
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from .. import denetim
from ..dosya_adi import yuklenen_dosya_adi
from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef, json_uyumlu
from ..oneri import servis as oneri_servisi
from ..yalitim import YALITIMLI_BAGLANTI
from . import asil, depo, gorunum
from .dogrulama import dogrula
from .model import Uyari
from .okuyucu import EFaturaOkumaHatasi, oku_hepsi, yon_belirle
from .paket import PaketHatasi, paket_ac, zip_mi

gunluk = logging.getLogger("constat.efatura")
yonlendirici = APIRouter()
_MB = 1024 * 1024
YONLER = ("gelen", "giden")
TURLER = ("efatura", "earsiv")


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.efatura_okuma:
        raise UygulamaHatasi(404, "bulunamadi", "")


@yonlendirici.post("/api/mukellefler/{mukellef_id}/belgeler")
async def belge_yukle(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    ayar = istek.app.state.ayarlar
    buro_id: UUID = istek.state.buro_id
    kart = _mukellef(bag, buro_id, mukellef_id)
    veri = await istek.body()
    if not veri:
        raise UygulamaHatasi(400, "dosya_bos", "Dosya gövdesi boş")
    if len(veri) > ayar.dosya_en_cok_mb * _MB:
        raise UygulamaHatasi(413, "cok_buyuk", f"Dosya {ayar.dosya_en_cok_mb} MB'den büyük")
    dosya_adi = yuklenen_dosya_adi(istek)
    if zip_mi(veri):
        try:
            dosyalar, atlananlar = paket_ac(veri, ayar.dosya_en_cok_mb * _MB, ayar.dosya_en_cok_mb * _MB * 10)
        except PaketHatasi as hata:
            raise UygulamaHatasi(400, "paket_okunamadi", str(hata)) from None
    else:
        dosyalar, atlananlar = [(dosya_adi, veri)], []

    sayac = {"okunan": 0, "eklenen": 0, "mukerrer": 0, "hatali": 0, "atlanan": len(atlananlar), "oneri": 0, "oneri_hatasi": 0,
             **({"asil": 0} if ayar.isleme_merkezi else {})}
    eklenenler: list[dict[str, object]] = []
    hatalar: list[dict[str, str]] = []
    mukellef_kimlik = str(kart["vkn"])
    for ad, bayt in dosyalar:
        try:
            faturalar = oku_hepsi(bayt, ad)
        except EFaturaOkumaHatasi as hata:
            hatalar.append({"dosya": ad, "kod": "belge_okunamadi", "mesaj": str(hata)})
            sayac["hatali"] += 1
            continue
        asillar = asil.faturalarin_asli(bayt) if ayar.isleme_merkezi else {}  # T-51: GİB görünümü için faturanın aslı
        for fatura in faturalar:
            sayac["okunan"] += 1
            fatura.uyarilar = dogrula(fatura)
            yon = yon_belirle(fatura, mukellef_kimlik)
            if yon is None:
                hatalar.append({"dosya": ad, "kod": "ilgisiz_belge", "mesaj": f"{fatura.numara}: satıcı {fatura.satici.kimlik or '-'}, alıcı {fatura.alici.kimlik or '-'}; mükellef {mukellef_kimlik}"})
                sayac["hatali"] += 1
                continue
            karsi = fatura.alici if yon == "giden" else fatura.satici
            if depo.numara_var_mi(bag, buro_id, mukellef_id, fatura.numara, karsi.kimlik):
                fatura.uyarilar.append(Uyari("numara_tekrar", "uyari", {"numara": fatura.numara}))
            belge_id = depo.belge_ekle(bag, buro_id, mukellef_id, fatura, yon, ad)
            if fatura.ettn in asillar and depo.asil_yaz(bag, buro_id, mukellef_id, asillar[fatura.ettn]):
                sayac["asil"] += 1  # yeni belge ya da aslı eksik eski belge (mükerrer yüklemede tamamlanır)
            if belge_id is None:
                sayac["mukerrer"] += 1
                continue
            sayac["eklenen"] += 1
            if ayar.kayit_onerisi:
                # T-6: belge girer girmez öneri; motor hatası yüklemeyi düşürmez, günlüğe yazılır ve sayılır (kural 10)
                try:
                    oneri_servisi.belge_icin_oneri(bag, buro_id, mukellef_id, depo.belge(bag, buro_id, mukellef_id, belge_id) or {}, kart["nace_kodu"],  # type: ignore[arg-type]
                                                   defter_acik=ayar.defter_ice_aktarma, alis_gecmisi_acik=ayar.alis_hesap_gecmisi,
                                                   doviz_acik=ayar.dovizli_oneri, tevkifat_acik=ayar.tevkifat_tablosu,
                                                   sektor_acik=ayar.sektor_siniflandirma, sabit_kiymet_sinirlari=ayar.sabit_kiymet_tablosu, iade_acik=ayar.iade_onerisi,
                                                   tevkifat_ogrenme_acik=ayar.tevkifat_ogrenme, vergi_ogrenme_acik=ayar.vergi_ogrenme)
                    sayac["oneri"] += 1
                except Exception:  # noqa: BLE001 — motor katmanı bozulabilir; belge kaydı korunur
                    gunluk.exception("öneri üretilemedi: belge %s", belge_id)
                    sayac["oneri_hatasi"] += 1
            eklenenler.append({"id": str(belge_id), "numara": fatura.numara, "yon": yon, "tur": fatura.belge_turu, "tarih": fatura.tarih,
                               "odenecek": str(fatura.toplamlar.odenecek), "tutarli": fatura.tutarli, "uyari_sayisi": len(fatura.uyarilar)})
    # Tek dosya yüklendi ve hiçbir belge eklenmediyse (okunamadı ya da ilgisiz) açık 400; paketlerde dosya dosya sonuç döner
    if len(dosyalar) == 1 and sayac["eklenen"] == 0 and sayac["mukerrer"] == 0 and hatalar:
        raise UygulamaHatasi(400, hatalar[0]["kod"], hatalar[0]["mesaj"])
    denetim.yaz(bag, "belge_yukle", str(mukellef_id), {"dosya": dosya_adi, **sayac}, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    gunluk.info("belge yüklendi: mükellef %s, %s", mukellef_id, sayac)
    return {**sayac, "belgeler": eklenenler, "hatalar": hatalar, "atlananlar": atlananlar}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/belgeler/ozet")
def belge_ozeti(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return json_uyumlu(depo.belge_sayilari(bag, istek.state.buro_id, mukellef_id))


@yonlendirici.get("/api/mukellefler/{mukellef_id}/belgeler")
def belge_listesi(mukellef_id: UUID, istek: Request, yon: str | None = None, tur: str | None = None,
                  bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    if yon is not None and yon not in YONLER:
        raise UygulamaHatasi(400, "gecersiz_istek", "yon gelen ya da giden olmalı", alan="yon")
    if tur is not None and tur not in TURLER:
        raise UygulamaHatasi(400, "gecersiz_istek", "tur efatura ya da earsiv olmalı", alan="tur")
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return {"belgeler": [json_uyumlu(b) for b in depo.belgeler(bag, istek.state.buro_id, mukellef_id, yon, tur)]}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/belgeler/{belge_id}")
def belge_getir(mukellef_id: UUID, belge_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    satir = depo.belge(bag, istek.state.buro_id, mukellef_id, belge_id)
    if satir is None:
        raise UygulamaHatasi(404, "bulunamadi", "Belge bulunamadı")
    if istek.app.state.ayarlar.isleme_merkezi:  # T-51: ekran GİB görünümü düğmesini buna göre açar
        satir = {**satir, "gib_gorunumu": depo.gib_var_mi(bag, istek.state.buro_id, mukellef_id, belge_id)}
    return json_uyumlu(satir)


@yonlendirici.get("/api/mukellefler/{mukellef_id}/belgeler/{belge_id}/gib-gorunumu", response_class=HTMLResponse)
def gib_gorunumu(mukellef_id: UUID, belge_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> HTMLResponse:
    """T-51 (K-84): faturanın kendi şablonuyla çizilmiş sayfa; ekranın çerçevesinde açılır (kendi içerik güvenlik kuralıyla)."""
    _bayrak(istek)
    if not istek.app.state.ayarlar.isleme_merkezi:
        raise UygulamaHatasi(404, "bulunamadi", "")
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    kaynak = depo.gib_kaynagi(bag, istek.state.buro_id, mukellef_id, belge_id)
    if kaynak is None:
        raise UygulamaHatasi(404, "gib_gorunumu_yok", "Bu faturanın GİB görünümü yok: şablonu yok ya da aslı saklanmadan yüklendi")
    try:
        sayfa = gorunum.gib_gorunumu(*kaynak)
    except gorunum.GorunumHatasi as hata:
        gunluk.warning("GİB görünümü üretilemedi: belge %s (%s)", belge_id, hata)
        raise UygulamaHatasi(422, "gib_gorunumu_uretilemedi", "Faturanın şablonu uygulanamadı; standart görünümü kullanın") from None
    return HTMLResponse(sayfa, headers=gorunum.BASLIKLAR)
