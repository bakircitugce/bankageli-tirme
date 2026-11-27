"""
Ölçüm panosu (T-11, K-8): oran üç haneye yuvarlanır, karar yoksa None (sıfır gibi gösterilmez); kalibrasyon hatası karar sayısıyla
ağırlıklı |ortalama güven − değişmeden onay oranı|; seviye satırları sabit sırada, gelmeyen seviye sıfır. Uç: değişmeden onay
(otomatik) ve düzeltme oranı kararlardan; kalibrasyon hatası önerilerin kendi güveninden (ikinci yol: test aynı değeri kuyruktan
bağımsız hesaplar); sonradan ters çevrilen kayıt sayılır (ters kaydın kendisi değil); bekleyen "şu an"dır, döneme bağlı değil; dönem
karar tarihine göre süzer; mükellef görünümü yalnız o mükellef; büro görünümünde kararı ya da bekleyeni olan mükellefler listelenir;
geçersiz dönem 400; bayrak kapalıyken 404. Tutarlar ve oranlar metin (kayan nokta yok).
Kırılırsa: pano başarıyı olduğundan iyi gösterir (düzeltme sayılmaz, ters çevrilen gizlenir), güven ile gerçek isabet arasındaki fark
kaybolur ya da başka mükellefin kararları karışır.
"""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import psycopg
import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.donem.servis import bugun
from uygulama.olcum import hesap
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True}
DUZELTME = [{"hesap_kodu": "153.01.001", "hesap_adi": "TİCARİ MAL A", "borc": "12860.00", "alacak": "0.00"},
            {"hesap_kodu": "191.01.020", "hesap_adi": "%20 İND. KDV", "borc": "2572.00", "alacak": "0.00"},
            {"hesap_kodu": "320.01.001", "hesap_adi": "ARI YEM SANAYİ LTD", "borc": "0.00", "alacak": "15432.00"}]


def test_oran_ve_kalibrasyon_hatasi():
    assert (hesap.oran(2, 3), hesap.oran(0, 4), hesap.oran(0, 0)) == (Decimal("0.667"), Decimal("0.000"), None)
    satirlar = [{"karar": 4, "onay": 3, "ort_guven": "0.95"}, {"karar": 2, "onay": 1, "ort_guven": "0.80"}, {"karar": 0, "onay": 0, "ort_guven": None}]
    assert hesap.kalibrasyon_hatasi(satirlar) == Decimal("0.233"), "(4 × 0,20 + 2 × 0,30) / 6"
    assert hesap.kalibrasyon_hatasi([]) is None
    sv = hesap.seviye_satirlari([{"seviye": "dusuk", "karar": 2, "onay": 1, "ort_guven": "0.4"}])
    assert [(s["seviye"], s["karar"], s["oran"]) for s in sv] == [("yuksek", 0, None), ("orta", 0, None), ("dusuk", 2, Decimal("0.500"))]


def _mukellef(istemci, unvan: str, vkn: str = MUKELLEF_VKN) -> str:  # type: ignore[no-untyped-def]
    m = istemci.post("/api/mukellefler", json={"unvan": unvan, "vkn": vkn}, headers=BASLIK).json()["id"]
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    return m


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, olcum_panosu=True, **BAYRAKLAR) as istemci:
        m = _mukellef(istemci, "Örnek Gıda Ltd.")
        for no in range(1, 5):
            istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=f"ABC202600000000{no}"), headers={**HAM, "X-Dosya-Adi": f"f{no}.xml"})
        oneriler = sorted(istemci.get("/api/onay/kuyruk").json()["oneriler"], key=lambda o: o["numara"])
        kararli = oneriler[:3]
        for o in kararli[:2]:
            assert istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK).status_code == 200
        assert istemci.post(f"/api/onay/{kararli[2]['id']}/duzelt", json={"satirlar": DUZELTME}, headers=BASLIK).status_code == 200
        yield istemci, m, kararli


