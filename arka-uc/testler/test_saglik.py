"""
Sağlık adresi ve fail-closed açılış. Kırılırsa: veritabanı çökmüşken uygulama "sağlıklı" der ya da şema kurulmamışken açılır.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from uygulama import __version__, goc
from uygulama.ana import AcilisHatasi, uygulama_olustur
from uygulama.ayarlar import Ayarlar
from yardimci import calisan_uygulama


def test_saglik_ok_sema_ve_surum_verir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        cevap = istemci.get("/api/saglik")
    assert cevap.status_code == 200
    govde = cevap.json()
    assert govde["durum"] == "ok" and govde["veritabani"] == "ok"
    assert govde["sema"] == len(goc.goclari_oku())
    assert govde["surum"] == __version__


def test_veritabani_yokken_503_kodlu():
    uyg = uygulama_olustur(Ayarlar(veritabani_url="postgresql://x:y@localhost:1/yok"), baglanti_dene=lambda _url: False, veritabani_hazirla=False)
    with TestClient(uyg) as istemci:
        cevap = istemci.get("/api/saglik")
    assert cevap.status_code == 503
    assert cevap.json() == {"kod": "veritabani_yok", "mesaj": "Veritabanına ulaşılamıyor"}


def test_sema_kurulmamissa_uygulama_acilmaz(bos_veritabani: str):
    """Kurulum adımı çalışmadan uygulama açılmaz; hata metni şifre taşımaz."""
    uyg = uygulama_olustur(Ayarlar(veritabani_url=bos_veritabani))
    with pytest.raises(AcilisHatasi, match="kurulmamış") as kayit:
        with TestClient(uyg):
            pass
    sifre = bos_veritabani.split(":")[2].split("@")[0]
    assert sifre not in str(kayit.value)
