"""
KDV dışı vergilerde öğrenme (T-27 b; K-38 c, K-62) — saf kurallar. Kayıttan okuma: türün tutarı kadar borç yazılmış tek hesap → o tür o
hesaba; birden çok türün toplamı tek hesapta → hepsi o hesaba; vergi ana satıra katılmışsa "ana" (özel iletişim vergisi hariç — kanun);
belirsiz kayıttan bir şey öğrenilmez. Öneride tür başına: öğrenilen tür ayrı satırda öğrenilen hesaba, öğrenilmemiş tür bugünkü gibi
(ÖİV adlardan 689 kırılımına, öteki vergiler ana satıra) — bir türün hesabı öteki türe önerilmez (Mehmet: "Tür başına").
Kırılırsa: müşavirin elektrik tüketim vergisini ayrı hesaba taşıması her faturada yinelenir, yanlış hesap öğrenilir, ÖTV gibi farklı
işlenen bir vergi başka türün hesabına itilir ya da ÖİV gidere yazılmaya başlar.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from efatura_fikstur import fatura_xml
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.oneri.motor import Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan
from uygulama.oneri.tevkifat import Ogrenilen
from uygulama.oneri.tevkifat_izi import kayit_satirlari
from uygulama.oneri.vergi_ogrenme import ANA, vergi_izi

BUGUN = date(2026, 11, 22)
NACE = "61.10.01"
_HESAPLAR = [("320", "SATICILAR", None, False), ("320.01", "SATICILAR", "320", False), ("320.01.001", "YILDIZ YEM SANAYİ A.Ş.", "320.01", True),
             ("191", "İNDİRİLECEK KDV", None, False), ("191.01", "İNDİRİLECEK KDV", "191", False), ("191.01.020", "%20 İndirilecek KDV", "191.01", True),
             ("770", "GENEL YÖNETİM GİDERLERİ", None, False), ("770.01", "GENEL YÖNETİM GİDERLERİ", "770", False),
             ("770.01.007", "MUHTELİF GİDERLER", "770.01", True), ("770.01.024", "ELEKTRİK GİDERLERİ", "770.01", True),
             ("770.01.030", "TELEFON GİDERLERİ", "770.01", True),
             ("689", "DİĞER OLAĞANDIŞI GİDER VE ZARARLAR (-)", None, False), ("689.01", "DİĞER OLAĞANDIŞI GİDER VE ZARARLAR (-)", "689", False),
             ("689.01.003", "KANUNEN KABUL EDİLMEYEN GİDER", "689.01", True)]  # adında "özel iletişim" yok
ELEKTRIK = [{"ad": "Elektrik enerjisi", "miktar": "1", "birim": "C62", "fiyat": "1000.00", "kdv": "20"}]
TELEFON = [{"ad": "Telefon hattı aylık ücret", "miktar": "1", "birim": "C62", "fiyat": "1000.00", "kdv": "20"}]
ETV = {"kod": "4071", "oran": "1", "matrah": "1000.00", "tutar": "10.00", "ad": "ELEKTRİK TÜKETİM VERGİSİ"}
UCRET = {"kod": "8006", "oran": "0", "matrah": "0.00", "tutar": "20.00", "ad": "Kullanım ücreti"}
OIV = {"kod": "4081", "oran": "10", "matrah": "1000.00", "tutar": "100.00", "ad": "ÖİV"}


def plan_kur() -> Plan:
    satirlar = [{"kod": k, "ad": a, "ust": u, "yaprak": y, "borc": Decimal("100"), "alacak": Decimal("0")} for k, a, u, y in _HESAPLAR]
    return Plan.satirlardan(satirlar, {"kdv": [{"kod": "191.01.020", "tur": "indirilecek", "oran": 20}],
                                       "giderler": [{"kod": "770.01.024", "ad": "ELEKTRİK GİDERLERİ"}, {"kod": "770.01.030", "ad": "TELEFON GİDERLERİ"}]})


def _fatura(kalemler: list[dict[str, str]], vergiler: list[dict[str, str]]) -> dict:
    return fatura_oku(fatura_xml(kalemler=kalemler, diger_vergiler=vergiler)).sozluk()  # type: ignore[arg-type]


def _k(kod: str, borc: str = "0.00", alacak: str = "0.00") -> dict[str, object]:
    return {"hesap_kodu": kod, "hesap_adi": kod, "borc": borc, "alacak": alacak}


def _izler(f: dict, kayit: list[dict[str, object]]) -> set[tuple[str, str]]:
    return {(i.anahtar, i.hesap_kodu) for i in vergi_izi(f, kayit_satirlari(kayit))}


def _oneri(f: dict, ogrenilen: dict[str, Ogrenilen] | None = None) -> Oneri:
    return oneri_uret(f, "gelen", plan_kur(), [], NACE, "7A", False, BUGUN, vergi_ogrenilen=ogrenilen)


def _satirlar(o: Oneri) -> dict[str, tuple[str, str]]:
    return {s.hesap_kodu: (str(s.borc), str(s.alacak)) for s in o.satirlar}


def _neden(o: Oneri, kod: str) -> dict | None:
    return next((n.ayrinti for n in o.nedenler if n.kod == kod), None)


def test_vergi_izi_ayri_hesap_ve_birlesik_hesap():
    """Kırılırsa: müşavirin vergiyi taşıdığı hesap öğrenilmez ya da iki türün tek hesaptaki toplamı "gidere katılmış" sanılır."""
    etv = _fatura(ELEKTRIK, [ETV])  # matrah 1.000, KDV 200, ETV 10, ödenecek 1.210
    assert _izler(etv, [_k("770.01.024", "1000.00"), _k("770.01.007", "10.00"), _k("191.01.020", "200.00"), _k("320.01.001", alacak="1210.00")]) == {
        ("4071", "770.01.007")}
    tel = _fatura(TELEFON, [OIV, UCRET])  # gerçek örnekteki kalıp: ÖİV 689'a, kullanım ücreti ayrı 770'e
    assert _izler(tel, [_k("770.01.030", "1000.00"), _k("689.01.003", "100.00"), _k("770.01.007", "20.00"), _k("191.01.020", "200.00"),
                        _k("320.01.001", alacak="1320.00")]) == {("4081", "689.01.003"), ("8006", "770.01.007")}
    iki = _fatura(ELEKTRIK, [ETV, UCRET])
    assert _izler(iki, [_k("770.01.024", "1000.00"), _k("770.01.007", "30.00"), _k("191.01.020", "200.00"), _k("320.01.001", alacak="1230.00")]) == {
        ("4071", "770.01.007"), ("8006", "770.01.007")}, "iki türün toplamı tek hesapta: ikisi de o hesaba"


def test_vergi_izi_ana_satira_katilmis_oiv_haric_ve_belirsiz():
    """Kırılırsa: gidere katılan vergi öğrenilmiş ayrı hesabı geri almaz, ÖİV'nin gidere katılması öğrenilir (kanun yasaklar) ya da
    belirsiz kayıttan hesap uydurulur."""
    etv = _fatura(ELEKTRIK, [ETV])
    assert _izler(etv, [_k("770.01.024", "1010.00"), _k("191.01.020", "200.00"), _k("320.01.001", alacak="1210.00")]) == {("4071", ANA)}
    tel = _fatura(TELEFON, [OIV, UCRET])
    assert _izler(tel, [_k("770.01.030", "1120.00"), _k("191.01.020", "200.00"), _k("320.01.001", alacak="1320.00")]) == {("8006", ANA)}, \
        "ÖİV gidere katılsa da 'ana' öğrenilmez"
    esit = _fatura(ELEKTRIK, [ETV, {**UCRET, "tutar": "10.00"}])
    assert _izler(esit, [_k("770.01.024", "1000.00"), _k("770.01.007", "10.00"), _k("770.01.008", "10.00"), _k("191.01.020", "200.00"),
                         _k("320.01.001", alacak="1220.00")]) == set(), "iki tür, iki eşit hesap: hangisinin hangisi olduğu bilinmez"
    assert _izler(_fatura(ELEKTRIK, []), [_k("770.01.024", "1000.00"), _k("191.01.020", "200.00"), _k("320.01.001", alacak="1200.00")]) == set()


def test_oneride_tur_basina_ogrenilen_hesap():
    """Kırılırsa: öğrenilen tür yine ana satıra katılır, ya da bir türün hesabı öteki türe de önerilir (Mehmet: "Tür başına")."""
    etv = _fatura(ELEKTRIK, [ETV])
    once = _oneri(etv)
    assert _satirlar(once)["770.01.024"] == ("1010.00", "0.00") and _neden(once, "diger_vergi_maliyete") is not None, "ön koşul: ana satıra"
    ogrenilen = {"4071": Ogrenilen("770.01.007", "MUHTELİF GİDERLER", "onay")}
    o = _oneri(etv, ogrenilen)
    assert _satirlar(o) == {"770.01.024": ("1000.00", "0.00"), "770.01.007": ("10.00", "0.00"), "191.01.020": ("200.00", "0.00"),
                            "320.01.001": ("0.00", "1210.00")}
    assert _neden(o, "vergi_onaydan") == {"vergi": "4071", "ad": "ELEKTRİK TÜKETİM VERGİSİ", "tutar": "10.00", "hesap": "770.01.007",
                                         "hesap_adi": "MUHTELİF GİDERLER"} and _neden(o, "diger_vergi_maliyete") is None
    tel = _oneri(_fatura(TELEFON, [UCRET]), ogrenilen)
    assert _satirlar(tel)["770.01.030"] == ("1020.00", "0.00") and "770.01.007" not in _satirlar(tel), "8006 öğrenilmedi: ETV'nin hesabına gitmez"
    ana = _oneri(etv, {"4071": Ogrenilen(ANA, "", "onay")})
    assert _satirlar(ana)["770.01.024"] == ("1010.00", "0.00") and "770.01.007" not in _satirlar(ana), "'ana' öğrenildiyse ana satıra"


def test_oivde_ogrenilen_hesap_adlarin_onunde_ana_yok_sayilir():
    """Kırılırsa: adında "özel iletişim" yazmayan planda ÖİV her seferinde 689 üst hesabına "yeni hesap" düşer ya da gidere katılır."""
    tel = _fatura(TELEFON, [OIV])
    once = _oneri(tel)
    assert _satirlar(once)["689"] == ("100.00", "0.00") and _neden(once, "oiv_hesap_yok") is not None, "ön koşul: adda yok, üst hesap"
    o = _oneri(tel, {"4081": Ogrenilen("689.01.003", "KANUNEN KABUL EDİLMEYEN GİDER", "onay")})
    assert _satirlar(o)["689.01.003"] == ("100.00", "0.00") and "689" not in _satirlar(o) and _neden(o, "vergi_onaydan")["hesap"] == "689.01.003"  # type: ignore[index]
    gidere = _oneri(tel, {"4081": Ogrenilen(ANA, "", "onay")})
    assert _satirlar(gidere)["689"] == ("100.00", "0.00") and _satirlar(gidere)["770.01.030"] == ("1000.00", "0.00"), "ÖİV gidere katılmaz"
