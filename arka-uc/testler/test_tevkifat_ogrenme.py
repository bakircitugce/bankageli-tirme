"""
Tevkifat tablosunun öğrenilmesi (T-26 b; K-36 a, d; K-46; K-61) — saf kurallar. Plan adlarında tevkifat işareti YOK ("5/10", "tevkif",
"sorumlu", tevkifat kodu yazmayan büro; gerçek ölçümde adları silinmiş planın benzetimi): tablo adlardan boş çıkar, öğrenilenle dolar.
Kaynaklar: müşavirin onayladığı kayıt (oneri/tevkifat_izi.py) ve geçmiş defterin tevkifatlı fişi (defter/tevkifat_ogrenme.py); öncelik
onay → defter → ad; defterde çoğunluk, eşitlikte hiçbiri. 5/10'da olağan ve sorumlu KDV eşittir: sorumlu yalnız kanıtla öğrenilir.
Kırılırsa: müşavirin düzeltmesi unutulur (her tevkifatlı faturada aynı düzeltme), yanlış hesap "öğrenilir" ya da olağan alışların KDV'si
"sorumlu sıfatıyla" hesabına gider (ölçümde adsız planda 59 alışın 57'si) — hiçbir toplam kontrolü bunu yakalamaz.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

from defter_fikstur import Fis, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from test_tevkifat_tablosu import plan_kur as adli_plan
from uygulama.defter import okuyucu as defter_okuyucu
from uygulama.defter.tevkifat_ogrenme import izler as defter_izleri
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.oneri.motor import Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan
from uygulama.oneri.tevkifat import Ogrenilen, ogrenilenle, tablo_cikar
from uygulama.oneri.tevkifat_izi import kayit_izleri, kayit_satirlari
from uygulama.oneri.tevkifat_ogrenme import defterden

BUGUN = date(2026, 11, 22)
NACE = "46.39.01"
KALEM = [{"ad": "İnşaat demiri", "miktar": "10", "birim": "C62", "fiyat": "100.00", "kdv": "20"}]  # matrah 1.000, KDV 200
_ADSIZ = [
    ("120", "ALICILAR", None, False), ("120.01", "ALICILAR", "120", False), ("120.01.001", "AKDENİZ GIDA LTD", "120.01", True),
    ("136", "DİĞER ÇEŞİTLİ ALACAKLAR", None, False), ("136.01.001", "DİĞER ALACAK", "136", True),
    ("153", "TİCARİ MALLAR", None, False), ("153.01", "TİCARİ MALLAR", "153", False), ("153.01.001", "TİCARİ MAL", "153.01", True),
    ("191", "İNDİRİLECEK KDV", None, False), ("191.01", "İNDİRİLECEK KDV", "191", False), ("191.01.020", "%20 İNDİRİLECEK KDV", "191.01", True),
    ("191.02", "İNDİRİLECEK KDV (2)", "191", False), ("191.02.020", "%20 İNDİRİLECEK KDV (2)", "191.02", True),  # sorumlu; adında yazmıyor
    ("320", "SATICILAR", None, False), ("320.01", "SATICILAR", "320", False), ("320.01.001", "YILDIZ YEM SANAYİ A.Ş.", "320.01", True),
    ("360", "ÖDENECEK VERGİ VE FONLAR", None, False), ("360.01", "ÖDENECEK VERGİ VE FONLAR", "360", False),
    ("360.01.005", "ÖDENECEK KDV A", "360.01", True), ("360.01.006", "ÖDENECEK KDV B", "360.01", True),
    ("391", "HESAPLANAN KDV", None, False), ("391.01", "HESAPLANAN KDV", "391", False), ("391.01.008", "%20 KDV", "391.01", True),
    ("391.01.011", "HESAPLANAN KDV B", "391.01", True), ("392", "DİĞER KDV", None, False), ("392.01", "DİĞER KDV", "392", True),
    ("600", "YURTİÇİ SATIŞLAR", None, False), ("600.01", "YURTİÇİ SATIŞLAR", "600", False), ("600.01.008", "%20 SATIŞLAR", "600.01", True),
    ("600.01.011", "YURTİÇİ SATIŞLAR B", "600.01", True),
    ("740", "HİZMET ÜRETİM MALİYETİ", None, False), ("740.01", "HİZMET ÜRETİM MALİYETİ", "740", False), ("740.01.001", "DEMİR ÇELİK", "740.01", True),
    ("770", "GENEL YÖNETİM GİDERLERİ", None, False), ("770.01", "GENEL YÖNETİM GİDERLERİ", "770", False), ("770.01.028", "KIRTASİYE", "770.01", True),
]


def plan_kur() -> Plan:
    """Adsız plan; bütün tutarlar 0 (defterden tamamlanan hesaplar gibi, T-24): olağan seçim kod sırasına kalır."""
    satirlar = [{"kod": k, "ad": a, "ust": u, "yaprak": y, "borc": Decimal("0"), "alacak": Decimal("0")} for k, a, u, y in _ADSIZ]
    kdv = [{"kod": "191.01.020", "tur": "indirilecek", "oran": 20}, {"kod": "191.02.020", "tur": "indirilecek", "oran": 20},
           {"kod": "391.01.008", "tur": "hesaplanan", "oran": 20}, {"kod": "391.01.011", "tur": "hesaplanan", "oran": None}]
    return Plan.satirlardan(satirlar, {"kdv": kdv, "satis": [{"kod": "600.01.008", "kok": "600", "oran": 20}, {"kod": "600.01.011", "kok": "600", "oran": None}],
                                      "giderler": [{"kod": "770.01.028", "ad": "KIRTASİYE"}]})


def _alis(**secenekler: object) -> dict:
    return fatura_oku(fatura_xml(**secenekler)).sozluk()  # type: ignore[arg-type]


def _satis(**secenekler: object) -> dict:
    return fatura_oku(fatura_xml(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=("8475639201", "Akdeniz Gıda Ltd."), **secenekler)).sozluk()  # type: ignore[arg-type]


def _oneri(f: dict, yon: str = "gelen", ogrenilen: dict | None = None, acik: bool = True) -> Oneri:
    return oneri_uret(f, yon, plan_kur(), [], NACE, "7A", False, BUGUN, tevkifat_acik=acik, tevkifat_ogrenilen=ogrenilen)


def _satirlar(o: Oneri) -> dict[str, tuple[str, str]]:
    return {s.hesap_kodu: (str(s.borc), str(s.alacak)) for s in o.satirlar}


def _neden(o: Oneri, kod: str) -> dict | None:
    return next((n.ayrinti for n in o.nedenler if n.kod == kod), None)


def _k(kod: str, borc: str = "0.00", alacak: str = "0.00") -> dict[str, object]:
    return {"hesap_kodu": kod, "hesap_adi": kod, "borc": borc, "alacak": alacak}


def _izler(f: dict, kayit: list[dict[str, object]], yon: str = "gelen", gec: bool = False, bilinen: frozenset[str] = frozenset(),
           kullanim: dict[str, int] | None = None) -> set[tuple[str, str, str]]:
    return {(i.rol, i.anahtar, i.hesap_kodu) for i in kayit_izleri(f, yon, kayit_satirlari(kayit), gec, bilinen, kullanim or {})}


def test_ogrenilen_sorumlu_olagan_kdv_seciminde_disarida():
    """Kırılırsa: adında "sorumlu" yazmayan planda olağan alışların KDV'si sorumlu hesabına gider (ölçüm: 59 alışın 57'si)."""
    f = _alis(kalemler=KALEM)
    assert _satirlar(_oneri(f))["191.02.020"] == ("200.00", "0.00"), "ön koşul: öğrenmeden, tutarlar eşitken kod sırasıyla sorumluya kayar"
    ogrenilen = {("sorumlu", "20"): Ogrenilen("191.02.020", "%20 İNDİRİLECEK KDV (2)", "defter")}
    s = _satirlar(_oneri(f, ogrenilen=ogrenilen))
    assert s["191.01.020"] == ("200.00", "0.00") and "191.02.020" not in s, "öğrenilen sorumlu hesap olağan seçimde dışarıda"
    assert "191.02.020" in _satirlar(_oneri(f, ogrenilen=ogrenilen, acik=False)), "tablo kapalıyken öğrenilen de okunmaz"


def test_onaydan_ogrenilen_tablo_tevkifatli_oneride():
    """Kırılırsa: müşavirin bir kez düzelttiği 360 kırılımı, sorumlu hesap ve matrah bir sonraki tevkifatlı faturada yine yanlış gelir."""
    f = _alis(kalemler=KALEM, tevkifat={"kod": "627", "oran": "50"})  # tevkifat 100, ödenecek 1.100
    once = _oneri(f)
    assert _neden(once, "tevkifat_tablo_yok")["eksik"] == "kesinti,sorumlu", "ön koşul: adsız planda tablo boş"  # type: ignore[index]
    ogrenilen = {("kesinti", "50"): Ogrenilen("360.01.005", "ÖDENECEK KDV A", "onay"), ("sorumlu", "20"): Ogrenilen("191.02.020", "", "onay"),
                 ("matrah", "627"): Ogrenilen("740.01.001", "DEMİR ÇELİK", "onay")}
    o = _oneri(f, ogrenilen=ogrenilen)
    assert _satirlar(o) == {"740.01.001": ("1000.00", "0.00"), "191.01.020": ("100.00", "0.00"), "191.02.020": ("100.00", "0.00"),
                            "360.01.005": ("0.00", "100.00"), "320.01.001": ("0.00", "1100.00")}
    assert _neden(o, "tevkifat_onaydan") == {"hesap": "191.02.020,360.01.005,740.01.001"} and _neden(o, "tevkifat_tablo_yok") is None
    assert _neden(o, "tevkifat_defterden") is None and o.kaynak == "tevkifat" and o.guven > once.guven


def test_ogrenilen_adlarin_ustune_kaynagiyla_ve_tablo_bozulmaz():
    """Kırılırsa: öğrenilen hesap adlardan gelene yenilir (K-36 d çalışmaz) ya da ad tablosu yerinde değişir (başka öneriye sızar)."""
    plan = adli_plan()
    adlar = tablo_cikar(plan)
    yeni = ogrenilenle(adlar, {("kesinti", "50"): Ogrenilen("360.01.002", "ÖDENECEK KDV", "defter"),
                               ("sorumlu", "20"): Ogrenilen("191.77.020", "PLANDA YOK", "onay"),
                               ("izleme_alacak", ""): Ogrenilen("136.01.001", "", "onay")}, plan)
    assert (yeni.kesinti[50].hesap.kod, yeni.kesinti[50].kaynak, yeni.kesinti[30].kaynak) == ("360.01.002", "defter", "ad")
    assert (yeni.sorumlu[20].hesap.kod, yeni.sorumlu[20].hesap.ad, yeni.sorumlu[20].kaynak) == ("191.77.020", "PLANDA YOK", "onay"), "planda yoksa kaydın adıyla"
    assert yeni.izleme_alacak is not None and yeni.izleme_alacak.kaynak == "onay"
    assert {"191.109.20", "191.77.020"} <= yeni.sorumlu_kodlari
    assert adlar.kesinti[50].hesap.kod == "360.01.008" and adlar.sorumlu[20].hesap.kod == "191.109.20", "ad tablosu yerinde kalır"


def test_defterden_cogunluk_esitlikte_hicbiri():
    """Kırılırsa: defterde iki hesap eşit görülünce biri uydurulur ya da tek fişlik istisna çoğunluğu yener."""
    satirlar = [{"rol": "kesinti", "anahtar": "50", "hesap_kodu": "360.01.005", "hesap_adi": "A", "fis": 3},
                {"rol": "kesinti", "anahtar": "50", "hesap_kodu": "360.01.006", "hesap_adi": "B", "fis": 1},
                {"rol": "sorumlu", "anahtar": "20", "hesap_kodu": "191.02.020", "hesap_adi": "S", "fis": 2},
                {"rol": "sorumlu", "anahtar": "20", "hesap_kodu": "191.03.020", "hesap_adi": "T", "fis": 2},
                {"rol": "kesinti", "anahtar": "30", "hesap_kodu": "360.01.006", "hesap_adi": "B", "fis": 1}]
    assert defterden(satirlar) == {("kesinti", "50"): Ogrenilen("360.01.005", "A", "defter"), ("kesinti", "30"): Ogrenilen("360.01.006", "B", "defter")}


def test_kayit_izi_alis_3_10_tutarla():
    """Kırılırsa: 3/10'da (olağan ≠ sorumlu tutar) bile düzeltme öğrenilmez ya da olağan hesap "sorumlu" öğrenilir."""
    f = _alis(kalemler=KALEM, tevkifat={"kod": "625", "oran": "30"})  # KDV 200, tevkifat 60, ödenecek 1.140
    kayit = [_k("740.01.001", "1000.00"), _k("191.01.020", "140.00"), _k("191.02.020", "60.00"), _k("360.01.006", alacak="60.00"),
             _k("320.01.001", alacak="1140.00")]
    assert _izler(f, kayit) == {("kesinti", "30", "360.01.006"), ("sorumlu", "20", "191.02.020"), ("matrah", "625", "740.01.001")}


