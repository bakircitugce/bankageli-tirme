"""
Dönem uçları (T-17, dönem kilidi): bayrak kapalıyken 404; ay kapatma (o ay ve öncesi), kapanacak aya düşen bekleyen belge varsa
önce sorulur (409 donemde_bekleyen_var, sayısıyla), onaylanınca kapanır; zaten kapalı / bitmemiş / geçersiz ay reddedilir; son
kapanan ayı yalnız yönetici gerekçeyle açar; olaylar (kim, ne zaman, gerekçe) ve denetim kaydı.
Kırılırsa: beyan edilmiş ay sessizce açılır ya da kapanır, personel dönemi açar, bekleyen işler habersiz kapanmış aya kalır.
"""

from __future__ import annotations

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.donem import kurallar, servis
from yardimci import BASLIK, calisan_uygulama, giris

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True}


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        yield istemci, m


def _kapat(istemci, m: str, ay: str, bekleyenle: bool = False):
    return istemci.post(f"/api/mukellefler/{m}/donem/kapat", json={"ay": ay, "bekleyenle": bekleyenle}, headers=BASLIK)


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, onay_kuyrugu=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["kayit_donemi"] is False
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.get(f"/api/mukellefler/{m}/donem").status_code == 404
        assert _kapat(istemci, m, "2026-08").status_code == 404
        assert istemci.post(f"/api/mukellefler/{m}/donem/ac", json={"gerekce": "deneme gerekçe"}, headers=BASLIK).status_code == 404


def test_kapat_bekleyeni_sorar_ac_yalniz_yonetici(ortam, bos_veritabani: str):
    istemci, m = ortam
    assert istemci.get("/api/oturum").json()["ozellikler"]["kayit_donemi"] is True
    bos = istemci.get(f"/api/mukellefler/{m}/donem").json()
    assert (bos["kapanmis_ay"], bos["olaylar"], bos["kapali_ayda_bekleyen"], bos["ters_kayit"], bos["kdv_duzeltmesi"]) == (None, [], 0, 0, 0)
    assert istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara="ABC2026000000001", tarih="2026-08-10"), headers=HAM).json()["oneri"] == 1
    soru = _kapat(istemci, m, "2026-08")
    assert (soru.status_code, soru.json()["kod"], soru.json()["sayi"]) == (409, "donemde_bekleyen_var", 1), "bekleyen iş varken habersiz kapanmaz"
    assert istemci.get(f"/api/mukellefler/{m}/donem").json()["kapanmis_ay"] is None, "soru hiçbir şey değiştirmez"
    kapandi = _kapat(istemci, m, "2026-08", bekleyenle=True)
    assert kapandi.status_code == 200, kapandi.text
    assert (kapandi.json()["kapanmis_ay"], kapandi.json()["kapali_ayda_bekleyen"]) == ("2026-08", 1)
    assert (_kapat(istemci, m, "2026-07").status_code, _kapat(istemci, m, "2026-07").json()["kod"]) == (409, "donem_zaten_kapali")
    bu_ay = kurallar.ay_metni(kurallar.ay_basi(servis.bugun()))
    assert _kapat(istemci, m, str(bu_ay)).json()["kod"] == "donem_bitmedi"
    assert _kapat(istemci, m, "2026-13").json()["kod"] == "gecersiz_istek"
    # Personel açamaz; yönetici gerekçeyle yalnız son kapanan ayı açar
    assert istemci.post("/api/kullanicilar", json={"kullanici_adi": "ayse", "ad_soyad": "Ayşe Örnek", "sifre": "Personel-Deneme-2026!", "rol": "personel"},
                        headers=BASLIK).status_code == 201
    yonetici_cerezi = dict(istemci.cookies)
    assert giris(istemci, "ayse", "Personel-Deneme-2026!").status_code == 200
    personel = istemci.post(f"/api/mukellefler/{m}/donem/ac", json={"gerekce": "yanlış kapatıldı"}, headers=BASLIK)
    assert (personel.status_code, personel.json()["kod"]) == (403, "yetki_yok")
    assert _kapat(istemci, m, "2026-09", bekleyenle=True).json()["kapanmis_ay"] == "2026-09", "personel ay kapatabilir"
    istemci.cookies.clear()
    istemci.cookies.update(yonetici_cerezi)
    assert istemci.post(f"/api/mukellefler/{m}/donem/ac", json={"gerekce": "kısa"}, headers=BASLIK).status_code == 422, "gerekçe zorunlu (≥ 5)"
    acildi = istemci.post(f"/api/mukellefler/{m}/donem/ac", json={"gerekce": "Eylül beyannamesi düzeltilecek"}, headers=BASLIK)
    assert acildi.status_code == 200, acildi.text
    durum = acildi.json()
    assert durum["kapanmis_ay"] == "2026-08", "yalnız son kapanan ay (Eylül) açıldı"
    assert [(o["islem"], o["onceki_ay"], o["yeni_ay"], o["kim"], o["gerekce"]) for o in durum["olaylar"]] == [
        ("ac", "2026-09", "2026-08", "yonetici", "Eylül beyannamesi düzeltilecek"), ("kapat", "2026-08", "2026-09", "ayse", ""), ("kapat", None, "2026-08", "yonetici", "")]
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT islem, count(*) FROM denetim_kaydi WHERE islem LIKE 'donem_%' GROUP BY islem ORDER BY islem").fetchall() == [("donem_ac", 1), ("donem_kapat", 2)]


def test_kapali_ay_yokken_acilamaz(ortam):
    istemci, m = ortam
    cevap = istemci.post(f"/api/mukellefler/{m}/donem/ac", json={"gerekce": "deneme gerekçe"}, headers=BASLIK)
    assert (cevap.status_code, cevap.json()["kod"]) == (409, "donem_acik")
