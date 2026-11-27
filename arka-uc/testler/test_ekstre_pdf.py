"""
PDF ekstre (T-5 b): Yapı Kredi "Hesap Hareketleri" düzeni (gerçek örneğin düzeni, sahte değerler) okunur — iki sayfa; yeniden eskiye
döküm eskiden yeniye çevrilir; sarılmış açıklama kendi hareketine gider, sayfa altlığı hiçbir harekete yapışmaz; açılış ilk hareketten;
zincir denetlenir. İki okuma (yerleşim ve düz akış) çelişirse ya da tablo bölgesinde tanınmayan satır varsa belge OKUNAMADI. Bayrak
kapalıyken PDF eskisi gibi biçim hatası; metinsiz, tanınmayan, bozuk ve açılış şifreli PDF açık hata. Kırılırsa: banka hareketi yanlış
yönde ya da başka hareketin açıklamasıyla muhasebeye girer, eksik ya da kaymış okunan döküm "tutuyor" sayılır.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal as D

import pytest

import ykb_pdf_fikstur as ykb
from ekstre_fikstur import YKB_IBAN
from pdf_yazici import pdf_yaz, sifrele
from uygulama.ekstre import okuyucu
from uygulama.ekstre.model import OkumaHatasi
from uygulama.ekstre.pdf import yapikredi_satirlari as satirlar_
from uygulama.ekstre.pdf.metin import Satir, duz_yazi

SONRAKI_UST = -(ykb.SATIR + 3)  # FHareket.ekler: bir sonraki hareketin en üst satırı


def _oku(icerik: bytes):
    return okuyucu.oku(icerik, pdf_acik=True)


def _hata(icerik: bytes, pdf_acik: bool = True) -> OkumaHatasi:
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(icerik, pdf_acik=pdf_acik)
    return hata.value


def test_yapikredi_hesap_hareketleri_okunur():
    [e] = _oku(ykb.belge())
    assert (e.okuyucu, e.bicim, e.banka, e.iban, e.hesap_no, e.para_birimi) == ("yapikredi_hesap_hareketleri_pdf/1", "pdf", "Yapı Kredi", YKB_IBAN, "", "TRY")
    assert (e.donem_basi, e.donem_sonu) == (date(2026, 7, 1), date(2026, 9, 30))
    # yeniden eskiye döküm eskiden yeniye çevrildi; sıra numarası yeni sıradan
    assert [(h.sira, h.islem_tarihi, h.tutar, h.bakiye) for h in e.hareketler] == [
        (1, date(2026, 7, 2), D("-1250.00"), D("8750.00")), (2, date(2026, 7, 10), D("3000.00"), D("11750.00")),
        (3, date(2026, 8, 20), D("-45.90"), D("11704.10")), (4, date(2026, 9, 15), D("500.00"), D("12204.10")),
        (5, date(2026, 9, 28), D("-2204.10"), D("10000.00"))]
    # sarılmış satırlar kendi hareketinde; 1. sayfanın altlığı 2. sayfanın ilk hareketine yapışmadı; işlem "Diger" değilse ek, kanal yok
    assert [h.aciklama for h in e.hareketler] == [
        "GIDEN EFT ORNEK TEDARIK AS SIPARIS 4471 · Para Gonder", "GELEN EFT ORNEK TICARET LTD",
        "HESAP ISLETIM UCRETI AGUSTOS DONEMI BSMV DAHIL", "GELEN FAST ORNEK MUSTERI AS FATURA 2026-118", "KIRA ODEMESI EYLUL · Para Gonder"]
    assert [(h.kaynak.sutun, h.kaynak.satir) for h in e.hareketler] == [(2, 8), (2, 6), (1, 21), (1, 18), (1, 16)], "kaynak: sayfa, satır"
    # açılış belgede yok: en eski hareketin bakiyesi − tutarı; kapanış en yeninin bakiyesi
    assert (e.acilis, e.kapanis) == (D("10000.00"), D("10000.00"))
    assert e.tutarli and [u.kod for u in e.uyarilar] == ["sira_ters_cevrildi"]


def test_tek_hareket_ve_bekleyen_islem():
    tek = [[ykb.FHareket("05/07/2026", "12:00:00", "-100,00", "900,00", ["POS ORNEK MARKET"])]]
    [e] = _oku(ykb.belge(tek, bekleyen="-125,40"))
    assert (len(e.hareketler), e.acilis, e.kapanis) == (1, D("1000.00"), D("900.00"))
    assert [(u.kod, u.seviye, u.ayrinti) for u in e.uyarilar] == [("bekleyen_islem", "bilgi", {"tutar": "-125.40", "para_birimi": "TRY"})]
    assert e.tutarli, "bekleyen işlem bilgidir: döküm kendi içinde tutarlı"


def test_bakiye_zinciri_tutmazsa_belge_tutmuyor():
    bozuk = [[*ykb.SAYFA_1[:2], replace(ykb.SAYFA_1[2], bakiye="11.714,10")], ykb.SAYFA_2]
    [e] = _oku(ykb.belge(bozuk))
    assert not e.tutarli
    kirik = [(u.ayrinti["sayfa"], u.ayrinti["satir"], u.ayrinti["bakiye"]) for u in e.uyarilar if u.kod == "bakiye_zinciri_tutmuyor"]
    assert kirik == [(1, 21, "11714.10"), (1, 18, "12204.10")], "zincir kırılan iki geçişte söylenir (yanlış bakiye ve ondan sonraki)"


def test_iki_okuma_celisirse_okunamaz():
    # 1. hareketten sonra çizilen parça yerleşimde 2. hareketin üst satırına (kanal sütunu) karışır, düz akışta hareketlerin dışında kalır
    celisen = [[replace(ykb.SAYFA_1[0], ekler=[(ykb.X["kanal"], SONRAKI_UST, "EK")]), *ykb.SAYFA_1[1:]], ykb.SAYFA_2]
    hata = _hata(ykb.belge(celisen))
    assert hata.kod == "deger" and "iki okuması" in hata.mesaj and "sayfa 1 satır 18" in hata.mesaj


def test_karsilastir_tutar_metin_ve_sayi_farkini_yakalar():
    s = Satir(1, 5, "x")
    yer = [satirlar_.HamHareket(("01", "07", "2026"), "10:00:00", "-1,00", "TL", "9,00", "TL", s, ["Diger"], ["Diger"], ["ODEME"])]
    satirlar_.karsilastir(yer, [(("01", "07", "2026"), "10:00:00", "Diger Diger ODEME", "-1,00", "TL", "9,00", "TL")])  # aynı: geçer
    for akis in ([(("01", "07", "2026"), "10:00:00", "Diger Diger ODEME", "-2,00", "TL", "9,00", "TL")],
                 [(("01", "07", "2026"), "10:00:00", "Diger Diger ODEME X", "-1,00", "TL", "9,00", "TL")], []):
        with pytest.raises(OkumaHatasi):
            satirlar_.karsilastir(yer, akis)


def test_tablo_bolgesinde_taninmayan_satir_okunamaz():
    ara_toplam = [[replace(ykb.SAYFA_1[0], ekler=[(ykb.X["tarih"], SONRAKI_UST, "ARA TOPLAM 1.234,56")]), *ykb.SAYFA_1[1:]], ykb.SAYFA_2]
    hata = _hata(ykb.belge(ara_toplam))
    assert hata.kod == "deger" and "tanınmadı" in hata.mesaj and "sayfa 1" in hata.mesaj


def test_iban_degilse_hesap_no():
    [e] = _oku(ykb.belge(iban="1234-5678901"))
    assert (e.iban, e.hesap_no, e.banka) == ("", "1234-5678901", "Yapı Kredi")
    assert ("iban_yok", "uyari") in [(u.kod, u.seviye) for u in e.uyarilar]


def test_bayrak_kapaliyken_pdf_bicim_hatasi():
    hata = _hata(ykb.belge(), pdf_acik=False)
    assert hata.kod == "bicim" and "PDF" in hata.mesaj


def test_metinsiz_taninmayan_ve_bozuk_pdf():
    assert _hata(pdf_yaz([[]])).kod == "pdf_metinsiz", "metin katmanı olmayan sayfa: taranmış görüntü"
    assert _hata(pdf_yaz([[(50, 800, "Hesap Ozeti"), (50, 780, "Tarih Aciklama Tutar")]])).kod == "pdf_taninmadi"
    assert _hata(b"%PDF-1.4\n bozuk icerik").kod == "dosya"


def test_sifreli_pdf():
    hata = _hata(sifrele(ykb.belge(), acilis_sifresi="1234"))
    assert hata.kod == "dosya" and "şifreli" in hata.mesaj
    [e] = _oku(sifrele(ykb.belge(), acilis_sifresi=""))
    assert len(e.hareketler) == 5, "yalnız sahip şifreli PDF (açılış şifresi yok) okunur"


def test_duz_yazi_turkce_harfleri_duzlestirir():
    assert duz_yazi("İşlem Tutarı") == duz_yazi("Islem Tutari") == "islem tutari"
    assert duz_yazi("  AÇIKLAMA ") == "aciklama" and duz_yazi("Kullanılabilir   Bakiye") == "kullanilabilir bakiye"
    assert duz_yazi("Yapı ve Kredi Bankası A.Ş.") == "yapi ve kredi bankasi a.s."
