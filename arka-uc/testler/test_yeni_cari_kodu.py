"""
Yeni cari kodu (T-25, K-35): cariler tek bir ara grubun altındaysa yeni kod o grubun altında açılır (120.01.004; eskiden 120.004
çıkıyordu). Sıradaki numara yalnız plandan değil, bilinen bütün kodlardan hesaplanır (onaylanmış eşlemeler, bekleyen öneriler, geçmiş
defter): iki farklı yeni cari aynı kodu almaz, aynı karşı taraf her belgede aynı kodu alır; harf gruplu düzende aynı harfin ikinci
yeni carisi önerilmiş yeni gruba girer. Mizan eksik ya da eskiyse "kod dolu olabilir" nedeni düşer. Yeni carinin adı Türkçe büyük harfle.
Kırılırsa: iki ayrı firmanın kaydı muhasebe programında aynı cariye yazılır ya da var olan bir carinin koduna yeni cari açılır —
hiçbir toplam kontrolü bunu yakalamaz.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from efatura_fikstur import BASKA_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.efatura.okuyucu import oku as fatura_oku
from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku as mizan_oku
from uygulama.mizan.hesap_plani import kur
from uygulama.oneri import cari_bulucu, plan_secici
from uygulama.oneri.cari_bulucu import CariBilgisi, CariGecmisi
from uygulama.oneri.motor import ETKI, oneri_uret
from uygulama.oneri.plan_secici import Plan

BUGUN = date(2026, 11, 19)
DUZ = {"cari_gruplama": {"120": {"gruplama": "duz"}, "320": {"gruplama": "duz"}}}


def _satir(kod: str, ad: str, ust: str | None, yaprak: bool) -> dict[str, object]:
    return {"kod": kod, "ad": ad, "ust": ust, "yaprak": yaprak, "borc": "10.00" if yaprak else "0", "alacak": "0"}


def _ara_gruplu(kok: str = "120", adet: int = 3) -> list[dict[str, object]]:
    """Cariler tek bir ara grubun altında: 120.01.001 …"""
    return [_satir(kok, "ALICILAR", None, False), _satir(f"{kok}.01", "ALICILAR", kok, False),
            *[_satir(f"{kok}.01.{n:03d}", f"DENEME {n} LTD", f"{kok}.01", True) for n in range(1, adet + 1)]]


@pytest.fixture(scope="module")
def harfli() -> Plan:
    belge = mizan_oku(mizan_calisma_kitabi())
    hp = kur(belge)
    return Plan.satirlardan([{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak} for h in hp.hesaplar.values()], cozumle(belge))


def test_tek_ara_grupta_kod_grubun_altinda_acilir():
    plan = Plan.satirlardan(_ara_gruplu(), DUZ)
    assert plan_secici.yeni_cari_kodu(plan, "120", "Yepyeni Ticaret A.Ş.") == ("120.01.004", False), "eskiden 120.004: yanlış basamak"
    iki_basamak = Plan.satirlardan([_satir("120", "ALICILAR", None, False), _satir("120.001", "DENEME BİR LTD", "120", True),
                                    _satir("120.002", "DENEME İKİ LTD", "120", True)], DUZ)
    assert plan_secici.yeni_cari_kodu(iki_basamak, "120", "Yepyeni Ticaret A.Ş.") == ("120.003", False), "cariler doğrudan kökün altındaysa değişmez"


def test_cok_gruplu_duz_duzende_en_kalabalik_grup():
    satirlar = [*_ara_gruplu(adet=3), _satir("120.02", "YURTDIŞI ALICILAR", "120", False), _satir("120.02.001", "DENEME DIŞ LTD", "120.02", True)]
    assert plan_secici.yeni_cari_kodu(Plan.satirlardan(satirlar, DUZ), "120", "Yepyeni Ticaret A.Ş.") == ("120.01.004", False)


def test_bilinen_kodlar_sayilir_bosluk_yeniden_kullanilmaz():
    plan = Plan.satirlardan(_ara_gruplu(), DUZ)
    dolu = {"120.01.004": "BAŞKA BİR LTD", "120.01.009": "DOKUZUNCU A.Ş.", "120.02.050": "BAŞKA GRUP", "320.01.099": "SATICI"}
    assert plan_secici.yeni_cari_kodu(plan, "120", "Yepyeni Ticaret A.Ş.", dolu) == ("120.01.010", False), "en büyük bilinen numara + 1; 005–008 kullanılmaz"


def test_harf_grubunda_bilinen_kodlar(harfli: Plan):
    assert plan_secici.cari_sec(harfli, "320", "Ceylan Ambalaj A.Ş.").kod == "320.03.002"
    assert plan_secici.cari_sec(harfli, "320", "Cem Nakliyat Ltd.", {"320.03.002": "CEYLAN AMBALAJ A.Ş."}).kod == "320.03.003"
    ilk = plan_secici.cari_sec(harfli, "320", "Zeta Lojistik")
    assert (ilk.kod, ilk.grup_yeni) == ("320.31.001", True)
    ikinci = plan_secici.cari_sec(harfli, "320", "Zirve Hırdavat", {"320.31.001": "ZETA LOJİSTİK"})
    assert (ikinci.kod, ikinci.grup_yeni) == ("320.31.002", True), "aynı harfin ikinci yeni carisi önerilmiş yeni gruba girer"


def test_baska_harfin_onerilmis_grubu_dolu_sayilir():
    """A=01, C=03, D=04, G=07 planında Ç'ye 05 önerilmişse (bekleyen öneri), E için alfabe konumu da 05 çıkar: dolu, sıradaki 06."""
    satirlar = [_satir("120", "ALICILAR", None, False)]
    for no, ad in {"01": "A", "03": "C", "04": "D", "07": "G"}.items():
        satirlar += [_satir(f"120.{no}", ad, "120", False), _satir(f"120.{no}.001", f"{ad} CARİ", f"120.{no}", True)]
    plan = Plan.satirlardan(satirlar, {"cari_gruplama": {"120": {"gruplama": "harf"}}})
    assert plan_secici.yeni_cari_kodu(plan, "120", "Çelik A.Ş.") == ("120.05.001", True)
    assert plan_secici.yeni_cari_kodu(plan, "120", "Erdem Ltd", {"120.05.001": "ÇELİK A.Ş."}) == ("120.06.001", True)
    assert plan_secici.yeni_cari_kodu(plan, "120", "Çınar Ltd", {"120.05.001": "ÇELİK A.Ş."}) == ("120.05.002", True)


