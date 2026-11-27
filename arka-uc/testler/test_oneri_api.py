"""
Öneri ve kural uçları: bayrak kapalıyken 404 ve özellik kapalı; yüklemede otomatik öneri; öneri getir/yeniden üret; liste ve
ölçüm özeti; elle kural etkin başlar ve öneriyi değiştirir; gölge kural kaydedilir; geri bildirimle gölge → etkin → gölge → kapalı;
çakışma 409; denetim kayıtları. Kırılırsa: öneri üretilmez ya da gölge kural öneriye karışır.
"""

from __future__ import annotations

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, kayit_onerisi=True, mizan_ice_aktarma=True, kural_etkinlesme_esigi=2) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        yield istemci, m


def _yukle(istemci, m: str, bayt: bytes):
    return istemci.post(f"/api/mukellefler/{m}/belgeler", content=bayt, headers=HAM).json()


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["kayit_onerisi"] is False
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        sonuc = _yukle(istemci, m, fatura_xml())
        assert sonuc["eklenen"] == 1 and sonuc["oneri"] == 0, "bayrak kapalıyken öneri üretilmez"
        assert istemci.get(f"/api/mukellefler/{m}/kurallar").status_code == 404
        assert istemci.get(f"/api/mukellefler/{m}/belgeler/{sonuc['belgeler'][0]['id']}/oneri").status_code == 404


