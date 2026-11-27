"""
Onay kuyruğu uçları (bayrak ONAY_KUYRUGU; kapalıyken 404):
  GET  /api/onay/kuyruk?durum=bekliyor&seviye=&mukellef_id=   → öneriler (belge ve mükellef özetiyle) + sayılar
  GET  /api/onay/sayilar?mukellef_id=                           → ölçüm: bekleyen, bugünkü ve toplam kararlar, kalibrasyon (K-8);
                                                                  mukellef_id verilirse yalnız o mükellef (T-32)
  POST /api/onay/{oneri_id}/onayla                              → öneri olduğu gibi kayda döner
  POST /api/onay/{oneri_id}/duzelt {satirlar}                   → düzeltilmiş satırlarla kayıt; kural adayı ve cari öğrenilir
  POST /api/onay/{oneri_id}/ertele                              → kuyruğun sonuna ("sonra")
  GET  /api/onay/kayitlar?mukellef_id=&aktarim_durumu=          → onaylanmış kayıtlar (T-8 aktarım bunları okur)
  POST /api/onay/kayitlar/{kayit_id}/ters {fis_tarihi, gerekce, yeniden_onaya} → ters kayıt (T-17; yalnız KAYIT_DONEMI açıkken)
Her karar denetim kaydına (onay_karar, onay_ertele, kayit_ters). Tutmayan kayıt yazılmaz (400 kayit_dengesiz); ikinci karar 409;
belgenin geçerli kaydı varken yenisi yazılmaz (409 kayit_var). T-17 (bayrak KAYIT_DONEMI): onayla / düzelt gövdesinde isteğe bağlı
fis_tarihi (YYYY-AA-GG) ve kdv_donemi (YYYY-AA); verilmezse belge tarihinden; belge kapanmış aya düşüyorsa seçilmeden yazılmaz
(409 donem_kapali); cevapta tarihler ve uyarılar (onceki_yil_faturasi). Kapalıyken T-17 alanları gövdelerde yok. T-25: planda
olmayan cari kodu başka karşı tarafa verilmişse kayıt yazılmaz (409 cari_kodu_baskasinda); ret denetim kaydında sayılır
(onay_cari_kodu_reddi; ayrı bağlantıyla, çünkü isteğin işlemi geri alınır). T-17 b: geç gelen alış faturasının kararından kural
öğrenilmez (bayraksız; onay/karar.py); GEC_FATURA açıkken müşavirin 689 seçimi hatırlanır ve süresi geçmiş KDV 191'de kalırsa cevapta
"sure_gecmis_kdv" uyarısı (önizleme ucu gec_api.py). T-26 b (K-61; TEVKIFAT_TABLOSU + TEVKIFAT_OGRENME): tevkifatlı belgenin kararında
cevapta ve denetimde "tevkifat" (kayıttan öğrenilen tevkifat hesapları) ve "yenilenen_oneri" (düzeltmeyle bir şey öğrenildiyse onay
bekleyen öteki tevkifatlı öneriler hemen yenilenir); tevkifatsız belgede bu alanlar yok. T-27 b (K-62; VERGI_OGRENME): KDV dışı vergili
belgede "vergi" (tür başına öğrenilen hesap; "ana" ise hesap kodu boş); yenileme ikisi için tektir (sayı "yenilenen_oneri").
"""

from __future__ import annotations

import logging
from datetime import date
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from .. import denetim
from ..donem import kurallar as donem_kurallari
from ..donem import servis as donem_servisi
from ..efatura import depo as belge_depo
from ..hatalar import UygulamaHatasi
from ..mukellef import depo as mukellef_depo
from ..mukellef.api import json_uyumlu
from ..oneri import plan_secici, tevkifat_ogrenme, vergi_ogrenme, yenile
from ..oneri import servis as oneri_servisi
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, gec_fatura, karar, ters_kayit

gunluk = logging.getLogger("constat.onay")
yonlendirici = APIRouter()
DURUMLAR = ("bekliyor", "onaylandi", "duzeltildi", "uygulanamaz")
AKTARIM_DURUMLARI = ("bekliyor", "aktarildi", "hata")


