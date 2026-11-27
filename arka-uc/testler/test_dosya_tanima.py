"""
Dosya tanıma (T-32 deneme, tek yükleme kutusu): her belge türü kendi okuyucusuyla tanınır; yevmiye defteri mizan sanılmaz (mizan
okuyucusu defteri de okuyor); tanınan banka PDF'i ekstre; taranmış ya da tanınmayan PDF ve fotoğraf SORULUR, iki okuyucu birden okursa
da sorulur (program tahmin etmez); eski Excel ve bilinmeyen dosya tanınmaz; özelliği kapalı tür aday olmaz; e-faturada bu mükellefin
olmayan fatura ayrıca sayılır.
Kırılırsa: tek kutuya bırakılan dosya yanlış türe gider (ör. yevmiye defteri mizan diye kaydedilir), program emin olmadığı hâlde bir tür
seçer, kapalı bir özelliğe dosya önerir ya da başka mükellefin faturası yüklenmeden önce görünmez.
"""

from __future__ import annotations

import pytest

import ekstre_fikstur as ef
import goruntu_fikstur as gf
import ykb_pdf_fikstur as ykb
from defter_fikstur import ALIS, SATIS, defter_xlsx
from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_xml, zip_paketi
from mizan_fikstur import mizan_calisma_kitabi
from pdf_yazici import pdf_yaz
from uygulama.ekstre.okuyucu import OLE2
from uygulama.goruntu.sayfa import png
from uygulama.yukleme import tanima
from uygulama.yukleme.tanima import Acik, tani

HEPSI = Acik(efatura=True, mizan=True, defter=True, ekstre=True, ekstre_pdf=True, z_raporu=True)
DEFTER = defter_xlsx([ALIS, SATIS])
TARANMIS_PDF = gf.goruntu_pdf_yaz([["Z RAPORU", "TOPLAM 100,00"]])
YAZILI_PDF = pdf_yaz([[(60, 780, "FATURA"), (60, 760, "Toplam 100,00 TL")]])  # metni var ama tanınan bir banka dökümü değil


def _tani(icerik: bytes, acik: Acik = HEPSI):
    return tani(icerik, acik, MUKELLEF_VKN, 20 * 1024 * 1024)


@pytest.mark.parametrize(("icerik", "bicim", "tur"), [
    (mizan_calisma_kitabi(), "xlsx", "mizan"),
    (DEFTER, "xlsx", "defter"),
    (ef.ziraat_gibi_xlsx(), "xlsx", "ekstre"),
    (ef.halkbank_gibi_csv(ef.ZIRAAT_IBAN), "csv", "ekstre"),
    (ef.mt940_metni(), "mt940", "ekstre"),
    (fatura_xml(), "xml", "efatura"),
    (zip_paketi({"a.xml": fatura_xml(numara="ABC2026000000001"), "b.xml": fatura_xml(numara="ABC2026000000002")}), "zip", "efatura"),
    (ykb.belge(), "pdf", "ekstre"),
], ids=["mizan", "defter", "ekstre_xlsx", "ekstre_csv", "mt940", "efatura_xml", "efatura_zip", "ekstre_pdf"])
def test_her_tur_kendi_okuyucusuyla_taninir(icerik: bytes, bicim: str, tur: str):
    s = _tani(icerik)
    assert (s.sonuc, s.bicim, s.tur, s.adaylar, s.neden) == ("tanindi", bicim, tur, [], None)
    assert s.ozet, "kullanıcı kaydetmeden önce programın ne okuduğunu görür"


def test_ozetler_okunani_soyler():
    assert _tani(mizan_calisma_kitabi()).ozet == {"hesap": 92, "isletme": "ÖRNEK GIDA SAN. VE TİC. LTD. ŞTİ.", "bitis": "2026-12-31"}
    assert _tani(DEFTER).ozet == {"fis": 2, "tutmayan": 0, "ilk": "2026-09-03", "son": "2026-09-10"}
    ekstre = _tani(ef.ziraat_gibi_xlsx()).ozet
    assert ekstre is not None and (ekstre["banka"], ekstre["hareket"], ekstre["bas"], ekstre["son"]) == ("Ziraat Bankası", 3, "2026-10-01", "2026-10-31")


def test_yevmiye_defteri_mizan_sanilmaz():
    """Kırılırsa: defter "mizan mı, defter mi?" diye sorulur ya da defter özelliği kapalıyken mizan diye önerilir (mizan ucu da kabul eder)."""
    assert tanima._mizan(DEFTER) is not None, "mizan okuyucusu defteri tek başına kabul ediyor — kuralın nedeni bu"
    assert _tani(DEFTER).tur == "defter"
    kapali = _tani(DEFTER, Acik(mizan=True, ekstre=True))
    assert (kapali.sonuc, kapali.tur, kapali.neden) == ("taninmadi", None, "kapali"), "defter özelliği kapalı: mizan diye önerilmez"


