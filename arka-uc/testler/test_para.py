"""Tutar okuma/yazma. Kırılırsa: "1.234,56" 1234.56 yerine başka bir sayı olur ya da çözülemeyen metin sessizce 0 sayılır."""

from __future__ import annotations

from decimal import Decimal

import pytest

from uygulama.para import TutarHatasi, toplam, tutar_oku, tutar_yaz


@pytest.mark.parametrize("metin, beklenen", [
    ("12.345.678,90 ", "12345678.90"), ("1.234,56", "1234.56"), ("1234,56", "1234.56"), ("0,30 ", "0.30"),
    ("1,234,567.89", "1234567.89"), ("1234567.89", "1234567.89"), ("1.234", "1234.00"), ("12.345", "12345.00"),
    ("0.5", "0.50"), ("-1.234,56", "-1234.56"), ("(1.234,56)", "-1234.56"), ("123,45-", "-123.45"),
    ("1.234,56 TL", "1234.56"), ("₺ 99,90", "99.90"), ("1 234,56", "1234.56"),
])
def test_metin_tutarlar(metin: str, beklenen: str):
    assert tutar_oku(metin) == Decimal(beklenen)


def test_sayi_hucreleri_kurusa_yuvarlanir():
    assert tutar_oku(9876543210.4599991) == Decimal("9876543210.46")
    assert tutar_oku(9876543210.4600002) == Decimal("9876543210.46")
    assert tutar_oku(5) == Decimal("5.00")
    assert tutar_oku(Decimal("1.005")) == Decimal("1.01")


def test_bos_hucre_none_bozuk_metin_acik_hata():
    assert tutar_oku(None) is None
    assert tutar_oku("   ") is None
    with pytest.raises(TutarHatasi):
        tutar_oku("abc")
    with pytest.raises(TutarHatasi):
        tutar_oku(True)


def test_yazma_turkce_bicim():
    assert tutar_yaz(Decimal("1234567.891")) == "1.234.567,89"
    assert tutar_yaz(Decimal("-0.5")) == "-0,50"
    assert tutar_yaz(Decimal("0")) == "0,00"


def test_toplam_boslari_sifir_sayar():
    assert toplam([Decimal("1.10"), None, Decimal("2.20")]) == Decimal("3.30")
