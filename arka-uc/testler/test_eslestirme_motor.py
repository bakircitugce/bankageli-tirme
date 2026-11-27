"""
Eşleştirme motoru (saf): ad eşleşmesiyle tek belge, aynı tutarlı iki belgede adın ayırması, ad yoksa "birden çok aday" insana,
toplu ödeme (iki belgenin toplamı), POS / banka gideri / transfer sınıfları, kısmi ödeme ipucu, aday yok, yuvarlama, uzak tarih,
paylaşılan belge (bir belge iki hareketin tek adayı → ikisi de insana), tarihi pencere dışında kalan belge ipucu. Açıklamadaki fatura
numarası (K-28 b, bayrakla): numara + karşı taraf aynı tutarlı iki faturayı ayırır, tutar farklıysa orta, numara tek başına yetmez (karşı
taraf ve yön gerekir; aynı numara iki firmadaysa adı geçen ayırır), numarayla alınan fatura başka hareketin tutar adayı olmaz, aynı
faturayı iki hareket numarayla isterse ikisi de insana; bayrak kapalıyken v2. Kırılırsa: yanlış fatura kapatılır, aynı belge iki
harekete bağlanır ya da var olan fatura için "yok" denir.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from uygulama.eslestirme.motor import Belge, Hareket, ad_gecer, eslestir

D = Decimal
B = [
    Belge("b1", "F-001", date(2026, 10, 5), "gelen", D("15432.00"), "Yıldız Yem San. A.Ş.", "1234567890"),
    Belge("b2", "F-002", date(2026, 10, 6), "gelen", D("2000.00"), "Yıldız Yem San. A.Ş.", "1234567890"),
    Belge("b3", "F-003", date(2026, 10, 6), "gelen", D("3000.00"), "Yıldız Yem San. A.Ş.", "1234567890"),
    Belge("b4", "S-001", date(2026, 10, 5), "giden", D("14146.00"), "Müşteri A.Ş.", "9876543217"),
    Belge("b5", "F-005", date(2026, 10, 5), "gelen", D("15432.00"), "Başka Tedarik Ltd.", "1111111110"),
    Belge("b6", "S-002", date(2026, 10, 7), "giden", D("500.00"), "Perakende Müşteri", "5555555550"),
    Belge("b7", "F-007", date(2026, 5, 1), "gelen", D("777.00"), "Eski Tedarikçi A.Ş.", "2222222220"),
]


def _h(id_: str, gun: int, tutar: str, aciklama: str, ay: int = 10) -> Hareket:
    return Hareket(id_, date(2026, ay, gun), D(tutar), aciklama)


def _sozluk(hareketler: list[Hareket]):
    return {e.hareket_id: e for e in eslestir(hareketler, B)}


def test_ad_eslesmesi_ascii_ve_hukuki_ek():
    assert ad_gecer("HAVALE YILDIZ YEM SAN A.S. FATURA", "Yıldız Yem San. A.Ş.")
    assert ad_gecer("MUSTERI A.S. HAVALE", "Müşteri A.Ş.")
    assert not ad_gecer("EFT 123456", "Yıldız Yem San. A.Ş.")
    assert not ad_gecer("YILDIZ", "")


def test_tek_belge_ad_ayirir_ve_adsiz_cok_aday_insana():
    s = _sozluk([_h("h1", 7, "-15432.00", "HAVALE YILDIZ YEM SAN A.S."), _h("h2", 7, "-15432.00", "EFT 123456")])
    e1 = s["h1"]
    assert (e1.tur, e1.belge_ids, e1.seviye, str(e1.guven)) == ("fatura", ["b1"], "yuksek", "0.950")
    assert [n.kod for n in e1.nedenler] == ["tutar_eslesti", "ad_eslesti"]
    e2 = s["h2"]
    assert (e2.tur, sorted(e2.belge_ids), e2.nedenler[0].kod, e2.nedenler[0].ayrinti["adet"]) == ("yok", ["b1", "b5"], "birden_cok_aday", 2), "ad ayırmıyor: insana"


def test_kimlik_aciklamada():
    [e] = eslestir([_h("h", 7, "-15432.00", "EFT VKN 1111111110 ODEME")], B)
    assert e.belge_ids == ["b5"] and e.nedenler[1].kod == "kimlik_eslesti"


def test_toplu_odeme_iki_belgenin_toplami():
    [e] = eslestir([_h("h", 8, "-5000.00", "YILDIZ YEM ODEME")], B)
    assert (e.tur, e.belge_ids, e.seviye, str(e.guven)) == ("fatura", ["b2", "b3"], "orta", "0.850")
    assert e.nedenler[0].kod == "toplu_odeme" and e.nedenler[0].ayrinti["belgeler"] == ["F-002", "F-003"]


def test_siniflar_pos_gider_transfer():
    s = _sozluk([_h("p", 10, "1200.00", "POS TAHSILAT 123"), _h("g", 10, "-12.50", "EFT UCRETI"), _h("t", 11, "-10000.00", "VIRMAN KENDI HESABIMA"),
                 _h("u", 10, "150.00", "ISLEM UCRETI IADESI")])
    assert (s["p"].tur, s["p"].seviye, str(s["p"].guven)) == ("pos", "yuksek", "0.900")
    assert (s["g"].tur, s["g"].seviye, str(s["g"].guven)) == ("banka_gideri", "orta", "0.850")
    assert (s["t"].tur, str(s["t"].guven)) == ("transfer", "0.800")
    assert s["u"].tur == "yok", "gider kelimesi para girişinde gider sayılmaz"


def test_pos_yalniz_giriste():
    """POS tahsilatı paradır, girer. Çıkıştaki POS / kredi kartı kelimesi kredi kartı borcu ödemesi ya da POS gideridir: gerçek pakette 26
    çıkış hareketi yüksek güvenle POS tahsilatı deniyor, banka fişi 108'e yazıyordu (defterde 309 ve 760). Kırılırsa bu hata geri gelir."""
    s = _sozluk([_h("g", 10, "1200.00", "POS TAHSILAT 123"), _h("k", 10, "-8500.00", "KREDI KARTI ODEMESI"),
                 _h("t", 11, "-640.00", "KK TAHSILAT 5544"), _h("c", 11, "-35.00", "POS KOMISYON")])
    assert s["g"].tur == "pos", "giriş POS tahsilatıdır"
    assert (s["k"].tur, s["t"].tur) == ("yok", "yok"), "çıkıştaki kredi kartı ödemesi POS tahsilatı değil (müşavire ya da öğrenmeye kalır)"
    assert s["c"].tur == "banka_gideri", "çıkıştaki POS komisyonu gider kelimesiyle banka gideri"


