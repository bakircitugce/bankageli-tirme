"""
Motor: alış kaydı (mal + gider kalemleri, KDV alt hesabı, yeni cari), etkin kural her şeyi tek hesaba yazar, gölge kural
kaydedilir ama uygulanmaz, satış kaydı (120/600/391), tevkifatlı alış ve satış dengeli, iade uygulanamaz, kontroller (belge
hatası güveni düşürür, mükerrer, gelecek tarih), kuruş dağıtımı. Kırılırsa: borç ≠ alacak bir kayıt önerilir ya da güven yalan söyler.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from efatura_fikstur import MUKELLEF_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku as mizan_oku
from uygulama.mizan.hesap_plani import kur
from uygulama.oneri.kurallar import Kural
from uygulama.oneri.motor import Oneri, dagit, oneri_uret
from uygulama.oneri.plan_secici import Plan
from test_oneri_plan import plan_yapraklarla

BUGUN = date(2026, 11, 4)
NACE_TICARET = "46.32.01"


@pytest.fixture(scope="module")
def plan() -> Plan:
    belge = mizan_oku(mizan_calisma_kitabi())
    hp = kur(belge)
    return Plan.satirlardan([{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak} for h in hp.hesaplar.values()], cozumle(belge))


def _fatura(**secenekler: object) -> dict:
    return fatura_oku(fatura_xml(**secenekler)).sozluk()  # type: ignore[arg-type]


def _kural(kimlik: str, yon: str, hesap: str, durum: str, kelime: str = "", dogru: int = 0) -> Kural:
    return Kural(uuid4(), kimlik, yon, kelime, hesap, "", durum, "elle", dogru, 0)


def _dengeli(o: Oneri) -> bool:
    return sum((s.borc for s in o.satirlar), Decimal("0")) == sum((s.alacak for s in o.satirlar), Decimal("0"))


def _satir(o: Oneri, kod: str):
    return next(s for s in o.satirlar if s.hesap_kodu == kod)


def test_alis_kaydi_mal_gider_kdv_yeni_cari(plan: Plan):
    o = oneri_uret(_fatura(), "gelen", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert o.uygulanabilir and _dengeli(o) and o.kaynak == "kelime"
    assert _satir(o, "153.01.001").borc == Decimal("12360.00"), "piliç yemi: kelime yok, ticaret NACE → ticari mal yaprağı"
    assert _satir(o, "770").borc == Decimal("500.00") and _satir(o, "770").yeni_hesap, "nakliye: kelime → gider, yaprak yok → üst 770"
    assert _satir(o, "191.01.020").borc == Decimal("2572.00")
    cari = _satir(o, "320.30.001")
    assert cari.alacak == Decimal("15432.00") and cari.yeni_hesap, "Y harf grubu yok: 320'de A=01, C=03 aralıklı → alfabe konumu, C'den sayılır: 320.30, yaprak 001"
    kodlar = {n.kod for n in o.nedenler}
    assert {"hesap_varsayilan", "hesap_kelime", "hesap_ust", "cari_yeni"} <= kodlar
    assert o.seviye == "dusuk" and [k.sonuc for k in o.kontroller] == ["gecti"] * 5


def test_etkin_kural_tek_hesaba_yazar_golge_kaydedilir(plan: Plan):
    etkin = _kural(SATICI_VKN, "gelen", "153.01.001", "etkin", dogru=4)
    golge = _kural(SATICI_VKN, "gelen", "770.01.001", "golge", kelime="nakliye")
    o = oneri_uret(_fatura(), "gelen", plan, [etkin, golge], NACE_TICARET, "7A", False, BUGUN)
    assert o.kaynak == "kural" and o.kural_id == str(etkin.id) and _dengeli(o)
    assert _satir(o, "153.01.001").borc == Decimal("12860.00"), "kural: vergiler hariç tutarın tamamı"
    assert all(s.hesap_kodu != "770" for s in o.satirlar)
    assert o.golge_kural_id == str(golge.id) and o.golge_hesap == "770.01.001"
    assert o.guven == Decimal("0.700") and o.seviye == "orta", "0,95 − 0,25 (yeni cari)"
    sade = oneri_uret(_fatura(), "gelen", plan, [golge], NACE_TICARET, "7A", False, BUGUN)
    assert sade.kaynak == "kelime" and sade.kural_id is None and sade.golge_hesap == "770.01.001", "gölge kural uygulanmaz, kaydedilir"


def test_satis_kaydi_ve_tevkifat(plan: Plan):
    giden = _fatura(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Beta Ticaret A.Ş."))
    o = oneri_uret(giden, "giden", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert _dengeli(o)
    assert _satir(o, "120.02.0001").borc == Decimal("15432.00") and not _satir(o, "120.02.0001").yeni_hesap
    assert _satir(o, "600.03.001").alacak == Decimal("12860.00")
    assert _satir(o, "391").alacak == Decimal("2572.00") and {"cari_eslesti", "kdv_ust"} <= {n.kod for n in o.nedenler}
    tevk = oneri_uret(_fatura(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Beta Ticaret A.Ş."), tur="TEVKIFAT", tevkifat={"kod": "604", "oran": "50"}),
                      "giden", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert _dengeli(tevk) and _satir(tevk, "120.02.0001").borc == Decimal("14146.00") and _satir(tevk, "391").alacak == Decimal("1286.00")
    alis = oneri_uret(_fatura(tur="TEVKIFAT", tevkifat={"kod": "604", "oran": "50"}), "gelen", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert _dengeli(alis) and _satir(alis, "360").alacak == Decimal("1286.00") and _satir(alis, "320.30.001").alacak == Decimal("14146.00")


def test_gercek_fatura_yapilari(plan: Plan):
    """15.11.2026 gerçek örnek paketinde motorun dengesiz bıraktığı ya da yanlış kaydedeceği yapılar (sahte tutarlarla).
    Kırılırsa: gerçek satış faturalarının bir kısmı 1 kuruş yüzünden onaylanamaz, elektrik faturası dengesiz kalır ya da
    dövizli fatura TL gibi kaydedilir (sessiz yanlış)."""
    # Tevkifatlı alış, başlıktaki vergi tutarı net yazılmış: 191 tam KDV, tevkifat 360'a; "KDV dışı vergi" diye bir şey üremez
    o = oneri_uret(_fatura(tur="TEVKIFAT", tevkifat={"kod": "627", "oran": "50"}, baslik_vergi="net"), "gelen", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert o.uygulanabilir and _dengeli(o) and _satir(o, "191.01.020").borc == Decimal("2572.00") and _satir(o, "360").alacak == Decimal("1286.00")
    assert "diger_vergi_maliyete" not in {n.kod for n in o.nedenler}
    # KDV dışı vergi başlıkta yok + ödenecek tutar yuvarlanmış: ikisi de ilk maliyet satırına, nedenleriyle; kayıt dengeli
    btv = [{"kod": "4071", "oran": "5", "matrah": "6000.00", "tutar": "300.00"}]
    o = oneri_uret(_fatura(diger_vergiler=btv, baslik_vergi="2572.00", yuvarlama="0.89"), "gelen", plan, [], NACE_TICARET, "7A", False, BUGUN)
    nedenler = {n.kod: n.ayrinti for n in o.nedenler}
    assert _dengeli(o) and _satir(o, "320.30.001").alacak == Decimal("15732.89")
    assert nedenler["diger_vergi_maliyete"] == {"tutar": "300.00", "hesap": "153.01.001"} and nedenler["yuvarlama_farki"] == {"tutar": "0.89", "hesap": "153.01.001"}
    assert _satir(o, "153.01.001").borc == Decimal("12360.00") + Decimal("300.00") + Decimal("0.89")
    # Satış: KDV alt toplamının matrahı belgenin vergiler hariç tutarından 1 kuruş eksik → 600 belge toplamından, kayıt dengeli
    satis = dict(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Beta Ticaret A.Ş."))
    o = oneri_uret(_fatura(**satis, matrah_kaydir="-0.01"), "giden", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert _dengeli(o) and _satir(o, "600.03.001").alacak == Decimal("12860.00") and _satir(o, "120.02.0001").borc == Decimal("15432.00")
    # Satışta yuvarlama: fark en büyük satış satırına
    o = oneri_uret(_fatura(**satis, yuvarlama="-0.40"), "giden", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert _dengeli(o) and _satir(o, "600.03.001").alacak == Decimal("12859.60") and "yuvarlama_farki" in {n.kod for n in o.nedenler}
    # Dövizli fatura: kur olmadan öneri üretilmez (TL gibi kaydedilmez)
    o = oneri_uret(_fatura(para_birimi="USD"), "gelen", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert not o.uygulanabilir and o.satirlar == [] and (o.nedenler[0].kod, o.nedenler[0].ayrinti) == ("doviz_v1_yok", {"para_birimi": "USD"})
    # Sıfır tutarlı kalem kayda boş satır eklemez
    kalemler = [{"ad": "Piliç yemi", "miktar": "1200", "birim": "KGM", "fiyat": "10.30", "kdv": "20"}, {"ad": "Nakliye", "miktar": "1", "birim": "C62", "fiyat": "0.00", "kdv": "20"}]
    o = oneri_uret(_fatura(kalemler=kalemler), "gelen", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert _dengeli(o) and all(s.borc != 0 or s.alacak != 0 for s in o.satirlar) and "770" not in {s.hesap_kodu for s in o.satirlar}
    assert all(n.ayrinti.get("hesap") != "770" for n in o.nedenler), "kayıtta olmayan hesap için neden yazılmaz"


def test_iade_uygulanamaz_ve_plan_yok():
    o = oneri_uret(_fatura(tur="IADE"), "gelen", None, [], None, None, False, BUGUN)
    assert not o.uygulanabilir and o.satirlar == [] and o.nedenler[0].kod == "iade_v1_yok" and o.seviye == "dusuk"
    standart = oneri_uret(_fatura(), "gelen", None, [], None, None, False, BUGUN)
    # T-45: mizan yokken cari kökün kendisi (320) değil, kendi sıralı kodu; kodun planla karşılaştırılamadığı uyarısıyla
    assert _dengeli(standart) and {s.hesap_kodu for s in standart.satirlar} == {"770", "191", "320.01.001"}
    assert {"plan_yok", "cari_kodu_belirsiz"} <= {n.kod for n in standart.nedenler}


def test_kontroller(plan: Plan):
    f = _fatura()
    f["uyarilar"] = [{"kod": "odenecek_tutmuyor", "seviye": "hata", "ayrinti": {}}]
    o = oneri_uret(f, "gelen", plan, [], NACE_TICARET, "7A", True, date(2026, 1, 1))
    sonuclar = {k.kod: k.sonuc for k in o.kontroller}
    assert sonuclar == {"borc_alacak": "gecti", "belge_dogrulamasi": "hata", "mukerrer": "uyari", "donem": "gecti", "tarih": "uyari"}
    assert o.guven <= Decimal("0.50") and {"belge_hatasi", "mukerrer_suphesi", "tarih_gelecek"} <= {n.kod for n in o.nedenler}
    disi = oneri_uret(_fatura(tarih="2025-12-31"), "gelen", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert {k.kod: k.sonuc for k in disi.kontroller}["donem"] == "uyari"


def test_dagit_kurusa_tam():
    assert dagit(Decimal("100.00"), [Decimal("1"), Decimal("1"), Decimal("1")]) == [Decimal("33.34"), Decimal("33.33"), Decimal("33.33")]
    assert dagit(Decimal("10.00"), []) == [] and dagit(Decimal("10.00"), [Decimal("0")]) == [Decimal("0.00")]
    assert sum(dagit(Decimal("12860.00"), [Decimal("12360.00"), Decimal("500.00")]), Decimal("0")) == Decimal("12860.00")


def test_satis_orana_uyan_hesap_yoksa_nedeni_yazilir(plan: Plan):
    # T-36: satış orana uyan alt hesaba yazılamayınca neden söylenir ve güven düşer (eskiden üst hesap 600, nedensiz)
    giden = _fatura(satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Beta Ticaret A.Ş."))
    kdv = ("391.01.020", "%20 HESAPLANAN KDV", "0,00", "8.000,00")
    tek = oneri_uret(giden, "giden", plan_yapraklarla([("600.01.001", "YURT İÇİ SATIŞLAR", "0,00", "40.000,00"), kdv]), [], NACE_TICARET, "7A", False, BUGUN)
    assert _dengeli(tek) and _satir(tek, "600.01.001").alacak == Decimal("12860.00") and not _satir(tek, "600.01.001").yeni_hesap
    neden = next(n for n in tek.nedenler if n.kod == "satis_oransiz")
    assert (neden.etki, neden.ayrinti["hesap"]) == (Decimal("-0.05"), "600.01.001")
    ust = oneri_uret(giden, "giden", plan_yapraklarla([("600.01.010", "YURT İÇİ SATIŞLAR %10", "0,00", "9.000,00"), kdv]), [], NACE_TICARET, "7A", False,
                     BUGUN)
    assert _satir(ust, "600").alacak == Decimal("12860.00") and _satir(ust, "600").yeni_hesap, "başka oranın hesabı seçilmez: üst hesap"
    neden = next(n for n in ust.nedenler if n.kod == "satis_ust")
    assert (neden.etki, neden.ayrinti["hesap"]) == (Decimal("-0.10"), "600")
    assert tek.guven - ust.guven == Decimal("0.05"), "üst hesap oransız yapraktan daha az güvenilir"
    eslesen = oneri_uret(giden, "giden", plan, [], NACE_TICARET, "7A", False, BUGUN)
    assert not {"satis_ust", "satis_oransiz", "satis_oransiz_coklu"} & {n.kod for n in eslesen.nedenler}, "orana uyan hesapta neden yok"
