"""
Ayar okuma ve .env yükleme. Kırılırsa: uygulama eksik ayarla sessizce açılır ya da kapalı başlaması gereken bir
özellik açık başlar (kararlar K-9).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from uygulama import ortam
from uygulama.ayarlar import AyarEksik, ayarlari_oku

URL = "postgresql://k:s@localhost:5490/constat"


def test_veritabani_adresi_zorunlu():
    """Adres yoksa açık hata; varsayılan adresle sessizce çalışmaz."""
    with pytest.raises(AyarEksik, match="VERITABANI_URL"):
        ayarlari_oku({})


def test_yeni_ozellik_bayragi_kapali_baslar():
    """Bayrak verilmemişse özellik kapalıdır."""
    assert ayarlari_oku({"VERITABANI_URL": URL}).mizan_ice_aktarma is False


@pytest.mark.parametrize("deger", ["true", "1", "evet", "TRUE", " Evet "])
def test_bayrak_evet_degerleriyle_acilir(deger: str):
    assert ayarlari_oku({"VERITABANI_URL": URL, "MIZAN_ICE_AKTARMA": deger}).mizan_ice_aktarma is True


@pytest.mark.parametrize("deger", ["false", "0", "hayir", "hayır", ""])
def test_bayrak_hayir_degerleriyle_kapali(deger: str):
    assert ayarlari_oku({"VERITABANI_URL": URL, "MIZAN_ICE_AKTARMA": deger}).mizan_ice_aktarma is False


def test_bayrakta_gecersiz_deger_acik_hata():
    """'belki' gibi bir değer sessizce kapalı sayılmaz; açılış durur."""
    with pytest.raises(AyarEksik, match="MIZAN_ICE_AKTARMA"):
        ayarlari_oku({"VERITABANI_URL": URL, "MIZAN_ICE_AKTARMA": "belki"})


def test_env_dosyasi_ortami_doldurur_ama_var_olani_ezmez(tmp_path: Path):
    """Yorum ve boş satır atlanır, tırnak kaldırılır; ortamda zaten olan değişken dosyadan üstündür."""
    dosya = tmp_path / ".env"
    dosya.write_text('# yorum\n\nVERITABANI_URL="postgresql://a:b@c/d"\nMIZAN_ICE_AKTARMA=true\nZATEN=dosyadaki\n', encoding="utf-8")
    hedef = {"ZATEN": "ortamdaki"}
    assert ortam.env_dosyasini_yukle(dosya, hedef) == 2
    assert hedef == {"ZATEN": "ortamdaki", "VERITABANI_URL": "postgresql://a:b@c/d", "MIZAN_ICE_AKTARMA": "true"}


def test_env_dosyasi_yoksa_sessizce_sifir(tmp_path: Path):
    assert ortam.env_dosyasini_yukle(tmp_path / "yok.env", {}) == 0
