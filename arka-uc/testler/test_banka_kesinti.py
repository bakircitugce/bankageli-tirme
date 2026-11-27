"""
Banka kesintisinin türü ve hesabı (T-49; K-79'un 5. işi, K-82) — saf kısım: tür açıklamadan (yalnız para çıkışı), hesap sırası önce
büronun geçmişi (açıklama öğrenmesi → tür belleği: müşavirin son kararı, yoksa geçmiş defterin çoğunluğu), geçmiş yoksa Tuğçe'nin tablosu
(7/A, 7/B), yoksa eski kural (780 / 797, kart borcunda 309); BSMV tablodan hesap aldıysa bağlı olduğu masrafınkini alır; bayraksız motor
eskisi gibi (v6: banka gideri hesapsız, kredi faizi ve kart borcu kesinti değil).
Kırılırsa: kesinti yine hesapsız gelir ya da büro hep düzeltir (Tuğçe'nin şikâyeti), müşavirin seçtiği hesap yerine tablo önerilir, kredi
kartı borcu gider diye yazılır, para girişi (mevduat faizi, POS tahsilatı) kesinti sanılır, BSMV masrafından ayrı hesaba gider.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from uygulama.eslestirme.kesinti import Baglam, TurHesabi, gider_hesabi_mi, karsilik, sayim, tablo_hesabi, tur_bellegi, turu
from uygulama.eslestirme.motor import Hareket, eslestir
from uygulama.eslestirme.ogrenme import Ogrenilen
from uygulama.oneri.plan_secici import Hesap, Plan

GUN = date(2026, 10, 7)


def _plan(*yapraklar: tuple[str, str], maliyet: str = "7A") -> Plan:
    return Plan([Hesap(kod, ad, None, True, Decimal("100"), Decimal("0")) for kod, ad in yapraklar], {"maliyet_secenegi": maliyet})


TAM = _plan(("770.01.001", "AKARYAKIT GİD."), ("770.05.001", "BANKA MASRAFLARI"), ("653.01.001", "KOMİSYON GİDERLERİ"),
            ("760.01.005", "POS GİDERLERİ"), ("780.01.001", "FİNANSMAN GİDERLERİ"), ("309.01.001", "KREDİ KARTLARI"))


def _h(no: int, aciklama: str, tutar: str, gun: date = GUN) -> Hareket:
    return Hareket(f"h{no}", gun, Decimal(tutar), aciklama)


def test_tur_yalniz_para_cikisinda_aciklamadan():
    beklenen = {"BSMV": "bsmv", "KREDI FAIZI TAHSILATI": "faiz", "KKDF KESINTISI": "faiz", "POS KOMISYONU 123": "pos",
                "UYE ISYERI KOMISYON": "pos", "POS BAKIM UCRETI": "pos", "EFT ÜCRETİ": "hizmet", "HESAP İŞLETİM ÜCRETİ": "hizmet",
                "KART AIDATI": "hizmet", "KREDI KARTI UCRETI": "hizmet", "KREDİ KARTI ÖDEMESİ": "kart_borcu", "FAIZSIZ TAKSIT": None,
                "EFT YILDIZ YEM SAN A.S.": None}
    assert {a: turu(a, Decimal("-5")) for a in beklenen} == beklenen, \
        "POS'la ilgili her kesinti ayrı tür (gerçek defterde 760; banka ücretleri 780); kartta ücret kelimesi varsa gider; tedarikçi ödemesi değil"
    assert turu("MASRAF", Decimal("-5"), "UYE ISYERI 1234") == "pos", "POS'a ait olduğu bankanın ikinci sütunundan da (detay)"
    assert turu("EFT", Decimal("-5"), "UCRET") is None, "kesinti mi — yalnız açıklamadan (detaydaki ücret kelimesi ana havaleyi masraf yapmaz)"
    assert turu("MEVDUAT FAIZI", Decimal("12.40")) is None and turu("POS TAHSILAT", Decimal("100")) is None, \
        "para girişi kesinti değil: mevduat faizi stopajla bölünür (müşavire kalır), POS tahsilatı paradır"


def test_gider_hesabi_yalniz_gercek_gider_hesaplari():
    gider = ["653.01", "659.01.001", "660.01.001", "689.01.001", "632.01.001", "710.01.001", "760.01.005", "770.05.001", "780.01.001",
             "794.01.001", "797.01.001"]
    degil = ["600.01.001", "621.01.001", "642.01.001", "761.01.001", "771.01.001", "798.01.001", "799.01.001", "100.01.001", "309.01.001", "780x"]
    assert [k for k in gider if not gider_hesabi_mi(k)] == [] and [k for k in degil if gider_hesabi_mi(k)] == [], \
        "satış (600), maliyet (621), faiz geliri (642), yansıtma (761, 771, 798) ve kasa / kart banka gideri değil; 6 / 7 ile başlamak yetmez"


def test_tablo_tugcenin_sirasi_7a_7b_ve_eski_kural():
    secim = {t: tablo_hesabi(t, TAM, "7A", "POS KOMISYONU" if t == "pos" else "") for t in ("hizmet", "pos", "faiz", "kart_borcu", "bsmv")}
    assert {t: (s.kod, n) for t, (s, n) in secim.items()} == {
        "hizmet": ("770.05.001", "kesinti_tablodan"), "pos": ("653.01.001", "kesinti_tablodan"),
        "faiz": ("780.01.001", "kesinti_tablodan"), "kart_borcu": ("309.01.001", "kesinti_tablodan"), "bsmv": ("770.05.001", "kesinti_tablodan")}, \
        "Tuğçe'nin tablosu: hizmet 770 (adında banka), POS komisyonu 653, kredi faizi 780, kart borcu 309, BSMV bağlı masrafı yoksa hizmet gibi"
    assert tablo_hesabi("pos", TAM, "7A", "POS BAKIM UCRETI")[0].kod == "770.05.001", "Tuğçe: POS bakım / yazılım ücreti hizmet satırında (770)"
    banka_adsiz = _plan(("770.01.001", "AKARYAKIT GİD."), ("780.01.001", "FİNANSMAN GİDERLERİ"), ("760.01.005", "POS GİDERLERİ"))
    s, neden = tablo_hesabi("hizmet", banka_adsiz, "7A")
    assert (s.kod, neden) == ("780.01.001", "kesinti_genel"), "770'te banka hesabı, 653'te komisyon yoksa eski kural: 780'in yaprağı"
    assert tablo_hesabi("pos", banka_adsiz, "7A", "POS KOMISYONU")[0].kod == "760.01.005", "653 yoksa 760'ın adında POS geçen yaprağı"
    s, neden = tablo_hesabi("hizmet", None, None)
    assert (s.kod, s.ad, s.yeni, neden) == ("780", "Finansman Giderleri", True, "kesinti_hesap_yok"), "plan yoksa üst hesap, yeni hesap uyarısıyla"
    yedi_b = _plan(("794.01.001", "BANKA MASRAFLARI"), ("797.01.001", "FİNANSMAN GİDERLERİ"), maliyet="7B")
    assert (tablo_hesabi("hizmet", yedi_b, "7B")[0].kod, tablo_hesabi("faiz", yedi_b, "7B")[0].kod) == ("794.01.001", "797.01.001"), \
        "7/B: hizmet 794, kredi faizi 797"
    assert tablo_hesabi("hizmet", _plan(("797.01.002", "FİNANSMAN"), maliyet="7B"), "7B")[0].kod == "797.01.002", "7/B'de eski kural 797"


def test_tur_bellegi_onayda_son_karar_defterde_cogunluk():
    izler = [Ogrenilen("780.01.001", "FİNANSMAN GİDERLERİ", "UCRETI"), Ogrenilen("780.01.001", "FİNANSMAN GİDERLERİ", "KOMISYON"),
             Ogrenilen("770.05.001", "BANKA MASRAFLARI", "HESAP ISLETIM UCRETI"), Ogrenilen("780.01.001", "FİNANSMAN GİDERLERİ", "BSMV"),
             Ogrenilen("108.01.001", "POS", "KREDI KARTI"), Ogrenilen("309.01.001", "KREDİ KARTLARI", "KREDI KARTI"),
             Ogrenilen("760.01.005", "POS GİDERLERİ", "POS KOMISYONU"), Ogrenilen("653.01.001", "KOMİSYON", "POS KOMISYON BEDELI")]
    bellek = tur_bellegi([], izler)
    assert {t: (b.kod, b.kaynak) for t, b in bellek.items()} == {"hizmet": ("780.01.001", "defter"), "bsmv": ("780.01.001", "defter"),
                                                                "kart_borcu": ("309.01.001", "defter")}, \
        "defterde tür başına çoğunluk; POS tahsilatının 108'i kart borcuna sayılmaz (türe uymayan hesap); eşitlikte (POS) hiçbiri"
    kararlar = [("770.05.001", "BANKA MASRAFLARI", "EFT UCRETI 123", "", Decimal("-5")),
                ("653.01.001", "KOMİSYON GİDERLERİ", "HAVALE UCRETI", "", Decimal("-3")), ("320.01.001", "ARI YEM", "HAVALE UCRETI", "", Decimal("-3")),
                ("760.01.005", "POS GİDERLERİ", "MASRAF", "UYE ISYERI", Decimal("-2"))]
    bellek = tur_bellegi(kararlar, izler)
    assert (bellek["hizmet"].kod, bellek["hizmet"].kaynak) == ("653.01.001", "onay"), \
        "müşavirin kararı defterin önüne geçer, son karar kazanır; cariye bağlanan ücret tür öğrenmesine girmez"
    assert bellek["pos"].kod == "760.01.005", "detayında üye işyeri yazan masraf POS türünün kararı (hizmetinkini bozmaz)"


def test_karsilik_once_buronun_gecmisi_sonra_tablo():
    h = _h(1, "EFT UCRETI 4455", "-5.00")
    bilinen = {"hizmet": TurHesabi("780.01.001", "FİNANSMAN GİDERLERİ", "onay")}
    ogrenilen = (Ogrenilen("770.05.001", "BANKA MASRAFLARI", "UCRETI"),)
    tur, kod, _, nedenler = karsilik(h, "hizmet", Baglam(TAM, "7A", bilinen, ogrenilen))
    assert (tur, kod, [n.kod for n in nedenler]) == ("banka_gideri", "770.05.001", ["banka_gideri", "kesinti_ogrenildi"]), \
        "1: aynı açıklamada seçilen hesap (açıklama öğrenmesi) tür belleğinin önünde"
    tur, kod, _, nedenler = karsilik(h, "hizmet", Baglam(TAM, "7A", bilinen))
    assert (kod, nedenler[1].kod, nedenler[1].ayrinti["kesinti"]) == ("780.01.001", "kesinti_onaydan", "hizmet"), "2: tür belleği tablonun önünde"
    assert karsilik(h, "hizmet", Baglam(TAM, "7A"))[1] == "770.05.001", "3: geçmiş yoksa tablo"
    bsmv = karsilik(_h(2, "BSMV", "-0.25"), "bsmv", Baglam(TAM, "7A", bilinen))
    assert (bsmv[1], bsmv[3][1].ayrinti["kesinti"]) == ("780.01.001", "hizmet"), "BSMV'nin geçmişi yoksa banka ücretlerinin hesabı"
    cari = karsilik(h, "hizmet", Baglam(TAM, "7A", {}, (Ogrenilen("320.01.001", "ARI YEM", "UCRETI"),)))
    assert (cari[0], cari[3][1].kod) == ("cari", "cari_ogrenildi"), "müşavir bu açıklamayı cariye bağladıysa cari"
    kasa = karsilik(h, "hizmet", Baglam(TAM, "7A", {}, (Ogrenilen("100.01.001", "MERKEZ KASA", "UCRETI"),)))
    assert (kasa[0], [n.kod for n in kasa[3]]) == ("hesap", ["banka_gideri", "kesinti_ogrenildi", "ortak_kasa"]), "kasa: hesap, işaretli (K-43 e)"
    kart = karsilik(_h(3, "KREDI KARTI ODEMESI", "-1000"), "kart_borcu", Baglam(TAM, "7A"))
    assert (kart[0], kart[1], kart[3][0].kod) == ("hesap", "309.01.001", "kart_borcu"), "kart borcu gider değil: karşı hesap 309"


def test_motor_bayraksiz_eskisi_gibi_bayrakla_tur_hesap_ve_bsmv():
    hareketler = [_h(1, "EFT UCRETI", "-5.00"), _h(2, "BSMV", "-0.25"), _h(3, "POS KOMISYONU", "-12.00"), _h(4, "BSMV", "-0.60"),
                  _h(5, "KREDI KARTI ODEMESI", "-1000.00"), _h(6, "KREDI FAIZI", "-50.00"), _h(7, "HAVALE UCRETI", "-3.00", date(2026, 10, 8)),
                  _h(8, "BSMV", "-0.15", date(2026, 10, 9))]
    eski = {e.hareket_id: e for e in eslestir(hareketler, [])}
    assert [(eski[f"h{i}"].tur, eski[f"h{i}"].cari_kodu) for i in range(1, 9)] == [
        ("banka_gideri", ""), ("banka_gideri", ""), ("banka_gideri", ""), ("banka_gideri", ""), ("yok", ""), ("yok", ""),
        ("banka_gideri", ""), ("banka_gideri", "")], "bayrak kapalıyken (kesinti verilmez) v6: hesapsız banka gideri; kart borcu ve faiz yok"
    yeni = {e.hareket_id: e for e in eslestir(hareketler, [], kesinti=Baglam(TAM, "7A"))}
    ozet = {hid: (e.tur, e.cari_kodu, e.nedenler[-1].kod) for hid, e in yeni.items()}
    assert ozet == {"h1": ("banka_gideri", "770.05.001", "kesinti_tablodan"), "h2": ("banka_gideri", "770.05.001", "kesinti_bsmv"),
                    "h3": ("banka_gideri", "653.01.001", "kesinti_tablodan"), "h4": ("banka_gideri", "653.01.001", "kesinti_bsmv"),
                    "h5": ("hesap", "309.01.001", "kesinti_tablodan"), "h6": ("banka_gideri", "780.01.001", "kesinti_tablodan"),
                    "h7": ("banka_gideri", "770.05.001", "kesinti_tablodan"), "h8": ("banka_gideri", "770.05.001", "kesinti_tablodan")}, \
        "BSMV ekstrede kendinden önceki masrafın hesabını alır (aynı gün); başka gündeki BSMV masraf bulamaz, tablodan"
    assert yeni["h6"].nedenler[0].kod == "kredi_faizi" and yeni["h5"].nedenler[0].kod == "kart_borcu", "faiz ve kart borcu kendi cümlesiyle"
    assert (yeni["h1"].seviye, str(yeni["h1"].guven)) == ("orta", "0.750"), "tablodan gelen hesap orta güvende (kontrol gerekli)"
    assert yeni["h1"].sozluk()["motor_surumu"] == "v7"
    assert sayim(yeni.values()) == {"tablodan": 6, "bsmv": 2}, "kural 22: kaynak başına öneri sayısı"
    plansiz = {e.hareket_id: e for e in eslestir(hareketler[:1], [], kesinti=Baglam(None))}
    assert (plansiz["h1"].cari_kodu, plansiz["h1"].seviye) == ("780", "dusuk"), "planda uygun hesap yoksa yeni hesap, düşük güven"
