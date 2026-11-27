"""
Motor, onaylanmış kayıtlardan öğrenilen cari eşlemesini (T-7, göç 0006) plandaki ad eşleşmesinin önüne alır: müşavirin bir kez
seçtiği cari ikinci belgede "yeni cari" diye önerilmez, güven de düşmez. Kırılırsa: aynı satıcı her belgede yeni cari kodu alır.
"""

from __future__ import annotations

from datetime import date

import pytest

from efatura_fikstur import SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku as mizan_oku
from uygulama.mizan.hesap_plani import kur
from uygulama.oneri.motor import oneri_uret
from uygulama.oneri.plan_secici import Plan

BUGUN = date(2026, 11, 4)


@pytest.fixture(scope="module")
def plan() -> Plan:
    belge = mizan_oku(mizan_calisma_kitabi())
    hp = kur(belge)
    return Plan.satirlardan([{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak} for h in hp.hesaplar.values()], cozumle(belge))


def test_cari_eslesmesi_ad_eslesmesinin_onunde(plan: Plan):
    f = fatura_oku(fatura_xml()).sozluk()
    bos = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN)
    assert "cari_yeni" in [n.kod for n in bos.nedenler], "eşleme yokken Yıldız Yem plandaki hiçbir cariyle eşleşmez: yeni cari"
    o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_eslesmeleri={(SATICI_VKN, "320"): ("320.01.001", "ARI YEM SANAYİ LTD")})
    cari = next(s for s in o.satirlar if s.hesap_kodu.startswith("320"))
    assert (cari.hesap_kodu, cari.yeni_hesap, cari.alacak) == ("320.01.001", False, bos.satirlar[-1].alacak)
    kodlar = [n.kod for n in o.nedenler]
    assert "cari_onceki_kayit" in kodlar and "cari_yeni" not in kodlar and "cari_benzer" not in kodlar
    assert o.guven > bos.guven, "bilinen cari: yeni cari cezası (−0,25) kalkar"
    # Mizanda olmayan koda eşleme (müşavir programda açmış, mizan eski): yine kullanılır ama "yeni hesap" diye işaretlenir
    o2 = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_eslesmeleri={(SATICI_VKN, "320"): ("320.99.001", "YILDIZ YEM")})
    assert next(s for s in o2.satirlar if s.hesap_kodu == "320.99.001").yeni_hesap is True
    # Başka kök (120) ya da başka kimlik için eşleme bu belgeyi etkilemez
    o3 = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_eslesmeleri={(SATICI_VKN, "120"): ("120.01.0001", "X"), ("1111111110", "320"): ("320.01.001", "Y")})
    assert "cari_yeni" in [n.kod for n in o3.nedenler]
