"""Metin yardımcıları: Türkçe küçültme, hukuki eklerin atılması, ad benzerliği, kalem kategorisi, ilk harf. Kırılırsa: cari yanlış eşleşir ya da kategori kaçar."""

from __future__ import annotations

from decimal import Decimal

from uygulama.oneri.metin import benzerlik, ilk_harf, kategori, kelimeler, kucult


def test_kucult_turkce():
    assert kucult("ARI YEM SAN. LTD.") == "arı yem san. ltd."
    assert kucult("İSTANBUL Iğdır") == "istanbul ığdır"


def test_kelimeler_hukuki_ekleri_atar():
    assert kelimeler("Yıldız Yem San. ve Tic. A.Ş.") == {"yıldız", "yem"}
    assert kelimeler("CAN AMBALAJ LTD. ŞTİ.") == {"can", "ambalaj"}


def test_benzerlik():
    assert benzerlik("Arı Yem Sanayi Ltd.", "ARI YEM SAN. LTD.") == Decimal("1.00")
    assert benzerlik("Aslan Market ve Şarküteri", "ASLAN MARKET") == Decimal("0.67")
    assert benzerlik("Atlas Nakliyat", "ATLAS NAKLİYE") == Decimal("1.00")  # kök eşleşmesi
    assert benzerlik("Ceylan Ambalaj", "CAN AMBALAJ") == Decimal("0.33")
    assert benzerlik("", "x") == Decimal("0")


def test_kategori_ve_ilk_harf():
    assert kategori("Motorin 50 lt") == "akaryakit"
    assert kategori("Nakliye bedeli") == "nakliye"
    assert kategori("Ofis kirası Ekim") == "kira"
    assert kategori("Dizüstü bilgisayar") == "demirbas"
    assert kategori("Piliç yemi") is None
    assert ilk_harf("ışık ticaret") == "I" and ilk_harf("İnci") == "İ" and ilk_harf("  34 Zeta") == "Z" and ilk_harf("") == ""
