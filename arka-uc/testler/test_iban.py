"""IBAN çıkarma ve sağlama. Kırılırsa: ekstre yanlış banka hesabına eşlenir ya da maskeli IBAN geçerli sayılır."""

from __future__ import annotations

from uygulama.iban import gecerli, kontrol_haneleri, metinden_ibanlar
from mizan_fikstur import iban_uret


def test_uretilen_iban_saglamasi_tutar():
    iban = iban_uret("00015", 5800732152932)
    assert gecerli(iban)
    assert not gecerli(iban.replace("5", "6", 1)) or iban.count("5") == 0


def test_kontrol_haneleri_bilinen_ornek():
    # TR33 0006 1005 1978 6457 8413 26: TCMB'nin örnek IBAN'ı
    assert kontrol_haneleri("0006100519786457841326") == "33"
    assert gecerli("TR33 0006 1005 1978 6457 8413 26")


def test_metinden_iban_ve_banka():
    ad = f"VAKIFBANK {iban_uret('00015', 7321529325)} vadesiz"
    bulgular = metinden_ibanlar(ad)
    assert len(bulgular) == 1
    b = bulgular[0]
    assert b.iban.startswith("TR") and " " not in b.iban and b.gecerli is True and b.maskeli is False
    assert b.banka_kodu == "00015" and b.banka == "VakıfBank"


def test_maskeli_iban_gecerliligi_bilinmez_bankasi_bilinir():
    bulgular = metinden_ibanlar("Halkbank TR56000120000123******4455")
    assert len(bulgular) == 1 and bulgular[0].maskeli and bulgular[0].gecerli is None
    assert bulgular[0].banka == "Halkbank"


def test_iban_yoksa_bos():
    assert metinden_ibanlar("ZİRAAT BANKASI A.Ş - 4242") == []
