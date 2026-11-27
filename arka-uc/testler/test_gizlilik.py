"""Şifre ayıklama. Kırılırsa: bozuk bağlantı adresindeki şifre hata mesajıyla günlüğe düşer."""

from __future__ import annotations

from uygulama.gizlilik import gizli_ayikla


def test_adresteki_sifre_metinden_silinir():
    url = "postgresql://constat:Cok-Gizli-123@localhost:5490/constat"
    metin = f'bağlanılamadı: {url} (password=Cok-Gizli-123)'
    sonuc = gizli_ayikla(metin, url)
    assert "Cok-Gizli-123" not in sonuc
    assert "***" in sonuc


def test_adres_verilmese_de_kalip_yakalanir():
    sonuc = gizli_ayikla("conn postgresql://a:sifre@h/d password=sifre")
    assert "sifre" not in sonuc