def test_iki_okuyucu_birden_okursa_sorulur(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(tanima, "_ekstre", lambda icerik, pdf_acik: ({"ekstre": 1}, None))
    s = _tani(mizan_calisma_kitabi())
    assert (s.sonuc, s.tur, s.adaylar, s.neden, s.ozet) == ("sor", None, ["mizan", "ekstre"], "birden_cok", None)


def test_pdf_tanınmazsa_sorulur():
    taranmis = _tani(TARANMIS_PDF)
    assert (taranmis.sonuc, taranmis.adaylar, taranmis.neden) == ("sor", ["z_raporu", "ekstre"], "pdf_metinsiz"), "taranmış: önce Z raporu"
    yazili = _tani(YAZILI_PDF)
    assert (yazili.sonuc, yazili.adaylar, yazili.neden) == ("sor", ["ekstre", "z_raporu"], "pdf_taninmadi"), "yazılı: önce başka bankanın dökümü"
    pdf_kapali = _tani(TARANMIS_PDF, Acik(ekstre=True, z_raporu=True))
    assert (pdf_kapali.sonuc, pdf_kapali.adaylar, pdf_kapali.neden) == ("sor", ["z_raporu"], "pdf"), "EKSTRE_PDF kapalı: ekstre aday değil"
    banka_pdf_z_kapali = _tani(ykb.belge(), Acik(ekstre=True))
    assert (banka_pdf_z_kapali.sonuc, banka_pdf_z_kapali.neden) == ("taninmadi", "kapali"), "PDF ekstre kapalı, Z kapalı: aday yok"


def test_fotograf_z_raporu_mu_diye_sorulur():
    resim = gf.sayfa_ciz(["Z RAPORU"])
    for icerik, bicim in ((gf.jpeg_yaz(resim), "jpeg"), (png(resim), "png")):
        s = _tani(icerik)
        assert (s.sonuc, s.bicim, s.tur, s.adaylar, s.neden) == ("sor", bicim, None, ["z_raporu"], "fotograf")
        assert (_tani(icerik, Acik(efatura=True, mizan=True)).sonuc, _tani(icerik, Acik(efatura=True, mizan=True)).neden) == ("taninmadi", "kapali")


def test_eski_excel_ve_bilinmeyen_dosya_taninmaz():
    assert (_tani(OLE2 + b"\x00" * 100).sonuc, _tani(OLE2 + b"\x00" * 100).neden) == ("taninmadi", "xls")
    bilinmeyen = _tani(bytes(range(256)) * 4)
    assert (bilinmeyen.sonuc, bilinmeyen.bicim, bilinmeyen.neden) == ("taninmadi", "bilinmiyor", "bicim")
    duz_metin = _tani("Merhaba, bu bir not.\nİkinci satır.".encode())
    assert (duz_metin.sonuc, duz_metin.bicim, duz_metin.neden) == ("taninmadi", "csv", "okunamadi")


def test_kapali_tur_aday_olmaz():
    mizan = mizan_calisma_kitabi()
    assert (_tani(mizan, Acik(defter=True, ekstre=True)).sonuc, _tani(mizan, Acik(defter=True, ekstre=True)).neden) == ("taninmadi", "okunamadi")
    assert (_tani(mizan, Acik()).sonuc, _tani(mizan, Acik()).neden) == ("taninmadi", "kapali")
    assert _tani(fatura_xml(), Acik(mizan=True, ekstre=True)).sonuc == "taninmadi", "e-fatura kapalı"
    assert _tani(ef.ziraat_gibi_xlsx(), Acik(mizan=True, defter=True)).sonuc == "taninmadi", "ekstre kapalı"


def test_efatura_yonleri_ve_bu_mukellefin_olmayan_fatura():
    paket = zip_paketi({
        "alis.xml": fatura_xml(numara="ABC2026000000001"),
        "satis.xml": fatura_xml(numara="ABC2026000000002", satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Yıldız Yem San. A.Ş.")),
        "baskasi.xml": fatura_xml(numara="ABC2026000000003", alici=(BASKA_VKN, "Başka Firma A.Ş.")),
        "not.xml": b"<?xml version='1.0'?><not>fatura degil</not>",
    })
    s = _tani(paket)
    assert (s.sonuc, s.tur, s.ozet) == ("tanindi", "efatura", {"fatura": 3, "gelen": 1, "giden": 1, "ilgisiz": 1, "okunamayan": 1})
