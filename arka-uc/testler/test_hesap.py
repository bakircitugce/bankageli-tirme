"""
Şifre değiştirme (Hesabım) ve yöneticinin şifre sıfırlaması: mevcut şifre doğrulanır ve yanlışı kilide sayılır, zayıf ve aynı şifre
reddedilir, değişince eski şifre geçmez ve öteki oturumlar kapanır (bu oturum kalır), sıfırlanan kullanıcının oturumu düşer,
personel sıfırlayamaz, yönetici kendini buradan sıfırlayamaz, hepsi denetim kaydına. Kırılırsa: çalınan oturumla şifre denenir,
eski şifre çalışmaya devam eder ya da sıfırlanan hesap açık kalır.
"""

from __future__ import annotations

import psycopg
from fastapi.testclient import TestClient

from yardimci import BASLIK, YONETICI, YONETICI_SIFRE, calisan_uygulama, giris

YENI = "Yeni-Sifre-2026"
PERSONEL = {"kullanici_adi": "ayse", "ad_soyad": "Ayşe Yılmaz", "sifre": "Ayse-2026-gizli", "rol": "personel"}


def _degistir(istemci: TestClient, mevcut: str, yeni: str):
    return istemci.post("/api/hesap/sifre", json={"mevcut_sifre": mevcut, "yeni_sifre": yeni}, headers=BASLIK)


def test_sifre_degisir_eski_gecmez_oteki_oturumlar_kapanir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        with TestClient(istemci.app) as ikinci:
            assert giris(ikinci).status_code == 200
            cevap = _degistir(istemci, YONETICI_SIFRE, YENI)
            assert cevap.status_code == 200, cevap.text
            assert cevap.json() == {"degisti": True, "kapatilan_oturum": 1}
            assert istemci.get("/api/oturum").status_code == 200, "şifreyi değiştiren oturum açık kalır"
            assert ikinci.get("/api/oturum").status_code == 401, "öteki oturum kapanır"
            assert giris(ikinci, YONETICI, YONETICI_SIFRE).status_code == 401, "eski şifre geçmez"
            assert giris(ikinci, YONETICI, YENI).status_code == 200
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT kim, hedef FROM denetim_kaydi WHERE islem = 'sifre_degistir'").fetchone() == (YONETICI, YONETICI)


def test_dogrulamalar(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        yanlis = _degistir(istemci, "yanlis-sifre-1", YENI)
        assert yanlis.status_code == 400 and yanlis.json()["kod"] == "sifre_yanlis" and yanlis.json()["alan"] == "mevcut_sifre"
        zayif = _degistir(istemci, YONETICI_SIFRE, "12345678")
        assert zayif.json()["kod"] == "sifre_zayif" and zayif.json()["neden"] == "tek_tur" and zayif.json()["alan"] == "yeni_sifre"
        assert _degistir(istemci, YONETICI_SIFRE, YONETICI_SIFRE).json()["kod"] == "sifre_ayni"
        assert _degistir(istemci, YONETICI_SIFRE, YENI).status_code == 200
        with psycopg.connect(bos_veritabani) as bag:
            kaynaklar = [k for (k,) in bag.execute("SELECT kaynak FROM giris_denemeleri WHERE kullanici_adi = %s ORDER BY id", (YONETICI,)).fetchall()]
        assert sum(k.startswith("sifre") for k in kaynaklar) == 2, "yanlış mevcut şifre ve başarılı değişiklik deneme olarak kaydedilir"


def test_yanlis_mevcut_sifre_kilitler(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, kilit_esigi=3, kilit_suresi_dk=15) as istemci:
        for _ in range(3):
            assert _degistir(istemci, "yanlis-sifre-1", YENI).json()["kod"] == "sifre_yanlis"
        kilit = _degistir(istemci, YONETICI_SIFRE, YENI)
        assert kilit.status_code == 429 and kilit.json()["kod"] == "hesap_kilitli"
        with TestClient(istemci.app) as baska:
            assert giris(baska).status_code == 429, "kilit girişte de geçerli"


def test_yonetici_sifre_sifirlar_oturum_duser(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as yonetici:
        yeni = yonetici.post("/api/kullanicilar", json=PERSONEL, headers=BASLIK).json()
        with TestClient(yonetici.app) as ayse:
            assert giris(ayse, "ayse", PERSONEL["sifre"]).status_code == 200
            cevap = yonetici.post(f"/api/kullanicilar/{yeni['id']}/sifre", json={"yeni_sifre": YENI}, headers=BASLIK)
            assert cevap.status_code == 200 and cevap.json() == {"id": yeni["id"], "sifirlandi": True, "kapatilan_oturum": 1}
            assert ayse.get("/api/oturum").status_code == 401, "sıfırlanan kullanıcının oturumu düşer"
            assert giris(ayse, "ayse", PERSONEL["sifre"]).status_code == 401
            assert giris(ayse, "ayse", YENI).status_code == 200
            assert ayse.post(f"/api/kullanicilar/{yeni['id']}/sifre", json={"yeni_sifre": "Baska-2026-x"}, headers=BASLIK).status_code == 403, "personel sıfırlayamaz"
            # iç istemci kapanınca uygulamanın yaşam döngüsü de kapanır; kalan denetimler bu blokta
            ben = next(k["id"] for k in yonetici.get("/api/kullanicilar").json()["kullanicilar"] if k["kullanici_adi"] == YONETICI)
            assert yonetici.post(f"/api/kullanicilar/{ben}/sifre", json={"yeni_sifre": YENI}, headers=BASLIK).json()["kod"] == "kendi_hesabi"
            assert yonetici.post("/api/kullanicilar/00000000-0000-0000-0000-000000000000/sifre", json={"yeni_sifre": YENI}, headers=BASLIK).status_code == 404
            zayif = yonetici.post(f"/api/kullanicilar/{yeni['id']}/sifre", json={"yeni_sifre": "ayse"}, headers=BASLIK)
            assert zayif.json()["kod"] == "sifre_zayif" and zayif.json()["neden"] == "kisa"
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT kim, hedef FROM denetim_kaydi WHERE islem = 'sifre_sifirla'").fetchone() == (YONETICI, "ayse")
