"""
Yevmiye defteri okuyucu ve cari öğrenme (T-20). Okuyucu: fişler, yaprak satırlar, yön, açıklama, fiş açıklaması; iki yoldan doğrulama
(yaprak toplamı = ana hesap, ana hesaplar = TOPLAM, borç = alacak); programın TOPLAM'daki kayan nokta artığı yalnız milyonda bir
kuruşun altındaysa yuvarlanır; okunamayan dosya açık hata. Öğrenme: açıklamalar temizlenir, fiş açıklaması yalnız tek carili fişte,
tutmayan fiş öğrenilmez. Kırılırsa: yanlış okunan defterden yanlış cari öğrenilir ve öneri motoru yanlış cariye yazar.
"""

from __future__ import annotations

from dataclasses import replace

import pytest

from defter_fikstur import ALIS, SATIS, TOPLU_ODEME, Fis, defter_xlsx
from ekstre_fikstur import xlsx_bayt
from uygulama.defter import ogrenme, okuyucu
from uygulama.ekstre.model import OkumaHatasi
from uygulama.oneri.metin import aciklama_temizle


def test_fisler_yapraklar_yon_ve_aciklamalar():
    defter = okuyucu.oku(defter_xlsx([ALIS, SATIS, TOPLU_ODEME]))
    assert [(f.madde, f.tarih.isoformat(), f.tutarli, f.aciklama) for f in defter.fisler] == [
        (1, "2026-09-03", True, "YILDIZ YEM SANAYİ VE TİCARET A.Ş."), (2, "2026-09-10", True, "AKDENİZ GIDA"), (3, "2026-09-20", True, "TOPLU ODEME BEREKET TARIM")]
    assert [(s.kod, s.yon, str(s.tutar)) for s in defter.fisler[0].satirlar] == [
        ("153.01.001", "B", "1000.00"), ("191.01.020", "B", "200.00"), ("320.03.001", "A", "1200.00")], "ara kademe (320.03) yaprak sayılmaz"
    assert defter.fisler[0].satirlar[2].aciklama == "FT YIL2026000000012 03/09 YILDIZ YEM SAN"
    assert [s.kod for s in defter.fisler[1].satirlar] == ["120.01.0001", "600.01", "391.01.020"]
    assert (str(defter.fisler[1].toplam_borc), str(defter.fisler[1].toplam_alacak)) == ("2400.00", "2400.00")
    assert (defter.donem_basi.isoformat(), defter.donem_sonu.isoformat()) == ("2026-09-03", "2026-09-20")


@pytest.mark.parametrize(("bozma", "sorun"), [
    ({"bozuk_yaprak": {"320.03.001": "1100.00"}}, "grup_tutmuyor"),  # yaprak ana hesabı tutmuyor
    ({"toplam_farki": "50.00"}, "toplam_tutmuyor"),  # TOPLAM ana hesapları tutmuyor
])
def test_iki_yoldan_dogrulama_tutmayani_isaretler(bozma: dict[str, object], sorun: str):
    defter = okuyucu.oku(defter_xlsx([replace(ALIS, **bozma), SATIS]))
    assert sorun in defter.fisler[0].sorunlar and not defter.fisler[0].tutarli
    assert defter.fisler[1].tutarli, "bozuk fiş ötekini etkilemez"


def test_borc_alacak_dengesizse_isaretler():
    dengesiz = Fis("04/09/2026", [("770.01.001", "KIRTASİYE", "B", "100.00", ""), ("100.01", "KASA", "A", "90.00", "")])
    defter = okuyucu.oku(defter_xlsx([dengesiz, SATIS]))
    assert defter.fisler[0].sorunlar == ["denge_yok"], "toplamlar kendi içinde tutar, borç ≠ alacak"


def test_toplamdaki_kayan_nokta_artigi():
    defter = okuyucu.oku(defter_xlsx([replace(ALIS, toplam_artigi=6e-13), SATIS]))
    assert defter.fisler[0].tutarli and str(defter.fisler[0].toplam_borc) == "1200.00", "programın artığı kuruşa yuvarlanır"
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(defter_xlsx([replace(ALIS, toplam_artigi=0.001), SATIS]))
    assert (hata.value.kod, hata.value.satir) == ("tutar", 17), "artık değil gerçek fazla hane: açık hata, satırıyla"


def test_okunamayan_dosya():
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku("Tarih;Tutar\n01.09.2026;5\n".encode())
    assert hata.value.kod == "bicim"
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(xlsx_bayt([["HESAP KODU", "HESAP ADI", "BORÇ", "ALACAK"], ["320", "SATICILAR", 1, None]]))
    assert hata.value.kod == "baslik", "mizan gibi başka bir tablo defter sanılmaz"
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(defter_xlsx([replace(ALIS, toplam_farki="1.00"), replace(SATIS, toplam_farki="1.00")]))
    assert hata.value.kod == "tutar", "hiçbir fiş tutmuyorsa düzen bu değildir"


def test_aciklama_temizle():
    assert aciklama_temizle("FT YIL2026000000012 03/09 YILDIZ YEM SAN") == "YILDIZ YEM SAN"
    assert aciklama_temizle("ÖDEME") == "" and aciklama_temizle("12/09 1.250,00") == ""
    assert aciklama_temizle("İADE FAT. NO: 45 ARI YEM") == "ARI YEM"


def test_ogrenme():
    tekrar = replace(ALIS, tarih="25/09/2026", satirlar=[(k, "CAN AMBALAJ LTD" if k.startswith("320") else a, y, t, x) for k, a, y, t, x in ALIS.satirlar])
    bozuk = Fis("26/09/2026", [("320.09.009", "SAHTE", "A", "10.00", "FT X 26/09 BOZUK CARI"), ("770.01.001", "GİDER", "B", "10.00", "")],
                toplam_farki="5.00")
    izler = ogrenme.ogren(okuyucu.oku(defter_xlsx([ALIS, SATIS, TOPLU_ODEME, tekrar, bozuk])))
    assert [(iz.kok, iz.hesap_kodu, iz.metin, iz.ilk_tarih.isoformat(), iz.son_tarih.isoformat()) for iz in izler] == [
        ("120", "120.01.0001", "AKDENİZ GIDA", "2026-09-10", "2026-09-10"),
        ("320", "320.03.001", "YILDIZ YEM SAN", "2026-09-03", "2026-09-25"),
        ("320", "320.03.001", "YILDIZ YEM SANAYİ VE TİCARET A.Ş", "2026-09-03", "2026-09-25"),
    ], "toplu ödemenin fiş açıklaması iki cariden birine yazılmaz; tutmayan fiş öğrenilmez; aynı metin bir iz, tarihleri genişler"
    assert {iz.hesap_adi for iz in izler if iz.hesap_kodu == "320.03.001"} == {"CAN AMBALAJ LTD"}, "hesap adı en son görülen"
