"""
Mükellef kartı uçları: oluşturma ve doğrulamalar, liste/kart, mizan yükleme ve düzen, hesaplar, araç kartı, denetim kaydı.
Kırılırsa: yanlış kimlik numarası kaydedilir, mizan düzeni mükellefe yazılmaz ya da yazma denetim izi bırakmaz.
"""

from __future__ import annotations

from pathlib import Path

import psycopg
import pytest

from uygulama.kimlik import vkn_kontrol_hanesi
from uygulama.nace import yukleyici
from mizan_fikstur import mizan_calisma_kitabi
from nace_fikstur import nace_dosyasi
from yardimci import calisan_uygulama

BASLIK = {"X-Istek-Kaynagi": "constat-arayuz"}
HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
VKN = "385012345" + vkn_kontrol_hanesi("385012345")


@pytest.fixture
def istemci(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True) as i:
        with psycopg.connect(bos_veritabani) as bag:
            with bag.transaction():
                yukleyici.yukle(bag, yukleyici.oku(nace_dosyasi(tmp_path)), "2026.03")
        yield i


def _olustur(istemci, **ek):
    govde = {"unvan": "Örnek Gıda Ltd.", "vkn": VKN, "nace_kodu": "46.32.01", "defter_tipi": "bilanco", "program": "Luca", **ek}
    return istemci.post("/api/mukellefler", json=govde, headers=BASLIK)


def test_olustur_etiketle_ve_listele(istemci):
    cevap = _olustur(istemci)
    assert cevap.status_code == 201, cevap.text
    kart = cevap.json()
    assert kart["etiket"]["meslek_tanim"] == "Tavukçuluk" and kart["etiket"]["sektor_kodu"] == "D" and kart["kimlik_turu"] == "vkn"
    assert kart["duzen_var"] is False and kart["arac_sayisi"] == 0
    liste = istemci.get("/api/mukellefler", headers=BASLIK).json()["mukellefler"]
    assert [m["unvan"] for m in liste] == ["Örnek Gıda Ltd."]
    tek = istemci.get(f"/api/mukellefler/{kart['id']}", headers=BASLIK).json()
    assert tek["vkn"] == VKN and tek["araclar"] == []
    assert istemci.get("/api/mukellefler/00000000-0000-0000-0000-000000000000", headers=BASLIK).status_code == 404


def test_dogrulamalar(istemci):
    bozuk_vkn = VKN[:-1] + str((int(VKN[-1]) + 1) % 10)
    assert _olustur(istemci, vkn=bozuk_vkn).json()["kod"] == "kimlik_gecersiz"
    assert _olustur(istemci, nace_kodu="99.99.99").json()["kod"] == "nace_bulunamadi"
    assert _olustur(istemci, defter_tipi="defter").json()["kod"] == "gecersiz_istek"
    assert _olustur(istemci).status_code == 201
    tekrar = _olustur(istemci)
    assert tekrar.status_code == 409 and tekrar.json()["alan"] == "vkn"
    assert istemci.post("/api/mukellefler", json={"unvan": "x"}, headers=BASLIK).status_code == 422
    assert istemci.post("/api/mukellefler", json={"unvan": "Y Ltd", "vkn": VKN}).status_code == 403