def test_iki_farkli_yeni_cari_ayni_kodu_almaz():
    plan = Plan.satirlardan(_ara_gruplu(), DUZ)
    x, y = {"kimlik": SATICI_VKN, "unvan": "Yepyeni Ticaret A.Ş."}, {"kimlik": BASKA_VKN, "unvan": "Bambaşka Gıda Sanayi Ltd. Şti."}
    ilk, neden, _ = cari_bulucu.bul(plan, "120", x, CariBilgisi())
    assert (ilk.kod, neden) == ("120.01.004", "cari_yeni")
    onayli = CariBilgisi(eslesmeler={(SATICI_VKN, "120"): (ilk.kod, ilk.ad)})  # müşavir birinciyi onayladı
    ikinci, neden2, _ = cari_bulucu.bul(plan, "120", y, onayli)
    assert (ikinci.kod, neden2) == ("120.01.005", "cari_yeni"), "onaylanmış yeni kod sayılır: ikinci firma aynı kodu almaz"
    assert cari_bulucu.bul(plan, "120", x, onayli)[0].kod == "120.01.004"


def test_bekleyen_oneride_ayni_karsi_taraf_ayni_kodu_alir():
    plan = Plan.satirlardan(_ara_gruplu(), DUZ)
    x, y = {"kimlik": SATICI_VKN, "unvan": "Yepyeni Ticaret A.Ş."}, {"kimlik": BASKA_VKN, "unvan": "Bambaşka Gıda Sanayi Ltd. Şti."}
    bekleyen = CariBilgisi(bekleyen={(SATICI_VKN, "120"): ("120.01.004", "YEPYENİ TİCARET A.Ş.")})  # aynı satıcının onay bekleyen ilk faturası
    ayni, neden, ayrinti = cari_bulucu.bul(plan, "120", x, bekleyen)
    assert (ayni.kod, ayni.yeni, neden, ayrinti["hesap"]) == ("120.01.004", True, "cari_yeni", "120.01.004"), "aynı firma ikinci belgede aynı kodu alır"
    assert cari_bulucu.bul(plan, "120", y, bekleyen)[0].kod == "120.01.005", "başka firma sıradaki kodu alır"


def test_bekleyen_kod_dolduysa_yeniden_kullanilmaz():
    """Öneri üretildikten sonra önerilen kod dolabilir: yeniden üretim dolu kodu yinelemez, sıradaki boş kodu verir. Kırılırsa
    "yeniden üret" hep aynı dolu kodu önerir ve kayıt programda başka bir carinin hesabına gider."""
    x = {"kimlik": SATICI_VKN, "unvan": "Yepyeni Ticaret A.Ş."}
    bekleyen = {(SATICI_VKN, "120"): ("120.01.004", "YEPYENİ TİCARET A.Ş.")}
    plan = Plan.satirlardan(_ara_gruplu(), DUZ)
    assert cari_bulucu.bul(plan, "120", x, CariBilgisi(bekleyen=bekleyen))[0].kod == "120.01.004", "kod hâlâ boş: korunur"
    yenilenen = Plan.satirlardan(_ara_gruplu(adet=4), DUZ)  # mizan yenilendi: 120.01.004 artık planda, başka bir hesabın
    assert cari_bulucu.bul(yenilenen, "120", x, CariBilgisi(bekleyen=bekleyen))[0].kod == "120.01.005"
    baskasina = CariBilgisi(eslesmeler={(BASKA_VKN, "120"): ("120.01.004", "BAMBAŞKA GIDA")}, bekleyen=bekleyen)  # kod başka firmaya onaylandı
    assert cari_bulucu.bul(plan, "120", x, baskasina)[0].kod == "120.01.005"
    gecmis = CariGecmisi([{"kok": "120", "hesap_kodu": "120.01.004", "hesap_adi": "ESKİ MÜŞTERİ", "metin": "ESKİ MÜŞTERİ TAHSİLAT", "son_tarih": date(2026, 9, 3)}])
    assert cari_bulucu.bul(plan, "120", x, CariBilgisi(gecmis=gecmis, bekleyen=bekleyen))[0].kod == "120.01.005", "kod sonradan yüklenen defterde görüldü"


