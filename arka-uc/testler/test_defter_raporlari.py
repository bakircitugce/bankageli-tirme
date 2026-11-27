"""
Defter görünümleri (T-19) — onaylanan kayıtlardan yevmiye, mizan, muavin: bayrak kapalıyken 404; yevmiye madde numaraları fiş tarihi
sırasıyla, dönem süzgeci, genel toplam dengede; ters kayıt deftere girer (asıl silinmez) ve mizanda hesabı sıfırlar; mizanda üst hesap
altlarının toplamı, kökler genel toplam, adlar hesap planından; muavinde devir, yürüyen bakiye, madde numarası yevmiyeyle aynı; fiş tarihi
olmayan kayıt girmez, sayılır; toplamlar iki yoldan tutmazsa rapor verilmez (500); geçersiz dönem ve hesap 400.

Kırılırsa: müşavir yanlış ya da eksik defteri doğru sanır (mizan tutmayan rakam gösterir, ters kayıt kaybolur, muavin bakiyesi kayar).
"""

from __future__ import annotations

from decimal import Decimal

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.rapor import kaynak
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True}


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, defter_raporlari=True, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        for numara, tarih in (("ABC2026000000002", "2026-08-12"), ("ABC2026000000001", "2026-08-10")):  # yükleme sırası tarih sırasının tersi
            sonuc = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih=tarih), headers=HAM).json()
            oneri = next(o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == sonuc["belgeler"][0]["id"])
            assert istemci.post(f"/api/onay/{oneri['id']}/onayla", headers=BASLIK).status_code == 200
        yield istemci, m


def _rapor(istemci, m: str, ad: str, **sorgu: str) -> dict:  # type: ignore[no-untyped-def]
    cevap = istemci.get(f"/api/mukellefler/{m}/raporlar/{ad}", params=sorgu)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["defter_raporlari"] is False
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.get(f"/api/mukellefler/{m}/raporlar/yevmiye").status_code == 404


def test_yevmiye_madde_sirasi_donem_ve_ters_kayit(ortam):
    istemci, m = ortam
    y = _rapor(istemci, m, "yevmiye")
    assert [(d["madde"], d["numara"], d["fis_tarihi"]) for d in y["maddeler"]] == [(1, "ABC2026000000001", "2026-08-10"), (2, "ABC2026000000002", "2026-08-12")]
    assert y["dengeli"] and y["toplam_borc"] == y["toplam_alacak"] == str(sum(Decimal(d["borc"]) for d in y["maddeler"]))
    assert all(Decimal(d["borc"]) == sum(Decimal(s["borc"]) for s in d["satirlar"]) for d in y["maddeler"])
    tek = _rapor(istemci, m, "yevmiye", bas="2026-08-11", bit="2026-08-31")
    assert [(d["madde"], d["numara"]) for d in tek["maddeler"]] == [(1, "ABC2026000000002")], "dönemin içinde 1'den"
    kayit = next(k for k in istemci.get("/api/onay/kayitlar").json()["kayitlar"] if k["numara"] == "ABC2026000000001")
    assert istemci.post(f"/api/onay/kayitlar/{kayit['id']}/ters", json={"gerekce": "yanlış hesap"}, headers=BASLIK).status_code == 200
    sonra = _rapor(istemci, m, "yevmiye")
    assert [(d["tur"], d["numara"]) for d in sonra["maddeler"]][-1] == ("ters", "ABC2026000000001") and len(sonra["maddeler"]) == 3
    assert next(d for d in sonra["maddeler"] if d["madde"] == 1)["durum"] == "ters_cevrildi", "asıl kayıt defterde kalır"
    ilk_tutar = Decimal(y["maddeler"][0]["borc"])
    assert sonra["dengeli"] and Decimal(sonra["toplam_borc"]) == Decimal(y["toplam_borc"]) + ilk_tutar, "ters kayıt da yevmiyede bir madde"


