"""Yönetim uçları: kullanıcı ekleme ve doğrulamaları, liste, rol yetkisi, kendini kapatamama. Kırılırsa: personel kullanıcı açar ya da zayıf şifre girer."""

from __future__ import annotations

from fastapi.testclient import TestClient

from yardimci import BASLIK, calisan_uygulama, giris

PERSONEL = {"kullanici_adi": "Ayse.Y", "ad_soyad": "Ayşe Yılmaz", "sifre": "Ayse-2026-gizli", "rol": "personel"}


def test_yonetici_kullanici_acar_listeler(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        cevap = istemci.post("/api/kullanicilar", json=PERSONEL, headers=BASLIK)
        assert cevap.status_code == 201 and cevap.json()["kullanici_adi"] == "ayse.y" and cevap.json()["etkin"] is True
        assert "sifre" not in cevap.text.lower()
        liste = istemci.get("/api/kullanicilar").json()["kullanicilar"]
        assert [k["kullanici_adi"] for k in liste] == ["ayse.y", "yonetici"]


def test_dogrulamalar(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.post("/api/kullanicilar", json={**PERSONEL, "sifre": "12345678"}, headers=BASLIK).json() == {
            "kod": "sifre_zayif", "mesaj": "Şifre en az 8 karakter, harf ve rakam karışık, kullanıcı adından farklı olmalı", "alan": "sifre", "neden": "tek_tur"}
        assert istemci.post("/api/kullanicilar", json={**PERSONEL, "kullanici_adi": "Ayşe Y"}, headers=BASLIK).json()["alan"] == "kullanici_adi"
        assert istemci.post("/api/kullanicilar", json={**PERSONEL, "rol": "patron"}, headers=BASLIK).json()["alan"] == "rol"
        assert istemci.post("/api/kullanicilar", json=PERSONEL, headers=BASLIK).status_code == 201
        tekrar = istemci.post("/api/kullanicilar", json=PERSONEL, headers=BASLIK)
        assert tekrar.status_code == 409 and tekrar.json()["alan"] == "kullanici_adi"


def test_personel_yonetim_uclarina_giremez(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as yonetici:
        yonetici.post("/api/kullanicilar", json=PERSONEL, headers=BASLIK)
        with TestClient(yonetici.app) as personel:
            assert giris(personel, "ayse.y", PERSONEL["sifre"]).status_code == 200
            assert personel.get("/api/kullanicilar").json() == {"kod": "yetki_yok", "mesaj": "Bu işlem için yetkiniz yok"}
            assert personel.post("/api/kullanicilar", json={**PERSONEL, "kullanici_adi": "b"}, headers=BASLIK).status_code == 403
            assert personel.get("/api/mukellefler").status_code == 200, "personel büronun verisini görür"


def test_kendini_kapatamaz_bilinmeyen_404(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        ben = istemci.get("/api/kullanicilar").json()["kullanicilar"][0]["id"]
        assert istemci.post(f"/api/kullanicilar/{ben}/pasif", headers=BASLIK).json()["kod"] == "kendi_hesabi"
        assert istemci.post("/api/kullanicilar/00000000-0000-0000-0000-000000000000/pasif", headers=BASLIK).status_code == 404
