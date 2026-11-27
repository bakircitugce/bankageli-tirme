"""
Alışta mal / gider ayrımı (T-22): geçmiş defterin alış fişlerinden satıcı başına alış hesabı öğrenilir — tutarlı, tek satıcılı, cari
alacakta olan fiş; hesap borçtaki en büyük ana satır (cari, KDV, tevkifat, iskonto dışı); iade, masraflı ödeme, satıcıdan gelen para,
toplu fiş, satış ve tutmayan fiş alış sayılmaz. Baskın hesap: en az 2 fiş ve en az %60; güçlü ≥ 3 fiş ve ≥ %80. Motorda sıra: kural → geçmiş → kelime →
varsayılan; geçmiş yolu bütün tutarı tek hesaba yazar, nedeni ve güveni söyler; yeni açılacak cari kodunun geçmişine bakılmaz; satış
faturası değişmez.
Kırılırsa: satıcının hep gidere yazılan alışı mala (ya da tersi) önerilir, iade ya da ödeme fişi alış sanılır, tek fişlik ya da dağınık
geçmiş kesin bilgi gibi uygulanır, ya da başka satıcının geçmişi yeni cariye taşınır.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from defter_fikstur import ALIS, SATIS, TOPLU_ODEME, Fis, defter_xlsx
from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.defter import alis_ogrenme, ogrenme, okuyucu
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku as mizan_oku
from uygulama.mizan.hesap_plani import kur
from uygulama.oneri.cari_bulucu import CariGecmisi
from uygulama.oneri.hesap_gecmisi import HesapGecmisi
from uygulama.oneri.kurallar import Kural
from uygulama.oneri.motor import ETKI, Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan

BUGUN = date(2026, 11, 4)
GIDER = Fis("05/09/2026", [("770.01.001", "AKARYAKIT GİD.", "B", "500.00", "FT AKY2026000000003 05/09 PETROL A.Ş."),
                           ("191.01.020", "KDV %20", "B", "100.00", ""), ("320.01.002", "ATLAS NAKLİYAT", "A", "600.00", "FT AKY2026000000003")])
KARISIK = Fis("06/09/2026", [("153.01.001", "TİCARİ MAL A", "B", "300.00", ""), ("770.01.001", "AKARYAKIT GİD.", "B", "700.00", ""),
                             ("191.01.020", "KDV %20", "B", "200.00", ""), ("320.01.001", "ARI YEM", "A", "1200.00", "FT ARI2026000000009")])
IADE = Fis("07/09/2026", [("320.03.001", "CAN AMBALAJ", "B", "120.00", "İADE"), ("153.01.001", "TİCARİ MAL A", "A", "100.00", ""),
                          ("191.01.020", "KDV %20", "A", "20.00", "")])
GERI_ODEME = Fis("08/09/2026", [("102.01.001", "ZİRAAT BANKASI", "B", "50.00", "İADE EFT"), ("320.03.001", "CAN AMBALAJ", "A", "50.00", "")])
IKI_SATICI = Fis("09/09/2026", [("153.01.001", "TİCARİ MAL A", "B", "200.00", ""), ("320.03.001", "CAN AMBALAJ", "A", "100.00", ""),
                                ("320.01.001", "ARI YEM", "A", "100.00", "")])
ODEME_MASRAFLI = Fis("12/09/2026", [("320.03.001", "CAN AMBALAJ", "B", "1000.00", "ÖDEME"), ("780.01.001", "FİNANSMAN GİD.", "B", "5.00", "EFT MASRAFI"),
                                     ("102.01.001", "ZİRAAT BANKASI", "A", "1005.00", "EFT")])
TUTMAYAN = Fis("26/09/2026", [("320.09.009", "SAHTE", "A", "10.00", "FT X"), ("770.01.001", "GİDER", "B", "10.00", "")], toplam_farki="5.00")


@pytest.fixture(scope="module")
def plan() -> Plan:
    belge = mizan_oku(mizan_calisma_kitabi())
    hp = kur(belge)
    return Plan.satirlardan([{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak} for h in hp.hesaplar.values()], cozumle(belge))


@pytest.fixture(scope="module")
def cari() -> CariGecmisi:
    """Satıcı Yıldız Yem defterde 320.03.001'e (CAN AMBALAJ adıyla) işlenmiş (T-20)."""
    return CariGecmisi([{"kok": iz.kok, "hesap_kodu": iz.hesap_kodu, "hesap_adi": iz.hesap_adi, "metin": iz.metin, "son_tarih": iz.son_tarih}
                        for iz in ogrenme.ogren(okuyucu.oku(defter_xlsx([ALIS])))])


