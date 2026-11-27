"""
Dönem kuralları (T-17, K-20; saf): varsayılan fiş tarihi ve KDV dönemi belgeden, kapanmış ayda varsayılan yok (insan seçer);
fiş tarihi belgeden, KDV dönemi belge ayından önce olamaz; kapanmış aya kayıt yazılmaz; önceki yıl faturası uyarı verir ama
yazımı durdurmaz; ters kaydın tarihi aslından önce ve kapanmış ayda olamaz; aslın KDV dönemi kapanmışsa ters kayıt KDV düzeltmesi
diye insana düşer; bitmemiş ya da zaten kapalı ay kapatılamaz.
Kırılırsa: kayıt yanlış aya ya da beyan edilmiş aya sessizce düşer, ters kayıt kapanmış dönemin KDV'sini kendiliğinden değiştirir.
"""

from __future__ import annotations

from datetime import date

import pytest

from uygulama.donem import kurallar
from uygulama.hatalar import UygulamaHatasi

EKIM, KASIM = date(2026, 10, 1), date(2026, 11, 1)


def _hata(fonk, *args) -> UygulamaHatasi:
    with pytest.raises(UygulamaHatasi) as h:
        fonk(*args)
    return h.value


def test_varsayilanlar_belgeden_kapanmis_ayda_yok():
    assert kurallar.varsayilanlar(date(2026, 11, 5), None) == (date(2026, 11, 5), KASIM)
    assert kurallar.varsayilanlar(date(2026, 11, 5), EKIM) == (date(2026, 11, 5), KASIM), "belge ayı açık"
    assert kurallar.varsayilanlar(date(2026, 10, 31), EKIM) == (None, None), "kapanmış ay: program kendiliğinden kaydırmaz"
    assert kurallar.varsayilanlar(date(2026, 9, 2), EKIM) == (None, None)


def test_dogrula_sirasi_ve_kodlari():
    belge = date(2026, 10, 20)
    h = _hata(kurallar.dogrula, belge, date(2026, 10, 19), KASIM, None)
    assert (h.durum, h.kod, h.ek["alan"]) == (400, "fis_tarihi_belgeden_once", "fis_tarihi")
    h = _hata(kurallar.dogrula, belge, date(2026, 11, 2), date(2026, 9, 1), None)
    assert (h.durum, h.kod, h.ek["alan"]) == (400, "kdv_donemi_belgeden_once", "kdv_donemi")
    h = _hata(kurallar.dogrula, belge, date(2026, 10, 25), KASIM, EKIM)
    assert (h.durum, h.kod, h.ek["alan"], h.ek["kapanmis_ay"]) == (409, "donem_kapali", "fis_tarihi", "2026-10")
    h = _hata(kurallar.dogrula, belge, date(2026, 11, 2), EKIM, EKIM)
    assert (h.kod, h.ek["alan"]) == ("donem_kapali", "kdv_donemi"), "gider Kasım'a alınsa da KDV'si beyan edilmiş Ekim'e yazılamaz"
    assert kurallar.dogrula(belge, date(2026, 11, 2), KASIM, EKIM) == []
    assert kurallar.dogrula(belge, belge, EKIM, None) == []


def test_onceki_yil_faturasi_uyari_verir_durdurmaz():
    belge = date(2025, 12, 20)
    assert kurallar.dogrula(belge, date(2026, 1, 5), date(2026, 1, 1), date(2025, 12, 1)) == ["onceki_yil_faturasi"]
    assert kurallar.dogrula(belge, date(2026, 1, 5), date(2025, 12, 1), None) == ["onceki_yil_faturasi"], "gider yeni yılda: yine uyarı"
    assert kurallar.dogrula(belge, belge, date(2025, 12, 1), None) == []


def test_ters_tarihi_ve_kdv():
    asil = date(2026, 10, 10)
    h = _hata(kurallar.ters_tarihi_dogrula, asil, date(2026, 10, 9), None)
    assert (h.durum, h.kod) == (400, "fis_tarihi_asildan_once")
    h = _hata(kurallar.ters_tarihi_dogrula, asil, date(2026, 10, 20), EKIM)
    assert (h.durum, h.kod) == (409, "donem_kapali")
    kurallar.ters_tarihi_dogrula(asil, date(2026, 11, 3), EKIM)
    assert kurallar.ters_kdv(KASIM, EKIM) == (KASIM, False), "aslın KDV dönemi açık: aynı dönemde düzelir"
    assert kurallar.ters_kdv(EKIM, EKIM) == (None, True), "kapanmış dönem: KDV düzeltmesi insana"
    assert kurallar.ters_kdv(None, None) == (None, True), "T-17 öncesi kayıt: dönemi bilinmiyor, insana"


def test_kapatilabilir():
    bugun = date(2026, 11, 18)
    kurallar.kapatilabilir(EKIM, None, bugun)
    kurallar.kapatilabilir(EKIM, date(2026, 8, 1), bugun)
    h = _hata(kurallar.kapatilabilir, EKIM, EKIM, bugun)
    assert (h.durum, h.kod) == (409, "donem_zaten_kapali")
    h = _hata(kurallar.kapatilabilir, KASIM, EKIM, bugun)
    assert (h.durum, h.kod) == (400, "donem_bitmedi"), "ay bitmeden KDV beyan edilmez"


def test_ay_ve_gun_cozumleme():
    assert kurallar.ay_coz("2026-10", "ay") == EKIM and kurallar.ay_metni(EKIM) == "2026-10" and kurallar.ay_metni(None) is None
    assert kurallar.gun_coz("2026-10-05", "fis_tarihi") == date(2026, 10, 5)
    assert kurallar.onceki_ay(date(2026, 1, 1)) == date(2025, 12, 1) and kurallar.onceki_ay(EKIM) == date(2026, 9, 1)
    for kotu in ("2026-13", "2026-1", "10-2026", ""):
        assert _hata(kurallar.ay_coz, kotu, "ay").kod == "gecersiz_istek"
    for kotu in ("2026-02-30", "05.10.2026", "2026-10"):
        assert _hata(kurallar.gun_coz, kotu, "fis_tarihi").ek["alan"] == "fis_tarihi"