def test_kismi_odeme_ipucu_ve_aday_yok():
    s = _sozluk([_h("k", 12, "-1000.00", "YILDIZ YEM KISMI"), _h("y", 12, "-999.00", "BILINMEYEN ODEME"), _h("g", 12, "250.00", "HAVALE GELEN")])
    assert s["k"].tur == "yok" and s["k"].nedenler[0].kod == "kismi_odeme_olabilir" and s["k"].nedenler[0].ayrinti["belge"] == "F-002"
    assert s["y"].nedenler[0].kod == "aday_yok" and s["y"].nedenler[0].ayrinti["yon"] == "gelen"
    assert s["g"].nedenler[0].ayrinti["yon"] == "giden", "para girişi giden faturaya bakar"


def test_yuvarlama_ve_uzak_tarih():
    [e] = eslestir([_h("y", 8, "499.50", "PERAKENDE MUSTERI")], B)
    assert (e.tur, e.belge_ids, str(e.guven)) == ("fatura", ["b6"], "0.850") and e.nedenler[0].kod == "yuvarlama"
    [e] = eslestir([_h("u", 7, "-777.00", "ESKI TEDARIKCI")], B)
    assert e.belge_ids == ["b7"] and [n.kod for n in e.nedenler] == ["tutar_eslesti", "ad_eslesti", "tarih_uzak"] and str(e.guven) == "0.850"
    [e] = eslestir([_h("c", 7, "-777.00", "ESKI TEDARIKCI", ay=12)], B)
    assert e.tur == "yok", "180 günden eski belge aday değil"


def test_paylasilan_belge_ikisi_de_insana():
    s = _sozluk([_h("h4", 9, "14146.00", "MUSTERI A.S. HAVALE"), _h("h10", 13, "14146.00", "MUSTERI A.S. HAVALE 2")])
    assert s["h4"].tur == "yok" and s["h10"].tur == "yok"
    assert s["h4"].nedenler[0].kod == "belge_paylasilan" and s["h4"].nedenler[0].ayrinti == {"belge": "S-001", "hareket_adedi": 2}
    [tek] = eslestir([_h("h4", 9, "14146.00", "MUSTERI A.S. HAVALE")], B)
    assert tek.tur == "fatura" and tek.belge_ids == ["b4"], "tek hareketken aynı belge eşleşir"


