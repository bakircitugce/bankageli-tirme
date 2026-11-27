"""
Fatura doğrulaması: temiz belge uyarısız; bozuk belge toplamları "hata" (tutarsız); satır KDV'si yanlışsa uyarı; geçersiz kimlik
uyarı; numara biçimi; tevkifat türüyle tutarsızlık; para birimi bilgisi. Kırılırsa: tutmayan fatura "tutuyor" diye geçer.
"""

from __future__ import annotations

from efatura_fikstur import fatura_xml
from uygulama.efatura.dogrulama import dogrula
from uygulama.efatura.okuyucu import oku


def _kodlar(**secenekler: object) -> dict[str, str]:
    f = oku(fatura_xml(**secenekler))  # type: ignore[arg-type]
    return {u.kod: u.seviye for u in dogrula(f)}


def test_temiz_belge_uyarisiz():
    assert _kodlar() == {}
    assert _kodlar(tur="TEVKIFAT", tevkifat={"kod": "601", "oran": "40"}) == {}


def test_bozuk_toplamlar_hata():
    assert _kodlar(boz={"PayableAmount": "1.00"}) == {"odenecek_tutmuyor": "hata"}
    assert _kodlar(boz={"TaxInclusiveAmount": "15000.00"}) == {"vergi_dahil_tutmuyor": "hata", "odenecek_tutmuyor": "hata"}
    assert _kodlar(boz={"TaxExclusiveAmount": "12000.00"}) == {"vergi_haric_tutmuyor": "hata", "vergi_dahil_tutmuyor": "hata"}
    assert _kodlar(boz={"LineExtensionAmount": "12000.00"}) == {"kalem_toplami_tutmuyor": "uyari", "vergi_haric_tutmuyor": "hata"}
    f = oku(fatura_xml(boz={"PayableAmount": "1.00"}))
    f.uyarilar = dogrula(f)
    assert f.tutarli is False and f.sozluk()["tutarli"] is False


def test_gercek_faturalarda_gorulen_yapilar():
    """15.11.2026 gerçek örnek paketinde doğrulama 192 faturanın 17'sine "tutmuyor" dedi; 16'sında yanlış ya da gereksiz sertti.
    Yapılar burada sahte tutarlarla. Kırılırsa: her tevkifatlı fatura ve KDV dışı vergili fatura (elektrik) onay kuyruğunda
    "tutmuyor" görünür ve olduğu gibi onaylanamaz; ya da gerçekten tutmayan belge "tutuyor" diye geçer."""
    # Başlıktaki vergi tutarı tevkifat düşülmüş yazılır (KDV − tevkifat); alt toplam tam KDV'dir, vergiler dahil onunla tutar
    assert _kodlar(tur="TEVKIFAT", tevkifat={"kod": "627", "oran": "50"}, baslik_vergi="net") == {}
    # KDV dışı vergi (ör. elektrik tüketim vergisi) alt toplamda var, başlık tutarında yok; ödenecek tutar yuvarlanmış
    btv = [{"kod": "4071", "oran": "5", "matrah": "6000.00", "tutar": "300.00"}]
    assert _kodlar(diger_vergiler=btv, baslik_vergi="2572.00", yuvarlama="0.89") == {}
    # Kalemlerde vergi bilgisi hiç yok: satır KDV toplamı karşılaştırılamaz; "tutmuyor" denmez
    assert _kodlar(satir_vergisiz=True) == {}
    # Kalem toplamı belge toplamından kuruş şaşıyor (kalem başına 1 kuruşa kadar): yuvarlama
    assert _kodlar(gizli_matrah="0.02") == {}
    assert _kodlar(gizli_matrah="0.03") == {"kalem_toplami_tutmuyor": "uyari"}, "iki kalemde 2 kuruştan fazlası yuvarlama değil"
    # Kalemlerde görünmeyen tutar belge matrahında; belge toplamları kendi içinde tutarlı → hata değil uyarı (kayıt belge toplamından)
    assert _kodlar(gizli_matrah="250.00") == {"kalem_toplami_tutmuyor": "uyari", "kdv_toplami_tutmuyor": "uyari"}
    f = oku(fatura_xml(gizli_matrah="250.00"))
    f.uyarilar = dogrula(f)
    assert f.tutarli is True
    assert next(u for u in f.uyarilar if u.kod == "kalem_toplami_tutmuyor").ayrinti == {"kalemler": "12860.00", "belge": "13110.00", "fark": "250.00"}
    # Ödenecek tutar vergiler dahil toplamdan fazla (vergi dışı başka kalem; ör. cihaz taksidi): gerçekten tutmuyor, insana düşer
    assert _kodlar(boz={"PayableAmount": "15570.04"}) == {"odenecek_tutmuyor": "hata"}
    # Tevkifat başlıkta net yazılmış olsa da vergiler dahil gerçekten bozuksa yakalanır
    assert _kodlar(tur="TEVKIFAT", tevkifat={"kod": "627", "oran": "50"}, baslik_vergi="net", boz={"TaxInclusiveAmount": "15000.00"}) == {
        "vergi_dahil_tutmuyor": "hata", "odenecek_tutmuyor": "hata"}


def test_satir_kdv_ve_kimlik_uyarilari():
    kalemler = [{"ad": "Un", "miktar": "10", "birim": "KGM", "fiyat": "100.00", "kdv": "20", "kdv_tutari": "150.00"}]
    kodlar = _kodlar(kalemler=kalemler)
    assert kodlar == {"kdv_tutmuyor": "uyari"}, kodlar  # satır KDV'si yanlış ama belge toplamları o yanlışla tutarlı üretildi
    assert _kodlar(satici=("1234567891", "Yanlış VKN A.Ş.")) == {"satici_kimlik_gecersiz": "uyari"}
    assert _kodlar(alici=("", "Kimliksiz")) == {"alici_kimlik_yok": "hata"}


def test_numara_tevkifat_para_birimi():
    assert _kodlar(numara="FTR-12") == {"numara_bicimi": "uyari"}
    assert _kodlar(tur="TEVKIFAT") == {"tevkifat_yok": "uyari"}
    assert _kodlar(tur="SATIS", tevkifat={"kod": "601", "oran": "40"}) == {"tevkifat_turu_degil": "bilgi"}
    assert _kodlar(para_birimi="USD") == {"para_birimi_try_degil": "bilgi", "kur_yok": "uyari"}, "T-16: kur olmadan TL kaydı önerilmez"
    assert _kodlar(para_birimi="USD", kur={"oran": "34.5678"}) == {"para_birimi_try_degil": "bilgi"}
    for kur in ({"oran": "34.5678", "hedef": "EUR"}, {"oran": "34.5678", "kaynak": "EUR"}, {"oran": "0"}, {"oran": "otuz"}):
        assert _kodlar(para_birimi="USD", kur=kur) == {"para_birimi_try_degil": "bilgi", "kur_gecersiz": "uyari"}, kur
    assert _kodlar(kalemler=[]) == {"kalem_yok": "hata"}
