"""
Karar servisinin saf kuralları: satır doğrulama (boş, hesap kodu, tutar biçimi, ya borç ya alacak, borç = alacak), ana hesap
(cari, KDV, tevkifat, iskonto dışındaki en büyük satır), cari satırı. Kırılırsa: tutmayan kayıt yazılır ya da yanlış hesap öğrenilir.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from uygulama.hatalar import UygulamaHatasi
from uygulama.onay.karar import ana_hesap, cari_satiri, satirlari_dogrula


def _s(kod: str, borc: str = "0", alacak: str = "0", ad: str = "") -> dict[str, object]:
    return {"hesap_kodu": kod, "hesap_adi": ad, "borc": borc, "alacak": alacak}


def test_dogrulama_gecerli_kayit():
    satirlar = satirlari_dogrula([_s("153.01.001", "12360.00", ad="Ticari mal"), _s("191.01.020", "2472"), _s("320.01.001", alacak="14832.00")])
    assert [s.hesap_kodu for s in satirlar] == ["153.01.001", "191.01.020", "320.01.001"]
    assert satirlar[1].borc == Decimal("2472.00") and satirlar[2].alacak == Decimal("14832.00"), "tutarlar kuruşa yuvarlı Decimal"
    assert satirlar[0].sozluk()["borc"] == "12360.00"


@pytest.mark.parametrize(
    ("satirlar", "kod", "alan"),
    [
        ([], "gecersiz_istek", "satirlar"),
        ([_s("", "10.00"), _s("320", alacak="10.00")], "gecersiz_istek", "satirlar"),
        ([_s("153", "10,00"), _s("320", alacak="10.00")], "gecersiz_istek", "satirlar"),
        ([_s("153", "abc"), _s("320", alacak="10.00")], "gecersiz_istek", "satirlar"),
        ([_s("153", "10.00", "10.00"), _s("320", alacak="10.00")], "gecersiz_istek", "satirlar"),
        ([_s("153", "0", "0"), _s("320", alacak="10.00")], "gecersiz_istek", "satirlar"),
    ],
)
def test_dogrulama_gecersiz_satir(satirlar: list[dict[str, object]], kod: str, alan: str):
    with pytest.raises(UygulamaHatasi) as hata:
        satirlari_dogrula(satirlar)
    assert hata.value.kod == kod and hata.value.ek.get("alan") == alan


def test_dogrulama_dengesiz_kayit_yazilmaz():
    """Borç ≠ alacak → kayit_dengesiz; hata gövdesinde iki toplam da var (ekran farkı gösterir)."""
    with pytest.raises(UygulamaHatasi) as hata:
        satirlari_dogrula([_s("153", "100.00"), _s("320", alacak="99.99")])
    assert hata.value.kod == "kayit_dengesiz" and (hata.value.ek["borc"], hata.value.ek["alacak"]) == ("100.00", "99.99")


def test_ana_hesap_ve_cari():
    satirlar = satirlari_dogrula([
        _s("153.01.001", "12360.00", ad="Ticari mal"), _s("770.01", "500.00", ad="Nakliye"), _s("191.01.020", "2572.00"),
        _s("360.01", alacak="100.00"), _s("320.30.001", alacak="15332.00", ad="Yıldız"),
    ])
    ana = ana_hesap(satirlar)
    assert ana is not None and ana.hesap_kodu == "153.01.001", "en büyük ana satır; KDV, tevkifat ve cari sayılmaz"
    cari = cari_satiri(satirlar)
    assert cari is not None and (cari.hesap_kodu, cari.kok) == ("320.30.001", "320")
    assert ana_hesap(satirlari_dogrula([_s("120.01.001", "10.00"), _s("391.99.020", alacak="10.00")])) is None, "yalnız cari ve KDV: öğrenilecek hesap yok"
    satis = satirlari_dogrula([_s("120.01.001", "120.00"), _s("600.03.001", alacak="100.00"), _s("391.99.020", alacak="20.00")])
    assert ana_hesap(satis).hesap_kodu == "600.03.001"  # type: ignore[union-attr]
