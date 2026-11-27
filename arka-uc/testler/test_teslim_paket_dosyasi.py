"""
Teslim paketinin paket dosyası (T-42, K-73; teslim/paket_dosyasi.py): geliştirme paketinin compose.yaml'ından türetilir — yapım blokları
(açıklama satırlarıyla) yok, Constat imajları sürümlü adlarla, hizmetler, birimler, bayraklar ve salt okunur kutular AYNEN, ad
constat-paket; sözleşme ekranı yalnız istenince açık; pakete girecek imajlar dosyadan okunur; geliştirme dosyasının düzeni değişirse (imaj
satırı yok ya da iki kez, ad yok) ya da sürüm imaj etiketi olamazsa türetme açık hata verir. Kurulum betiği (kur.ps1) aynı proje adını
kullanır.
Kırılırsa: müşteriye giden paket dosyası kaynak koddan imaj yapmaya çalışır (müşteride kaynak yok: kurulum durur), geliştirme paketinde
açılan yeni bir bayrak teslim paketinde sessizce kapalı kalır, salt okunur kutu kaybolur, müşterinin paketi geliştirme paketinin
verisine dokunur ya da kurulum betiği başka bir projeyi başlatır.
"""

from __future__ import annotations

import re

import pytest

from teslim_yardimci import KOK, teslim_modulu

pd = teslim_modulu("paket_dosyasi")
GELISTIRME = (KOK / "compose.yaml").read_text(encoding="utf-8")
SURUM = "0.1.0-20261123.0215"


def _hizmetler(metin: str) -> list[str]:
    bolum = metin.split("\nservices:\n", 1)[1].split("\nvolumes:\n", 1)[0]
    return re.findall(r"^  ([a-z-]+):\s*$", bolum, re.M)


def test_paket_dosyasi_yapimsiz_surumlu_ve_hizmetleri_ayni():
    paket = pd.paket_dosyasi(GELISTIRME, SURUM)
    assert re.search(r"^\s+build:", GELISTIRME, re.M), "deneme anlamlı: geliştirme dosyasında yapım blokları var"
    assert not re.search(r"^\s+build:", paket, re.M) and "dockerfile:" not in paket and ":yerel" not in paket
    assert "son aşama paket" not in paket, "yapım bloğunun açıklama satırları da gider"
    assert "\nname: constat-paket\n" in paket and "name: constat-uygulama" not in paket
    assert pd.imajlar(paket) == [f"constat-arka-uc:{SURUM}", "postgres:16-alpine", f"constat-kapi:{SURUM}"]
    assert _hizmetler(paket) == _hizmetler(GELISTIRME) == ["sirlar", "db", "kurulum", "yedek", "yedekci", "arka-uc", "kapi"]
    for hizmet in ("db", "kurulum", "yedekci", "arka-uc"):
        assert pd.ortam_anahtarlari(paket, hizmet) == pd.ortam_anahtarlari(GELISTIRME, hizmet), hizmet
    assert len(pd.ortam_anahtarlari(paket, "arka-uc")) >= 38, "arka ucun bütün bayrakları sayıldı"
    for satir in ("read_only: true", "- /tmp", "- /var/cache/nginx", '"127.0.0.1:5290:80"', "- ./yedekler:/yedekler", "veritabani: {}"):
        assert paket.count(satir) == GELISTIRME.count(satir) > 0, satir


def test_sozlesme_ekrani_yalniz_istenince_acik():
    assert 'SOZLESME: "false"' in pd.paket_dosyasi(GELISTIRME, SURUM)
    acik = pd.paket_dosyasi(GELISTIRME, SURUM, sozlesme=True)
    assert 'SOZLESME: "true"' in acik and 'SOZLESME: "false"' not in acik


@pytest.mark.parametrize(("bozulmus", "beklenen"), [
    (GELISTIRME.replace("  image: constat-arka-uc:yerel\n", ""), "constat-arka-uc:yerel' tek satır değil"),
    (GELISTIRME.replace("image: constat-kapi:yerel", "image: constat-kapi:yerel\n    labels: [image: constat-kapi:yerel]"), "tek satır değil"),
    (GELISTIRME.replace("name: constat-uygulama\n", ""), "'name:' yok"),
])
def test_duzeni_degisen_gelistirme_dosyasinda_acik_hata(bozulmus: str, beklenen: str):
    with pytest.raises(pd.PaketDosyasiHatasi, match=re.escape(beklenen)):
        pd.paket_dosyasi(bozulmus, SURUM)


@pytest.mark.parametrize("surum", ["", "0.1.0 deneme", "-0.1.0", "0.1.0/x", "a" * 64])
def test_imaj_etiketi_olamayan_surum_reddedilir(surum: str):
    with pytest.raises(pd.PaketDosyasiHatasi, match="sürüm imaj etiketi olamaz"):
        pd.paket_dosyasi(GELISTIRME, surum)


def test_kurulum_betigi_ayni_proje_adini_ve_kapiyi_kullanir():
    betik = (KOK / "teslim" / "calistir" / "kur.ps1").read_text(encoding="utf-8-sig")
    assert f"$Proje = '{pd.AD}'" in betik
    assert "$Adres = 'http://localhost:5290'" in betik and '"127.0.0.1:5290:80"' in GELISTIRME