def test_tarih_penceresi_belge_sonrasi():
    [e] = eslestir([_h("o", 1, "-15432.00", "YILDIZ YEM")], B)
    assert e.tur == "yok", "belge 05.10, ödeme 01.10: 3 günden fazla önce; aday değil"
    [e] = eslestir([_h("o", 3, "-15432.00", "YILDIZ YEM")], B)
    assert e.tur == "fatura", "2 gün önce ödeme (avans) kabul"


def test_tarih_disi_ipucu_fatura_yok_denmez():
    """Tutarı tutan belge pencerenin dışındaysa motor bağlamaz ama söyler. Kırılırsa: ekran "bu tutarda fatura yok" der, oysa vardır."""
    [e] = eslestir([_h("o", 1, "-15432.00", "YILDIZ YEM")], B)
    assert (e.tur, e.belge_ids, e.nedenler[0].kod) == ("yok", ["b1"], "tarih_disi"), "ödeme faturadan 4 gün önce: avans olabilir"
    assert e.nedenler[0].ayrinti == {"belge": "F-001", "tarih": "2026-10-05", "gun": 4, "unvan": "Yıldız Yem San. A.Ş."}
    [e] = eslestir([_h("c", 7, "-777.00", "ESKI TEDARIKCI", ay=12)], B)
    assert (e.belge_ids, e.nedenler[0].kod, e.nedenler[0].ayrinti["gun"]) == (["b7"], "tarih_disi", -220), "fatura 220 gün önce: gecikmiş ödeme olabilir"
    [e] = eslestir([_h("a", 1, "-15432.00", "EFT 123456")], B)
    assert (e.belge_ids, e.nedenler[0].kod) == (["b1"], "tarih_disi"), "ad yoksa da söylenir"
    # Pencere içinde karşı tarafı açıklamada geçen belge varsa ve dışarıdaki belge başka firmanınsa kısmi ödeme ipucu öne geçer
    [e] = eslestir([_h("k", 7, "-777.00", "YILDIZ YEM", ay=12)], B)
    assert (e.belge_ids, e.nedenler[0].kod, e.nedenler[0].ayrinti["belge"]) == ([], "kismi_odeme_olabilir", "F-002")


# --- K-28 b: açıklamadaki fatura numarası (bayrak BANKA_FATURA_NUMARASI → fatura_numarasi)
NUMARALI = [
    Belge("n1", "ABC2026000000123", date(2026, 10, 1), "gelen", D("1500.00"), "Yıldız Yem San. A.Ş.", "1234567890"),
    Belge("n2", "ABC2026000000124", date(2026, 10, 2), "gelen", D("1500.00"), "Yıldız Yem San. A.Ş.", "1234567890"),
    Belge("n3", "GIB2026000000007", date(2026, 10, 3), "gelen", D("800.00"), "Kuzey Kırtasiye Ltd.", "3333333330"),
    Belge("n4", "GIB2026000000007", date(2026, 10, 3), "gelen", D("800.00"), "Güney Matbaa Ltd.", "4444444440"),
    Belge("n5", "SAT2026000000050", date(2026, 10, 4), "giden", D("1500.00"), "Yıldız Yem San. A.Ş.", "1234567890"),
]


def _numarali(hareketler: list[Hareket], acik: bool = True, belgeler: list[Belge] = NUMARALI):
    return {e.hareket_id: e for e in eslestir(hareketler, belgeler, fatura_numarasi=acik)}


def _kodlar(e) -> list[str]:  # type: ignore[no-untyped-def]
    return [n.kod for n in e.nedenler]


def test_numara_ve_karsi_taraf_ayni_tutarli_iki_faturayi_ayirir():
    """Aynı satıcının aynı tutarlı iki faturası: açıklamadaki numara hangisi olduğunu söyler (bayrak kapalıyken insana kalır)."""
    h = _h("h1", 10, "-1500.00", "HAVALE YILDIZ YEM SAN FT ABC2026000000124")
    e = _numarali([h])["h1"]
    assert (e.tur, e.belge_ids, e.seviye, str(e.guven), _kodlar(e)) == ("fatura", ["n2"], "yuksek", "0.950",
                                                                         ["fatura_no_eslesti", "tutar_eslesti", "ad_eslesti"])
    assert _kodlar(_numarali([h], acik=False)["h1"]) == ["birden_cok_aday"], "bayrak kapalıyken v2: numaraya bakılmaz"
    detayda = Hareket("h2", date(2026, 10, 10), D("-1500.00"), "HAVALE YILDIZ YEM", "FT ABC2026000000124")
    assert _numarali([detayda])["h2"].belge_ids == ["n2"], "numara bankanın ikinci açıklama sütununda da okunur"


