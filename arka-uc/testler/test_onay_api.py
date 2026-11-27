"""
Onay kuyruğu uçları: bayrak kapalıyken 404; kuyruk ve sayılar; onay kayıt yazar, kural adayı (gölgede) ve cari eşlemesi
öğrenir; ikinci belgede motor cariyi önceki kayıttan alır, gölge kural onaylarla etkinleşir (shadow-then-enforce uçtan uca);
düzeltme düzeltilmiş satırları kaydeder ve zayıf kuralı son karara göre yeniden kurar; dengesiz / geçersiz kayıt yazılmaz;
ikinci karar 409; erteleme sırayı değiştirir; denetim kayıtları. Kırılırsa: onay kaybolur, kural öğrenmez ya da tutmayan kayıt
programa gider.
"""

from __future__ import annotations

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, YONETICI, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
YOK = "00000000-0000-0000-0000-000000000000"


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, kayit_onerisi=True, mizan_ice_aktarma=True, onay_kuyrugu=True, kural_etkinlesme_esigi=2) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        yield istemci, m


def _yukle(istemci, m: str, numara: str, **secenekler: object) -> str:
    sonuc = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, **secenekler), headers=HAM).json()
    assert sonuc["eklenen"] == 1 and sonuc["oneri"] == 1, sonuc
    return sonuc["belgeler"][0]["id"]