def test_kayit_izi_5_10_esitlikte_yalniz_kanitla():
    """Kırılırsa: 5/10'da eşit iki KDV satırından biri tahminle "sorumlu" öğrenilir; yanlışsa olağan alışların KDV'si oraya itilir."""
    f = _alis(kalemler=KALEM, tevkifat={"kod": "627", "oran": "50"})  # KDV 200, tevkifat 100
    kayit = [_k("740.01.001", "1000.00"), _k("191.01.020", "100.00"), _k("191.02.020", "100.00"), _k("360.01.005", alacak="100.00"),
             _k("320.01.001", alacak="1100.00")]

    def sorumlu(bilinen: frozenset[str] = frozenset(), kullanim: dict[str, int] | None = None) -> str | None:
        return next((k for r, _, k in _izler(f, kayit, bilinen=bilinen, kullanim=kullanim) if r == "sorumlu"), None)

    assert sorumlu() is None, "kanıt yoksa öğrenilmez"
    assert sorumlu(frozenset({"191.02.020"})) == "191.02.020", "biri zaten sorumlu biliniyor (ad, defter, önceki onay)"
    assert sorumlu(kullanim={"191.01.020": 3}) == "191.02.020", "öteki tevkifatsız alışlarda tek KDV hesabı (olağan)"
    assert sorumlu(kullanim={"191.01.020": 2}) is None, "kanıt eşiğin altında"
    assert sorumlu(kullanim={"191.01.020": 9, "191.02.020": 1}) is None, "ikisi de olağan kullanılmış"
    assert sorumlu(kullanim={"191.02.020": 3}) == "191.01.020", "kanıt hangi kodda olursa: kanıtlı olan olağan, öteki sorumlu"
    assert sorumlu(kullanim={"191.01.020": 1, "191.02.020": 9}) is None, "ikisi de olağan kullanılmış (öteki yönden)"
    assert sorumlu(frozenset({"191.01.020", "191.02.020"})) is None
    assert ("kesinti", "50", "360.01.005") in _izler(f, kayit), "360 her durumda öğrenilir"
    tek = [_k("740.01.001", "1000.00"), _k("191.01.020", "200.00"), _k("360.01.005", alacak="100.00"), _k("320.01.001", alacak="1100.00")]
    assert _izler(f, tek, kullanim={"191.01.020": 9}) == {("kesinti", "50", "360.01.005"), ("matrah", "627", "740.01.001")}, "tek KDV hesabı: sorumlu yok"
    tam = _alis(kalemler=KALEM, tevkifat={"kod": "801", "oran": "100"})  # tam tevkifat: KDV'nin tamamı 200 tevkif edilir
    tam_kayit = [_k("740.01.001", "1000.00"), _k("191.01.020", "200.00"), _k("360.01.005", alacak="200.00"), _k("320.01.001", alacak="1000.00")]
    assert not any(r == "sorumlu" for r, _, _ in _izler(tam, tam_kayit)), "tek kodun toplamı tevkifata eşit olsa da (10/10): olağanı ayırmayan büro olabilir"


