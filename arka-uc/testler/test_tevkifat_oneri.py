"""
Tevkifatlı faturanın önerisi (T-26; K-36 alış, K-46 satış) — tevkifat tablosu mükellefin planındaki adlardan (test_tevkifat_tablosu
adları, gerçek bütün hesaplı mizandaki yazımla). Alış: matrah tevkifat koduna özel hesaba, KDV iki satır (tevkif edilmeyen olağan 191,
tevkif edilen "sorumlu sıfatıyla" 191), 360 tevkifat oranının kırılımı. Satış: tevkifatlı satış ve hesaplanan KDV kırılımı, 136 / 392
izleme çifti. Tabloda karşılığı olmayan parça uydurulmaz: bugünkü yol + neden + güven düşer. Bayrak kapalıyken eski davranış.
Kırılırsa: tevkifatlı fatura beyannameye yanlış satırdan girer (yanlış 360 kırılımı, tek KDV satırı) ya da olağan alışın KDV'si "sorumlu
sıfatıyla" hesabına yazılır.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

from efatura_fikstur import MUKELLEF_VKN, SATICI_VKN, fatura_xml
from test_tevkifat_tablosu import _ADLAR
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.oneri.kurallar import Kural
from uygulama.oneri.motor import ETKI, Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan

BUGUN = date(2026, 11, 21)
_CARILER = [("120", "ALICILAR", None, False), ("120.01", "ALICILAR", "120", False), ("120.01.001", "AKDENİZ GIDA LTD", "120.01", True),
            ("320", "SATICILAR", None, False), ("320.01", "SATICILAR", "320", False), ("320.01.001", "YILDIZ YEM SANAYİ A.Ş.", "320.01", True),
            ("153", "TİCARİ MALLAR", None, False), ("153.01", "TİCARİ MALLAR", "153", False), ("153.01.001", "TİCARİ MAL", "153.01", True)]
KDV = [{"kod": "191.108.20", "tur": "indirilecek", "oran": 20}, {"kod": "191.109.20", "tur": "indirilecek", "oran": 20},
       {"kod": "191.109.10", "tur": "indirilecek", "oran": 10}, {"kod": "391.01.008", "tur": "hesaplanan", "oran": 20},
       {"kod": "391.01.009", "tur": "hesaplanan", "oran": None}, {"kod": "391.01.011", "tur": "hesaplanan", "oran": None}]
SATIS = [{"kod": "600.01.008", "kok": "600", "oran": 20}, {"kod": "600.01.009", "kok": "600", "oran": None}, {"kod": "600.01.011", "kok": "600", "oran": None}]
NACE = "46.39.01"
ALICI_VKN = "8475639201"


def plan_kur(cikar: tuple[str, ...] = (), tutar: str = "100") -> Plan:
    satirlar = [{"kod": k, "ad": a, "ust": u, "yaprak": y, "borc": Decimal(tutar), "alacak": Decimal("0")} for k, a, u, y in _ADLAR + _CARILER if k not in cikar]
    return Plan.satirlardan(satirlar, {"kdv": [k for k in KDV if k["kod"] not in cikar], "satis": [s for s in SATIS if s["kod"] not in cikar],
                                      "giderler": [{"kod": "770.01.028", "ad": "KIRTASİYE"}, {"kod": "770.01.027", "ad": "TEVKİFATLI İNTERNET REKLAM 625"}]})


def _alis(**secenekler: object) -> dict:
    return fatura_oku(fatura_xml(**secenekler)).sozluk()  # type: ignore[arg-type]


def _satis(**secenekler: object) -> dict:
    return fatura_oku(fatura_xml(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(ALICI_VKN, "Akdeniz Gıda Ltd."), **secenekler)).sozluk()  # type: ignore[arg-type]


def _satirlar(o: Oneri) -> dict[str, tuple[str, str]]:
    return {s.hesap_kodu: (str(s.borc), str(s.alacak)) for s in o.satirlar}


def _dengeli(o: Oneri) -> bool:
    return sum((s.borc for s in o.satirlar), Decimal("0")) == sum((s.alacak for s in o.satirlar), Decimal("0"))


def _neden(o: Oneri, kod: str) -> dict | None:
    return next((n.ayrinti for n in o.nedenler if n.kod == kod), None)


KALEM = [{"ad": "İnşaat demiri", "miktar": "10", "birim": "C62", "fiyat": "100.00", "kdv": "20"}]  # matrah 1.000, KDV 200


def test_alis_5_10_tabloyla():
    f = _alis(kalemler=KALEM, tevkifat={"kod": "627", "oran": "50"})  # tevkifat 100, ödenecek 1.100
    o = oneri_uret(f, "gelen", plan_kur(), [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    assert _satirlar(o) == {"740.01.001": ("1000.00", "0.00"), "191.108.20": ("100.00", "0.00"), "191.109.20": ("100.00", "0.00"),
                            "360.01.008": ("0.00", "100.00"), "320.01.001": ("0.00", "1100.00")}, "KDV iki satır, 360 5/10 kırılımı, matrah kodun hesabı"
    assert _dengeli(o) and o.kaynak == "tevkifat"
    assert _neden(o, "tevkifat_tablo") == {"oran": "5/10", "kod": "627"} and _neden(o, "tevkifat_matrah")["hesap"] == "740.01.001"  # type: ignore[index]
    assert _neden(o, "tevkifat_tablo_yok") is None


def test_alis_3_10_baska_kirilim_ve_kod():
    o = oneri_uret(_alis(kalemler=KALEM, tevkifat={"kod": "625", "oran": "30"}), "gelen", plan_kur(), [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    s = _satirlar(o)
    assert (s["360.01.010"], s["191.109.20"], s["191.108.20"], s["770.01.027"]) == (("0.00", "60.00"), ("60.00", "0.00"), ("140.00", "0.00"), ("1000.00", "0.00"))
    assert "360.01.008" not in s, "3/10 faturası 5/10 kırılımına yazılmaz (eski hata: 7 faturanın 2'sinde)"


def test_bayrak_kapaliyken_eski_davranis_ama_olagan_kdv_sorumluya_gitmez():
    o = oneri_uret(_alis(kalemler=KALEM, tevkifat={"kod": "627", "oran": "50"}), "gelen", plan_kur(), [], NACE, "7A", False, BUGUN)
    s = _satirlar(o)
    assert s["191.108.20"] == ("200.00", "0.00") and "191.109.20" not in s, "kapalıyken KDV tek satır, olağan hesaba"
    assert "740.01.001" not in s and o.kaynak != "tevkifat" and _neden(o, "tevkifat") is not None and _dengeli(o)
    # tevkifatsız alış: tutarlar eşitken (defterden gelen hesaplar, T-24) olağan KDV yine "sorumlu sıfatıyla" hesabına gitmez
    sifir = oneri_uret(_alis(kalemler=KALEM), "gelen", plan_kur(tutar="0"), [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    assert _satirlar(sifir)["191.108.20"] == ("200.00", "0.00") and "191.109.20" not in _satirlar(sifir)


def test_tabloda_karsiligi_yoksa_uydurmaz_guven_duser():
    o = oneri_uret(_alis(kalemler=KALEM, tevkifat={"kod": "601", "oran": "70"}), "gelen", plan_kur(), [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    s = _satirlar(o)
    assert _neden(o, "tevkifat_tablo_yok") == {"oran": "7/10", "kod": "601", "eksik": "kesinti"}
    assert "360.01.008" in s or "360.01.010" in s, "360 bugünkü yolla (en çok kullanılan tevkifat kırılımı)"
    assert s["191.109.20"] == ("140.00", "0.00") and s["191.108.20"] == ("60.00", "0.00"), "sorumlu hesabı biliniyorsa KDV yine ayrılır"
    tam = oneri_uret(_alis(kalemler=KALEM, tevkifat={"kod": "627", "oran": "50"}), "gelen", plan_kur(), [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    assert o.guven < tam.guven and ETKI["tevkifat_tablo_yok"] == Decimal("-0.30"), "K-36 c: eksik tabloda güven düşer (eskiden tevkifat 0)"
    sorumsuz = oneri_uret(_alis(kalemler=KALEM, tevkifat={"kod": "627", "oran": "50"}), "gelen", plan_kur(cikar=("191.109.20", "191.109.10", "191.109")),
                          [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    assert _neden(sorumsuz, "tevkifat_tablo_yok")["eksik"] == "sorumlu" and _satirlar(sorumsuz)["191.108.20"] == ("200.00", "0.00")  # type: ignore[index]


def test_karisik_fatura_kalem_kalem_ve_etkin_kural_once():
    kalemler = [*KALEM, {"ad": "Kırtasiye", "miktar": "1", "birim": "C62", "fiyat": "500.00", "kdv": "20", "tevkifatsiz": "1"}]
    f = _alis(kalemler=kalemler, tevkifat={"kod": "627", "oran": "50"})  # tevkifat yalnız demirin KDV'sinden: 100
    o = oneri_uret(f, "gelen", plan_kur(), [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    s = _satirlar(o)
    assert s["740.01.001"] == ("1000.00", "0.00") and s["770.01.028"] == ("500.00", "0.00"), "tevkifatlı kalem kodun hesabına, öteki kelimeden"
    assert (s["191.108.20"], s["191.109.20"], s["360.01.008"]) == (("200.00", "0.00"), ("100.00", "0.00"), ("0.00", "100.00")) and _dengeli(o)
    kural = Kural(uuid4(), SATICI_VKN, "gelen", "", "153.01.001", "TİCARİ MAL", "etkin", "elle", 5, 0)
    kurallı = oneri_uret(_alis(kalemler=KALEM, tevkifat={"kod": "627", "oran": "50"}), "gelen", plan_kur(), [kural], NACE, "7A", False, BUGUN,
                         tevkifat_acik=True)
    assert "153.01.001" in _satirlar(kurallı) and "740.01.001" not in _satirlar(kurallı) and kurallı.kaynak == "kural", "sıra: kural → tablo"
    assert _satirlar(kurallı)["191.109.20"] == ("100.00", "0.00"), "kural matrahı değiştirir, KDV ve 360 yine tablodan"


def test_satis_4_10_tabloyla_izleme_cifti():
    f = _satis(kalemler=KALEM, tevkifat={"kod": "616", "oran": "40"})  # matrah 1.000, KDV 200, tevkifat 80, ödenecek 1.120
    o = oneri_uret(f, "giden", plan_kur(), [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    assert _satirlar(o) == {"120.01.001": ("1120.00", "0.00"), "600.01.011": ("0.00", "1000.00"), "391.01.011": ("0.00", "120.00"),
                            "136.01.001": ("80.00", "0.00"), "392.01": ("0.00", "80.00")}, "K-46 kalıbı"
    assert _dengeli(o) and _neden(o, "tevkifat_tablo") == {"oran": "4/10", "kod": "616"}


def test_satis_tabloda_eksikse_bugunku_yol():
    f = _satis(kalemler=KALEM, tevkifat={"kod": "616", "oran": "40"})
    o = oneri_uret(f, "giden", plan_kur(cikar=("391.01.011", "136.01.001")), [], NACE, "7A", False, BUGUN, tevkifat_acik=True)
    s = _satirlar(o)
    assert s["600.01.011"] == ("0.00", "1000.00") and s["391.01.008"] == ("0.00", "120.00"), "KDV olağan hesaptan tevkifat düşülerek (bugünkü yol)"
    assert "392.01" not in s and _neden(o, "tevkifat_tablo_yok")["eksik"] == "hesaplanan,izleme" and _dengeli(o)  # type: ignore[index]
    kapali = oneri_uret(f, "giden", plan_kur(), [], NACE, "7A", False, BUGUN)
    assert "600.01.008" in _satirlar(kapali) and "600.01.011" not in _satirlar(kapali), "bayrak kapalıyken tevkifatlı satış kırılımı seçilmez"


def test_olagan_secimde_tevkifata_ayrilmis_hesap_dislanir():
    """Adında %20 de yazan tevkifatlı satış / hesaplanan KDV hesabı (oranı 20 okunur) olağan satışta seçilmez — daha çok kullanılmış olsa da.
    Kırılırsa: tevkifatsız satış tevkifatlı kırılıma yazılır, beyannamede yanlış satır."""
    ek = [("600.01.012", "%20 YURTİÇİ SATIŞLAR 9/10 TEVKİFATLI", "600.01", True), ("391.01.012", "%20 HESAPLANAN KDV 9/10 TEVKİFATLI", "391.01", True)]
    satirlar = [{"kod": k, "ad": a, "ust": u, "yaprak": y, "borc": Decimal("100"), "alacak": Decimal("0")} for k, a, u, y in _ADLAR + _CARILER]
    satirlar += [{"kod": k, "ad": a, "ust": u, "yaprak": y, "borc": Decimal("9000"), "alacak": Decimal("0")} for k, a, u, y in ek]
    plan = Plan.satirlardan(satirlar, {"kdv": KDV + [{"kod": "391.01.012", "tur": "hesaplanan", "oran": 20}],
                                       "satis": SATIS + [{"kod": "600.01.012", "kok": "600", "oran": 20}]})
    o = oneri_uret(_satis(kalemler=KALEM), "giden", plan, [], NACE, "7A", False, BUGUN)
    assert _satirlar(o) == {"120.01.001": ("1200.00", "0.00"), "600.01.008": ("0.00", "1000.00"), "391.01.008": ("0.00", "200.00")}