class Tarihler(BaseModel):
    fis_tarihi: str | None = Field(default=None, max_length=10)
    kdv_donemi: str | None = Field(default=None, max_length=7)


class Duzeltme(Tarihler):
    satirlar: list[dict[str, object]] = Field(min_length=1, max_length=50)


class TersKayit(BaseModel):
    fis_tarihi: str | None = Field(default=None, max_length=10)
    gerekce: str = Field(min_length=3, max_length=300)
    yeniden_onaya: bool = False


class TopluOnay(BaseModel):
    oneri_ids: list[UUID] = Field(min_length=1, max_length=100)


PANO_ALANLARI = ("kdv", "vade")  # T-53 (K-86): onay ekranının özetinde; PANO kapalıyken gövdede yok (kural 8)


def _pano_suz(govde: dict[str, object], pano: bool) -> dict[str, object]:
    if not pano:
        for alan in PANO_ALANLARI:
            govde.pop(alan, None)
    return govde


def _govde_ayi(satir: dict[str, object], t17: bool, pano: bool = False) -> dict[str, object]:
    """T-17 açıkken aylar "YYYY-AA"; kapalıyken T-17 alanları gövdede yok (kural 8). T-53: PANO kapalıyken kdv / vade de yok."""
    govde = _pano_suz(json_uyumlu(satir), pano)
    for alan in ("kapanmis_ay", "kdv_donemi"):
        if alan in satir:
            govde[alan] = donem_kurallari.ay_metni(satir[alan])  # type: ignore[arg-type]
    if not t17:
        for alan in (*depo.T17_ALANLARI, "kapanmis_ay"):
            # 🔴 "tur" kayıtta kayıt türü (olagan / ters, T-17 alanı) ama kuyrukta BELGE türü (efatura, z_raporu, banka): o atılmaz,
            # yoksa T-17 kapalıyken ekran Z raporunu ve banka fişini fatura sanıp ayrıntısını yanlış açar (T-9 c'de görüldü)
            if alan == "tur" and govde.get("tur") not in ("olagan", "ters"):
                continue
            govde.pop(alan, None)
    return govde


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.onay_kuyrugu:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _oneri(bag: psycopg.Connection, buro_id: UUID, oneri_id: UUID) -> dict[str, object]:
    satir = depo.oneri(bag, buro_id, oneri_id)
    if satir is None:
        raise UygulamaHatasi(404, "bulunamadi", "Öneri bulunamadı")
    return satir


def _reddi_say(istek: Request, oneri_id: UUID, hesap_kodu: str, kim: str, buro_id: UUID) -> None:
    """Cari kodu kapısının geri çevirdiği onay sayılabilsin (T-25; kural 22: "günlüğe yazıyoruz" yetmez). Reddedilen isteğin işlemi
    geri alınır; bu yüzden denetim satırı AYRI bağlantıyla yazılır. Yazılamazsa ret yine döner (kapı fail-closed kalır), günlüğe düşer."""
    try:
        with istek.app.state.havuz.connection(timeout=3) as ayri:
            denetim.yaz(ayri, "onay_cari_kodu_reddi", str(oneri_id), {"hesap_kodu": hesap_kodu}, kim=kim, buro_id=buro_id)
    except psycopg.Error:
        gunluk.warning("cari kodu reddi denetim kaydına yazılamadı (öneri %s)", oneri_id, exc_info=True)


def _gec_fatura_sonrasi(bag: psycopg.Connection, buro_id: UUID, oneri: dict[str, object], yeni_satirlar: list[dict[str, object]] | None,
                        gec: gec_fatura.Durum, uyarilar: list[str]) -> dict[str, object]:
    """T-17 b: müşavirin 689 seçimi hatırlanır (K-39 c); süresi geçmiş KDV 191'de kaldıysa uyarı (K-39 d). Denetim kaydına da girer (sayılır)."""
    eski = oneri["satirlar"]
    assert isinstance(eski, list)
    son = yeni_satirlar if yeni_satirlar is not None else eski
    secim = gec_fatura.hatirlanacak(eski, son, gec)
    if secim:
        mukellef_id = oneri["mukellef_id"]
        assert isinstance(mukellef_id, UUID)
        mukellef_depo.gec_fatura_hatirla(bag, buro_id, mukellef_id, secim)
    if gec_fatura.sure_gecmis_kdv(son, gec):
        uyarilar = [*uyarilar, "sure_gecmis_kdv"]
    return {"uyarilar": uyarilar, "gec_fatura": {"gider": gec.gider, "kdv": gec.kdv, "hatirlanan": secim}}


