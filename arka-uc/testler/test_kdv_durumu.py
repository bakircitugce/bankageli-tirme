"""
Ay sonu KDV durumu (T-30 ilk kısım; K-50): hesaplanan (391), indirilecek (191, sorumlu sıfatıyla olanlar hariç), sorumlu sıfatıyla
indirilecek (191 sorumlu, farka girmez) ve ödenecek (360 KDV tevkifatı) yalnız onaylanan kayıtlardan, KDV dönemine göre; fark =
hesaplanan − indirilecek − önceki aydan devreden; devreden zincirle: ilk ayda mizandaki 190, yalnız mizan o ayın hemen öncesinde bitiyorsa
(yoksa bilinmiyor, kesin değil), sonraki aylarda bir öncekinin sonucu; ters kayıt kendi KDV döneminde sıfırlar; onay bekleyen belge
"rakam eksik" için sayılır; ay kapalı mı; toplamlar iki yoldan tutmazsa 500; büro ve mükellef görünümü; bayrak kapalıyken 404.
T-38: oturumda `kdv_durumu` yalnız uç gerçekten açıkken (üç bayrak) — ekranın menü düğmesi buna bakar.
Kırılırsa: müşavir ay sonunda ödenecek ya da devreden KDV'yi yanlış görür (eksik rakamı tam sanar, devredeni uydurulmuş sanar).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal as D

import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi, varsayilan_yapraklar
from uygulama.kdv import depo as kdv_depo
from uygulama.kdv import hesap
from uygulama.kdv.api import _siniflar
from uygulama.oneri.plan_secici import Plan
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True}


def _s(kod: str, borc: str = "0.00", alacak: str = "0.00") -> dict[str, object]:
    return {"hesap_kodu": kod, "borc": borc, "alacak": alacak}


def test_topla_ve_zincir():
    sorumlu, kesinti = frozenset({"191.09.020"}), frozenset({"360.02.005"})
    satis = [_s("120.01.001", "12000.00"), _s("600.01.001", alacak="10000.00"), _s("391.01.020", alacak="2000.00")]
    alis = [_s("153.01.001", "5000.00"), _s("191.01.020", "1000.00"), _s("191.09.020", "500.00"), _s("360.02.005", alacak="500.00"),
            _s("320.01.001", alacak="6000.00")]
    ters = [_s("120.01.001", alacak="12000.00"), _s("600.01.001", "10000.00"), _s("391.01.020", "2000.00")]
    t = hesap.topla([satis, alis], sorumlu, kesinti)
    assert t == hesap.AyToplami(D("2000.00"), D("1000.00"), D("500.00"), D("500.00"), 2), "sorumlu sıfatıyla olan indirilecekle toplanmaz"
    assert hesap.topla([satis, ters], sorumlu, kesinti).hesaplanan == D("0.00"), "ters kayıt sıfırlar"
    ekim, kasim, aralik = date(2026, 10, 1), date(2026, 11, 1), date(2026, 12, 1)
    z = hesap.zincir(hesap.aylar(ekim, aralik), {ekim: hesap.AyToplami(D("2000"), D("2600")), aralik: hesap.AyToplami(D("1000"), D("100"))}, D("300.00"))
    assert [(x.devreden_onceki, x.devreden_kaynagi, x.fark, x.odenecek, x.sonraki_devreden) for x in z] == [
        (D("300.00"), "mizan", D("-900.00"), D("0.00"), D("900.00")), (D("900.00"), "onceki_ay", D("-900.00"), D("0.00"), D("900.00")),
        (D("900.00"), "onceki_ay", D("0.00"), D("0.00"), D("0.00"))]
    bilinmeyen = hesap.zincir([ekim], {ekim: hesap.AyToplami(D("2000"), D("600"))}, None)[0]
    assert (bilinmeyen.devreden_onceki, bilinmeyen.devreden_kesin, bilinmeyen.fark, bilinmeyen.odenecek) == (None, False, D("1400"), D("1400"))
    assert hesap.aylar(date(2026, 11, 1), date(2027, 2, 1)) == [date(2026, 11, 1), date(2026, 12, 1), date(2027, 1, 1), date(2027, 2, 1)]


def test_siniflar_planin_adlarindan():
    satirlar = [("191", "İNDİRİLECEK KDV", None, False), ("191.01.020", "%20 İNDİRİLECEK KDV", "191", True),
                ("191.09", "SORUMLU SIFATIYLA ÖDENEN KDV", "191", False), ("191.09.020", "%20", "191.09", True),
                ("360", "ÖDENECEK VERGİ VE FONLAR", None, False), ("360.02.005", "KDV TEVKİFATI 5/10", "360", True),
                ("360.04.001", "MUHTASAR TEVKİFAT", "360", True), ("360.01.001", "GELİR VERGİSİ STOPAJI", "360", True)]
    plan = Plan.satirlardan([{"kod": k, "ad": a, "ust": u, "yaprak": y} for k, a, u, y in satirlar], None)
    assert _siniflar(plan) == (frozenset({"191.09.020"}), frozenset({"360.02.005"})), "sorumlu üst hesabın adından; KDV tevkifatı N/10'lu ad"
    assert _siniflar(None) == (frozenset(), frozenset())


def _yukle(istemci, m: str, xml: bytes) -> str:  # type: ignore[no-untyped-def]
    belge = istemci.post(f"/api/mukellefler/{m}/belgeler", content=xml, headers=HAM).json()["belgeler"][0]
    return next(o["id"] for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == belge["id"])


def _onayla(istemci, oneri_id: str, fis: str, kdv: str) -> None:  # type: ignore[no-untyped-def]
    cevap = istemci.post(f"/api/onay/{oneri_id}/onayla", json={"fis_tarihi": fis, "kdv_donemi": kdv}, headers=BASLIK)
    assert cevap.status_code == 200, cevap.text


def _durum(istemci, **sorgu: str) -> dict:  # type: ignore[no-untyped-def]
    cevap = istemci.get("/api/kdv-durumu", params=sorgu)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, kdv_durumu=True, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        kitap = mizan_calisma_kitabi([*varsayilan_yapraklar(), ("190.01.001", "DEVREDEN KDV", "1.000,00", "0,00")], donem="01/01/2026 - 30/09/2026")
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=kitap, headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        _onayla(istemci, _yukle(istemci, m, fatura_xml(numara="ABC2026000000301", tarih="2026-10-05")), "2026-10-05", "2026-10")  # KDV 2572,00
        satis = fatura_xml(numara="SAT2026000000302", tarih="2026-10-10", satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(BASKA_VKN, "Başka Ltd."),
                           kalemler=[{"ad": "Piliç", "miktar": "1", "birim": "C62", "fiyat": "10000.00", "kdv": "20"}])
        _onayla(istemci, _yukle(istemci, m, satis), "2026-10-10", "2026-10")  # hesaplanan 2000,00
        _yukle(istemci, m, fatura_xml(numara="ABC2026000000303", tarih="2026-10-20"))  # onay bekliyor
        yield istemci, m


def test_ay_sonu_kdv_durumu(ortam):
    istemci, m = ortam
    assert istemci.get("/api/oturum").json()["ozellikler"]["kdv_durumu"] is True, "uç açık: ekran menüsünde düğme"
    ekim = _durum(istemci, ay="2026-10", mukellef_id=m)
    assert (ekim["ay"], ekim["kapsam"], len(ekim["satirlar"])) == ("2026-10", "yalniz_constat", 1)
    s = ekim["satirlar"][0]
    assert (s["hesaplanan"], s["indirilecek"], s["sorumlu_indirilecek"], s["sorumlu_odenecek"]) == ("2000.00", "2572.00", "0.00", "0.00")
    assert (s["devreden_onceki"], s["devreden_kaynagi"], s["devreden_kesin"]) == ("1000.00", "mizan", True), "mizan 30.09'da bitiyor: 190 bakiyesi"
    assert (s["fark"], s["odenecek"], s["sonraki_devreden"], s["kayit"], s["bekleyen"], s["kapali"]) == ("-1572.00", "0.00", "1572.00", 2, 1, False)
    kasim = _durum(istemci, ay="2026-11", mukellef_id=m)["satirlar"][0]
    assert (kasim["devreden_onceki"], kasim["devreden_kaynagi"], kasim["fark"], kasim["sonraki_devreden"], kasim["kayit"]) == (
        "1572.00", "onceki_ay", "-1572.00", "1572.00", 0), "kaydı olmayan ay önceki ayın devredeniyle"
    eylul = _durum(istemci, ay="2026-09", mukellef_id=m)["satirlar"][0]
    assert (eylul["devreden_onceki"], eylul["devreden_kesin"], eylul["bekleyen"]) == (None, False, 0), "mizan bu ayın öncesinde bitmiyor: devreden bilinmez"
    satis = next(k for k in istemci.get("/api/onay/kayitlar").json()["kayitlar"] if k["numara"] == "SAT2026000000302")
    assert istemci.post(f"/api/onay/kayitlar/{satis['id']}/ters", json={"fis_tarihi": "2026-10-25", "gerekce": "yanlış fatura"}, headers=BASLIK).status_code == 200
    ters = _durum(istemci, ay="2026-10", mukellef_id=m)["satirlar"][0]
    assert (ters["hesaplanan"], ters["fark"], ters["kayit"]) == ("0.00", "-3572.00", 3), "ters kayıt kendi KDV döneminde sıfırlar"
    assert istemci.post(f"/api/mukellefler/{m}/donem/kapat", json={"ay": "2026-10", "bekleyenle": True}, headers=BASLIK).status_code == 200
    assert _durum(istemci, ay="2026-10", mukellef_id=m)["satirlar"][0]["kapali"] is True


def test_buro_gorunumu_dogrulama_ve_hatalar(ortam, monkeypatch: pytest.MonkeyPatch):
    istemci, m = ortam
    baska = istemci.post("/api/mukellefler", json={"unvan": "Başka Ltd.", "vkn": BASKA_VKN}, headers=BASLIK).json()["id"]
    buro = _durum(istemci, ay="2026-10")["satirlar"]
    assert [(x["unvan"], x["kayit"]) for x in buro] == [("Başka Ltd.", 0), ("Örnek Gıda Ltd.", 2)], "her mükellef bir satır"
    assert (buro[0]["devreden_onceki"], buro[0]["devreden_kaynagi"], buro[0]["fark"]) == (None, None, "0.00"), "mizanı yok: devreden bilinmez"
    assert _durum(istemci, ay="2026-10", mukellef_id=baska)["satirlar"][0]["hesaplanan"] == "0.00"
    assert istemci.get("/api/kdv-durumu", params={"ay": "2026-13"}).json()["alan"] == "ay"
    assert istemci.get("/api/kdv-durumu", params={"ay": "2026-10", "mukellef_id": "00000000-0000-0000-0000-000000000000"}).status_code == 404
    gercek = kdv_depo.sql_toplamlari
    monkeypatch.setattr(kdv_depo, "sql_toplamlari", lambda *a: (lambda h, i, s: (h + D("0.01"), i, s))(*gercek(*a)))
    bozuk = istemci.get("/api/kdv-durumu", params={"ay": "2026-10", "mukellef_id": m})
    assert (bozuk.status_code, bozuk.json()["kod"]) == (500, "rapor_dogrulanamadi"), "iki yol tutmazsa rakam dönmez"


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/kdv-durumu", params={"ay": "2026-10"}).status_code == 404
        assert istemci.get("/api/oturum").json()["ozellikler"]["kdv_durumu"] is False
    # T-38: KDV_DURUMU açık ama dönem kapalı → uç 404; menü de düğme göstermemeli (yoksa 404 veren sayfa)
    with calisan_uygulama(bos_veritabani, kdv_durumu=True, **{**BAYRAKLAR, "kayit_donemi": False}) as istemci:
        assert istemci.get("/api/kdv-durumu", params={"ay": "2026-10"}).status_code == 404
        assert istemci.get("/api/oturum").json()["ozellikler"]["kdv_durumu"] is False
