"""
Z raporu kayıt önerisi (oneri/z_raporu.py) — planı olmayan mükellefte standart hesaplar (100, 108, 600, 391) ve düşük güven; yemek kartı
108'e ayrı nedenle (Tuğçe'ye soruldu) ve güven düşer; satırlar kuruşu kuruşuna, borç = alacak; KDV'siz oran (0) yalnız satış satırı.

Kırılırsa: Z raporu kaydında satış KDV dahil yazılır (matrah yerine brüt), KDV satırı kaybolur, yemek kartı sessizce kredi kartı sayılır
ya da dengesiz kayıt onaya gider. T-36: planda orana uyan satış hesabı yoksa oran yazmayan 600 yaprağı (nedeniyle), o da yoksa üst
hesap (nedeniyle) — fatura önerisiyle aynı kural.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal as D

from test_oneri_plan import plan_yapraklarla
from uygulama.oneri.z_raporu import z_oneri_uret

Z = {"tarih": "2026-11-18", "z_no": "42", "cihaz_no": "AB1234567890", "toplam": "1361.00", "topkdv": "201.00",
     "odemeler": {"nakit": "301.00", "kredi_karti": "1000.00", "yemek_karti": "60.00"},
     "kdv_dagilimi": [{"oran": 0, "brut": "60.00", "kdv": "0.00"}, {"oran": 1, "brut": "101.00", "kdv": "1.00"},
                      {"oran": 20, "brut": "1200.00", "kdv": "200.00"}]}


def test_plansiz_mukellefte_standart_hesaplar_ve_kurusu_kurusuna_denge():
    oneri = z_oneri_uret(Z, None, date(2026, 11, 19))
    satirlar = [(s.hesap_kodu, s.borc, s.alacak) for s in oneri.satirlar]
    assert satirlar == [("100", D("301.00"), D("0.00")), ("108", D("1060.00"), D("0.00")), ("600", D("0.00"), D("1160.00")),
                        ("391", D("0.00"), D("201.00"))], "satış = brüt − KDV (60 + 100 + 1.000); KDV'siz oranda KDV satırı yok"
    assert oneri.uygulanabilir and {k.kod: k.sonuc for k in oneri.kontroller}["borc_alacak"] == "gecti"
    kodlar = [n.kod for n in oneri.nedenler]
    assert {"z_raporu", "plan_yok", "z_odeme_108", "hesap_ust"} <= set(kodlar) and oneri.seviye == "dusuk"


def test_yalniz_nakit_ve_kart_ise_yemek_nedeni_yok():
    z = {**Z, "toplam": "1301.00", "odemeler": {"nakit": "301.00", "kredi_karti": "1000.00"}, "kdv_dagilimi": Z["kdv_dagilimi"][1:]}
    oneri = z_oneri_uret(z, None, date(2026, 11, 19))
    assert "z_odeme_108" not in [n.kod for n in oneri.nedenler]
    assert sum((s.borc for s in oneri.satirlar), D("0")) == sum((s.alacak for s in oneri.satirlar), D("0")) == D("1301.00")


def test_satis_orana_uyan_hesap_yoksa_oran_yazmayan_yaprak_nedeniyle():
    # T-36: eskiden orana uyan yoksa satış üst hesaba (600) nedensiz yazılıyordu
    plan = plan_yapraklarla([("100.01.001", "MERKEZ KASA", "5.000,00", "0,00"), ("108.01.001", "POS", "9.000,00", "0,00"),
                             ("600.01.001", "YURT İÇİ SATIŞLAR", "0,00", "40.000,00"), ("391.01.020", "%20 HESAPLANAN KDV", "0,00", "8.000,00")])
    z = {**Z, "toplam": "1301.00", "odemeler": {"nakit": "301.00", "kredi_karti": "1000.00"}, "kdv_dagilimi": Z["kdv_dagilimi"][1:]}
    oneri = z_oneri_uret(z, plan, date(2026, 11, 19))
    assert [(s.hesap_kodu, s.alacak) for s in oneri.satirlar if s.hesap_kodu.startswith("600")] == [("600.01.001", D("1100.00"))], \
        "iki oranın satışı aynı yaprağa (aynı hesap tek satırda toplanır)"
    satis = [(n.kod, n.etki, n.ayrinti["hesap"]) for n in oneri.nedenler if n.kod.startswith("satis_")]
    assert satis == [("satis_oransiz", D("-0.05"), "600.01.001")] * 2, "her oranın satışı için ayrı neden"
    ust = z_oneri_uret(z, None, date(2026, 11, 19))
    assert [n.kod for n in ust.nedenler].count("satis_ust") == 2, "plan yokken standart 600: üst hesap nedeni"
