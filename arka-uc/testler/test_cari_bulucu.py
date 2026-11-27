"""
Cari bulucu (T-20): geçmiş defterden öğrenilen açıklamalar, plandaki adın tanımadığı karşı tarafı doğru cariye götürür; sıra onay
eşlemesi → geçmiş defter → plandaki ad → yeni. Eşit puanlı iki cari seçilmez; kazanan plandaki adsa eski neden kalır; yalnız defterde
olan hesap "yeni hesap" işaretlenir; zayıf eşleşme (0,50–0,85) küçük güven cezası alır; geçmiş yokken motor eskisi gibi çalışır.
Kırılırsa: defterde bilinen satıcıya yeni cari açılır, ya da aynı adlı iki cariden biri sessizce seçilir.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from defter_fikstur import ALIS, defter_xlsx
from efatura_fikstur import SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.defter import ogrenme, okuyucu
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku as mizan_oku
from uygulama.mizan.hesap_plani import kur
from uygulama.oneri.cari_bulucu import CariGecmisi
from uygulama.oneri.motor import Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan

BUGUN = date(2026, 11, 4)


@pytest.fixture(scope="module")
def plan() -> Plan:
    belge = mizan_oku(mizan_calisma_kitabi())
    hp = kur(belge)
    return Plan.satirlardan([{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak} for h in hp.hesaplar.values()], cozumle(belge))


def _gecmis(*izler: tuple[str, str, str]) -> CariGecmisi:
    return CariGecmisi([{"kok": kod[:3], "hesap_kodu": kod, "hesap_adi": ad, "metin": metin, "son_tarih": date(2026, 9, 3)} for kod, ad, metin in izler])


def _cari(o: Oneri) -> tuple[str, bool]:
    s = next(s for s in o.satirlar if s.hesap_kodu.startswith("320"))
    return s.hesap_kodu, s.yeni_hesap


def _neden(o: Oneri) -> tuple[str, dict[str, object]]:
    return next((n.kod, n.ayrinti) for n in o.nedenler if n.kod.startswith("cari_"))


def test_gecmis_defterden_bulur(plan: Plan):
    f = fatura_oku(fatura_xml()).sozluk()  # satıcı Yıldız Yem: planda böyle adlı cari yok
    once = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN)
    assert _neden(once)[0] == "cari_yeni"
    gecmis = CariGecmisi([{"kok": iz.kok, "hesap_kodu": iz.hesap_kodu, "hesap_adi": iz.hesap_adi, "metin": iz.metin, "son_tarih": iz.son_tarih}
                          for iz in ogrenme.ogren(okuyucu.oku(defter_xlsx([ALIS])))])
    o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=gecmis)
    assert _cari(o) == ("320.03.001", False), "programda CAN AMBALAJ adıyla açılmış ama faturaları Yıldız Yem'in"
    kod, ayrinti = _neden(o)
    assert (kod, ayrinti["metin"], ayrinti["benzerlik"], ayrinti["tarih"]) == ("cari_gecmis", "YILDIZ YEM SAN", "1.00", "2026-09-03")
    assert o.guven - once.guven == Decimal("0.25"), "yeni cari cezası kalkar; güçlü geçmiş eşleşmesinin cezası yok"


def test_esit_puanda_secmez(plan: Plan):
    f = fatura_oku(fatura_xml()).sozluk()
    o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN,
                   cari_gecmisi=_gecmis(("320.03.001", "CAN AMBALAJ", "YILDIZ YEM"), ("320.01.002", "ATLAS NAKLİYAT", "YILDIZ YEM")))
    assert _neden(o)[0] == "cari_yeni", "aynı karşı taraf iki caride: program seçmez, plandaki ad kuralına düşer"


def test_onay_eslemesi_gecmisin_onunde(plan: Plan):
    f = fatura_oku(fatura_xml()).sozluk()
    o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_eslesmeleri={(SATICI_VKN, "320"): ("320.01.002", "ATLAS NAKLİYAT")},
                   cari_gecmisi=_gecmis(("320.03.001", "CAN AMBALAJ", "YILDIZ YEM")))
    assert (_cari(o), _neden(o)[0]) == (("320.01.002", False), "cari_onceki_kayit"), "müşavirin onayı defterden önce gelir"


def test_plandaki_ad_kazanirsa_ad_nedeni(plan: Plan):
    f = fatura_oku(fatura_xml(satici=(SATICI_VKN, "Arı Yem San. Ltd."))).sozluk()
    o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=_gecmis(("320.03.001", "CAN AMBALAJ", "ARI")))
    assert (_cari(o), _neden(o)[0]) == (("320.01.001", False), "cari_eslesti"), "adı birebir tutan cari, yarım tutan geçmiş metninden önce"


def test_yalniz_defterde_olan_hesap(plan: Plan):
    f = fatura_oku(fatura_xml()).sozluk()
    o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=_gecmis(("320.05.007", "YILDIZ", "YILDIZ YEM")))
    assert (_cari(o), _neden(o)[0]) == (("320.05.007", True), "cari_gecmis"), "mizan eskiyse hesap programda vardır, planda yoktur: işaretli"


def test_zayif_eslesme_kucuk_ceza(plan: Plan):
    f = fatura_oku(fatura_xml()).sozluk()
    guclu = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=_gecmis(("320.03.001", "CAN AMBALAJ", "YILDIZ YEM")))
    zayif = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=_gecmis(("320.03.001", "CAN AMBALAJ", "YILDIZ YEM KARMA DEPOSU")))
    kod, ayrinti = _neden(zayif)
    assert (_cari(zayif), kod, ayrinti["benzerlik"]) == (("320.03.001", False), "cari_gecmis_benzer", "0.50")
    assert guclu.guven - zayif.guven == Decimal("0.05")


def test_gecmis_yokken_eskisi_gibi(plan: Plan):
    f = fatura_oku(fatura_xml()).sozluk()
    eski = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN)
    for gecmis in (None, CariGecmisi([])):
        yeni = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN, cari_gecmisi=gecmis)
        assert (yeni.satirlar, yeni.nedenler, yeni.guven) == (eski.satirlar, eski.nedenler, eski.guven)
