"""
Oturum — giriş/çıkış uçları, çerez, oturum doğrulama bağımlılıkları (gecerli_kullanici, rol_gerekli).

Belirteç rastgele (32 bayt), çerezde HttpOnly + SameSite=Lax (+ Secure, OTURUM_CEREZ_GUVENLI), veritabanında yalnız sha256 özeti.
Süre kayan: erişildikçe uzar (dakikada en çok bir kez yazılır). Yanlış şifre ve var olmayan kullanıcı aynı cevabı alır
(giris_hatali) ve aynı sürede (sahte özetle karşılaştırma); ardışık başarısız deneme kilitler (giris_denemesi.py).
Başarısız deneme kaydı hata fırlatılmadan ÖNCE kaydedilir (bağlantı hatada geri alınır).
T-31 (bayrak SOZLESME): açılış sözleşmesi — oturumda bu sürümün kabulü yoksa gecerli_kullanici 403 sozlesme_kabul_edilmedi verir; bütün
veri uçları (yalıtımlı bağlantı, rol) bu kapıdan geçer. Kapısız olan yalnız oturum bilgisi ve sözleşmenin kendi uçları
(gecerli_kullanici_kapisiz). Kabul oturum başına: her girişte yeniden sorulur.
T-31 2. parça: lisans kapısı (lisans/kapi.py) sözleşmeden ÖNCE gelir — teslim paketinde her zaman, geliştirmede LISANS_ZORUNLU açıkken
lisans geçerli değilse 403 lisans_gecersiz. Lisans uçları da kapısızdır (yönetici anahtarı ancak böyle girer).
"""

from __future__ import annotations

import hashlib
import secrets
from collections.abc import Callable
from uuid import UUID

import psycopg
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, Field

from . import denetim, giris_denemesi, kullanicilar, sifre, sozlesme_metni
from .hatalar import UygulamaHatasi
from .ayarlar import Ayarlar
from .kullanicilar import Kullanici
from .lisans import kapi as lisans_kapisi
from .veritabani import BAGLANTI

CEREZ_ADI = "constat_oturum"
yonlendirici = APIRouter()


class GirisGovdesi(BaseModel):
    kullanici_adi: str = Field(min_length=1, max_length=80)
    sifre: str = Field(min_length=1, max_length=200)


def belirtec_ozeti(belirtec: str) -> str:
    return hashlib.sha256(belirtec.encode("utf-8")).hexdigest()


def oturum_ac(bag: psycopg.Connection, kullanici_id: UUID, sure_dk: int, istemci: str) -> str:
    belirtec = secrets.token_urlsafe(32)
    bag.execute(
        "INSERT INTO oturumlar (belirtec_ozeti, kullanici_id, biter, istemci) VALUES (%s, %s, now() + make_interval(mins => %s), %s)",
        (belirtec_ozeti(belirtec), str(kullanici_id), sure_dk, istemci[:200]),
    )
    return belirtec


def oturumdan_kullanici(bag: psycopg.Connection, belirtec: str, sure_dk: int) -> Kullanici | None:
    """Belirteç canlı bir oturuma ve etkin bir kullanıcıya aitse kullanıcı; süreyi kaydırır."""
    bilgi = oturum_bilgisi(bag, belirtec, sure_dk)
    return bilgi[0] if bilgi else None


def oturum_bilgisi(bag: psycopg.Connection, belirtec: str, sure_dk: int) -> tuple[Kullanici, str | None] | None:
    """(kullanıcı, bu oturumda kabul edilen sözleşme sürümü); oturum canlı değilse None. Süreyi kaydırır."""
    ozet = belirtec_ozeti(belirtec)
    satir = bag.execute(
        "SELECT k.id, k.buro_id, k.kullanici_adi, k.ad_soyad, k.rol, k.etkin, o.sozlesme_surumu FROM oturumlar o JOIN kullanicilar k "
        "ON k.id = o.kullanici_id WHERE o.belirtec_ozeti = %s AND o.cikis IS NULL AND o.biter > now() AND k.etkin",
        (ozet,),
    ).fetchone()
    if satir is None:
        return None
    bag.execute(
        "UPDATE oturumlar SET son_erisim = now(), biter = now() + make_interval(mins => %s) WHERE belirtec_ozeti = %s AND son_erisim < now() - interval '1 minute'",
        (sure_dk, ozet),
    )
    return Kullanici(satir[0], satir[1], satir[2], satir[3], satir[4], satir[5]), satir[6]


def sozlesme_kabul_yaz(bag: psycopg.Connection, belirtec: str, surum: str) -> None:
    bag.execute("UPDATE oturumlar SET sozlesme_surumu = %s, sozlesme_zamani = now() WHERE belirtec_ozeti = %s", (surum, belirtec_ozeti(belirtec)))