def test_gecmis_defterdeki_kodlar_sayilir():
    plan = Plan.satirlardan(_ara_gruplu(), DUZ)
    gecmis = CariGecmisi([{"kok": "120", "hesap_kodu": "120.01.017", "hesap_adi": "ESKİ MÜŞTERİ", "metin": "ESKİ MÜŞTERİ TAHSİLAT", "son_tarih": date(2026, 9, 3)}])
    secim, neden, _ = cari_bulucu.bul(plan, "120", {"kimlik": SATICI_VKN, "unvan": "Yepyeni Ticaret A.Ş."}, CariBilgisi(gecmis=gecmis))
    assert (secim.kod, neden) == ("120.01.018", "cari_yeni"), "mizanda olmayan ama defterde geçen 017 doludur"


def test_yeni_cari_adi_turkce_buyuk_harfle():
    """Ad muhasebe programında açılacak hesabın adıdır: "Çimento" → "ÇİMENTO" (ASCII büyütme "ÇIMENTO" yazardı), ı → I."""
    plan = Plan.satirlardan(_ara_gruplu(kok="320"), DUZ)
    secim = plan_secici.cari_sec(plan, "320", "  Yıldız Çimento Sanayi ve Ticaret A.Ş. ")
    assert (secim.durum, secim.kod, secim.ad) == ("yeni", "320.01.004", "YILDIZ ÇİMENTO SANAYİ VE TİCARET A.Ş.")


def test_kod_belirsizligi_nedeni(harfli: Plan):
    f = fatura_oku(fatura_xml()).sozluk()  # satıcı planda yok: yeni cari

    def belirsiz(plan: Plan) -> dict[str, object] | None:
        o = oneri_uret(f, "gelen", plan, [], None, None, False, BUGUN)
        assert "cari_yeni" in [n.kod for n in o.nedenler]
        return next((n.ayrinti for n in o.nedenler if n.kod == "cari_kodu_belirsiz"), None)

    hesaplar = list(harfli.hesaplar.values())
    assert belirsiz(Plan(hesaplar, harfli.cozum, yuklendi=date(2026, 11, 10))) is None, "tam ve yeni mizan: uyarı yok"
    eksik = Plan(hesaplar, {**harfli.cozum, "toplamlar": {**harfli.cozum["toplamlar"], "yollar_tutarli": False}}, yuklendi=date(2026, 11, 10))  # type: ignore[dict-item]
    assert belirsiz(eksik) == {"neden": "mizan_eksik", "hesap": "320.30.001"}
    # T-24: yalnız bakiyeli mizan, toplam yolları tutsa da (yalnız alt hesaplar eksikse yollar tutar) eksik sayılır
    bakiyeli = Plan(hesaplar, {**harfli.cozum, "toplamlar": {**harfli.cozum["toplamlar"], "yalniz_bakiyeli": True}}, yuklendi=date(2026, 11, 10))  # type: ignore[dict-item]
    assert belirsiz(bakiyeli) == {"neden": "mizan_eksik", "hesap": "320.30.001"}
    eski = Plan(hesaplar, harfli.cozum, yuklendi=date(2026, 9, 30))
    assert belirsiz(eski) == {"neden": "mizan_eski", "hesap": "320.30.001", "gun": 50}
    assert belirsiz(Plan(hesaplar, harfli.cozum, yuklendi=date(2026, 10, 15))) is None, "35 gün sınırın içinde"
    onceki = oneri_uret(f, "gelen", eksik, [], None, None, False, BUGUN)
    bilinen = oneri_uret(f, "gelen", eksik, [], None, None, False, BUGUN, cari_eslesmeleri={(SATICI_VKN, "320"): ("320.01.001", "ARI YEM SANAYİ LTD")})
    assert "cari_kodu_belirsiz" not in [n.kod for n in bilinen.nedenler], "cari yeni değilse uyarı yok"
    assert ETKI["cari_kodu_belirsiz"] == Decimal("-0.05")
    assert onceki.guven == oneri_uret(f, "gelen", harfli, [], None, None, False, BUGUN).guven + ETKI["cari_kodu_belirsiz"], "belirsizlik güveni düşürür"
