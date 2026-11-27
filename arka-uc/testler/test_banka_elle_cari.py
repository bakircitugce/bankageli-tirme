"""
Elle cari bağlama ve öğrenme (T-9 c ikinci kısım; K-28 a, K-59; bayrak BANKA_ELLE_CARI, öğrenme BANKA_KARSI_HESAP): banka hareketi
listeden bilinen bir cariye ya da yeni bir cariye elle bağlanır; yeni carinin kodu bilinen bütün kodların (plan, onay bekleyen faturalar,
banka kararları …) üstünden önerilir; çakışan yeni kod ve listede olmayan cari bağlanmaz (fail-closed). Müşavirin kararları belleğe girer
(yalnız BANKA_KARSI_HESAP açıkken: bellek bütün hesapları taşımalı, T-9 c (2) ölçümü): temizlenmiş açıklaması geçmiştekine en az 0,80
benzeyen ve tek cari çıkan hareket o cariye orta güvenle önerilir; eşiğin altında ve eşitlikte öneri yok; addan bulunan cari, fatura ve
sınıf önce gelir. Fatura tarafı: banka kararındaki kod yeni fatura carisine verilmez; bankada açılan cari aynı adlı
firmanın faturasında yeniden kullanılır. Banka günü fişi elle bağlanan yeni cariyi yazar. Bayrak kapalıyken uçlar 404, "cari" elle bağlanmaz.
Kırılırsa: iki firma tek cariye yazılır, yanlış cari güvenle önerilir, müşavirin bir kez gösterdiği cari her ay yeniden sorulur ya da banka
hareketi kayda dönmez.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from ekstre_fikstur import ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.eslestirme.cari import Cari
from uygulama.eslestirme.motor import Belge, Hareket, eslestir
from uygulama.eslestirme.ogrenme import bellek_satiri, ogrenilen_hesap
from uygulama.kimlik import vkn_kontrol_hanesi
from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku as mizan_oku
from uygulama.mizan.hesap_plani import kur
from uygulama.oneri.cari_bulucu import CariBilgisi, bul
from uygulama.oneri.plan_secici import Plan
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"ekstre_okuma": True, "banka_eslestirme": True, "mizan_ice_aktarma": True, "banka_elle_cari": True, "banka_karsi_hesap": True}
DOGAN_VKN = "246813579" + vkn_kontrol_hanesi("246813579")
DENIZ_VKN = "135792468" + vkn_kontrol_hanesi("135792468")
GUN = date(2026, 10, 7)


def _bellek(*satirlar: tuple[str, str, str]):
    return [s for s in (bellek_satiri(*x) for x in satirlar) if s is not None]


def test_ogrenilen_cari_esik_esitlik_ve_temizleme():
    bellek = _bellek(("320.01.002", "ATLAS NAKLİYAT", "GIDEN EFT KARGO HIZMET BEDELI 0012345 REF 99"),
                     ("320.03.001", "CAN AMBALAJ", "GIDEN EFT AMBALAJ MALZEME BEDELI 77"))
    o = ogrenilen_hesap("GIDEN EFT KARGO HIZMET BEDELI 0067890 REF 12", bellek)
    assert o is not None and (o[0].kod, o[0].metin, o[1]) == ("320.01.002", "GIDEN KARGO HIZMET BEDELI", Decimal("1.00")), \
        "rakamlı parçalar ve işlem kelimeleri (EFT, REF) atılınca aynı kalıp"
    sinirda = ogrenilen_hesap("GIDEN KARGO HIZMET BEDELI EYLUL", bellek)
    assert sinirda is not None and sinirda[1] == Decimal("0.80"), "4 / 5 = 0,80: eşikte öneri var"
    assert ogrenilen_hesap("GIDEN KARGO HIZMET", bellek) is None, "3 / 4 = 0,75: eşiğin altında öneri yok"
    assert ogrenilen_hesap("GIDEN EFT KARGO HIZMET UCRETI", bellek) is None, "3 / 5 = 0,60"
    ikili = bellek + _bellek(("320.01.001", "ARI YEM SAN. LTD.", "GIDEN EFT KARGO HIZMET BEDELI 5"))
    assert ogrenilen_hesap("GIDEN EFT KARGO HIZMET BEDELI 6", ikili) is None, "en iyi puanı iki ayrı cari paylaşıyor: öneri yok"
    ayni = bellek + _bellek(("320.01.002", "ATLAS NAKLİYAT", "GIDEN EFT KARGO HIZMET BEDELI 7"))
    assert ogrenilen_hesap("GIDEN EFT KARGO HIZMET BEDELI 8", ayni) is not None, "aynı carinin iki satırı eşitlik sayılmaz"
    assert bellek_satiri("320.01.002", "ATLAS", "EFT 12345 REF 9") is None and ogrenilen_hesap("HAVALE 123", bellek) is None, \
        "açıklamada ad kalmazsa belleğe girmez, öneri aranmaz"


def test_motor_ogrenme_yolu_sirasi():
    bellek = _bellek(("320.03.001", "CAN AMBALAJ", "GIDEN EFT KARGO HIZMET BEDELI 1"), ("320.03.001", "CAN AMBALAJ", "GIDEN EFT ATLAS NAKLIYAT KARGO 9"))
    hareketler = [Hareket("1", GUN, Decimal("-100"), "GIDEN EFT KARGO HIZMET BEDELI 2"),
                  Hareket("2", GUN, Decimal("-100"), "GIDEN EFT", "ATLAS NAKLIYAT KARGO 3"),  # bellek de bir cari diyor ama adı geçen cari önce
                  Hareket("3", GUN, Decimal("-480"), "GIDEN EFT KARGO HIZMET BEDELI 4"),  # bu tutarda tek fatura: fatura önce
                  Hareket("4", GUN, Decimal("-50"), "EFT UCRETI KARGO HIZMET BEDELI")]  # sınıf önce
    fatura = Belge("b1", "CAN2026000000001", date(2026, 10, 5), "gelen", Decimal("480.00"), "CAN AMBALAJ", "")
    sonuc = {e.hareket_id: e for e in eslestir(hareketler, [fatura], [Cari("320.01.002", "ATLAS NAKLİYAT")], bellek=bellek)}
    e = sonuc["1"]
    assert (e.tur, e.cari_kodu, e.cari_adi, e.belge_ids, e.seviye, str(e.guven)) == ("cari", "320.03.001", "CAN AMBALAJ", [], "orta", "0.750")
    assert e.nedenler[0].kod == "cari_ogrenildi" and e.nedenler[0].ayrinti == {"hesap": "320.03.001", "ad": "CAN AMBALAJ",
                                                                               "metin": "GIDEN KARGO HIZMET BEDELI", "benzerlik": "1.00"}
    assert (sonuc["2"].tur, sonuc["2"].cari_kodu, sonuc["2"].nedenler[0].kod) == ("cari", "320.01.002", "cari_adi_gecer")
    assert (sonuc["3"].tur, sonuc["3"].belge_ids, sonuc["4"].tur) == ("fatura", ["b1"], "banka_gideri")
    assert eslestir(hareketler[:1], [], (), bellek=bellek)[0].cari_kodu == "320.03.001", "ad yolu kapalıyken de öğrenilen çalışır"
    assert [x.tur for x in eslestir(hareketler, [fatura], [Cari("320.01.002", "ATLAS NAKLİYAT")])] == ["yok", "cari", "fatura", "banka_gideri"], \
        "bellek verilmezse (bayrak kapalı) eskisi gibi"


def test_fatura_tarafinda_bankadaki_kodlar_dolu_ve_elle_acilan_yeniden_kullanilir():
    bilgi = CariBilgisi(banka={"320.05.001": ("DOĞAN KIRTASİYE", True), "120.03.001": ("EGE MARKET", False)})
    assert (bilgi.dolu("320"), bilgi.dolu("120")) == ({"320.05.001": "DOĞAN KIRTASİYE"}, {"120.03.001": "EGE MARKET"})
    belge = mizan_oku(mizan_calisma_kitabi())
    hp = kur(belge)
    plan = Plan.satirlardan([{"kod": h.kod, "ad": h.ad, "ust": h.ust, "yaprak": h.yaprak, "borc": h.borc, "alacak": h.alacak}
                             for h in hp.hesaplar.values()], cozumle(belge))
    taraf = {"kimlik": DOGAN_VKN, "unvan": "Doğan Kırtasiye Ltd. Şti."}
    secim, neden, ayrinti = bul(plan, "320", taraf, bilgi)
    assert (secim.kod, secim.yeni, neden, ayrinti["benzerlik"]) == ("320.05.001", True, "cari_bankada", "1.00")
    programa_gitmis = CariBilgisi(banka={"320.05.001": ("DOĞAN KIRTASİYE", False)})  # elle değil: onaylı banka fişinden
    secim, neden, _ = bul(plan, "320", taraf, programa_gitmis)
    assert (secim.kod, neden) == ("320.05.002", "cari_yeni"), "yalnız bankada elle açılan cari adla yeniden kullanılır; öteki yalnız dolu"
    assert bul(plan, "320", {"kimlik": DOGAN_VKN, "unvan": "Dicle Matbaa"}, bilgi)[0].kod == "320.05.002", "benzemeyen ad: sıradaki boş kod"


def _kur(istemci, hareketler: list[tuple[str, str, str, str, str]], mizan: bool = True) -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    if mizan:
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    yuklenen = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(devir="20.000,00", hareketler=hareketler),
                            headers={**HAM, "X-Dosya-Adi": "ekim.xlsx"}).json()
    assert yuklenen["hareket_eklenen"] == len(hareketler), yuklenen
    return m


def _eslesmeler(istemci, m: str) -> dict[str, dict]:
    return {e["aciklama"]: e for e in istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"]}


def _bagla(istemci, m: str, e: dict, **govde: object):
    return istemci.post(f"/api/mukellefler/{m}/hareketler/{e['hareket_id']}/esle", json={"tur": "cari", "belge_ids": [], **govde}, headers=BASLIK)


def test_bayrak_kapaliyken_uc_ve_tur_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **{**BAYRAKLAR, "banka_elle_cari": False, "banka_karsi_hesap": False}) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["banka_elle_cari"] is False
        m = _kur(istemci, [("07.10.2026", "F1", "-1.500,00", "18.500,00", "GIDEN EFT KARGO HIZMET BEDELI 1")])
        assert istemci.get(f"/api/mukellefler/{m}/banka-carileri").status_code == 404
        assert istemci.post(f"/api/mukellefler/{m}/banka-carileri/yeni-kod", json={"ad": "Doğan", "kok": "320"}, headers=BASLIK).status_code == 404
        istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
        [e] = _eslesmeler(istemci, m).values()
        cevap = _bagla(istemci, m, e, cari_kodu="320.01.002")
        assert (cevap.status_code, cevap.json()["alan"]) == (400, "tur")
        assert "ogrenilen" not in istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()


@pytest.mark.parametrize(("acik", "karar", "mizan", "beklenen"), [
    (True, "onayla", True, "320.30.001"),  # onaylanan faturanın carisi (faturanın önerisinden) öğrenilir
    (True, "reddet", True, None),  # reddedilen öneri bellek değildir
    (True, "onayla", False, "320.01.001"),  # T-45: mizan yokken de faturanın carisi kendi sıralı kodu (eskiden üst hesap 320): öğrenilir
    (False, "onayla", True, None),  # öğrenme bayrağı (BANKA_KARSI_HESAP) kapalıyken motor öğrenilene bakmaz
])
def test_faturali_karardan_ogrenir(bos_veritabani: str, acik: bool, karar: str, mizan: bool, beklenen: str | None):
    """Bellek yalnız müşavirin karar verdiği (onaylanan, elle bağlanan) hareketlerden."""
    hareketler = [("07.10.2026", "F1", "-15.432,00", "4.568,00", "GIDEN EFT YEM ALIMI 0001"),
                  ("21.10.2026", "F2", "-777,00", "3.791,00", "GIDEN EFT YEM ALIMI 0002")]
    with calisan_uygulama(bos_veritabani, **{**BAYRAKLAR, "banka_karsi_hesap": acik, "efatura_okuma": True, "kayit_onerisi": True}) as istemci:
        m = _kur(istemci, hareketler, mizan=mizan)
        assert istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(tarih="2026-10-01"), headers={**HAM, "X-Dosya-Adi": "f.xml"}).json()["oneri"] == 1
        istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
        e = _eslesmeler(istemci, m)
        f1, f2 = e["GIDEN EFT YEM ALIMI 0001"], e["GIDEN EFT YEM ALIMI 0002"]
        assert (f1["tur"], f2["tur"]) == ("fatura", "yok"), "F1 henüz onaylanmadı: öneri belleğe girmez"
        assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{f1['id']}/{karar}", headers=BASLIK).status_code == 200
        istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
        f2 = _eslesmeler(istemci, m)["GIDEN EFT YEM ALIMI 0002"]
        if beklenen is None:
            assert (f2["tur"], f2["cari_kodu"]) == ("yok", "")
            return
        assert (f2["tur"], f2["cari_kodu"], f2["cari_adi"], f2["nedenler"][0]["kod"]) == ("cari", beklenen, "YILDIZ YEM SAN. A.Ş.", "cari_ogrenildi")


def test_listeden_baglama_ogrenme_ve_kalibrasyon(bos_veritabani: str):
    hareketler = [("07.10.2026", "F1", "-1.500,00", "18.500,00", "GIDEN EFT KARGO HIZMET BEDELI 0012345"),
                  ("21.10.2026", "F2", "-1.750,00", "16.750,00", "GIDEN EFT KARGO HIZMET BEDELI 0067890"),
                  ("22.10.2026", "F3", "-90,00", "16.660,00", "GIDEN EFT KIRTASIYE 55")]
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["banka_elle_cari"] is True
        m = _kur(istemci, hareketler)
        liste = istemci.get(f"/api/mukellefler/{m}/banka-carileri").json()
        assert liste["plan_var"] is True and {"kod": "320.01.002", "ad": "ATLAS NAKLİYAT", "kaynak": "plan"} in liste["cariler"]
        assert {c["kaynak"] for c in liste["cariler"]} == {"plan"} and all(c["kod"][:4] in ("120.", "320.") for c in liste["cariler"])
        ilk = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert (ilk["yok"], ilk["ogrenilen"]) == (3, 0)
        e = _eslesmeler(istemci, m)
        f1 = e["GIDEN EFT KARGO HIZMET BEDELI 0012345"]
        for govde, alan in (({"cari_kodu": "320.01.999"}, "cari_kodu"), ({"cari_kodu": "153.01.001"}, "cari_kodu"), ({"cari_kodu": "320.01.002", "yeni": False, "tur": "pos"}, "cari_kodu")):
            cevap = _bagla(istemci, m, f1, **govde)
            assert (cevap.status_code, cevap.json()["alan"]) == (400, alan), (govde, cevap.text)
        cevap = _bagla(istemci, m, f1, cari_kodu="320.01.002", cari_adi="UYDURMA AD")
        assert cevap.status_code == 200, cevap.text
        b = cevap.json()
        assert (b["tur"], b["cari_kodu"], b["cari_adi"], b["durum"], b["belge_ids"]) == ("cari", "320.01.002", "ATLAS NAKLİYAT", "elle", []), \
            "listeden seçilen carinin adı sunucudan"
        assert b["nedenler"] == [{"kod": "elle", "ayrinti": {"hesap": "320.01.002", "ad": "ATLAS NAKLİYAT", "yeni": False}}]
        ikinci = istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).json()
        assert (ikinci["ogrenilen"], ikinci["cari"], ikinci["yok"]) == (1, 1, 1)
        e = _eslesmeler(istemci, m)
        f2 = e["GIDEN EFT KARGO HIZMET BEDELI 0067890"]
        assert (f2["tur"], f2["cari_kodu"], f2["seviye"], f2["nedenler"][0]["kod"], f2["nedenler"][0]["ayrinti"]["benzerlik"]) == (
            "cari", "320.01.002", "orta", "cari_ogrenildi", "1.00")
        assert e["GIDEN EFT KIRTASIYE 55"]["tur"] == "yok", "benzemeyen açıklamaya öneri yok"
        assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{f2['id']}/onayla", headers=BASLIK).status_code == 200
        sayilar = istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["sayilar"]
        assert sayilar["kalibrasyon"]["orta"] == {"karar": 1, "onay": 1}
        # Öğrenilen öneriyi elle başka cariye çevirmek önerinin hükmünü "red" yazar (kalibrasyon, K-8)
        f2_tekrar = _bagla(istemci, m, f2, cari_kodu="320.03.001")
        assert f2_tekrar.status_code == 200 and istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["sayilar"]["kalibrasyon"]["orta"] == {"karar": 1, "onay": 0}
        with psycopg.connect(bos_veritabani) as bag:
            elle = bag.execute("SELECT ayrinti->>'cari_kodu', ayrinti->>'yeni_cari' FROM denetim_kaydi WHERE islem = 'eslesme_elle' ORDER BY zaman").fetchall()
            ogrenilen = [r[0] for r in bag.execute("SELECT ayrinti->>'ogrenilen' FROM denetim_kaydi WHERE islem = 'eslestir' ORDER BY zaman").fetchall()]
        assert (elle, ogrenilen) == ([("320.01.002", "false"), ("320.03.001", "false")], ["0", "1"])


def test_yeni_cari_kodu_bilinenlerin_ustunden_fatura_tarafi_ve_banka_fisi(bos_veritabani: str):
    hareketler = [("07.10.2026", "F1", "-2.000,00", "18.000,00", "GIDEN EFT DOGAN KIRT 1"),
                  ("08.10.2026", "F2", "-300,00", "17.700,00", "GIDEN EFT DILEK MATBAA 2"),
                  ("09.10.2026", "F3", "-120,00", "17.580,00", "HAVALE DOGAN KIRTASIYE ODEME")]
    bayraklar = {**BAYRAKLAR, "efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True, "banka_fisi": True, "banka_cari_eslestirme": True}
    with calisan_uygulama(bos_veritabani, **bayraklar) as istemci:
        m = _kur(istemci, hareketler)
        yukle = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara="ABC2026000000001", tarih="2026-10-01"),
                             headers={**HAM, "X-Dosya-Adi": "f.xml"}).json()  # Yıldız Yem: planda yok, onay bekleyen yeni cari
        assert yukle["oneri"] == 1
        liste = {c["kod"]: c for c in istemci.get(f"/api/mukellefler/{m}/banka-carileri").json()["cariler"]}
        assert liste["320.30.001"]["kaynak"] == "bekleyen", "onay bekleyen faturadaki yeni cari listede ve dolu"
        for govde, alan in (({"ad": "Doğan", "kok": "220"}, "kok"), ({"ad": "   ", "kok": "320"}, "ad")):
            cevap = istemci.post(f"/api/mukellefler/{m}/banka-carileri/yeni-kod", json=govde, headers=BASLIK)
            assert (cevap.status_code, cevap.json()["alan"]) == (400, alan), cevap.text
        oneri = istemci.post(f"/api/mukellefler/{m}/banka-carileri/yeni-kod", json={"ad": " doğan   kırtasiye ", "kok": "320"}, headers=BASLIK).json()
        assert (oneri["kod"], oneri["ad"], oneri["grup_yeni"], oneri["benzerler"]) == ("320.05.001", "DOĞAN KIRTASİYE", True, []), oneri
        istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
        e = _eslesmeler(istemci, m)
        assert e["HAVALE DOGAN KIRTASIYE ODEME"]["tur"] == "yok", "cari henüz yok"
        b1 = _bagla(istemci, m, e["GIDEN EFT DOGAN KIRT 1"], cari_kodu="320.05.001", cari_adi="doğan  kırtasiye", yeni=True)
        assert b1.status_code == 200, b1.text
        assert (b1.json()["cari_adi"], b1.json()["nedenler"][0]["ayrinti"]["yeni"]) == ("DOĞAN KIRTASİYE", True)
        ikinci = istemci.post(f"/api/mukellefler/{m}/banka-carileri/yeni-kod", json={"ad": "Dilek Matbaa", "kok": "320"}, headers=BASLIK).json()
        assert ikinci["kod"] == "320.05.002", "bankada açılan kod dolu: sıradaki verilir"
        f2 = e["GIDEN EFT DILEK MATBAA 2"]
        for kod, sahibi in (("320.05.001", "DOĞAN KIRTASİYE"), ("320.01.001", "ARI YEM SAN. LTD."), ("320.30.001", "YILDIZ YEM SAN. A.Ş."), ("320.03", "C")):
            cevap = _bagla(istemci, m, f2, cari_kodu=kod, cari_adi="Dilek Matbaa", yeni=True)
            assert (cevap.status_code, cevap.json()["kod"], cevap.json()["hesap_kodu"], cevap.json()["hesap_adi"]) == (409, "cari_kodu_baskasinda", kod, sahibi), cevap.text
        cevap = _bagla(istemci, m, f2, cari_kodu="153.99.001", cari_adi="Dilek Matbaa", yeni=True)
        assert (cevap.status_code, cevap.json()["alan"]) == (400, "cari_kodu"), "yeni cari yalnız 120 / 320 altında"
        assert _bagla(istemci, m, f2, cari_kodu="320.05.002", cari_adi="Dilek Matbaa", yeni=True).status_code == 200
        liste = {c["kod"]: c for c in istemci.get(f"/api/mukellefler/{m}/banka-carileri").json()["cariler"]}
        assert (liste["320.05.001"]["kaynak"], liste["320.05.002"]["ad"]) == ("banka", "DİLEK MATBAA")
        benzer = istemci.post(f"/api/mukellefler/{m}/banka-carileri/yeni-kod", json={"ad": "Doğan Kırtasiye Ltd.", "kok": "320"}, headers=BASLIK).json()
        assert benzer["benzerler"][0]["kod"] == "320.05.001" and benzer["kod"] == "320.05.003", "benzer adlı bilinen cari gösterilir"
        # Adı açıklamada geçen hareket artık bankada açılan cariye önerilir (ad yolu bilinen carileri de tanır)
        istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
        f3 = _eslesmeler(istemci, m)["HAVALE DOGAN KIRTASIYE ODEME"]
        assert (f3["tur"], f3["cari_kodu"], f3["nedenler"][0]["kod"]) == ("cari", "320.05.001", "cari_adi_gecer")
        # Fatura tarafı: aynı firmanın faturası bankada açılan cariyi kullanır; başka firmanın yeni kodu çakışmaz
        for numara, satici in (("DGN2026000000001", (DOGAN_VKN, "Doğan Kırtasiye")), ("DNZ2026000000001", (DENIZ_VKN, "Deniz Boya A.Ş."))):
            sonuc = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih="2026-10-02", satici=satici),
                                 headers={**HAM, "X-Dosya-Adi": "f.xml"}).json()
            assert sonuc["oneri"] == 1, sonuc
        oneriler = {o["karsi_taraf_unvan"]: o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["tur"] != "banka"}
        dogan, deniz = oneriler["Doğan Kırtasiye"], oneriler["Deniz Boya A.Ş."]
        assert next(s["hesap_kodu"] for s in dogan["satirlar"] if s["hesap_kodu"].startswith("320")) == "320.05.001"
        assert "cari_bankada" in {n["kod"] for n in dogan["nedenler"]}
        assert next(s["hesap_kodu"] for s in deniz["satirlar"] if s["hesap_kodu"].startswith("320")) == "320.05.003", "dolu kodların üstünden"
        # Banka günü fişi elle bağlanan yeni cariyi yazar
        assert istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).json()["oneri"] >= 1
        fisler = [o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["tur"] == "banka"]
        kodlar = {s["hesap_kodu"] for o in fisler for s in o["satirlar"]}
        assert {"320.05.001", "320.05.002"} <= kodlar


def test_programa_gitmis_yeni_kod_eslesme_degisse_de_dolu(bos_veritabani: str):
    """Onaylanan banka fişindeki yeni cari kodu, hareketin bağı sonradan değişse de bilinen kalır (programda o kod açılmış olabilir)."""
    bayraklar = {**BAYRAKLAR, "kayit_onerisi": True, "onay_kuyrugu": True, "banka_fisi": True}
    with calisan_uygulama(bos_veritabani, **bayraklar) as istemci:
        m = _kur(istemci, [("07.10.2026", "F1", "-2.000,00", "18.000,00", "GIDEN EFT DOGAN KIRT 1")])
        istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK)
        [f1] = _eslesmeler(istemci, m).values()
        assert _bagla(istemci, m, f1, cari_kodu="320.05.001", cari_adi="Doğan Kırtasiye", yeni=True).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).json()["oneri"] == 1
        [fis] = [o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["tur"] == "banka"]
        assert "320.05.001" in {s["hesap_kodu"] for s in fis["satirlar"]}
        assert istemci.post(f"/api/onay/{fis['id']}/onayla", headers=BASLIK).status_code == 200
        assert _bagla(istemci, m, f1, cari_kodu="320.01.002").status_code == 200  # müşavir bağı değiştirdi
        liste = {c["kod"]: c for c in istemci.get(f"/api/mukellefler/{m}/banka-carileri").json()["cariler"]}
        assert (liste["320.05.001"]["kaynak"], liste["320.05.001"]["ad"]) == ("banka", "DOĞAN KIRTASİYE")
        oneri = istemci.post(f"/api/mukellefler/{m}/banka-carileri/yeni-kod", json={"ad": "Dilek Matbaa", "kok": "320"}, headers=BASLIK).json()
        assert oneri["kod"] == "320.05.002"