def oturum_kapat(bag: psycopg.Connection, belirtec: str) -> None:
    bag.execute("UPDATE oturumlar SET cikis = now() WHERE belirtec_ozeti = %s AND cikis IS NULL", (belirtec_ozeti(belirtec),))


def gecerli_kullanici(istek: Request) -> Kullanici:
    """Çerezdeki oturumun kullanıcısı; yoksa 401 oturum_yok. 🔴 T-31: lisans zorunluyken geçerli değilse 403 lisans_gecersiz; sözleşme
    bayrağı açıksa ve bu oturum güncel sürümü kabul etmediyse 403 sozlesme_kabul_edilmedi — ikisi olmadan hiçbir veri ucu açılmaz."""
    kullanici = gecerli_kullanici_kapisiz(istek)
    lisans_kapisi.kapi(istek)
    if istek.app.state.ayarlar.sozlesme and getattr(istek.state, "sozlesme_surumu", None) != sozlesme_metni.SURUM:
        raise UygulamaHatasi(403, "sozlesme_kabul_edilmedi", "Kullanım sözleşmesi kabul edilmeden program kullanılamaz")
    return kullanici


def gecerli_kullanici_kapisiz(istek: Request) -> Kullanici:
    """Çerezdeki oturumun kullanıcısı, sözleşme kapısı olmadan (yalnız oturum bilgisi ve sözleşme uçları). İstek boyunca
    istek.state.kullanici ve istek.state.sozlesme_surumu'nda tutulur."""
    onbellek = getattr(istek.state, "kullanici", None)
    if onbellek is not None:
        return onbellek
    belirtec = istek.cookies.get(CEREZ_ADI)
    if not belirtec:
        raise UygulamaHatasi(401, "oturum_yok", "Oturum bulunamadı")
    havuz = istek.app.state.havuz
    if havuz is None:
        raise UygulamaHatasi(503, "veritabani_yok", "Veritabanı hazır değil")
    with havuz.connection() as bag:
        bilgi = oturum_bilgisi(bag, belirtec, istek.app.state.ayarlar.oturum_suresi_dk)
    if bilgi is None:
        raise UygulamaHatasi(401, "oturum_yok", "Oturum bulunamadı")
    istek.state.kullanici, istek.state.sozlesme_surumu = bilgi
    return bilgi[0]


def rol_gerekli(*roller: str) -> Callable[..., Kullanici]:
    def bagimlilik(kullanici: Kullanici = Depends(gecerli_kullanici)) -> Kullanici:
        if kullanici.rol not in roller:
            raise UygulamaHatasi(403, "yetki_yok", "Bu işlem için yetkiniz yok")
        return kullanici

    return bagimlilik


def _govde(bag: psycopg.Connection, kullanici: Kullanici, ayar: Ayarlar, sozlesme_surumu: str | None = None,
           lisans: dict[str, object] | None = None) -> dict[str, object]:
    """Oturum gövdesi: kişi, büro ve açık özellikler (ekran bayrağı kapalı özelliğin bölümünü hiç çizmez; kural 8). T-31: sözleşme
    bayrağı açıksa "sozlesme": {"gerekli": bu oturum güncel sürümü kabul etmedi mi} — kapalıyken alan yok; lisans zorunluysa "lisans":
    {gecerli, neden, kalan_gun, uyari} (lisans_kapisi.ozet) — zorunlu değilse alan yok."""
    buro = bag.execute("SELECT ad FROM burolar WHERE id = %s", (str(kullanici.buro_id),)).fetchone()
    ek: dict[str, object] = {"sozlesme": {"gerekli": sozlesme_surumu != sozlesme_metni.SURUM}} if ayar.sozlesme else {}
    if lisans is not None:
        ek["lisans"] = lisans
    return {**ek, "kullanici_adi": kullanici.kullanici_adi, "ad_soyad": kullanici.ad_soyad, "rol": kullanici.rol,
            "buro": {"id": str(kullanici.buro_id), "ad": buro[0] if buro else ""},
            "ozellikler": {"mizan_ice_aktarma": ayar.mizan_ice_aktarma, "efatura_okuma": ayar.efatura_okuma, "kayit_onerisi": ayar.kayit_onerisi,
                           "onay_kuyrugu": ayar.onay_kuyrugu, "ekstre_okuma": ayar.ekstre_okuma, "ekstre_pdf": ayar.ekstre_pdf,
                           "banka_eslestirme": ayar.banka_eslestirme, "defter_ice_aktarma": ayar.defter_ice_aktarma,
                           "kayit_donemi": ayar.kayit_donemi, "luca_aktarim": ayar.luca_aktarim,
                           "z_raporu_okuma": ayar.z_raporu_okuma, "defter_raporlari": ayar.defter_raporlari,
                           "gelir_tablosu": ayar.gelir_tablosu and ayar.defter_raporlari,
                           "bilanco": ayar.bilanco and ayar.defter_raporlari,
                           "alis_hesap_gecmisi": ayar.alis_hesap_gecmisi,
                           "dovizli_oneri": ayar.dovizli_oneri,
                           "banka_cari_eslestirme": ayar.banka_cari_eslestirme, "banka_elle_cari": ayar.banka_elle_cari, "banka_karsi_hesap": ayar.banka_karsi_hesap,
                           "banka_kesinti_hesabi": ayar.banka_kesinti_hesabi,
                           "olcum_panosu": ayar.olcum_panosu, "hesap_plani_defterden": ayar.hesap_plani_defterden,
                           "sektor_siniflandirma": ayar.sektor_siniflandirma, "banka_fisi": ayar.banka_fisi, "tevkifat_ogrenme": ayar.tevkifat_ogrenme, "vergi_ogrenme": ayar.vergi_ogrenme,
                           "gec_fatura": ayar.gec_fatura, "yedekler": ayar.yedekler, "tek_yukleme": ayar.tek_yukleme, "toplu_yukleme": ayar.toplu_yukleme, "isleme_merkezi": ayar.isleme_merkezi, "toplu_onay": ayar.toplu_onay and ayar.onay_kuyrugu, "pano": ayar.pano,
                           "bugun_yapilacaklar": ayar.bugun_yapilacaklar, "ogrenilenler": ayar.ogrenilenler,
                           # T-38 deneme: KDV durumu sayfası — ucun kendi koşuluyla açık (KDV_DURUMU + KAYIT_DONEMI + ONAY_KUYRUGU):
                           # menüdeki düğme 404 veren sayfaya götürmesin
                           "kdv_durumu": ayar.kdv_durumu and ayar.kayit_donemi and ayar.onay_kuyrugu}}