def test_kayit_izi_matrah_karisik_faturada_ve_gec_faturada_yok():
    """Kırılırsa: karışık faturada tevkifatsız kalemin hesabı matrah öğrenilir; geç gelen faturanın 689'u tevkifat koduna yapışır (T-17 b)."""
    kalemler = [*KALEM, {"ad": "Kırtasiye", "miktar": "1", "birim": "C62", "fiyat": "500.00", "kdv": "20", "tevkifatsiz": "1"}]
    f = _alis(kalemler=kalemler, tevkifat={"kod": "627", "oran": "50"})  # matrah 1.500, KDV 300, tevkifat 100, ödenecek 1.700
    kayit = [_k("740.01.001", "1000.00"), _k("770.01.028", "500.00"), _k("191.01.020", "200.00"), _k("191.02.020", "100.00"),
             _k("360.01.005", alacak="100.00"), _k("320.01.001", alacak="1700.00")]
    assert ("matrah", "627", "740.01.001") in _izler(f, kayit), "tevkifatlı kalemlerin tutarı kadar olan hesap"
    gec = _izler(f, kayit, gec=True)
    assert not any(r == "matrah" for r, _, _ in gec) and ("sorumlu", "20", "191.02.020") in gec


def test_kayit_izi_satis_ve_oneride():
    """Kırılırsa: tevkifatlı satışın düzeltmesi öğrenilmez (satış / hesaplanan kırılımı, 136 / 392 izleme çifti her seferinde elle)."""
    f = _satis(kalemler=KALEM, tevkifat={"kod": "616", "oran": "40"})  # matrah 1.000, KDV 200, tevkifat 80, ödenecek 1.120
    kayit = [_k("120.01.001", "1120.00"), _k("600.01.011", alacak="1000.00"), _k("391.01.011", alacak="120.00"), _k("136.01.001", "80.00"),
             _k("392.01", alacak="80.00")]
    izler = _izler(f, kayit, yon="giden")
    assert izler == {("izleme_alacak", "", "136.01.001"), ("izleme_borc", "", "392.01"), ("hesaplanan", "40", "391.01.011"), ("satis", "40", "600.01.011")}
    o = _oneri(f, "giden", {(r, a): Ogrenilen(k, k, "onay") for r, a, k in izler})
    assert _satirlar(o) == {"120.01.001": ("1120.00", "0.00"), "600.01.011": ("0.00", "1000.00"), "391.01.011": ("0.00", "120.00"),
                            "136.01.001": ("80.00", "0.00"), "392.01": ("0.00", "80.00")}


