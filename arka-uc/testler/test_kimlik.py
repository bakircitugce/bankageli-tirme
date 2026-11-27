"""VKN ve TCKN sağlaması. Kırılırsa: yanlış kimlik numarası mükellef kartına sessizce girer."""

from __future__ import annotations

import pytest

from uygulama.kimlik import kimlik_turu, tckn_gecerli, vkn_gecerli, vkn_kontrol_hanesi


@pytest.mark.parametrize("ilk_dokuz", ["123456789", "987654321", "000000001", "385012345"])
def test_vkn_uretilen_kontrol_hanesiyle_gecerli_tek_hane_degisince_gecersiz(ilk_dokuz: str):
    vkn = ilk_dokuz + vkn_kontrol_hanesi(ilk_dokuz)
    assert vkn_gecerli(vkn)
    bozuk = vkn[:3] + str((int(vkn[3]) + 1) % 10) + vkn[4:]
    assert not vkn_gecerli(bozuk)


def test_vkn_bicim_hatalari():
    assert not vkn_gecerli("12345")
    assert not vkn_gecerli("12345678ab")


def test_tckn_bilinen_ornek_ve_bozulmasi():
    assert tckn_gecerli("10000000146")
    assert not tckn_gecerli("10000000147")
    assert not tckn_gecerli("00000000146")
    assert not tckn_gecerli("1000000014")


def test_kimlik_turu():
    assert kimlik_turu("10000000146") == "tckn"
    vkn = "123456789" + vkn_kontrol_hanesi("123456789")
    assert kimlik_turu(vkn) == "vkn"
    assert kimlik_turu(vkn[:-1] + str((int(vkn[-1]) + 1) % 10)) is None
    assert kimlik_turu("abc") is None