def _kuyruk(istemci, **params: object) -> dict:
    cevap = istemci.get("/api/onay/kuyruk", params=params)
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def _oneri(istemci, m: str, belge_id: str) -> dict:
    return istemci.get(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri").json()


def _kurallar(istemci, m: str) -> list[dict]:
    return istemci.get(f"/api/mukellefler/{m}/kurallar").json()["kurallar"]


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, kayit_onerisi=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["onay_kuyrugu"] is False
        assert istemci.get("/api/onay/kuyruk").status_code == 404
        assert istemci.get("/api/onay/sayilar").status_code == 404
        assert istemci.get("/api/onay/kayitlar").status_code == 404
        assert istemci.post(f"/api/onay/{YOK}/onayla", headers=BASLIK).status_code == 404


def test_onay_kayit_yazar_ve_kural_ogretir(ortam, bos_veritabani: str):
    istemci, m = ortam
    assert istemci.get("/api/oturum").json()["ozellikler"]["onay_kuyrugu"] is True
    belge_id = _yukle(istemci, m, "ABC2026000000001")
    k = _kuyruk(istemci)
    assert len(k["oneriler"]) == 1 and k["sayilar"]["bekleyen"] == 1 and k["sayilar"]["bekleyen_dusuk"] == 1 and k["sayilar"]["ertelenen"] == 0
    o = k["oneriler"][0]
    assert o["mukellef_unvan"] == "Örnek Gıda Ltd." and o["belge_id"] == belge_id and o["karsi_taraf_kimlik"] == SATICI_VKN and o["ertelendi"] is None
    cevap = istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK)
    assert cevap.status_code == 200, cevap.text
    s = cevap.json()
    assert (s["durum"], s["karar"]) == ("onaylandi", "onay")
    assert (s["ogrenilen"]["kural"], s["ogrenilen"]["kural_durumu"]) == ("770", "golge"), "onaydan öğrenilen kural gölgede başlar (K-15)"
    assert s["ogrenilen"]["cari"] == "320.30.001"
    assert s["sayilar"]["bekleyen"] == 0 and s["sayilar"]["onaylanan"] == 1 and s["sayilar"]["bugun_onaylanan"] == 1
    assert s["sayilar"]["kalibrasyon"]["dusuk"] == {"karar": 1, "onay": 1}
    assert _kuyruk(istemci)["oneriler"] == []
    onaylananlar = _kuyruk(istemci, durum="onaylandi")["oneriler"]
    assert len(onaylananlar) == 1 and onaylananlar[0]["karar_veren"] == YONETICI and onaylananlar[0]["karar_zamani"] is not None
    kayitlar = istemci.get("/api/onay/kayitlar", params={"mukellef_id": m}).json()["kayitlar"]
    assert len(kayitlar) == 1 and kayitlar[0]["karar"] == "onay" and kayitlar[0]["aktarim_durumu"] == "bekliyor" and kayitlar[0]["belge_id"] == belge_id
    assert {x["hesap_kodu"] for x in kayitlar[0]["satirlar"]} == {"770", "191.01.020", "320.30.001"} and kayitlar[0]["mukellef_unvan"] == "Örnek Gıda Ltd."
    assert istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK).json()["kod"] == "karar_verilmis"
    assert istemci.post(f"/api/onay/{o['id']}/ertele", headers=BASLIK).status_code == 409
    kurallar = _kurallar(istemci, m)
    assert [(x["hesap_kodu"], x["durum"], x["kaynak"], x["kelime"]) for x in kurallar] == [("770", "golge", "onay", "")]
    # İkinci belge: cari önceki kayıttan (yeni cari cezası yok), gölge kural görünür ama uygulanmaz
    belge2 = _yukle(istemci, m, "ABC2026000000002")
    o2 = _oneri(istemci, m, belge2)
    kodlar = {n["kod"] for n in o2["nedenler"]}
    assert "cari_onceki_kayit" in kodlar and "cari_yeni" not in kodlar
    assert next(x for x in o2["satirlar"] if x["hesap_kodu"] == "320.30.001")["alacak"] == "15432.00"
    assert o2["golge_hesap"] == "770" and o2["golge_kural_id"] == kurallar[0]["id"] and o2["kaynak"] == "kelime"
    assert float(o2["guven"]) > float(o["guven"]), "bilinen cari: güven yükselir"
    # Onaylar gölge kuralı doğru sayar; eşik 2 dolunca etkin olur, dördüncü belgede öneri kuraldan gelir
    assert istemci.post(f"/api/onay/{o2['id']}/onayla", headers=BASLIK).status_code == 200
    k2 = _kurallar(istemci, m)[0]
    assert (k2["dogru"], k2["durum"]) == (1, "golge"), "eşik 2: bir doğru yetmez"
    belge3 = _yukle(istemci, m, "ABC2026000000003")
    assert istemci.post(f"/api/onay/{_oneri(istemci, m, belge3)['id']}/onayla", headers=BASLIK).status_code == 200
    k3 = _kurallar(istemci, m)[0]
    assert (k3["dogru"], k3["durum"]) == (2, "etkin"), "ikinci doğruyla etkin (shadow-then-enforce)"
    o4 = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000004"))
    assert o4["kaynak"] == "kural" and o4["kural_id"] == k3["id"] and o4["seviye"] in ("orta", "yuksek") and o4["golge_hesap"] == ""
    assert _kuyruk(istemci)["sayilar"]["bekleyen"] == 1
    with psycopg.connect(bos_veritabani) as bag:
        islemler = [x[0] for x in bag.execute("SELECT islem FROM denetim_kaydi WHERE islem LIKE 'onay_%' ORDER BY id").fetchall()]
    assert islemler == ["onay_karar", "onay_karar", "onay_karar"]