def test_yuklemede_oneri_ve_getirme(ortam, bos_veritabani: str):
    istemci, m = ortam
    assert istemci.get("/api/oturum").json()["ozellikler"]["kayit_onerisi"] is True
    sonuc = _yukle(istemci, m, fatura_xml())
    assert sonuc["eklenen"] == 1 and sonuc["oneri"] == 1 and sonuc["oneri_hatasi"] == 0
    belge_id = sonuc["belgeler"][0]["id"]
    oneri = istemci.get(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri").json()
    assert oneri["durum"] == "bekliyor" and oneri["uygulanabilir"] is True and oneri["kaynak"] == "kelime"
    kodlar = {s["hesap_kodu"]: s for s in oneri["satirlar"]}
    assert kodlar["191.01.020"]["borc"] == "2572.00" and kodlar["320.30.001"]["alacak"] == "15432.00" and kodlar["320.30.001"]["yeni_hesap"] is True
    assert kodlar["770"]["borc"] == "12860.00" and {"hesap_varsayilan", "hesap_kelime"} <= {n["kod"] for n in oneri["nedenler"]}, \
        "NACE yok: piliç yemi (kelime yok) ve nakliye (kelime) gider üst hesabında tek satırda birikir"
    assert oneri["numara"] == "ABC2026000000001" and oneri["yon"] == "gelen" and oneri["seviye"] == "dusuk"
    assert {k["kod"]: k["sonuc"] for k in oneri["kontroller"]}["borc_alacak"] == "gecti"
    yeniden = istemci.post(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri", headers=BASLIK)
    assert yeniden.status_code == 200 and yeniden.json()["belge_id"] == belge_id
    liste = istemci.get(f"/api/mukellefler/{m}/oneriler", params={"durum": "bekliyor"}).json()["oneriler"]
    assert [o["belge_id"] for o in liste] == [belge_id]
    assert istemci.get(f"/api/mukellefler/{m}/oneriler", params={"durum": "yok"}).json()["alan"] == "durum"
    ozet = istemci.get(f"/api/mukellefler/{m}/oneriler/ozet").json()
    assert (ozet["toplam"], ozet["kelime"], ozet["dusuk"], ozet["golge"]) == (1, 1, 1, 0)
    assert istemci.get(f"/api/mukellefler/{m}/belgeler/00000000-0000-0000-0000-000000000000/oneri").json()["kod"] == "oneri_yok"
    with psycopg.connect(bos_veritabani) as bag:
        islemler = [s[0] for s in bag.execute("SELECT islem FROM denetim_kaydi WHERE islem IN ('belge_yukle', 'oneri_uret') ORDER BY id").fetchall()]
    assert islemler == ["belge_yukle", "oneri_uret"]


def test_kural_ekle_etkin_ve_golge(ortam):
    istemci, m = ortam
    belge_id = _yukle(istemci, m, fatura_xml())["belgeler"][0]["id"]
    kural = istemci.post(f"/api/mukellefler/{m}/kurallar", json={"karsi_taraf_kimlik": SATICI_VKN, "yon": "gelen", "hesap_kodu": "153.01.001", "hesap_adi": "Ticari mal"}, headers=BASLIK)
    assert kural.status_code == 201 and kural.json()["durum"] == "etkin" and kural.json()["kaynak"] == "elle"
    golge = istemci.post(f"/api/mukellefler/{m}/kurallar", json={"karsi_taraf_kimlik": SATICI_VKN, "yon": "gelen", "kelime": "Nakliye", "hesap_kodu": "770.01.001", "golgede": True}, headers=BASLIK).json()
    assert golge["durum"] == "golge" and golge["kelime"] == "nakliye"
    tekrar = istemci.post(f"/api/mukellefler/{m}/kurallar", json={"karsi_taraf_kimlik": SATICI_VKN, "yon": "gelen", "hesap_kodu": "153"}, headers=BASLIK)
    assert tekrar.status_code == 409
    assert istemci.post(f"/api/mukellefler/{m}/kurallar", json={"karsi_taraf_kimlik": SATICI_VKN, "yon": "yukari", "hesap_kodu": "153"}, headers=BASLIK).json()["alan"] == "yon"
    oneri = istemci.post(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri", headers=BASLIK).json()
    assert oneri["kaynak"] == "kural" and oneri["kural_id"] == kural.json()["id"]
    assert {s["hesap_kodu"]: s["borc"] for s in oneri["satirlar"] if s["borc"] != "0.00"} == {"153.01.001": "12860.00", "191.01.020": "2572.00"}
    assert oneri["golge_kural_id"] == golge["id"] and oneri["golge_hesap"] == "770.01.001", "gölge kural kaydedilir, uygulanmaz"
    assert oneri["seviye"] == "orta"
    liste = istemci.get(f"/api/mukellefler/{m}/kurallar").json()["kurallar"]
    assert sorted(k["durum"] for k in liste) == ["etkin", "golge"]
    assert istemci.get(f"/api/mukellefler/{m}/oneriler/ozet").json()["golge"] == 1


def test_geri_bildirim_yasam_dongusu(ortam, bos_veritabani: str):
    istemci, m = ortam
    kural = istemci.post(f"/api/mukellefler/{m}/kurallar", json={"karsi_taraf_kimlik": SATICI_VKN, "yon": "gelen", "hesap_kodu": "153.01.001", "golgede": True}, headers=BASLIK).json()
    yol = f"/api/mukellefler/{m}/kurallar/{kural['id']}/geri-bildirim"
    assert istemci.post(yol, json={"dogru": True}, headers=BASLIK).json()["durum"] == "golge", "eşik 2: bir doğru yetmez"
    assert istemci.post(yol, json={"dogru": True}, headers=BASLIK).json()["durum"] == "etkin", "ikinci doğruyla etkin"
    assert istemci.post(yol, json={"dogru": False}, headers=BASLIK).json()["durum"] == "golge", "etkin kural yanlışta gölgeye düşer"
    assert istemci.post(yol, json={"dogru": False}, headers=BASLIK).json()["durum"] == "golge"
    son = istemci.post(yol, json={"dogru": False}, headers=BASLIK).json()
    assert son["durum"] == "kapali" and (son["dogru"], son["yanlis"]) == (2, 3), "yanlışı doğrusunu aşınca kapanır"
    assert istemci.post(f"/api/mukellefler/{m}/kurallar/{kural['id']}/kapat", headers=BASLIK).json()["durum"] == "kapali"
    assert istemci.post(f"/api/mukellefler/{m}/kurallar/00000000-0000-0000-0000-000000000000/kapat", headers=BASLIK).status_code == 404
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem IN ('kural_ekle', 'kural_geri_bildirim', 'kural_kapat')").fetchone()[0] == 7