def _ogrenme_sonrasi(bag: psycopg.Connection, istek: Request, buro_id: UUID, oneri: dict[str, object], sonuc: dict[str, object]) -> dict[str, object]:
    """T-26 b (K-61) ve T-27 b (K-62): onaylanan kayıttan öğrenilen tevkifat ve KDV dışı vergi hesapları; düzeltmeyle bir şey öğrenildiyse
    onay bekleyen öteki ilgili öneriler hemen yenilenir — tek yenileme (müşavir aynı düzeltmeyi bir daha yapmasın). İlgisiz belgede alan yok."""
    ayar = istek.app.state.ayarlar
    mukellef_id, kayit_id, duzeltme = oneri["mukellef_id"], str(sonuc["kayit_id"]), sonuc["karar"] == "duzeltme"
    assert isinstance(mukellef_id, UUID)
    ek: dict[str, object] = {}
    tevkifat = vergi = False
    if ayar.tevkifat_tablosu and ayar.tevkifat_ogrenme:
        izler = tevkifat_ogrenme.yukle(bag, buro_id, mukellef_id, plan_secici.plan_yukle(bag, buro_id, mukellef_id)).kayit_izleri.get(kayit_id)
        if izler is not None:
            ek["tevkifat"], tevkifat = [iz.sozluk() for iz in izler], bool(izler) and duzeltme
    if ayar.vergi_ogrenme:
        izler = vergi_ogrenme.yukle(bag, buro_id, mukellef_id).kayit_izleri.get(kayit_id)
        if izler is not None:
            ek["vergi"], vergi = [iz.sozluk() for iz in izler], bool(izler) and duzeltme
    if ek:
        ek["yenilenen_oneri"] = (yenile.bekleyenleri_yenile(bag, ayar, buro_id, mukellef_id, yalniz_tevkifatli=tevkifat, yalniz_vergili=vergi)
                                 if tevkifat or vergi else 0)
    return ek


def _karar(istek: Request, bag: psycopg.Connection, oneri_id: UUID, yeni_satirlar: list[dict[str, object]] | None,
           govde: Tarihler | None) -> dict[str, object]:
    buro_id: UUID = istek.state.buro_id
    kim = istek.state.kullanici.kullanici_adi
    ayar = istek.app.state.ayarlar
    oneri = _oneri(bag, buro_id, oneri_id)
    if oneri["durum"] != "bekliyor":  # tarih denetiminden önce: kararlı öneride "dönem kapalı" değil "karar verilmiş" denir
        raise UygulamaHatasi(409, "karar_verilmis", "Bu öneri için karar verilmiş", oneri_durumu=str(oneri["durum"]))
    tarihler, ek = None, {}
    if ayar.kayit_donemi:
        mukellef_id, belge_tarihi = oneri["mukellef_id"], oneri["tarih"]
        assert isinstance(mukellef_id, UUID) and isinstance(belge_tarihi, date)
        fis, kdv, uyarilar = donem_servisi.kayit_tarihleri(bag, buro_id, mukellef_id, belge_tarihi, govde.fis_tarihi if govde else None,
                                                          govde.kdv_donemi if govde else None)
        tarihler, ek = (fis, kdv), {"fis_tarihi": fis.isoformat(), "kdv_donemi": donem_kurallari.ay_metni(kdv), "uyarilar": uyarilar}
    gec = gec_fatura.durum(oneri["tarih"], *tarihler) if tarihler and isinstance(oneri["tarih"], date) else None  # type: ignore[arg-type]
    gec_alis = gec is not None and gec.var and gec_fatura.alis_mi(oneri)
    try:
        sonuc = karar.karar_ver(bag, buro_id, oneri, kim, ayar.kural_etkinlesme_esigi, yeni_satirlar, tarihler, kural_ogren=not gec_alis)
    except UygulamaHatasi as hata:
        if hata.kod == "cari_kodu_baskasinda":
            _reddi_say(istek, oneri_id, str(hata.ek.get("hesap_kodu") or ""), kim, buro_id)
        raise
    if gec_alis and ayar.gec_fatura:
        assert gec is not None
        ek.update(_gec_fatura_sonrasi(bag, buro_id, oneri, yeni_satirlar, gec, list(ek.get("uyarilar") or [])))  # type: ignore[call-overload]
    ek.update(_ogrenme_sonrasi(bag, istek, buro_id, oneri, sonuc))
    sonuc.update(ek)
    ogrenilen = sonuc["ogrenilen"]
    assert isinstance(ogrenilen, dict)
    denetim.yaz(bag, "onay_karar", str(oneri_id), {"durum": sonuc["durum"], "karar": sonuc["karar"], "kayit_id": sonuc["kayit_id"], "belge_id": str(oneri["belge_id"]),
                                                   "kural": ogrenilen.get("kural"), "kural_durumu": ogrenilen.get("kural_durumu"), "cari": ogrenilen.get("cari"), **ek},
                kim=kim, buro_id=buro_id)
    sonuc["sayilar"] = json_uyumlu(depo.sayilar(bag, buro_id))
    return sonuc