def test_duzeltme_satirlari_kaydeder_ve_kural_ogretir(ortam):
    istemci, m = ortam
    _yukle(istemci, m, "ABC2026000000001")
    o = _kuyruk(istemci)["oneriler"][0]
    yeni = [
        {"hesap_kodu": "153.01.001", "hesap_adi": "TİCARİ MAL A", "borc": "12860.00", "alacak": "0.00"},
        {"hesap_kodu": "191.01.020", "hesap_adi": "%20 İND. KDV", "borc": "2572.00", "alacak": "0.00"},
        {"hesap_kodu": "320.01.001", "hesap_adi": "ARI YEM SANAYİ LTD", "borc": "0.00", "alacak": "15432.00"},
    ]
    cevap = istemci.post(f"/api/onay/{o['id']}/duzelt", json={"satirlar": yeni}, headers=BASLIK)
    assert cevap.status_code == 200, cevap.text
    s = cevap.json()
    assert (s["durum"], s["karar"]) == ("duzeltildi", "duzeltme")
    assert (s["ogrenilen"]["kural"], s["ogrenilen"]["kural_durumu"], s["ogrenilen"]["cari"]) == ("153.01.001", "golge", "320.01.001")
    assert s["sayilar"]["duzeltilen"] == 1 and s["sayilar"]["kalibrasyon"]["dusuk"] == {"karar": 1, "onay": 0}
    kayit = istemci.get("/api/onay/kayitlar").json()["kayitlar"][0]
    assert kayit["karar"] == "duzeltme" and [x["hesap_kodu"] for x in kayit["satirlar"]] == ["153.01.001", "191.01.020", "320.01.001"]
    assert kayit["satirlar"][0]["borc"] == "12860.00" and kayit["satirlar"][2]["alacak"] == "15432.00"
    assert _kuyruk(istemci, durum="duzeltildi")["oneriler"][0]["karar_satirlari"][0]["hesap_kodu"] == "153.01.001"
    # İkinci belge: cari düzeltmeden (plandaki Arı Yem; yeni değil), gölge kural 153.01.001 görünür
    o2 = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000002"))
    cari = next(x for x in o2["satirlar"] if x["hesap_kodu"].startswith("320"))
    assert (cari["hesap_kodu"], cari["yeni_hesap"]) == ("320.01.001", False) and o2["golge_hesap"] == "153.01.001"
    # Bu kez öneri olduğu gibi (770) onaylanır: zayıf gölge kural yanlış sayılır ve son karara göre yeniden kurulur
    s2 = istemci.post(f"/api/onay/{o2['id']}/onayla", headers=BASLIK).json()
    assert (s2["ogrenilen"]["kural"], s2["ogrenilen"]["kural_durumu"]) == ("770", "golge")
    assert [(k["hesap_kodu"], k["durum"], k["kaynak"], k["dogru"], k["yanlis"]) for k in _kurallar(istemci, m)] == [("770", "golge", "onay", 0, 0)]
    # Düzeltmede satırlar öneriyle aynıysa onay sayılır
    o3 = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000003"))
    ayni = [{"hesap_kodu": x["hesap_kodu"], "hesap_adi": x["hesap_adi"], "borc": x["borc"], "alacak": x["alacak"]} for x in o3["satirlar"]]
    s3 = istemci.post(f"/api/onay/{o3['id']}/duzelt", json={"satirlar": ayni}, headers=BASLIK).json()
    assert (s3["durum"], s3["karar"]) == ("onaylandi", "onay")


def test_koklu_kural_tek_istisnayla_yeniden_yazilmaz(ortam):
    """Elle açılan etkin kural (doğru sayımı eşiğin üstünde) bir düzeltmede yanlış çıkınca gölgeye düşer ama hesabı değişmez."""
    istemci, m = ortam
    kural = istemci.post(f"/api/mukellefler/{m}/kurallar", json={"karsi_taraf_kimlik": SATICI_VKN, "yon": "gelen", "hesap_kodu": "153.01.001", "hesap_adi": "Ticari mal"}, headers=BASLIK).json()
    yol = f"/api/mukellefler/{m}/kurallar/{kural['id']}/geri-bildirim"
    for _ in range(4):
        istemci.post(yol, json={"dogru": True}, headers=BASLIK)
    o = _oneri(istemci, m, _yukle(istemci, m, "ABC2026000000001"))
    assert o["kaynak"] == "kural" and o["kural_id"] == kural["id"]
    yeni = [{"hesap_kodu": "770.01", "hesap_adi": "Gider", "borc": "12860.00", "alacak": "0.00"}, {"hesap_kodu": "191.01.020", "borc": "2572.00", "alacak": "0.00"},
            {"hesap_kodu": "320.01.001", "hesap_adi": "ARI YEM", "borc": "0.00", "alacak": "15432.00"}]
    s = istemci.post(f"/api/onay/{o['id']}/duzelt", json={"satirlar": yeni}, headers=BASLIK).json()
    assert s["karar"] == "duzeltme"
    k = _kurallar(istemci, m)[0]
    assert (k["hesap_kodu"], k["durum"], k["dogru"], k["yanlis"]) == ("153.01.001", "golge", 4, 1), "köklü kural korunur: yalnız yanlış sayılır, gölgeye düşer"
    assert s["ogrenilen"]["kural"] == "153.01.001" and s["ogrenilen"]["kural_durumu"] == "golge"