def _fis(tarih: str, satirlar: list[tuple[str, str, str]]) -> Fis:
    return Fis(tarih, [(kod, "HESAP", yon, tutar, "FT ORN") for kod, yon, tutar in satirlar], aciklama="ALIŞ")


UC_ONDA = _fis("03/09/2026", [("740.01.001", "B", "1000.00"), ("191.01.020", "B", "140.00"), ("191.02.020", "B", "60.00"),
                              ("360.01.006", "A", "60.00"), ("320.01.001", "A", "1140.00")])
BES_ONDA = _fis("10/09/2026", [("740.01.001", "B", "1000.00"), ("191.01.020", "B", "100.00"), ("191.02.020", "B", "100.00"),
                               ("360.01.005", "A", "100.00"), ("320.01.001", "A", "1100.00")])
BOLUNMUS = _fis("12/09/2026", [("153.01.001", "B", "500.00"), ("740.01.001", "B", "1000.00"), ("191.01.020", "B", "100.00"),
                               ("191.01.020", "B", "100.00"), ("191.02.020", "B", "100.00"), ("360.01.005", "A", "100.00"), ("320.01.001", "A", "1700.00")])
STOPAJ = _fis("15/09/2026", [("770.01.028", "B", "1000.00"), ("360.01.007", "A", "200.00"), ("320.01.002", "A", "800.00")])
SMM = _fis("16/09/2026", [("770.01.028", "B", "1000.00"), ("191.01.020", "B", "200.00"), ("360.01.007", "A", "200.00"), ("320.01.002", "A", "1000.00")])
OLAGAN = _fis("05/09/2026", [("153.01.001", "B", "1000.00"), ("191.01.020", "B", "200.00"), ("320.01.001", "A", "1200.00")])
IKI_360 = _fis("18/09/2026", [("740.01.001", "B", "1000.00"), ("191.01.020", "B", "100.00"), ("191.02.020", "B", "100.00"),
                              ("360.01.005", "A", "100.00"), ("360.01.007", "A", "50.00"), ("320.01.001", "A", "1050.00")])