@yonlendirici.get("/api/onay/kuyruk")
def kuyruk(istek: Request, durum: str = "bekliyor", seviye: str | None = None, mukellef_id: UUID | None = None,
           bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    if durum not in DURUMLAR:
        raise UygulamaHatasi(400, "gecersiz_istek", "durum geçersiz", alan="durum")
    if seviye is not None and seviye not in depo.SEVIYELER:
        raise UygulamaHatasi(400, "gecersiz_istek", "seviye geçersiz", alan="seviye")
    buro_id: UUID = istek.state.buro_id
    t17, pano = istek.app.state.ayarlar.kayit_donemi, istek.app.state.ayarlar.pano
    return {"oneriler": [_govde_ayi(o, t17, pano) for o in depo.kuyruk(bag, buro_id, durum, mukellef_id, seviye)],
            "sayilar": json_uyumlu(depo.sayilar(bag, buro_id))}


@yonlendirici.get("/api/onay/sayilar")
def sayilar(istek: Request, mukellef_id: UUID | None = None, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    return json_uyumlu(depo.sayilar(bag, istek.state.buro_id, mukellef_id))


@yonlendirici.post("/api/onay/{oneri_id}/onayla")
def onayla(oneri_id: UUID, istek: Request, govde: Tarihler | None = None, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    return _karar(istek, bag, oneri_id, None, govde)


@yonlendirici.post("/api/onay/toplu-onayla")
def toplu_onayla(govde: TopluOnay, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    """Birkaç 'Hazır' öneriyi tek seferde onaylar (olduğu gibi; düzeltme toplu yapılmaz). Her öğe KENDİ savepoint'inde tek-tek onay
    mantığından (_karar) geçer; fail-closed bir kapıya takılan (dengesiz, cari kodu başkasında, dönem kapalı, karar verilmiş) ATLANIR
    ve kod + mesajıyla raporlanır, ötekiler korunur. Yalnız TOPLU_ONAY açıkken (kapalıyken 404). Tek-tek onaydaki tüm güvenlik kapıları
    aynen geçerli — bu uç yeni muhasebe mantığı yazmaz, var olanı tek tek çağırır."""
    _bayrak(istek)
    if not istek.app.state.ayarlar.toplu_onay:
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    onaylanan: list[dict[str, object]] = []
    atlanan: list[dict[str, object]] = []
    gorulen: set[UUID] = set()
    for oneri_id in govde.oneri_ids:
        if oneri_id in gorulen:
            continue
        gorulen.add(oneri_id)
        try:
            with bag.transaction():  # savepoint: bu öğe takılırsa yalnız o geri alınır, ötekiler korunur
                sonuc = _karar(istek, bag, oneri_id, None, None)
            onaylanan.append({"oneri_id": str(oneri_id), "kayit_id": sonuc["kayit_id"], "durum": sonuc["durum"]})
        except UygulamaHatasi as hata:
            atlanan.append({"oneri_id": str(oneri_id), "kod": hata.kod, "mesaj": hata.mesaj})
    return {"onaylanan": onaylanan, "atlanan": atlanan, "sayilar": json_uyumlu(depo.sayilar(bag, buro_id))}


@yonlendirici.post("/api/onay/{oneri_id}/duzelt")
def duzelt(oneri_id: UUID, govde: Duzeltme, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    return _karar(istek, bag, oneri_id, govde.satirlar, govde)


@yonlendirici.post("/api/onay/{oneri_id}/ertele")
def ertele(oneri_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _oneri(bag, buro_id, oneri_id)
    if not depo.ertele(bag, buro_id, oneri_id):
        raise UygulamaHatasi(409, "karar_verilmis", "Karar verilmiş öneri ertelenemez")
    denetim.yaz(bag, "onay_ertele", str(oneri_id), {}, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return _pano_suz(json_uyumlu(_oneri(bag, buro_id, oneri_id)), istek.app.state.ayarlar.pano)


@yonlendirici.get("/api/onay/kayitlar")
def kayitlar(istek: Request, mukellef_id: UUID | None = None, aktarim_durumu: str | None = None, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    if aktarim_durumu is not None and aktarim_durumu not in AKTARIM_DURUMLARI:
        raise UygulamaHatasi(400, "gecersiz_istek", "aktarim_durumu geçersiz", alan="aktarim_durumu")
    t17 = istek.app.state.ayarlar.kayit_donemi
    return {"kayitlar": [_govde_ayi(k, t17) for k in depo.kayitlar(bag, istek.state.buro_id, mukellef_id, aktarim_durumu)]}


@yonlendirici.post("/api/onay/kayitlar/{kayit_id}/ters")
def ters(kayit_id: UUID, govde: TersKayit, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    """Ters kayıt; yeniden_onaya ise belge yeniden onaya gider (öneri yeniden üretilir; KAYIT_ONERISI gerekir)."""
    _bayrak(istek)
    ayar = istek.app.state.ayarlar
    if not ayar.kayit_donemi:
        raise UygulamaHatasi(404, "bulunamadi", "")
    if govde.yeniden_onaya and not ayar.kayit_onerisi:
        raise UygulamaHatasi(400, "gecersiz_istek", "Kayıt önerisi kapalıyken belge yeniden onaya gönderilemez", alan="yeniden_onaya")
    buro_id: UUID = istek.state.buro_id
    kim = istek.state.kullanici.kullanici_adi
    sonuc = ters_kayit.ters_cevir(bag, buro_id, kayit_id, kim, govde.fis_tarihi, govde.gerekce.strip())
    sonuc["oneri_id"] = None
    if govde.yeniden_onaya:
        mukellef_id, belge_id = UUID(str(sonuc["mukellef_id"])), UUID(str(sonuc["belge_id"]))
        kart = mukellef_depo.mukellef(bag, buro_id, mukellef_id) or {}
        belge = belge_depo.belge(bag, buro_id, mukellef_id, belge_id) or {}
        oneri_servisi.belge_icin_oneri(bag, buro_id, mukellef_id, belge, kart.get("nace_kodu"), defter_acik=ayar.defter_ice_aktarma,  # type: ignore[arg-type]
                                       alis_gecmisi_acik=ayar.alis_hesap_gecmisi, doviz_acik=ayar.dovizli_oneri, tevkifat_acik=ayar.tevkifat_tablosu,
                                       sektor_acik=ayar.sektor_siniflandirma, sabit_kiymet_sinirlari=ayar.sabit_kiymet_tablosu, iade_acik=ayar.iade_onerisi,
                                       tevkifat_ogrenme_acik=ayar.tevkifat_ogrenme, vergi_ogrenme_acik=ayar.vergi_ogrenme)
        satir = bag.execute("SELECT id FROM kayit_onerileri WHERE buro_id = %s AND belge_id = %s", (str(buro_id), str(belge_id))).fetchone()
        sonuc["oneri_id"] = str(satir[0]) if satir else None
    denetim.yaz(bag, "kayit_ters", str(kayit_id), {**sonuc, "gerekce": govde.gerekce.strip(), "yeniden_onaya": govde.yeniden_onaya}, kim=kim, buro_id=buro_id)
    return sonuc