def test_dengesiz_ve_gecersiz_kayit_yazilmaz(ortam):
    istemci, m = ortam
    _yukle(istemci, m, "ABC2026000000001")
    o = _kuyruk(istemci)["oneriler"][0]
    yol = f"/api/onay/{o['id']}/duzelt"
    dengesiz = istemci.post(yol, json={"satirlar": [{"hesap_kodu": "153", "borc": "100.00", "alacak": "0.00"}, {"hesap_kodu": "320", "borc": "0.00", "alacak": "99.99"}]}, headers=BASLIK)
    assert dengesiz.status_code == 400 and dengesiz.json()["kod"] == "kayit_dengesiz" and (dengesiz.json()["borc"], dengesiz.json()["alacak"]) == ("100.00", "99.99")
    assert istemci.post(yol, json={"satirlar": []}, headers=BASLIK).status_code in (400, 422)
    bos_kod = istemci.post(yol, json={"satirlar": [{"hesap_kodu": "", "borc": "1.00", "alacak": "0.00"}]}, headers=BASLIK).json()
    assert bos_kod["kod"] == "gecersiz_istek" and bos_kod["alan"] == "satirlar"
    assert istemci.post(yol, json={"satirlar": [{"hesap_kodu": "153", "borc": "1,00", "alacak": "0"}]}, headers=BASLIK).json()["kod"] == "gecersiz_istek"
    assert _kuyruk(istemci)["sayilar"]["bekleyen"] == 1 and istemci.get("/api/onay/kayitlar").json()["kayitlar"] == [], "hatalı istek hiçbir şey yazmaz"
    # Tutmayan belgenin önerisi (borç ≠ alacak) olduğu gibi onaylanamaz; müşavir düzeltmek zorunda
    tutmayan = _yukle(istemci, m, "ABC2026000000009", boz={"PayableAmount": "1.00"})
    o9 = _oneri(istemci, m, tutmayan)
    assert {k["kod"]: k["sonuc"] for k in o9["kontroller"]}["borc_alacak"] == "hata"
    assert istemci.post(f"/api/onay/{o9['id']}/onayla", headers=BASLIK).json()["kod"] == "kayit_dengesiz"
    assert istemci.post(f"/api/onay/{YOK}/onayla", headers=BASLIK).status_code == 404


def test_erteleme_kuyrugun_sonuna_atar(ortam, bos_veritabani: str):
    istemci, m = ortam
    b1, b2 = _yukle(istemci, m, "ABC2026000000001"), _yukle(istemci, m, "ABC2026000000002")
    ilk = _kuyruk(istemci)["oneriler"]
    assert [o["belge_id"] for o in ilk] == [b1, b2], "aynı güven ve tarih: belge numarası sırası"
    e = istemci.post(f"/api/onay/{ilk[0]['id']}/ertele", headers=BASLIK)
    assert e.status_code == 200 and e.json()["ertelendi"] is not None
    sonra = _kuyruk(istemci)
    assert [o["belge_id"] for o in sonra["oneriler"]] == [b2, b1] and sonra["sayilar"]["ertelenen"] == 1
    assert len(_kuyruk(istemci, seviye="dusuk")["oneriler"]) == 2 and _kuyruk(istemci, seviye="yuksek")["oneriler"] == []
    assert len(_kuyruk(istemci, mukellef_id=m)["oneriler"]) == 2 and _kuyruk(istemci, mukellef_id=YOK)["oneriler"] == []
    assert istemci.get("/api/onay/kuyruk", params={"durum": "yok"}).json()["alan"] == "durum"
    assert istemci.get("/api/onay/kuyruk", params={"seviye": "cok"}).json()["alan"] == "seviye"
    assert istemci.get("/api/onay/kayitlar", params={"aktarim_durumu": "ucmus"}).json()["alan"] == "aktarim_durumu"
    assert istemci.post(f"/api/onay/{YOK}/ertele", headers=BASLIK).status_code == 404
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'onay_ertele'").fetchone()[0] == 1