def _gecmis(*satirlar: tuple[str, str, str, int]) -> HesapGecmisi:
    return HesapGecmisi([{"cari_kodu": c, "hesap_kodu": h, "hesap_adi": ad, "fis": n} for c, h, ad, n in satirlar])


def _ana(o: Oneri) -> list[tuple[str, Decimal]]:
    """Cari ve KDV dışındaki satırlar (alışın yazıldığı hesap)."""
    return [(s.hesap_kodu, s.borc) for s in o.satirlar if s.hesap_kodu[:3] not in ("320", "191")]


def test_alis_fisleri_ogrenilir_iade_odeme_toplu_satis_tutmayan_atlanir():
    defter = okuyucu.oku(defter_xlsx([ALIS, GIDER, KARISIK, IADE, GERI_ODEME, ODEME_MASRAFLI, IKI_SATICI, SATIS, TOPLU_ODEME, TUTMAYAN]))
    assert [f.tutarli for f in defter.fisler] == [True] * 9 + [False]
    izler = alis_ogrenme.ogren(defter)
    assert [(i.cari_kodu, i.hesap_kodu, i.hesap_adi, i.fis_tarihi.isoformat(), i.tutar) for i in izler] == [
        ("320.03.001", "153.01.001", "TİCARİ MAL A", "2026-09-03", Decimal("1000.00")),
        ("320.01.002", "770.01.001", "AKARYAKIT GİD.", "2026-09-05", Decimal("500.00")),
        ("320.01.001", "770.01.001", "AKARYAKIT GİD.", "2026-09-06", Decimal("700.00")),  # karışık fiş: en büyük satır
    ], "iade ve masraflı ödeme (cari borçta), satıcıdan gelen para (banka borçta), iki satıcılı fiş, satış ve tutmayan fiş alış değil"


@pytest.mark.parametrize(("satirlar", "beklenen"), [
    ([], None),
    ([("153.01.001", 1)], None),  # tek fiş kural değildir
    ([("153.01.001", 2)], ("153.01.001", 2, 2, False)),  # baskın ama az fişli: zayıf
    ([("153.01.001", 3)], ("153.01.001", 3, 3, True)),
    ([("153.01.001", 2), ("770.01.001", 2)], None),  # eşit: program seçmez
    ([("153.01.001", 3), ("770.01.001", 2)], ("153.01.001", 3, 5, False)),  # %60: baskın, karışık
    ([("153.01.001", 4), ("770.01.001", 1)], ("153.01.001", 4, 5, True)),  # %80
    ([("153.01.001", 5), ("770.01.001", 4)], None),  # %56
])
def test_baskin_hesap_esikleri(satirlar: list[tuple[str, int]], beklenen: tuple[str, int, int, bool] | None):
    g = _gecmis(*[("320.03.001", kod, "AD", n) for kod, n in satirlar])
    b = g.baskin("320.03.001")
    assert (None if b is None else (b.hesap_kodu, b.fis, b.toplam, b.guclu)) == beklenen
    assert g.baskin("320.99.999") is None
    assert g.baskin_sayisi() == (0 if beklenen is None else 1)