def _olcum(istemci, **sorgu: str) -> dict:  # type: ignore[no-untyped-def]
    cevap = istemci.get("/api/olcum", params=sorgu)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def test_buro_olcumu_oranlar_kalibrasyon_ters_bekleyen(ortam, bos_veritabani: str):
    istemci, m, kararli = ortam
    with psycopg.connect(bos_veritabani) as bag:  # belgeler iki saat önce yüklenmiş gibi: süre yüklemeden karara ölçülür
        bag.execute("UPDATE belgeler SET yuklendi = yuklendi - interval '2 hours'")
    o = _olcum(istemci)
    on = o["oneri"]
    assert (on["karar"], on["onaylanan"], on["duzeltilen"], on["otomatik_oran"], on["duzeltme_oran"]) == (3, 2, 1, "0.667", "0.333")
    assert (on["bekleyen"], sum(s["karar"] for s in on["seviyeler"]), sum(k["karar"] for k in on["kaynaklar"])) == (1, 3, 3)
    # ikinci yol: kalibrasyon hatası kuyruktaki önerilerin kendi güven ve sonucundan yeniden hesaplanır
    bekle: dict[str, list[tuple[Decimal, bool]]] = {}
    for i, x in enumerate(kararli):
        bekle.setdefault(x["seviye"], []).append((Decimal(x["guven"]), i < 2))
    satirlar = [{"karar": len(v), "onay": sum(1 for _, ok in v if ok), "ort_guven": sum((g for g, _ in v), Decimal("0")) / len(v)} for v in bekle.values()]
    assert on["kalibrasyon_hatasi"] == str(hesap.kalibrasyon_hatasi(satirlar))
    assert isinstance(on["sure_medyan_saniye"], int) and 7200 <= on["sure_medyan_saniye"] < 7260, "yüklemeden karara: iki saat + saniyeler"
    assert o["hedefler"] == {"otomatik": "0.70", "yuksek_duzeltme": "0.05"}
    assert [(x["unvan"], x["karar"], x["onay"], x["bekleyen"]) for x in o["mukellefler"]] == [("Örnek Gıda Ltd.", 3, 2, 1)]
    kayit = next(k for k in istemci.get("/api/onay/kayitlar").json()["kayitlar"] if k["numara"] == kararli[0]["numara"])
    assert istemci.post(f"/api/onay/kayitlar/{kayit['id']}/ters", json={"gerekce": "yanlış hesap"}, headers=BASLIK).status_code == 200
    assert _olcum(istemci)["ters"] == {"kayit": 3, "ters": 1, "oran": "0.333"}, "ters kaydın kendisi sayılmaz"
    assert _olcum(istemci)["eslesme"] == {"karar": 0, "onay": 0, "oran": None, "seviyeler": [
        {"seviye": s, "karar": 0, "onay": 0, "oran": None, "ort_guven": None} for s in hesap.SEVIYELER]}


def test_mukellef_gorunumu_donem_ve_gecersiz_istek(ortam):
    istemci, m, _ = ortam
    baska = _mukellef(istemci, "Başka Ltd.", BASKA_VKN)
    yalniz = _olcum(istemci, mukellef_id=m)
    assert (yalniz["oneri"]["karar"], yalniz["mukellefler"]) == (3, [])
    assert _olcum(istemci, mukellef_id=baska)["oneri"]["karar"] == 0, "başka mükellefin kararları karışmaz"
    assert [x["unvan"] for x in _olcum(istemci)["mukellefler"]] == ["Örnek Gıda Ltd."], "kararı ve bekleyeni olmayan mükellef listelenmez"
    yarin = (bugun() + timedelta(days=1)).isoformat()  # Türkiye günü: makinenin günü (UTC) gece 00–03 arası bir gün geride
    ileri = _olcum(istemci, bas=yarin)["oneri"]
    assert (ileri["karar"], ileri["otomatik_oran"], ileri["kalibrasyon_hatasi"], ileri["bekleyen"]) == (0, None, None, 1), "bekleyen şu an"
    assert istemci.get("/api/olcum", params={"bas": "2026-12-01", "bit": "2026-11-01"}).json()["alan"] == "bas"
    assert istemci.get("/api/olcum", params={"mukellef_id": "00000000-0000-0000-0000-000000000000"}).status_code == 404
    son = istemci.get("/api/onay/kuyruk").json()["oneriler"][0]
    assert istemci.post(f"/api/onay/{son['id']}/onayla", headers=BASLIK).status_code == 200
    assert _olcum(istemci, bas=yarin)["mukellefler"] == [], "dönemde kararı ve şu an bekleyeni olmayan mükellef listelenmez"
    assert [(x["karar"], x["onay"], x["bekleyen"]) for x in _olcum(istemci)["mukellefler"]] == [(4, 3, 0)]


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["olcum_panosu"] is False
        assert istemci.get("/api/olcum").status_code == 404