def test_mizan_yukle_duzen_ve_hesaplar(istemci, bos_veritabani: str):
    mukellef_id = _olustur(istemci).json()["id"]
    cevap = istemci.post(f"/api/mukellefler/{mukellef_id}/mizan", content=mizan_calisma_kitabi(), headers=HAM)
    assert cevap.status_code == 200, cevap.text
    ozet = cevap.json()
    assert ozet["tutuyor"] is True and ozet["hesap_sayisi"] == ozet["kayit_sayisi"] > 40 and ozet["banka_sayisi"] == 5
    duzen = istemci.get(f"/api/mukellefler/{mukellef_id}/duzen", headers=BASLIK).json()
    assert duzen["kaynak_dosya"] == "mizan.xlsx" and duzen["cozum"]["maliyet_secenegi"] == "7A" and duzen["baslangic"] == "2026-01-01"
    bankalar = istemci.get(f"/api/mukellefler/{mukellef_id}/hesaplar", params={"yaprak": "true", "kok": "102"}, headers=BASLIK).json()["hesaplar"]
    assert len(bankalar) == 5 and bankalar[0]["borc"] == "500000.00"
    assert istemci.get(f"/api/mukellefler/{mukellef_id}", headers=BASLIK).json()["duzen_var"] is True
    # ikinci yükleme öncekini değiştirir, çoğaltmaz
    istemci.post(f"/api/mukellefler/{mukellef_id}/mizan", content=mizan_calisma_kitabi(), headers=HAM)
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM mukellef_hesaplari").fetchone()[0] == ozet["hesap_sayisi"]
        assert bag.execute("SELECT count(*) FROM mukellef_duzenleri").fetchone()[0] == 1


def test_duzen_yoksa_404_ve_bozuk_dosya_400(istemci):
    mukellef_id = _olustur(istemci).json()["id"]
    assert istemci.get(f"/api/mukellefler/{mukellef_id}/duzen", headers=BASLIK).json()["kod"] == "duzen_yok"
    assert istemci.post(f"/api/mukellefler/{mukellef_id}/mizan", content=b"excel degil", headers=HAM).json()["kod"] == "mizan_okunamadi"


def test_arac_karti(istemci):
    mukellef_id = _olustur(istemci).json()["id"]
    cevap = istemci.post(f"/api/mukellefler/{mukellef_id}/araclar", json={"plaka": "34 abc 123", "tur": "binek"}, headers=BASLIK)
    assert cevap.status_code == 201 and cevap.json()["plaka"] == "34ABC123"
    assert istemci.post(f"/api/mukellefler/{mukellef_id}/araclar", json={"plaka": "34 abc 123", "tur": "ticari"}, headers=BASLIK).status_code == 409
    assert istemci.post(f"/api/mukellefler/{mukellef_id}/araclar", json={"plaka": "ABCDE12", "tur": "binek"}, headers=BASLIK).json()["kod"] == "plaka_gecersiz"
    assert istemci.post(f"/api/mukellefler/{mukellef_id}/araclar", json={"plaka": "06XY42", "tur": "kamyon"}, headers=BASLIK).json()["alan"] == "tur"
    araclar = istemci.get(f"/api/mukellefler/{mukellef_id}/araclar", headers=BASLIK).json()["araclar"]
    assert [a["plaka"] for a in araclar] == ["34ABC123"]


def test_her_yazma_denetim_kaydina_gider(istemci, bos_veritabani: str):
    mukellef_id = _olustur(istemci).json()["id"]
    istemci.post(f"/api/mukellefler/{mukellef_id}/mizan", content=mizan_calisma_kitabi(), headers=HAM)
    istemci.post(f"/api/mukellefler/{mukellef_id}/araclar", json={"plaka": "34ABC123", "tur": "binek"}, headers=BASLIK)
    with psycopg.connect(bos_veritabani) as bag:
        islemler = [s[0] for s in bag.execute("SELECT islem FROM denetim_kaydi ORDER BY id").fetchall()]
    assert islemler == ["giris", "mukellef_olustur", "mizan_yukle", "arac_ekle"]


def test_bayrak_kapaliyken_mizan_yukleme_yok(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani) as istemci:
        with psycopg.connect(bos_veritabani) as bag:
            with bag.transaction():
                yukleyici.yukle(bag, yukleyici.oku(nace_dosyasi(tmp_path)), "2026.03")
        mukellef_id = _olustur(istemci).json()["id"]
        assert istemci.post(f"/api/mukellefler/{mukellef_id}/mizan", content=mizan_calisma_kitabi(), headers=HAM).status_code == 404
