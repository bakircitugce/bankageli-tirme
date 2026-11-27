"""
Özel iletişim vergisi (T-27; K-38): alış faturasındaki ÖİV (e-fatura vergi kodu 4080 / 4081) ana gider satırına eklenmez, ayrı satırda
689'un "özel iletişim vergisi" kırılımına yazılır (gerçek defterde büro öyle yazıyor; kanun: gider kaydedilmez); öteki KDV dışı vergiler
(kullanım ücreti 8006 …) bugünkü gibi ana satıra. Kırılımı planda yoksa 689 üst hesabı "yeni hesap" ve neden, güven düşer.
Kırılırsa: kanunen kabul edilmeyen gider indirilebilir gidere girer (vergi matrahı yanlış) ya da ÖİV satırı kaybolur, kayıt dengesizleşir.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from efatura_fikstur import fatura_xml
from uygulama.efatura import kodlar
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.oneri.motor import ETKI, Oneri, oneri_uret
from uygulama.oneri.plan_secici import Plan

BUGUN = date(2026, 11, 21)
NACE = "61.10.01"
KALEM = [{"ad": "Telefon hattı aylık ücret", "miktar": "1", "birim": "C62", "fiyat": "1000.00", "kdv": "20"}]
VERGILER = [{"kod": "4081", "oran": "10", "matrah": "1000.00", "tutar": "100.00", "ad": "ÖİV"},
            {"kod": "8006", "oran": "0", "matrah": "0.00", "tutar": "20.00", "ad": "Kullanım ücreti"}]
_HESAPLAR = [("320", "SATICILAR", None, False), ("320.01", "SATICILAR", "320", False), ("320.01.001", "YILDIZ YEM SANAYİ A.Ş.", "320.01", True),
             ("191", "İNDİRİLECEK KDV", None, False), ("191.01", "İNDİRİLECEK KDV", "191", False), ("191.01.020", "%20 İndirilecek KDV", "191.01", True),
             ("770", "GENEL YÖNETİM GİDERLERİ", None, False), ("770.01", "GENEL YÖNETİM GİDERLERİ", "770", False),
             ("770.01.030", "TELEFON GİDERLERİ", "770.01", True),
             ("689", "DİĞER OLAĞANDIŞI GİDER VE ZARARLAR (-)", None, False), ("689.01", "DİĞER OLAĞANDIŞI GİDER VE ZARARLAR (-)", "689", False),
             ("689.01.002", "DİĞER OLAĞANDIŞI GİDER VE ZARARLAR", "689.01", True), ("689.01.003", "ÖZEL İLETİŞİM VERGİSİ", "689.01", True)]


def plan_kur(cikar: tuple[str, ...] = ()) -> Plan:
    satirlar = [{"kod": k, "ad": a, "ust": u, "yaprak": y, "borc": Decimal("100"), "alacak": Decimal("0")} for k, a, u, y in _HESAPLAR if k not in cikar]
    return Plan.satirlardan(satirlar, {"kdv": [{"kod": "191.01.020", "tur": "indirilecek", "oran": 20}],
                                       "giderler": [{"kod": "770.01.030", "ad": "TELEFON GİDERLERİ"}]})


def _oneri(plan: Plan | None) -> Oneri:
    f = fatura_oku(fatura_xml(kalemler=KALEM, diger_vergiler=VERGILER)).sozluk()
    return oneri_uret(f, "gelen", plan, [], NACE, "7A", False, BUGUN)  # type: ignore[arg-type]


def _satirlar(o: Oneri) -> dict[str, tuple[str, str]]:
    return {s.hesap_kodu: (str(s.borc), str(s.alacak)) for s in o.satirlar}


def test_oiv_ayri_satir_689_kirilimina_obur_vergi_ana_satira():
    o = _oneri(plan_kur())
    assert _satirlar(o) == {"770.01.030": ("1020.00", "0.00"), "689.01.003": ("100.00", "0.00"), "191.01.020": ("200.00", "0.00"),
                            "320.01.001": ("0.00", "1320.00")}, "ÖİV 689 kırılımına; kullanım ücreti (8006) telefon giderine"
    assert sum((s.borc for s in o.satirlar), Decimal("0")) == sum((s.alacak for s in o.satirlar), Decimal("0"))
    nedenler = {n.kod: n.ayrinti for n in o.nedenler}
    assert nedenler["oiv_ayri"] == {"tutar": "100.00", "hesap": "689.01.003", "ad": "ÖZEL İLETİŞİM VERGİSİ"}
    assert nedenler["diger_vergi_maliyete"]["tutar"] == "20.00", "maliyete eklenen yalnız ÖİV dışındaki vergi"


def test_kirilim_yoksa_689_yeni_hesap_ve_guven_duser():
    tam = _oneri(plan_kur())
    eksik = _oneri(plan_kur(cikar=("689.01.003",)))
    s = {x.hesap_kodu: x for x in eksik.satirlar}
    assert s["689"].borc == Decimal("100.00") and s["689"].yeni_hesap, "üst hesap, yeni hesap işaretli (müşavir açar)"
    assert "oiv_hesap_yok" in {n.kod for n in eksik.nedenler} and eksik.guven == tam.guven + ETKI["oiv_hesap_yok"]
    assert ETKI["oiv_hesap_yok"] == Decimal("-0.10") and eksik.guven < tam.guven, "kırılım yoksa güven gerçekten düşer"
    plansiz = {x.hesap_kodu: x for x in _oneri(None).satirlar}
    assert plansiz["689"].borc == Decimal("100.00") and plansiz["689"].yeni_hesap


def test_4081_kodunun_adi_ozel_iletisim_vergisi():
    """Resmî vergi türü listesinde 4080 ve 4081 özel iletişim vergisi (4081: 5035 sayılı Kanun); eskiden 4081'e "Telsiz ücreti" deniyordu."""
    assert "iletişim" in kodlar.VERGI_TURLERI["4081"].lower() and "iletişim" in kodlar.VERGI_TURLERI["4080"].lower()
