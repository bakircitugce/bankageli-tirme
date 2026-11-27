"""
UBL-TR okuyucu: başlık alanları, taraflar (VKN/TCKN, vergi dairesi, il/ilçe), kalemler (miktar, birim adı, iskonto, KDV),
belge vergileri (adı faturadan, yoksa resmî listeden — T-37), tevkifat, ödeme, e-arşiv ayrımı, zarf içindeki birden çok fatura, DOCTYPE reddi, zorunlu alan ve bozuk XML
hataları, yön belirleme. Kırılırsa: fatura yanlış tarafa, yanlış tutara ya da yanlış mükellefe gider.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_govdesi, fatura_xml, tckn_uret, zarf_xml
from uygulama.efatura.okuyucu import EFaturaOkumaHatasi, oku, oku_hepsi, yon_belirle


def test_baslik_taraflar_kalemler_toplamlar():
    f = oku(fatura_xml(odeme={"kod": "42", "vade": "2026-11-05", "iban": "TR12 0001 0000 0000 0000 0000 01", "not": "30 gün vade"}, notlar=("İrsaliye yerine geçer",)), "f1.xml")
    assert (f.belge_turu, f.profil, f.tur, f.numara, f.tarih, f.saat, f.para_birimi) == ("efatura", "TEMELFATURA", "SATIS", "ABC2026000000001", "2026-10-05", "10:15:00", "TRY")
    assert len(f.ettn) == 36 and f.kaynak_dosya == "f1.xml" and f.notlar == ["İrsaliye yerine geçer"]
    assert f.satici.kimlik == SATICI_VKN and f.satici.kimlik_turu == "vkn" and f.satici.unvan == "Yıldız Yem San. A.Ş."
    assert f.satici.vergi_dairesi == "Ceyhan" and f.satici.il == "Adana" and f.satici.ilce == "Ceyhan" and f.satici.adres == "Sanayi Cad. No 5"
    assert f.alici.kimlik == MUKELLEF_VKN and f.alici.unvan == "Örnek Gıda Ltd."
    assert [k.ad for k in f.kalemler] == ["Piliç yemi", "Nakliye"]
    k = f.kalemler[0]
    assert (k.sira, k.miktar, k.birim, k.birim_adi, k.birim_fiyat, k.tutar, k.kdv_orani, k.kdv_tutari, k.satici_kodu) == \
        ("1", Decimal("1200"), "KGM", "Kilogram", Decimal("10.30"), Decimal("12360.00"), Decimal("20"), Decimal("2472.00"), "PY-01")
    assert f.toplamlar.mal_hizmet == Decimal("12860.00") and f.toplamlar.kdv == Decimal("2572.00") and f.toplamlar.vergi == Decimal("2572.00")
    assert f.toplamlar.vergiler_dahil == f.toplamlar.odenecek == Decimal("15432.00") and f.toplamlar.tevkifat == 0
    assert [(v.tur_kodu, v.ad, v.oran, v.matrah, v.tutar) for v in f.vergiler] == [("0015", "KDV", Decimal("20"), Decimal("12860.00"), Decimal("2572.00"))]
    assert f.odeme is not None and (f.odeme.yontem_kodu, f.odeme.yontem, f.odeme.vade, f.odeme.iban, f.odeme.aciklama) == \
        ("42", "Banka hesabına ödeme", "2026-11-05", "TR120001000000000000000001", "30 gün vade")
    assert f.uyarilar == [] and f.tutarli is True


def test_satir_iskontosu_farkli_oranlar_ve_sahis_alici():
    kalemler = [{"ad": "Un", "miktar": "100", "birim": "KGM", "fiyat": "20.00", "kdv": "1", "iskonto": "100.00"},
                {"ad": "Danışmanlık", "miktar": "2", "birim": "HUR", "fiyat": "1500.00", "kdv": "20"}]
    tckn = tckn_uret()
    f = oku(fatura_xml(kalemler=kalemler, alici=(tckn, "Ayşe Yılmaz"), alici_sahis=True, profil="EARSIVFATURA"))
    assert f.belge_turu == "earsiv"
    assert f.kalemler[0].iskonto == Decimal("100.00") and f.kalemler[0].tutar == Decimal("1900.00") and f.kalemler[0].kdv_tutari == Decimal("19.00")
    assert f.kalemler[1].birim_adi == "Saat" and f.kalemler[1].kdv_tutari == Decimal("600.00")
    assert [(v.oran, v.tutar) for v in f.vergiler] == [(Decimal("1"), Decimal("19.00")), (Decimal("20"), Decimal("600.00"))]
    assert f.alici.kimlik == tckn and f.alici.kimlik_turu == "tckn" and f.alici.unvan == "Ayşe Yılmaz"


def test_tevkifat_okunur():
    f = oku(fatura_xml(tur="TEVKIFAT", tevkifat={"kod": "601", "oran": "40"}))
    assert len(f.tevkifatlar) == 1
    t = f.tevkifatlar[0]
    assert (t.kod, t.oran, t.matrah, t.tutar) == ("601", Decimal("40"), Decimal("2572.00"), Decimal("1028.80")) and t.ad.startswith("Yapım işleri")
    assert f.toplamlar.tevkifat == Decimal("1028.80") and f.toplamlar.odenecek == Decimal("15432.00") - Decimal("1028.80")
    assert f.kalemler[0].tevkifat_orani == Decimal("40")
    assert f.sozluk()["toplamlar"]["tevkifat"] == "1028.80"  # type: ignore[index]


def test_vergi_toplami_alt_toplamlardan():
    """Gerçek faturalarda başlıktaki vergi tutarı tevkifat düşülmüş yazılabiliyor ya da KDV dışı vergiyi içermeyebiliyor; alt
    toplamlar her vergiyi tam yazar. Kırılırsa: vergi toplamı yanlış okunur; doğrulama tevkifatlı faturaya "tutmuyor" der ve
    öneride maliyete eklenecek KDV dışı vergi kaybolur."""
    f = oku(fatura_xml(tur="TEVKIFAT", tevkifat={"kod": "627", "oran": "50"}, baslik_vergi="net"))
    assert (f.toplamlar.vergi, f.toplamlar.kdv, f.toplamlar.tevkifat) == (Decimal("2572.00"), Decimal("2572.00"), Decimal("1286.00"))
    btv = [{"kod": "4071", "oran": "5", "matrah": "6000.00", "tutar": "300.00"}]
    f = oku(fatura_xml(diger_vergiler=btv, baslik_vergi="2572.00", yuvarlama="0.89"))
    t = f.toplamlar
    assert (t.vergi, t.kdv, t.yuvarlama, t.vergiler_dahil, t.odenecek) == (Decimal("2872.00"), Decimal("2572.00"), Decimal("0.89"), Decimal("15732.00"), Decimal("15732.89"))
    assert [(v.tur_kodu, v.tutar) for v in f.vergiler] == [("4071", Decimal("300.00")), ("0015", Decimal("2572.00"))]


def test_vergi_adi_faturada_yoksa_resmi_listeden():
    """Faturada vergi adı yazmıyorsa ad resmî listeden (GİB UBL-TR vergi türleri), yazıyorsa faturadaki; listede de yoksa kod (uydurma
    yok). Kırılırsa: ekranda vergi yerine çıplak kod ya da başka bir verginin adı görünür — T-37 öncesi 4071 listede yoktu, 1048'e
    "elektrik ve havagazı tüketim vergisi" yazılmıştı."""
    vergiler = [{"kod": kod, "oran": "1", "matrah": "1000.00", "tutar": "10.00", "ad": ad}
                for kod, ad in (("4071", ""), ("1048", ""), ("8005", "ELK. TÜK. VERGİSİ"), ("9999", ""))]
    f = oku(fatura_xml(diger_vergiler=vergiler))
    assert {v.tur_kodu: v.ad for v in f.vergiler if v.tur_kodu != "0015"} == {
        "4071": "Elektrik ve havagazı tüketim vergisi", "1048": "Damga vergisi (5035 sayılı Kanun)", "8005": "ELK. TÜK. VERGİSİ", "9999": "9999"}

def test_zarf_icinde_iki_fatura_ve_sozluk_metin_tutar():
    zarf = zarf_xml(fatura_govdesi(numara="ABC2026000000001"), fatura_govdesi(numara="ABC2026000000002", satici=(BASKA_VKN, "Başka A.Ş.")))
    faturalar = oku_hepsi(zarf, "zarf.xml")
    assert [f.numara for f in faturalar] == ["ABC2026000000001", "ABC2026000000002"]
    s = faturalar[0].sozluk()
    assert s["kalemler"][0]["tutar"] == "12360.00" and s["toplamlar"]["odenecek"] == "15432.00" and s["tutarli"] is True  # type: ignore[index]


def test_yon_mukellefe_gore():
    gelen = oku(fatura_xml())  # alıcı mükellef
    giden = oku(fatura_xml(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Müşteri A.Ş.")))
    ilgisiz = oku(fatura_xml(alici=(BASKA_VKN, "Başka Ltd.")))
    assert yon_belirle(gelen, MUKELLEF_VKN) == "gelen"
    assert yon_belirle(giden, MUKELLEF_VKN) == "giden"
    assert yon_belirle(ilgisiz, MUKELLEF_VKN) is None


@pytest.mark.parametrize("bayt, parca", [
    (b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><Invoice/>', "DOCTYPE"),
    (b"<Invoice", "XML"),
    (b'<?xml version="1.0"?><Baska/>', "Invoice bulunamad"),
    (fatura_xml().replace(b"<cbc:UUID>", b"<cbc:UUIDX>").replace(b"</cbc:UUID>", b"</cbc:UUIDX>"), "ETTN"),
])
def test_okunamayan_belge_acik_hata(bayt: bytes, parca: str):
    with pytest.raises(EFaturaOkumaHatasi) as hata:
        oku_hepsi(bayt)
    assert parca in str(hata.value)