SATIS = _fis("20/09/2026", [("120.01.001", "B", "1120.00"), ("600.01.011", "A", "1000.00"), ("391.01.011", "A", "120.00"), ("136.01.001", "B", "80.00"),
                            ("392.01", "A", "80.00")])


def _defter(*fisler: Fis) -> set[tuple[str, str, str, str]]:
    return {(i.rol, i.anahtar, i.hesap_kodu, i.fis_tarihi.isoformat()) for i in defter_izleri(defter_okuyucu.oku(defter_xlsx(list(fisler))))}


def test_defter_izleri_kalip_bolunmus_fis_ve_satis():
    """Kırılırsa: defterden tevkifat tablosu çıkmaz, kalem kalem bölünmüş fiş (gerçekte 19'da 6) kaçar ya da stopaj / serbest meslek
    fişi tevkifat sanılır (360'ı yanlış orana, olağan KDV'yi sorumluya öğretir); iki 360 satırlı fişte (tevkifat + stopaj) hangisinin
    tevkifat olduğu bilinmez, alınmaz."""
    assert _defter(UC_ONDA, BES_ONDA, BOLUNMUS, STOPAJ, SMM, IKI_360, SATIS) == {
        ("kesinti", "30", "360.01.006", "2026-09-03"), ("sorumlu", "20", "191.02.020", "2026-09-03"),
        ("kesinti", "50", "360.01.005", "2026-09-10"), ("sorumlu", "20", "191.02.020", "2026-09-10"),  # eşitlik aynı defterin 3/10'uyla çözüldü
        ("kesinti", "50", "360.01.005", "2026-09-12"), ("sorumlu", "20", "191.02.020", "2026-09-12"),
        ("izleme_alacak", "", "136.01.001", "2026-09-20"), ("izleme_borc", "", "392.01", "2026-09-20"),
        ("hesaplanan", "40", "391.01.011", "2026-09-20"), ("satis", "40", "600.01.011", "2026-09-20")}


def test_defter_esitlik_kullanimla_ya_da_hic():
    """Kırılırsa: 5/10'dan başka tevkifatı olmayan defterde sorumlu tahminle öğrenilir (yanlışsa olağan KDV oraya itilir)."""
    olaganlar = [replace(OLAGAN, tarih=f"0{g}/09/2026") for g in (5, 6, 7)]
    assert ("sorumlu", "20", "191.02.020", "2026-09-10") in _defter(BES_ONDA, *olaganlar), "üç tevkifatsız alışta tek KDV hesabı: olağan"
    iki = _defter(BES_ONDA, *olaganlar[:2])
    assert not any(r == "sorumlu" for r, _, _, _ in iki) and ("kesinti", "50", "360.01.005", "2026-09-10") in iki, "kanıt az: yalnız 360"