@yonlendirici.post("/api/oturum/giris")
def giris(govde: GirisGovdesi, istek: Request, yanit: Response, bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    ad = govde.kullanici_adi.strip().lower()
    kaynak = istek.client.host if istek.client else ""
    kalan = giris_denemesi.kilit_kalan_dk(bag, ad, ayar.kilit_esigi, ayar.kilit_suresi_dk)
    if kalan:
        raise UygulamaHatasi(429, "hesap_kilitli", "Çok fazla başarısız deneme; hesap geçici olarak kilitli", kalan_dk=kalan)
    bulunan = kullanicilar.kullanici_ve_ozet(bag, ad)
    dogru = sifre.dogru_mu(govde.sifre, bulunan[1] if bulunan else None)
    if bulunan is None or not dogru or not bulunan[0].etkin:
        giris_denemesi.kaydet(bag, ad, False, kaynak)
        bag.commit()  # hata fırlatılınca bağlantı geri alınır; deneme kaydı kalmalı
        kalan = giris_denemesi.kilit_kalan_dk(bag, ad, ayar.kilit_esigi, ayar.kilit_suresi_dk)
        if kalan:
            raise UygulamaHatasi(429, "hesap_kilitli", "Çok fazla başarısız deneme; hesap geçici olarak kilitli", kalan_dk=kalan)
        raise UygulamaHatasi(401, "giris_hatali", "Kullanıcı adı ya da şifre yanlış")
    kullanici = bulunan[0]
    giris_denemesi.kaydet(bag, ad, True, kaynak)
    kullanicilar.son_girisi_yaz(bag, kullanici.id)
    belirtec = oturum_ac(bag, kullanici.id, ayar.oturum_suresi_dk, istek.headers.get("user-agent", ""))
    denetim.yaz(bag, "giris", kullanici.kullanici_adi, {"kaynak": kaynak}, kim=kullanici.kullanici_adi, buro_id=kullanici.buro_id)
    yanit.set_cookie(CEREZ_ADI, belirtec, max_age=ayar.oturum_suresi_dk * 60, httponly=True, samesite="lax", secure=ayar.cerez_guvenli, path="/")
    return _govde(bag, kullanici, ayar, lisans=lisans_kapisi.ozet(istek))


@yonlendirici.post("/api/oturum/cikis")
def cikis(istek: Request, yanit: Response, bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    belirtec = istek.cookies.get(CEREZ_ADI)
    if belirtec:
        kullanici = oturumdan_kullanici(bag, belirtec, istek.app.state.ayarlar.oturum_suresi_dk)
        oturum_kapat(bag, belirtec)
        if kullanici is not None:
            denetim.yaz(bag, "cikis", kullanici.kullanici_adi, {}, kim=kullanici.kullanici_adi, buro_id=kullanici.buro_id)
    yanit.delete_cookie(CEREZ_ADI, path="/")
    return {"cikis": True}


@yonlendirici.get("/api/oturum")
def oturum(istek: Request, kullanici: Kullanici = Depends(gecerli_kullanici_kapisiz), bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    return _govde(bag, kullanici, istek.app.state.ayarlar, istek.state.sozlesme_surumu, lisans_kapisi.ozet(istek))