def test_numara_tutuyor_tutar_farkli_guven_orta():
    e = _numarali([_h("h1", 10, "-700.00", "YILDIZ YEM ABC2026000000123 KISMI")])["h1"]
    assert (e.tur, e.belge_ids, e.seviye, str(e.guven)) == ("fatura", ["n1"], "orta", "0.750"), "kısmi ödeme olabilir: karar müşavirin"
    assert _kodlar(e) == ["fatura_no_eslesti", "fatura_no_tutar_farkli", "ad_eslesti"]


def test_numara_tek_basina_yetmez_karsi_taraf_ve_yon_gerekir():
    adsiz = _numarali([_h("h1", 10, "-1500.00", "EFT ABC2026000000123")])["h1"]
    assert (adsiz.tur, _kodlar(adsiz)) == ("yok", ["birden_cok_aday"]), "karşı taraf açıklamada yok: numara kuralı uygulanmaz"
    ters = _numarali([_h("h2", 10, "1500.00", "YILDIZ YEM ABC2026000000123")])["h2"]
    assert (ters.belge_ids, "fatura_no_eslesti" in _kodlar(ters)) == (["n5"], False), "giriş alış faturasını kapatmaz (tutar yolu satışı bulur)"
    secilen = _numarali([_h("h3", 10, "-800.00", "KUZEY KIRTASIYE GIB2026000000007")])["h3"]
    assert (secilen.tur, secilen.belge_ids, _kodlar(secilen)[0]) == ("fatura", ["n3"], "fatura_no_eslesti"), "aynı numara iki firmada: ad ayırır"
    iki_firma = _numarali([_h("h4", 10, "-800.00", "EFT GIB2026000000007")])["h4"]
    assert (iki_firma.tur, _kodlar(iki_firma)) == ("yok", ["birden_cok_aday"])
    iki_ad = _numarali([_h("h5", 10, "-800.00", "KUZEY KIRTASIYE GUNEY MATBAA GIB2026000000007")])["h5"]
    assert (iki_ad.tur, _kodlar(iki_ad)) == ("yok", ["birden_cok_aday"]), "iki firmanın adı da geçiyor: numara ayırmaz, seçilmez"
    gomulu = _numarali([_h("h6", 10, "-1500.00", "YILDIZ YEM REFABC2026000000123")])["h6"]
    assert "fatura_no_eslesti" not in _kodlar(gomulu), "numara başka bir kelimenin içinde: tam numara sayılmaz"


def test_numarayla_alinan_fatura_baska_hareketin_tutar_adayi_olmaz():
    """Gerçek veride görülen durum: adsız ikinci hareket faturayı tutardan istiyordu, ikisi de "paylaşılan" diye insana düşüyordu.
    Numara + ad güçlü kanıt: fatura numaralı harekete gider, öteki "yok" kalır (insan bakar)."""
    hareketler = [_h("h1", 10, "-1500.00", "YILDIZ YEM ABC2026000000123"), _h("h2", 11, "-1500.00", "EFT ODEME")]
    acik = _numarali(hareketler, belgeler=[NUMARALI[0]])
    assert (acik["h1"].tur, acik["h1"].belge_ids, acik["h2"].tur, _kodlar(acik["h2"])) == ("fatura", ["n1"], "yok", ["aday_yok"])
    kapali = _numarali(hareketler, acik=False, belgeler=[NUMARALI[0]])
    assert [_kodlar(kapali[h]) for h in ("h1", "h2")] == [["belge_paylasilan"]] * 2, "bayrak kapalıyken eski davranış"


def test_ayni_faturayi_iki_hareket_numarayla_isterse_ikisi_de_insana():
    s = _numarali([_h("h1", 10, "-700.00", "YILDIZ YEM ABC2026000000123"), _h("h2", 12, "-800.00", "YILDIZ YEM ABC2026000000123")])
    assert [(s[h].tur, _kodlar(s[h])) for h in ("h1", "h2")] == [("yok", ["belge_paylasilan"])] * 2
