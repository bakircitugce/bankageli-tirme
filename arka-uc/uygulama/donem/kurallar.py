"""
Dönem kuralları (T-17, K-20) — saf, veritabanı yok. Kayıt üç tarih taşır (belge tarihi, fiş tarihi, giriş zamanı) ve bir KDV
dönemi. Fiş tarihi ve KDV dönemi varsayılan olarak belge tarihinden gelir; belge KAPANMIŞ aya düşüyorsa varsayılan yoktur:
program tarihi kendiliğinden kaydırmaz, insana sorar (altın kural). Kapanmış ay = KDV'si beyan edilmiş son ay; o ay ve
öncesi kapalıdır (aylar sırayla beyan edilir).

Doğrulama fail-closed: kapanmış aya kayıt yazılmaz (409 donem_kapali); fiş tarihi belge tarihinden, KDV dönemi belge ayından
önce olamaz (400). Fiş tarihi ya da KDV dönemi belgenin yılından sonraki yıla düşüyorsa kayıt yazılır ama "onceki_yil_faturasi"
uyarısı döner: maliyet hesabı (681 / 689) ve KDV indirim süresi müşavirin kararıdır; yasal süreler (VUK 219, KDVK 29/3)
resmi metinden doğrulanmadan koda sabitlenmez (K-20). Aylar API'de "YYYY-AA" metni, veritabanında ayın ilk günü.
"""

from __future__ import annotations

import re
from datetime import date

from ..hatalar import UygulamaHatasi

_AY = re.compile(r"^(\d{4})-(\d{2})$")
_GUN = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")


def ay_basi(tarih: date) -> date:
    return tarih.replace(day=1)


def ay_metni(ay: date | None) -> str | None:
    return f"{ay.year:04d}-{ay.month:02d}" if ay is not None else None


def ay_coz(metin: str, alan: str) -> date:
    """"2026-10" → 2026-10-01; geçersizse 400 gecersiz_istek (alanıyla)."""
    e = _AY.match(metin.strip())
    if not e or not 1 <= int(e.group(2)) <= 12:
        raise UygulamaHatasi(400, "gecersiz_istek", "Ay YYYY-AA biçiminde olmalı (örnek: 2026-10)", alan=alan)
    return date(int(e.group(1)), int(e.group(2)), 1)


def gun_coz(metin: str, alan: str) -> date:
    """"2026-10-05" → tarih; geçersizse 400 gecersiz_istek (alanıyla)."""
    e = _GUN.match(metin.strip())
    try:
        if e:
            return date(int(e.group(1)), int(e.group(2)), int(e.group(3)))
    except ValueError:
        pass
    raise UygulamaHatasi(400, "gecersiz_istek", "Tarih YYYY-AA-GG biçiminde olmalı (örnek: 2026-10-05)", alan=alan)


def onceki_ay(ay: date) -> date:
    return date(ay.year - 1, 12, 1) if ay.month == 1 else date(ay.year, ay.month - 1, 1)


def kapali_mi(tarih: date, kapanmis_ay: date | None) -> bool:
    return kapanmis_ay is not None and ay_basi(tarih) <= kapanmis_ay


def varsayilanlar(belge_tarihi: date, kapanmis_ay: date | None) -> tuple[date | None, date | None]:
    """(fiş tarihi, KDV dönemi) önerisi: belge ayı açıksa belgeden; kapanmışsa (None, None) — insan seçer."""
    if kapali_mi(belge_tarihi, kapanmis_ay):
        return None, None
    return belge_tarihi, ay_basi(belge_tarihi)


def dogrula(belge_tarihi: date, fis_tarihi: date, kdv_donemi: date, kapanmis_ay: date | None) -> list[str]:
    """Olağan kaydın tarihleri; ihlalde UygulamaHatasi. Yazmayı durdurmayan uyarı kodlarını döner."""
    if fis_tarihi < belge_tarihi:
        raise UygulamaHatasi(400, "fis_tarihi_belgeden_once", "Fiş tarihi belge tarihinden önce olamaz", alan="fis_tarihi",
                             belge_tarihi=belge_tarihi.isoformat())
    if kdv_donemi < ay_basi(belge_tarihi):
        raise UygulamaHatasi(400, "kdv_donemi_belgeden_once", "KDV dönemi belgenin ayından önce olamaz", alan="kdv_donemi",
                             belge_tarihi=belge_tarihi.isoformat())
    for alan, ay in (("fis_tarihi", ay_basi(fis_tarihi)), ("kdv_donemi", kdv_donemi)):
        if kapanmis_ay is not None and ay <= kapanmis_ay:
            raise UygulamaHatasi(409, "donem_kapali", "Seçilen ay kapanmış (KDV'si beyan edilmiş)", alan=alan, kapanmis_ay=ay_metni(kapanmis_ay))
    return ["onceki_yil_faturasi"] if max(fis_tarihi.year, kdv_donemi.year) > belge_tarihi.year else []


def ters_tarihi_dogrula(asil_fis_tarihi: date, fis_tarihi: date, kapanmis_ay: date | None) -> None:
    """Ters kaydın fiş tarihi: aslından önce olamaz (400), kapanmış aya düşemez (409)."""
    if fis_tarihi < asil_fis_tarihi:
        raise UygulamaHatasi(400, "fis_tarihi_asildan_once", "Ters kaydın tarihi asıl kaydın tarihinden önce olamaz", alan="fis_tarihi",
                             asil_fis_tarihi=asil_fis_tarihi.isoformat())
    if kapali_mi(fis_tarihi, kapanmis_ay):
        raise UygulamaHatasi(409, "donem_kapali", "Seçilen ay kapanmış (KDV'si beyan edilmiş)", alan="fis_tarihi", kapanmis_ay=ay_metni(kapanmis_ay))


def ters_kdv(asil_kdv_donemi: date | None, kapanmis_ay: date | None) -> tuple[date | None, bool]:
    """Ters kaydın KDV dönemi ve "KDV düzeltmesi gerekir" işareti. Aslın KDV dönemi açıksa aynı dönemde düzelir; kapanmışsa
    (ya da T-17 öncesi kayıt, dönemi bilinmiyorsa) ters kayıt yeni vergi olayı değildir: dönem boş kalır, insana düşer
    (düzeltme beyannamesi kararı müşavirin)."""
    if asil_kdv_donemi is None or (kapanmis_ay is not None and asil_kdv_donemi <= kapanmis_ay):
        return None, True
    return asil_kdv_donemi, False


def kapatilabilir(ay: date, kapanmis_ay: date | None, bugun: date) -> None:
    """Kapatılacak ay: kapanmış aydan sonra (409 donem_zaten_kapali) ve bitmiş olmalı (400 donem_bitmedi: KDV ay bitmeden beyan edilmez)."""
    if kapanmis_ay is not None and ay <= kapanmis_ay:
        raise UygulamaHatasi(409, "donem_zaten_kapali", "Bu ay zaten kapalı", alan="ay", kapanmis_ay=ay_metni(kapanmis_ay))
    if ay >= ay_basi(bugun):
        raise UygulamaHatasi(400, "donem_bitmedi", "Bitmemiş ay kapatılamaz", alan="ay")
