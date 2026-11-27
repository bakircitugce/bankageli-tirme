"""
ZIP paketi: XML'ler okunur, XML olmayanlar atlanır, bozuk ZIP ve sınır aşımı açık hata, iç içe zip atlanır.
Kırılırsa: zip bombası belleği şişirir ya da pdf "okunamayan fatura" diye hata üretir.
"""

from __future__ import annotations

import pytest

from efatura_fikstur import fatura_xml, zip_paketi
from uygulama.efatura import paket
from uygulama.efatura.paket import PaketHatasi, paket_ac, zip_mi


def test_xmlleri_verir_otekileri_atlar():
    icerik = {"faturalar/a.xml": fatura_xml(), "faturalar/b.XML": fatura_xml(numara="ABC2026000000002"), "a.pdf": b"%PDF-1.4", "ic.zip": zip_paketi({"x.xml": b"<a/>"})}
    bayt = zip_paketi(icerik)
    assert zip_mi(bayt) and not zip_mi(fatura_xml())
    dosyalar, atlananlar = paket_ac(bayt, 1_000_000, 10_000_000)
    assert [ad for ad, _ in dosyalar] == ["faturalar/a.xml", "faturalar/b.XML"]
    assert dosyalar[0][1].startswith(b"<?xml") and dosyalar[1][1] == icerik["faturalar/b.XML"]
    assert atlananlar == ["a.pdf", "ic.zip"]


def test_bozuk_zip_ve_sinirlar():
    with pytest.raises(PaketHatasi):
        paket_ac(b"PK\x03\x04bozuk", 1_000_000, 10_000_000)
    buyuk = zip_paketi({"a.xml": b"<a>" + b"x" * 5000 + b"</a>"})
    with pytest.raises(PaketHatasi) as tek:
        paket_ac(buyuk, 1000, 10_000_000)
    assert "çok büyük" in str(tek.value)
    with pytest.raises(PaketHatasi) as toplam:
        paket_ac(zip_paketi({"a.xml": b"x" * 600, "b.xml": b"y" * 600}), 1000, 1000)
    assert "açılmış boyutu" in str(toplam.value)


def test_cok_dosya_siniri(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(paket, "EN_COK_DOSYA", 2)
    with pytest.raises(PaketHatasi) as hata:
        paket_ac(zip_paketi({"a.xml": b"<a/>", "b.xml": b"<b/>", "c.xml": b"<c/>"}), 1000, 10_000)
    assert "en çok 2" in str(hata.value)
