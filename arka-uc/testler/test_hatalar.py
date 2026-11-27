"""
Tek hata biçimi. Kırılırsa: ekran sunucu hatasını sözlükten çözemez ya da beklenmeyen hatanın ayrıntısı kullanıcıya sızar.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from uygulama.ana import uygulama_olustur
from uygulama.ayarlar import Ayarlar
from uygulama.hatalar import UygulamaHatasi

AYAR = Ayarlar(veritabani_url="postgresql://x:y@localhost:1/yok")


def _uygulama():
    uyg = uygulama_olustur(AYAR, baglanti_dene=lambda _url: True, veritabani_hazirla=False)

    @uyg.get("/api/deneme/patla")
    def patla() -> dict[str, str]:
        raise RuntimeError("gizli ayrıntı: bağlantı dizesi")

    @uyg.get("/api/deneme/kodlu")
    def kodlu() -> dict[str, str]:
        raise UygulamaHatasi(409, "cakisma", "Aynı kayıt zaten var", alan="belgeNo")

    @uyg.get("/api/deneme/sayi")
    def sayi(adet: int) -> dict[str, int]:
        return {"adet": adet}

    return uyg


def test_bilinmeyen_adres_kodlu_404():
    with TestClient(_uygulama()) as istemci:
        cevap = istemci.get("/api/yok")
    assert cevap.status_code == 404
    assert cevap.json()["kod"] == "bulunamadi"


def test_bilinen_hata_kod_mesaj_ve_ek_alan_doner():
    with TestClient(_uygulama()) as istemci:
        cevap = istemci.get("/api/deneme/kodlu")
    assert cevap.status_code == 409
    assert cevap.json() == {"kod": "cakisma", "mesaj": "Aynı kayıt zaten var", "alan": "belgeNo"}


def test_beklenmeyen_hata_ayrinti_sizdirmaz():
    with TestClient(_uygulama(), raise_server_exceptions=False) as istemci:
        cevap = istemci.get("/api/deneme/patla")
    assert cevap.status_code == 500
    assert cevap.json() == {"kod": "ic_hata", "mesaj": "Beklenmeyen bir hata oluştu"}
    assert "gizli" not in cevap.text


def test_gecersiz_alan_422_ve_alan_adi():
    with TestClient(_uygulama()) as istemci:
        cevap = istemci.get("/api/deneme/sayi", params={"adet": "abc"})
    assert cevap.status_code == 422
    govde = cevap.json()
    assert govde["kod"] == "gecersiz_istek" and govde["alanlar"] == ["query.adet"]