def test_mizan_ust_hesap_toplami_kokler_genel_toplam_adlar_plandan(ortam):
    istemci, m = ortam
    mizan = _rapor(istemci, m, "mizan")
    yevmiye_satirlari = [s for d in _rapor(istemci, m, "yevmiye")["maddeler"] for s in d["satirlar"]]
    for s in mizan["satirlar"]:  # ikinci yol: her mizan satırı, yevmiyede kendisine ve altlarına yazılan satırlardan yeniden toplanır
        ait = [y for y in yevmiye_satirlari if y["hesap_kodu"] == s["kod"] or y["hesap_kodu"].startswith(s["kod"] + ".")]
        assert (Decimal(s["borc"]), Decimal(s["alacak"])) == (sum(Decimal(y["borc"]) for y in ait), sum(Decimal(y["alacak"]) for y in ait)), s["kod"]
    assert {s["kod"].split(".")[0] for s in mizan["satirlar"]} == {s["kod"] for s in mizan["satirlar"] if s["kademe"] == 0}, "her hesabın kökü var"
    kokler = [s for s in mizan["satirlar"] if s["kademe"] == 0]
    assert mizan["dengeli"] and str(sum(Decimal(s["borc"]) for s in kokler)) == mizan["toplam_borc"] == _rapor(istemci, m, "yevmiye")["toplam_borc"]
    assert all(s["ad"] for s in kokler), "üst hesap adları planda ya da standartta"
    for s in mizan["satirlar"]:
        fark = Decimal(s["borc"]) - Decimal(s["alacak"])
        assert (Decimal(s["borc_bakiye"]), Decimal(s["alacak_bakiye"])) == (max(fark, Decimal("0")), max(-fark, Decimal("0")))


def test_muavin_devir_yuruyen_bakiye_ve_ters_kayit(ortam):
    istemci, m = ortam
    kayitlar = istemci.get("/api/onay/kayitlar").json()["kayitlar"]
    cari = next(s["hesap_kodu"] for s in kayitlar[0]["satirlar"] if Decimal(s["alacak"]) > 0)
    kok = cari.split(".")[0]
    tum = _rapor(istemci, m, "muavin", hesap=kok)
    assert [s["madde"] for s in tum["satirlar"]] == [1, 2] and tum["devir_bakiye"] == "0.00"
    bakiye = Decimal("0")
    for s in tum["satirlar"]:
        bakiye += Decimal(s["borc"]) - Decimal(s["alacak"])
        assert Decimal(s["bakiye"]) == bakiye
    ikinci = _rapor(istemci, m, "muavin", hesap=kok, bas="2026-08-11")
    assert Decimal(ikinci["devir_bakiye"]) == Decimal(tum["satirlar"][0]["bakiye"]) and len(ikinci["satirlar"]) == 1, "devir: dönem başından öncesi"
    assert ikinci["kapanis_bakiye"] == tum["kapanis_bakiye"]
    ilk = next(k for k in kayitlar if k["numara"] == "ABC2026000000001")
    assert istemci.post(f"/api/onay/kayitlar/{ilk['id']}/ters", json={"gerekce": "yanlış hesap"}, headers=BASLIK).status_code == 200
    sonra = _rapor(istemci, m, "muavin", hesap=kok)
    tutar = next(Decimal(s["alacak"]) for s in ilk["satirlar"] if s["hesap_kodu"] == cari)
    assert Decimal(sonra["kapanis_bakiye"]) == Decimal(tum["kapanis_bakiye"]) + tutar, "ters kayıt carideki faturayı kapatır"


def test_tarihsiz_kayit_deftere_girmez_sayilir(ortam, bos_veritabani: str):
    istemci, m = ortam
    with psycopg.connect(bos_veritabani) as bag:
        bag.execute("UPDATE kayitlar SET fis_tarihi = NULL WHERE id = (SELECT id FROM kayitlar ORDER BY olusturuldu LIMIT 1)")
    y = _rapor(istemci, m, "yevmiye")
    assert (y["tarihsiz"], len(y["maddeler"])) == (1, 1)


def test_iki_yol_tutmazsa_rapor_verilmez(ortam, monkeypatch: pytest.MonkeyPatch):
    istemci, m = ortam
    gercek = kaynak.sql_toplamlari
    monkeypatch.setattr(kaynak, "sql_toplamlari", lambda *a, **k: (gercek(*a, **k)[0] + Decimal("0.01"), gercek(*a, **k)[1]))
    for ad, sorgu in (("yevmiye", {}), ("mizan", {}), ("muavin", {"hesap": "320"})):
        cevap = istemci.get(f"/api/mukellefler/{m}/raporlar/{ad}", params=sorgu)
        assert (cevap.status_code, cevap.json()["kod"]) == (500, "rapor_dogrulanamadi"), ad


def test_gecersiz_donem_ve_hesap(ortam):
    istemci, m = ortam
    assert istemci.get(f"/api/mukellefler/{m}/raporlar/yevmiye", params={"bas": "2026-09-01", "bit": "2026-08-01"}).json()["alan"] == "bas"
    assert istemci.get(f"/api/mukellefler/{m}/raporlar/mizan", params={"bas": "01.08.2026"}).status_code == 400
    assert istemci.get(f"/api/mukellefler/{m}/raporlar/muavin", params={"hesap": "12A"}).json()["alan"] == "hesap"
