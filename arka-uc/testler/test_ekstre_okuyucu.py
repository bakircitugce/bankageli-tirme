"""
Ekstre okuma: biçim içerikten (xlsx / csv / MT940; xls ve PDF açık hata), bankaya benzeyen düzenlerde başlık, IBAN, para birimi,
dönem, devir, işaret, ters sıra, bakiye zinciri, sarma satırı; tanınmayan tablo açık hata. Kırılırsa: hareket yönü yanlış okunur,
tutmayan ekstre "tutuyor" sayılır ya da bilinmeyen biçim sessizce okunur.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from ekstre_fikstur import ISB_IBAN, TEB_IBAN, YKB_IBAN, ZIRAAT_IBAN, ba_sutunlu_xlsx, halkbank_gibi_csv, is_bankasi_gibi_xlsx, isaretsiz_bakiyeli_xlsx, \
    maskeye_uyan_iban, mt940_metni, xlsx_bayt, ykb_gibi_xlsx, ziraat_gibi_xlsx
from uygulama.ekstre import okuyucu
from uygulama.ekstre.model import OkumaHatasi

D = Decimal


def _kodlar(e) -> dict[str, str]:
    return {u.kod: u.seviye for u in e.uyarilar}


def test_bicim_icerikten():
    assert okuyucu.bicim_bul(ziraat_gibi_xlsx()) == "xlsx"
    assert okuyucu.bicim_bul(halkbank_gibi_csv(ZIRAAT_IBAN)) == "csv"
    assert okuyucu.bicim_bul(mt940_metni()) == "mt940"
    assert okuyucu.bicim_bul(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 100) == "xls"
    assert okuyucu.bicim_bul(b"%PDF-1.4 ...") == "pdf"
    assert okuyucu.bicim_bul(b"\x00\x01\x02\xff") == "bilinmiyor"
    for icerik, parca in ((b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 100, ".xlsx"), (b"%PDF-1.4", "PDF"), (b"\x00\x01\xff", "tan")):
        with pytest.raises(OkumaHatasi) as hata:
            okuyucu.oku(icerik)
        assert hata.value.kod == "bicim" and parca in hata.value.mesaj


def test_ziraat_gibi_excel():
    [e] = okuyucu.oku(ziraat_gibi_xlsx())
    assert (e.okuyucu, e.bicim, e.banka, e.iban, e.para_birimi) == ("hareket_tablosu/2", "xlsx", "Ziraat Bankası", ZIRAAT_IBAN, "TRY")
    assert (e.donem_basi, e.donem_sonu) == (date(2026, 10, 1), date(2026, 10, 31)), "dönem etiketten, hareketlerden değil"
    assert (e.acilis, e.kapanis) == (D("10000.00"), D("9200.00")), "açılış Devir Bakiye satırından, kapanış son bakiyeden"
    assert [(h.islem_tarihi.isoformat(), str(h.tutar), str(h.bakiye), h.referans, h.aciklama) for h in e.hareketler] == [
        ("2026-10-05", "-1234.56", "8765.44", "F001", "POS ÖDEMESİ"), ("2026-10-07", "500.00", "9265.44", "F002", "HAVALE GELEN"),
        ("2026-10-12", "-65.44", "9200.00", "F003", "EFT ÜCRETİ")]
    assert (e.borc_toplami, e.alacak_toplami) == (D("1300.00"), D("500.00"))
    assert e.tutarli and _kodlar(e) == {}, "zincir ve açılış+hareketler=kapanış tutuyor; uyarı yok"
    assert e.kaynaklar["baslik"] == 8 and e.kaynaklar["donem"] == 6


def test_is_bankasi_gibi_ters_sirali_sayi_hucreli():
    [e] = okuyucu.oku(is_bankasi_gibi_xlsx())
    assert (e.banka, e.iban, e.para_birimi) == ("İş Bankası", ISB_IBAN, "TRY")
    assert (e.donem_basi, e.donem_sonu) == (date(2026, 10, 1), date(2026, 10, 31)), "dönem 'Sorgulama Kriterleri' cümlesinden"
    assert [(h.islem_tarihi.isoformat(), h.valor and h.valor.isoformat(), str(h.tutar), str(h.bakiye), h.referans) for h in e.hareketler] == [
        ("2026-10-02", "2026-10-02", "-200.00", "1000.00", "R1"), ("2026-10-10", "2026-10-10", "1800.00", "2800.00", "R2"),
        ("2026-10-20", "2026-10-20", "-300.00", "2500.00", "R3")], "yeniden eskiye yazılmış döküm ters çevrilir; sayı hücreleri kesin"
    assert (e.acilis, e.kapanis) == (D("1200.00"), D("2500.00")), "açılış = ilk bakiye − ilk tutar"
    assert e.tutarli and _kodlar(e) == {"sira_ters_cevrildi": "bilgi", "para_birimi_varsayildi": "bilgi"}


def test_halkbank_gibi_csv_borc_alacak_sutunlu():
    iban = maskeye_uyan_iban("TR56000120000123******4455")
    [e] = okuyucu.oku(halkbank_gibi_csv(iban))
    assert (e.bicim, e.banka, e.iban, e.para_birimi, e.hesap_no) == ("csv", "Halkbank", iban, "TRY", "1234567-5")
    assert [(str(h.tutar), h.bakiye, h.aciklama, h.referans) for h in e.hareketler] == [
        ("1500.00", None, "POS TAHSİLAT", "D1"), ("-2000.00", None, "KİRA ÖDEMESİ", "D2"), ("750.00", None, "HAVALE GELEN - ÖRNEK MÜŞTERİ", "D3")]
    assert (e.donem_basi, e.donem_sonu) == (date(2026, 10, 3), date(2026, 10, 9)), "dönem etiketi yok: hareketlerden"
    assert e.acilis is None and e.kapanis is None and _kodlar(e) == {"bakiye_yok": "bilgi"} and e.tutarli
    assert okuyucu.oku(halkbank_gibi_csv(iban, kodlama="utf-8-sig"))[0].hareketler[0].aciklama == "POS TAHSİLAT", "BOM'lu UTF-8 de okunur"


def test_ykb_gibi_acilis_kapanis_etiketli():
    [e] = okuyucu.oku(ykb_gibi_xlsx())
    assert (e.banka, e.iban) == ("Yapı Kredi", YKB_IBAN)
    assert (e.acilis, e.kapanis) == (D("1000.00"), D("2000.00")), "açılış etiketinden, kapanış son bakiyeden; Kapanış satırı tablo sayılmaz"
    assert [(str(h.tutar), h.valor.isoformat()) for h in e.hareketler if h.valor] == [("-250.00", "2026-10-06"), ("1250.00", "2026-10-09")]
    assert e.tutarli


def test_tur_sutunu_ve_bakiye_farki():
    [e] = okuyucu.oku(ba_sutunlu_xlsx())
    assert [str(h.tutar) for h in e.hareketler] == ["-100.00", "50.00"] and e.acilis == D("1000.00") and e.tutarli, "B/A sütunu yönü söyler"
    [e] = okuyucu.oku(isaretsiz_bakiyeli_xlsx())
    assert [str(h.tutar) for h in e.hareketler] == ["-100.00", "50.00"] and _kodlar(e)["yon_bakiyeden"] == "bilgi", "devir + bakiye farkı yönü verir"
    [e] = okuyucu.oku(isaretsiz_bakiyeli_xlsx(devir=None))
    assert _kodlar(e)["ilk_hareket_yonu_belirsiz"] == "uyari" and e.acilis == D("800.00"), "devirsiz belgede ilk hareketin yönü bilinmez, açıkça söylenir"
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(xlsx_bayt([["Tarih", "Açıklama", "Tutar"], ["01.10.2026", "X", "100,00"]]))
    assert hata.value.kod == "deger" and "yönü" in hata.value.mesaj


def test_zincir_tutmayan_belge_saklanir_ama_tutmuyor():
    hareketler = [("05.10.2026", "F1", "-100,00", "9.900,00", "A"), ("06.10.2026", "F2", "-50,00", "9.800,00", "B")]
    [e] = okuyucu.oku(ziraat_gibi_xlsx(hareketler=hareketler))
    assert not e.tutarli
    assert _kodlar(e)["bakiye_zinciri_tutmuyor"] == "hata" and next(u for u in e.uyarilar if u.kod == "bakiye_zinciri_tutmuyor").ayrinti["satir"] == 11


def test_sarma_satiri_ve_toplam_satiri():
    satirlar = [[f"IBAN: {TEB_IBAN}"], ["Tarih", "Açıklama", "Tutar", "Bakiye"], ["01.10.2026", "HAVALE", "-100,00", "900,00"], [None, "AÇIKLAMA DEVAMI"],
                ["TOPLAM", None, "-100,00", None]]
    [e] = okuyucu.oku(xlsx_bayt(satirlar))
    assert [h.aciklama for h in e.hareketler] == ["HAVALE AÇIKLAMA DEVAMI"] and len(e.hareketler) == 1


def test_taninmayan_tablo_ve_bozuk_satir():
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(xlsx_bayt([["Kod", "Ad", "Borç"], ["100", "KASA", "1,00"]]))
    assert hata.value.kod == "baslik"
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(xlsx_bayt([["Tarih", "Tutar", "Bakiye"], ["01.10.2026", "abc", "1,00"]]))
    assert hata.value.kod == "tutar" and hata.value.satir == 2
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(xlsx_bayt([["Tarih", "Tutar", "Bakiye"], ["bugün", "-1,00", "1,00"]]))
    assert hata.value.kod == "tarih" and hata.value.satir == 2


def test_mt940_iki_ekstre():
    e1, e2 = okuyucu.oku(mt940_metni(ikinci=True))
    assert (e1.okuyucu, e1.banka, e1.iban, e1.para_birimi) == ("mt940/1", "TEB", TEB_IBAN, "TRY")
    assert (e1.acilis, e1.kapanis, e1.donem_basi, e1.donem_sonu) == (D("1000.00"), D("1250.00"), date(2026, 10, 1), date(2026, 10, 31))
    assert [(h.islem_tarihi.isoformat(), str(h.tutar), h.referans, h.aciklama) for h in e1.hareketler] == [
        ("2026-10-05", "-250.00", "REF1", "EFT ÜCRETİ"), ("2026-10-10", "500.00", "REF2", "HAVALE GELEN ÖRNEK MÜŞTERİ")]
    assert e1.tutarli and _kodlar(e1) == {}
    assert (e2.iban, e2.hesap_no, e2.para_birimi, e2.acilis, e2.kapanis) == ("", "9999-99999/81518844", "USD", D("-100.00"), D("-140.00"))
    assert [str(h.tutar) for h in e2.hareketler] == ["-40.00"], "RC ters kayıt borçtur"
    assert _kodlar(e2)["iban_yok"] == "uyari" and e2.tutarli


def test_mt940_hatalari():
    bozuk = mt940_metni().replace(b"1250,00", b"1300,00")
    [e] = okuyucu.oku(bozuk)
    assert not e.tutarli and _kodlar(e)["acilis_kapanis_tutmuyor"] == "hata"
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(mt940_metni(hesap=TEB_IBAN[:-1] + ("0" if TEB_IBAN[-1] != "0" else "1")))
    assert hata.value.kod == "iban"
    with pytest.raises(OkumaHatasi) as hata:
        okuyucu.oku(mt940_metni().replace(b":62F:C261031TRY1250,00\n", b""))
    assert hata.value.kod == "deger" and "kapanış" in hata.value.mesaj
