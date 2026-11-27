"""
Plan seçici, mizan fikstürünün planıyla: cari eşleşme / benzer / yeni (harf grubu ve genişlik düzeniyle yeni kod, yeni grup),
KDV ve satış alt hesabı orana göre (ikili düzende en çok kullanılan), satışta orana uyan yoksa oran yazmayan yaprak, o da yoksa üst
hesap — her düşüşün neden kodu (T-36), gider yaprağı kelimeyle, plan yokken standart kod.
Kırılırsa: yeni cari yanlış kodla açılır, KDV yanlış alt hesaba yazılır ya da satış alt hesabı olan üst hesaba sessizce düşer.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from mizan_fikstur import mizan_calisma_kitabi
from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku
from uygulama.mizan.hesap_plani import kur
from uygulama.oneri import plan_secici
from uygulama.oneri.plan_secici import Plan


@pytest.fixture(scope="module")
def plan() -> Plan:
    belge = oku(mizan_calisma_kitabi())
    hp = kur(belge)
    satirlar = [{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak} for h in hp.hesaplar.values()]
    return Plan.satirlardan(satirlar, cozumle(belge))


def plan_yapraklarla(yapraklar: list[tuple[str, str, str, str]]) -> Plan:
    """Verilen yapraklarla mizan → hesap planı + düzen (motor ve Z raporu testleri de kullanır)."""
    belge = oku(mizan_calisma_kitabi(yapraklar))
    hp = kur(belge)
    return Plan.satirlardan([{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak}
                             for h in hp.hesaplar.values()], cozumle(belge))


def test_cari_eslesme_benzer_ve_yeni(plan: Plan):
    assert (plan_secici.cari_sec(plan, "320", "Arı Yem Sanayi Ltd.").kod, plan_secici.cari_sec(plan, "320", "Arı Yem Sanayi Ltd.").durum) == ("320.01.001", "eslesti")
    benzer = plan_secici.cari_sec(plan, "120", "Aslan Market ve Şarküteri")
    assert (benzer.kod, benzer.durum, benzer.benzerlik) == ("120.01.0002", "benzer", Decimal("0.67"))
    assert plan_secici.cari_sec(plan, "120", "Beta Ticaret A.Ş.").kod == "120.02.0001"
    yeni = plan_secici.cari_sec(plan, "320", "Ceylan Ambalaj A.Ş.")
    assert (yeni.kod, yeni.durum, yeni.yeni, yeni.grup_yeni) == ("320.03.002", "yeni", True, False), "C grubunda sıradaki kod"
    grup_yeni = plan_secici.cari_sec(plan, "320", "Zeta Lojistik")
    # 320'de A=01, C=03: aralıklı → alfabe konumu düzeni; Z en yakın komşu C'den sayılır → 31 (eskiden "en büyük + 1" = 04 idi)
    assert (grup_yeni.kod, grup_yeni.grup_yeni) == ("320.31.001", True), "Z grubu yok: yeni grup alfabe konumuyla, yaprak genişliği 3"
    assert plan_secici.cari_sec(plan, "120", "Ahmet Usta").kod == "120.01.0011", "A grubunda en yaygın genişlik 4, sıradaki 11"


def test_eksik_harf_grubu_alfabe_konumuyla_numaralanir() -> None:
    """
    Harf grupları aralıklıysa (A=01, B=02, D=05 … 99 DİĞER) eksik harfin grubu "en büyük + 1" ile değil, alfabede en yakın
    komşudan sayılarak açılır; dolu numara atlanır. Kırılırsa: 120.99 varken yeni cari 120.100.001 gibi düzen dışı kodla önerilir.
    """
    def satir(kod: str, ad: str, ust: str | None, yaprak: bool) -> dict[str, object]:
        return {"kod": kod, "ad": ad, "ust": ust, "yaprak": yaprak, "borc": "0", "alacak": "0"}

    satirlar = [satir("120", "ALICILAR", None, False)]
    for no, ad in {"01": "A", "02": "B", "05": "D", "16": "N", "22": "S", "30": "Y", "99": "DİĞER ALICILAR"}.items():
        satirlar += [satir(f"120.{no}", ad, "120", False), satir(f"120.{no}.001", f"{ad} CARİ", f"120.{no}", True)]
    plan = Plan.satirlardan(satirlar, {"cari_gruplama": {"120": {"gruplama": "harf"}}})
    kod = lambda ad: plan_secici.yeni_cari_kodu(plan, "120", ad)  # noqa: E731
    assert kod("Perakende Müşteri") == ("120.19.001", True), "N=16'dan sayılır: O, Ö, P → 19"
    assert kod("Mehmet Usta") == ("120.15.001", True), "en yakın komşu N=16; bir önceki harf → 15"
    assert kod("Can Market") == ("120.03.001", True), "B=02'den sonraki harf → 03"
    assert kod("Zirve Ltd") == ("120.31.001", True), "Y=30'dan sonra Z → 31; 99 DİĞER harf grubu sayılmaz"
    assert kod("Erdem Ltd") == ("120.06.001", True), "D=05'ten sonraki harf → 06"
    # Sayılan numara dolu: A=01, C=03, D=04 planında Ç → C+1 = 04 dolu; C'den sonraki ilk boş numara 05
    satirlar = [satir("120", "ALICILAR", None, False)]
    for no, ad in {"01": "A", "03": "C", "04": "D", "07": "G"}.items():
        satirlar += [satir(f"120.{no}", ad, "120", False), satir(f"120.{no}.001", f"{ad} CARİ", f"120.{no}", True)]
    plan = Plan.satirlardan(satirlar, {"cari_gruplama": {"120": {"gruplama": "harf"}}})
    assert plan_secici.yeni_cari_kodu(plan, "120", "Çelik A.Ş.") == ("120.05.001", True)
    assert plan_secici.yeni_cari_kodu(plan, "120", "Barış Ltd") == ("120.02.001", True), "A=01 ile C=03 arası boş → 02"


def test_kdv_satis_gider_mal(plan: Plan):
    assert plan_secici.kdv_hesabi(plan, "191", Decimal("20")).kod == "191.01.020"
    assert plan_secici.kdv_hesabi(plan, "191", Decimal("1")).kod == "191.01.001"
    ust = plan_secici.kdv_hesabi(plan, "191", Decimal("8"))
    assert (ust.kod, ust.durum, ust.yeni) == ("191", "ust", True)
    bir = plan_secici.satis_hesabi(plan, Decimal("1"))
    assert (bir.kod, bir.ikili) == ("600.01.001", True), "ikili düzende en çok kullanılan"
    assert plan_secici.satis_hesabi(plan, Decimal("20")).kod == "600.03.001"
    assert plan_secici.satis_hesabi(plan, Decimal("10")).durum == "ust"
    assert plan_secici.gider_hesabi(plan, "akaryakit", "7A").kod == "770.01.001"
    kira = plan_secici.gider_hesabi(plan, "kira", "7A")
    assert (kira.kod, kira.durum) == ("770", "ust")
    assert plan_secici.yaprak_sec(plan, "153").kod == "153.01.001"
    assert plan_secici.tevkifat_hesabi(plan).durum == "standart"


def test_plan_yokken_standart():
    assert plan_secici.cari_sec(None, "320", "X").kod == "320.01.001"  # T-45: mizan yokken de kendi sıralı kodu (eskiden kökün kendisi)
    assert plan_secici.kdv_hesabi(None, "391", Decimal("20")) == plan_secici.Secim("391", "Hesaplanan KDV", "standart", yeni=True)
    assert plan_secici.gider_hesabi(None, None, "7B").kod == "794"
    assert plan_secici.gider_hesabi(None, None, None).kod == "770"


def test_satis_orana_uyan_yoksa_oran_yazmayan_yaprak_o_da_yoksa_ust_hesap():
    # T-36: eskiden orana uyan yoksa doğrudan üst hesap (600), nedensiz — planında yalnız "600.01.001 YURT İÇİ SATIŞLAR" olan mükellefin
    # her satışı alt hesabı olan üst hesaba düşüyordu (T-35 tarayıcı denemesi)
    tek = plan_yapraklarla([("600.01.001", "YURT İÇİ SATIŞLAR", "0,00", "40.000,00")])
    secim = plan_secici.satis_hesabi(tek, Decimal("20"))
    assert (secim.kod, secim.durum, secim.ikili, plan_secici.satis_nedeni(secim)) == ("600.01.001", "oransiz", False, "satis_oransiz")
    iki = plan_yapraklarla([("600.01.001", "YURT İÇİ SATIŞLAR", "0,00", "40.000,00"), ("600.02.001", "HİZMET SATIŞLARI", "0,00", "90.000,00"),
                            ("600.03.001", "TEVKİFATLI SATIŞLAR", "0,00", "500.000,00")])
    secim = plan_secici.satis_hesabi(iki, Decimal("20"))
    assert (secim.kod, secim.durum, secim.ikili) == ("600.02.001", "oransiz", True), "en çok kullanılan; tevkifata ayrılmış hesap seçilmez"
    assert plan_secici.satis_nedeni(secim) == "satis_oransiz_coklu"
    oranli = plan_yapraklarla([("600.01.020", "YURT İÇİ SATIŞLAR %20", "0,00", "40.000,00"), ("600.01.010", "YURT İÇİ SATIŞLAR %10", "0,00", "9.000,00")])
    yirmi = plan_secici.satis_hesabi(oranli, Decimal("20"))
    assert (yirmi.kod, plan_secici.satis_nedeni(yirmi)) == ("600.01.020", None), "orana uyan tek hesap: neden yok"
    ust = plan_secici.satis_hesabi(oranli, Decimal("1"))
    assert (ust.kod, ust.durum, plan_secici.satis_nedeni(ust)) == ("600", "ust", "satis_ust"), "başka oranın hesabı seçilmez"
    karisik = plan_yapraklarla([("600.01.020", "YURT İÇİ SATIŞLAR %20", "0,00", "40.000,00"), ("600.09.001", "DİĞER SATIŞLAR", "0,00", "1.000,00")])
    assert plan_secici.satis_hesabi(karisik, Decimal("20")).kod == "600.01.020", "orana uyan varken oransız yaprak seçilmez"
    assert plan_secici.satis_hesabi(karisik, Decimal("10")).kod == "600.09.001", "%10 yok: oran yazmayan yaprak, %20'nin hesabı değil"
    assert plan_secici.satis_nedeni(plan_secici.satis_hesabi(None, Decimal("20"))) == "satis_ust", "plan yokken standart 600"
