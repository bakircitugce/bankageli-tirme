"""
İade faturası (T-23; K-30 a): satıştan iade (gelen IADE: müşteri iade faturası kesti) → borç 610'un oran kırılımı + 191'in "iade"
kırılımı, alacak müşterinin carisi (120); alıştan iade (giden IADE: biz satıcıya iade faturası kestik) → borç satıcının carisi (320;
yoksa alıcı olarak izlenen 120), alacak 153'ün "iade" kırılımı + 391'in "ilave edilecek" kırılımı. Hesaplar planın ADLARINDAN; kırılım
yoksa yakın hesap + neden; güven en çok orta; iade edilen faturanın numarası nedende. Bayrak kapalıyken ve tevkifatlı iadede eskisi gibi
uygulanamaz.
Kırılırsa: iade normal fatura gibi (mal alışı / satış) yazılır, KDV yanlış yöne gider; ya da iade hiç önerilmez (gerçek pakette 3 iade).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.oneri.motor import Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan

BUGUN = date(2026, 11, 21)
MUSTERI = ("1234567890", "Beta Ticaret A.Ş.")
_HESAPLAR = [("120", "ALICILAR"), ("120.01", "ALICILAR"), ("120.01.001", "BETA TİCARET A.Ş."),
             ("320", "SATICILAR"), ("320.01", "SATICILAR"), ("320.01.001", "YILDIZ YEM SANAYİ A.Ş."),
             ("153", "TİCARİ MALLAR"), ("153.01", "TİCARİ MALLAR"), ("153.01.005", "%20 TİCARİ MALLAR"), ("153.01.006", "ALIŞTAN İADE"),
             ("191", "İNDİRİLECEK KDV"), ("191.01", "İNDİRİLECEK KDV"), ("191.01.001", "SATIŞ İADESİ İND KDV"), ("191.01.020", "%20 İNDİRİLECEK KDV"),
             ("391", "HESAPLANAN KDV"), ("391.01", "HESAPLANAN KDV"), ("391.01.006", "İLAVE EDİLECEK KDV"), ("391.01.008", "%20 KDV"),
             ("610", "SATIŞTAN İADELER (-)"), ("610.01", "SATIŞTAN İADELER"), ("610.01.001", "SATIŞTAN İADELER %1"),
             ("610.01.002", "SATIŞTAN İADELER %20"), ("610.01.003", "SATIŞTAN İADELER %10")]
KALEM = [{"ad": "İade edilen mal", "miktar": "1", "birim": "C62", "fiyat": "1000.00", "kdv": "20"}]


def _plan(cikar: tuple[str, ...] = ()) -> Plan:
    # Kırılım olmayan kardeş hesaplar daha çok kullanılmış: "en çok kullanılan" yedeği iade kırılımını tesadüfen seçmesin
    cok = {"153.01.005": Decimal("900"), "610.01.003": Decimal("900")}
    satirlar = [{"kod": k, "ad": a, "ust": k.rsplit(".", 1)[0] if "." in k else None, "yaprak": k.count(".") == 2,
                 "borc": cok.get(k, Decimal("100")), "alacak": Decimal("0")} for k, a in _HESAPLAR if k not in cikar]
    return Plan.satirlardan(satirlar, {"kdv": [{"kod": "191.01.020", "tur": "indirilecek", "oran": 20}, {"kod": "391.01.008", "tur": "hesaplanan", "oran": 20}]})


def _satistan(plan: Plan | None = None, **ek: object) -> Oneri:
    f = fatura_oku(fatura_xml(tur="IADE", satici=MUSTERI, iade_referansi=("BTA2026000000077", "2026-09-30"), **{"kalemler": KALEM, **ek})).sozluk()
    return oneri_uret(f, "gelen", plan or _plan(), [], "46.39.03", "7A", False, BUGUN, iade_acik=True)  # type: ignore[arg-type]


def _alistan(plan: Plan | None = None, **ek: object) -> Oneri:
    f = fatura_oku(fatura_xml(tur="IADE", satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."),
                              **{"alici": ("1234567890", "Yıldız Yem San. A.Ş."), "kalemler": KALEM, **ek})).sozluk()
    return oneri_uret(f, "giden", plan or _plan(), [], "46.39.03", "7A", False, BUGUN, iade_acik=True)  # type: ignore[arg-type]


def _satirlar(o: Oneri) -> dict[str, tuple[str, str]]:
    return {s.hesap_kodu: (str(s.borc), str(s.alacak)) for s in o.satirlar}


def _nedenler(o: Oneri) -> dict[str, dict]:
    return {n.kod: n.ayrinti for n in o.nedenler}


def test_satistan_iade_610_orani_191_iade_kirilimi_musteri_carisi():
    o = _satistan()
    assert o.uygulanabilir and o.kaynak == "iade"
    assert _satirlar(o) == {"610.01.002": ("1000.00", "0.00"), "191.01.001": ("200.00", "0.00"), "120.01.001": ("0.00", "1200.00")}
    n = _nedenler(o)
    assert n["iade_referans"] == {"numara": "BTA2026000000077", "tarih": "2026-09-30"} and "iade_satistan" in n
    assert o.guven <= Decimal("0.80") and o.seviye == "orta", "iade önerisi en çok orta güven (K-30 a: onay şart)"


def test_alistan_iade_satici_carisi_153_iade_391_ilave():
    o = _alistan()
    assert _satirlar(o) == {"320.01.001": ("1200.00", "0.00"), "153.01.006": ("0.00", "1000.00"), "391.01.006": ("0.00", "200.00")}
    assert "iade_alistan" in _nedenler(o) and "iade_referans" not in _nedenler(o), "referans yoksa neden de yok"
    assert "iade_hesap_yok" not in _nedenler(o), "kırılımlar planda: neden yok"


def test_kirilim_yoksa_yakin_hesap_ve_neden():
    o = _satistan(plan=_plan(cikar=("191.01.001",)))
    assert "191.01.020" in _satirlar(o) and _nedenler(o)["iade_hesap_yok"] == {"kokler": "191"}
    a = _alistan(plan=_plan(cikar=("153.01.006", "391.01.006")))
    assert {"153.01.005", "391.01.008"} <= set(_satirlar(a)) and _nedenler(a)["iade_hesap_yok"] == {"kokler": "153, 391"}
    assert a.guven < _alistan().guven, "kırılım yoksa güven düşer"


def test_oran_kirilimi_yuzde_birden_yuzde_ona_dusmez_ve_cok_oran():
    on = _satistan(kalemler=[{**KALEM[0], "kdv": "10"}])
    assert "610.01.003" in _satirlar(on) and "610.01.001" not in _satirlar(on), "%10 iade %1 kırılımına düşmez"
    bir = _satistan(kalemler=[{**KALEM[0], "kdv": "1"}])
    assert "610.01.001" in _satirlar(bir) and "610.01.003" not in _satirlar(bir), "%1 iade (daha çok kullanılmış) %10 kırılımına düşmez"
    iki = _satistan(kalemler=[KALEM[0], {**KALEM[0], "ad": "İkinci mal", "fiyat": "500.00", "kdv": "10"}])
    s = _satirlar(iki)
    assert s["610.01.002"] == ("1000.00", "0.00") and s["610.01.003"] == ("500.00", "0.00") and s["191.01.001"] == ("250.00", "0.00")
    assert sum(x.borc for x in iki.satirlar) == sum(x.alacak for x in iki.satirlar)


def test_alistan_iadede_karsi_taraf_alici_olarak_izleniyorsa_120():
    plan = _plan(cikar=("320.01.001",))
    o = _alistan(plan=plan, alici=("1234567890", "Beta Ticaret A.Ş."))
    assert "120.01.001" in _satirlar(o) and _satirlar(o)["120.01.001"] == ("1200.00", "0.00"), "satıcıda yok, alıcıda tam eşleşme: 120"


def test_bayrak_kapaliyken_ve_tevkifatli_iadede_uygulanamaz():
    f = fatura_oku(fatura_xml(tur="IADE", satici=MUSTERI, kalemler=KALEM)).sozluk()
    kapali = oneri_uret(f, "gelen", _plan(), [], "46.39.03", "7A", False, BUGUN)
    assert not kapali.uygulanabilir and [n.kod for n in kapali.nedenler] == ["iade_v1_yok"]
    tev = fatura_oku(fatura_xml(tur="TEVKIFATIADE", satici=MUSTERI, kalemler=KALEM)).sozluk()
    assert not oneri_uret(tev, "gelen", _plan(), [], "46.39.03", "7A", False, BUGUN, iade_acik=True).uygulanabilir