def test_gecmis_hesap_kelimeden_ve_varsayilandan_once(plan: Plan, cari: CariGecmisi):
    f = fatura_oku(fatura_xml()).sozluk()  # Piliç yemi + Nakliye: kelime / varsayılan gider sanar
    once = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=cari)
    assert once.kaynak in ("kelime", "varsayilan") and "153.01.001" not in dict(_ana(once))
    o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=cari,
                   hesap_gecmisi=_gecmis(("320.03.001", "153.01.001", "ESKİ AD", 4), ("320.03.001", "770.01.001", "AKARYAKIT GİD.", 1)))
    assert o.kaynak == "gecmis" and _ana(o) == [("153.01.001", Decimal(f["toplamlar"]["vergiler_haric"]))], "bütün tutar tek hesaba"
    assert next(s.hesap_adi for s in o.satirlar if s.hesap_kodu == "153.01.001") == "TİCARİ MAL A", "ad plandan"
    neden = next(n for n in o.nedenler if n.kod.startswith("hesap_"))
    assert (neden.kod, neden.etki, neden.ayrinti) == ("hesap_gecmis", Decimal("0"), {"hesap": "153.01.001", "ad": "TİCARİ MAL A", "fis": 4, "toplam": 5})
    assert not [n for n in o.nedenler if n.kod in ("hesap_kelime", "hesap_varsayilan")]
    assert sum(s.borc for s in o.satirlar) == sum(s.alacak for s in o.satirlar)
    kalkan = -sum((n.etki for n in once.nedenler if n.kod in ("hesap_kelime", "hesap_varsayilan", "hesap_ust")), Decimal("0"))
    assert o.guven - once.guven == kalkan > 0, "kelime / varsayılan cezası kalkar; güçlü geçmişin cezası yok"
    zayif = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=cari, hesap_gecmisi=_gecmis(("320.03.001", "153.01.001", "", 2)))
    assert next(n.kod for n in zayif.nedenler if n.kod.startswith("hesap_")) == "hesap_gecmis_zayif"
    assert o.guven - zayif.guven == -ETKI["hesap_gecmis_zayif"] == Decimal("0.15")


def test_dagin_ya_da_tek_fislik_gecmis_ve_kural(plan: Plan, cari: CariGecmisi):
    f = fatura_oku(fatura_xml()).sozluk()
    once = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=cari).sozluk()
    for g in (_gecmis(("320.03.001", "153.01.001", "", 1)), _gecmis(("320.03.001", "153.01.001", "", 2), ("320.03.001", "770.01.001", "", 2))):
        assert oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=cari, hesap_gecmisi=g).sozluk() == once, "öneri değişmez"
    kural = Kural(uuid4(), SATICI_VKN, "gelen", "", "770.01.001", "AKARYAKIT GİD.", "etkin", "onay", 4, 0)
    o = oneri_uret(f, "gelen", plan, [kural], None, None, False, BUGUN, cari_gecmisi=cari, hesap_gecmisi=_gecmis(("320.03.001", "153.01.001", "", 5)))
    assert (o.kaynak, [k for k, _ in _ana(o)]) == ("kural", ["770.01.001"]), "müşavirden öğrenilen kural geçmişten önce gelir"


def test_yeni_cari_kodunun_gecmisine_bakilmaz_plan_disi_hesap(plan: Plan, cari: CariGecmisi):
    f = fatura_oku(fatura_xml()).sozluk()
    yeni = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN)  # geçmiş defter yok: satıcıya yeni cari kodu açılır
    yeni_kod = next(s.hesap_kodu for s in yeni.satirlar if s.hesap_kodu.startswith("320"))
    assert any(n.kod == "cari_yeni" for n in yeni.nedenler)
    o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, hesap_gecmisi=_gecmis((yeni_kod, "153.01.001", "", 5)))
    assert o.kaynak != "gecmis", "plan eskiyse aynı kod defterde başka satıcının olabilir"
    disari = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=cari, hesap_gecmisi=_gecmis(("320.03.001", "770.09.001", "AMBALAJ GİD.", 3)))
    satir = next(s for s in disari.satirlar if s.hesap_kodu == "770.09.001")
    assert (satir.hesap_adi, satir.yeni_hesap) == ("AMBALAJ GİD.", False), "planda yok ama programda var: defterdeki adıyla"


def test_satis_faturasi_degismez(plan: Plan, cari: CariGecmisi):
    f = fatura_oku(fatura_xml(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(BASKA_VKN, "Akdeniz Gıda"))).sozluk()
    g = _gecmis(("320.03.001", "153.01.001", "", 5), ("120.01.0001", "153.01.001", "", 5))
    assert oneri_uret(f, "giden", plan, [], None, None, False, BUGUN, cari_gecmisi=cari, hesap_gecmisi=g).sozluk() == \
        oneri_uret(f, "giden", plan, [], None, None, False, BUGUN, cari_gecmisi=cari).sozluk()

