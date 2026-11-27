"""Şifre özeti ve zayıflık kuralları. Kırılırsa: yanlış şifre geçer, zayıf şifre kabul edilir ya da uzun şifre sessizce kesilir."""

from __future__ import annotations

from uygulama import sifre


def test_ozet_dogrulanir_yanlis_sifre_gecmez():
    ozet = sifre.ozetle("Gizli-Sifre-2026", 4)
    assert ozet.startswith("$2") and "Gizli" not in ozet
    assert sifre.dogru_mu("Gizli-Sifre-2026", ozet)
    assert not sifre.dogru_mu("gizli-sifre-2026", ozet)
    assert not sifre.dogru_mu("Gizli-Sifre-2026", None)
    assert not sifre.dogru_mu("x", "bozuk-ozet")


def test_zayiflik_kurallari():
    assert sifre.zayiflik("kisa1", "ali") == "kisa"
    assert sifre.zayiflik("a" * 80, "ali") == "uzun"
    assert sifre.zayiflik("Mehmet12", "mehmet12") == "kullanici_adi"
    assert sifre.zayiflik("12345678", "ali") == "tek_tur"
    assert sifre.zayiflik("abcdefgh", "ali") == "tek_tur"
    assert sifre.zayiflik("Test-Yonetici-2026!", "yonetici") is None
