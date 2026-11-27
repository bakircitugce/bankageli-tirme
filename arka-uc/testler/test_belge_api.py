"""
Belge uçları: bayrak kapalıyken 404 ve oturum gövdesinde özellik kapalı; tek XML yükleme (yön, özet, içerik), mükerrer ETTN,
ilgisiz belge reddi, tutmayan belge işaretli, ZIP paketi dosya dosya sonuç, liste süzgeçleri, sayılar, denetim kaydı.
Kırılırsa: başka mükellefin faturası karta girer, aynı fatura iki kez sayılır ya da tutmayan belge "tutuyor" görünür.
"""

from __future__ import annotations

import psycopg
import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_govdesi, fatura_xml, zarf_xml, zip_paketi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True) as istemci:
        cevap = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK)
        assert cevap.status_code == 201, cevap.text
        yield istemci, cevap.json()["id"]


def _yukle(istemci, mukellef_id: str, bayt: bytes, ad: str = "fatura.xml"):
    return istemci.post(f"/api/mukellefler/{mukellef_id}/belgeler", content=bayt, headers={**HAM, "X-Dosya-Adi": ad})


def test_bayrak_kapaliyken_uc_yok_ve_ozellik_kapali(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        oturum = istemci.get("/api/oturum").json()
        assert oturum["ozellikler"] == {"mizan_ice_aktarma": False, "efatura_okuma": False, "kayit_onerisi": False, "onay_kuyrugu": False, "ekstre_okuma": False,
                                        "ekstre_pdf": False, "banka_eslestirme": False, "defter_ice_aktarma": False,
                                        "kayit_donemi": False, "luca_aktarim": False, "z_raporu_okuma": False, "defter_raporlari": False, "gelir_tablosu": False, "bilanco": False,
                                        "alis_hesap_gecmisi": False, "dovizli_oneri": False,
                                        "banka_cari_eslestirme": False, "banka_elle_cari": False, "banka_karsi_hesap": False, "banka_kesinti_hesabi": False, "olcum_panosu": False,
                                        "hesap_plani_defterden": False, "sektor_siniflandirma": False, "banka_fisi": False, "tevkifat_ogrenme": False, "vergi_ogrenme": False,
                                        "gec_fatura": False, "yedekler": False, "tek_yukleme": False, "toplu_yukleme": False, "isleme_merkezi": False, "toplu_onay": False, "pano": False, "bugun_yapilacaklar": False, "ogrenilenler": False,
                                        "kdv_durumu": False}
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert _yukle(istemci, m, fatura_xml()).status_code == 404
        assert istemci.get(f"/api/mukellefler/{m}/belgeler").status_code == 404


def test_tek_xml_yukle_listele_getir(ortam, bos_veritabani: str):
    istemci, m = ortam
    assert istemci.get("/api/oturum").json()["ozellikler"]["efatura_okuma"] is True
    cevap = _yukle(istemci, m, fatura_xml(odeme={"kod": "42", "vade": "2026-11-05"}))
    assert cevap.status_code == 200, cevap.text
    sonuc = cevap.json()
    assert {k: sonuc[k] for k in ("okunan", "eklenen", "mukerrer", "hatali", "atlanan")} == {"okunan": 1, "eklenen": 1, "mukerrer": 0, "hatali": 0, "atlanan": 0}
    assert sonuc["belgeler"][0]["yon"] == "gelen" and sonuc["belgeler"][0]["tutarli"] is True and sonuc["hatalar"] == []
    liste = istemci.get(f"/api/mukellefler/{m}/belgeler").json()["belgeler"]
    assert len(liste) == 1 and liste[0]["numara"] == "ABC2026000000001" and liste[0]["karsi_taraf_unvan"] == "Yıldız Yem San. A.Ş."
    assert liste[0]["odenecek"] == "15432.00" and liste[0]["kdv"] == "2572.00" and liste[0]["tur"] == "efatura" and liste[0]["kaynak_dosya"] == "fatura.xml"
    belge = istemci.get(f"/api/mukellefler/{m}/belgeler/{liste[0]['id']}").json()
    assert belge["icerik"]["kalemler"][0]["ad"] == "Piliç yemi" and belge["icerik"]["odeme"]["yontem"] == "Banka hesabına ödeme"
    assert belge["icerik"]["toplamlar"]["odenecek"] == "15432.00"
    assert istemci.get(f"/api/mukellefler/{m}/belgeler/00000000-0000-0000-0000-000000000000").status_code == 404
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT ayrinti->>'eklenen' FROM denetim_kaydi WHERE islem = 'belge_yukle'").fetchone() == ("1",)


def test_mukerrer_ilgisiz_ve_tutmayan(ortam):
    istemci, m = ortam
    ayni = fatura_xml(ettn="11111111-1111-1111-1111-111111111111")
    assert _yukle(istemci, m, ayni).json()["eklenen"] == 1
    tekrar = _yukle(istemci, m, ayni).json()
    assert tekrar["eklenen"] == 0 and tekrar["mukerrer"] == 1
    ilgisiz = _yukle(istemci, m, fatura_xml(alici=(BASKA_VKN, "Başka Ltd.")))
    assert ilgisiz.status_code == 400 and ilgisiz.json()["kod"] == "ilgisiz_belge" and MUKELLEF_VKN in ilgisiz.json()["mesaj"]
    bozuk = _yukle(istemci, m, b"<Invoice")
    assert bozuk.status_code == 400 and bozuk.json()["kod"] == "belge_okunamadi"
    tutmayan = _yukle(istemci, m, fatura_xml(numara="ABC2026000000009", boz={"PayableAmount": "1.00"})).json()
    assert tutmayan["eklenen"] == 1 and tutmayan["belgeler"][0]["tutarli"] is False and tutmayan["belgeler"][0]["uyari_sayisi"] == 1
    liste = {b["numara"]: b for b in istemci.get(f"/api/mukellefler/{m}/belgeler").json()["belgeler"]}
    assert liste["ABC2026000000009"]["tutarli"] is False and liste["ABC2026000000001"]["tutarli"] is True
    # aynı numara, aynı satıcı, yeni ETTN: eklenir ama numara_tekrar uyarısıyla (T-6 mükerrer belge kontrolünün ilk adımı)
    tekrar_numara = _yukle(istemci, m, fatura_xml()).json()
    assert tekrar_numara["eklenen"] == 1 and tekrar_numara["belgeler"][0]["uyari_sayisi"] == 1 and tekrar_numara["belgeler"][0]["tutarli"] is True
    belge = istemci.get(f"/api/mukellefler/{m}/belgeler/{tekrar_numara['belgeler'][0]['id']}").json()
    assert [u["kod"] for u in belge["icerik"]["uyarilar"]] == ["numara_tekrar"]


def test_zip_paketi_dosya_dosya(ortam):
    istemci, m = ortam
    giden = fatura_govdesi(numara="ABC2026000000003", satici=(MUKELLEF_VKN, "Örnek Gıda Ltd."), alici=(SATICI_VKN, "Müşteri A.Ş."))
    paket = zip_paketi({
        "gelen/a.xml": fatura_xml(numara="ABC2026000000001"),
        "giden/zarf.xml": zarf_xml(giden, fatura_govdesi(numara="ABC2026000000004", satici=(MUKELLEF_VKN, "Örnek"), alici=(BASKA_VKN, "X"), profil="EARSIVFATURA")),
        "ilgisiz.xml": fatura_xml(numara="ABC2026000000005", satici=(BASKA_VKN, "A"), alici=(SATICI_VKN, "B")),
        "bozuk.xml": b"<Invoice",
        "okuma.pdf": b"%PDF",
    })
    cevap = _yukle(istemci, m, paket, "paket.zip")
    assert cevap.status_code == 200, cevap.text
    s = cevap.json()
    assert {k: s[k] for k in ("okunan", "eklenen", "mukerrer", "hatali", "atlanan")} == {"okunan": 4, "eklenen": 3, "mukerrer": 0, "hatali": 2, "atlanan": 1}
    assert sorted(h["kod"] for h in s["hatalar"]) == ["belge_okunamadi", "ilgisiz_belge"] and s["atlananlar"] == ["okuma.pdf"]
    gelen = istemci.get(f"/api/mukellefler/{m}/belgeler", params={"yon": "gelen"}).json()["belgeler"]
    giden_liste = istemci.get(f"/api/mukellefler/{m}/belgeler", params={"yon": "giden"}).json()["belgeler"]
    earsiv = istemci.get(f"/api/mukellefler/{m}/belgeler", params={"tur": "earsiv"}).json()["belgeler"]
    assert [b["numara"] for b in gelen] == ["ABC2026000000001"] and sorted(b["numara"] for b in giden_liste) == ["ABC2026000000003", "ABC2026000000004"]
    assert [b["numara"] for b in earsiv] == ["ABC2026000000004"] and giden_liste[0]["kaynak_dosya"] == "giden/zarf.xml"
    assert istemci.get(f"/api/mukellefler/{m}/belgeler", params={"yon": "yanlis"}).json()["alan"] == "yon"
    ozet = istemci.get(f"/api/mukellefler/{m}/belgeler/ozet").json()
    assert (ozet["toplam"], ozet["gelen"], ozet["giden"], ozet["tutarsiz"]) == (3, 1, 2, 0) and ozet["gelen_tutar"] == "15432.00"
    bozuk_paket = _yukle(istemci, m, b"PK\x03\x04bozuk", "p.zip")
    assert bozuk_paket.status_code == 400 and bozuk_paket.json()["kod"] == "paket_okunamadi"


def test_baska_mukellefin_belgesi_gorunmez(ortam):
    istemci, m = ortam
    _yukle(istemci, m, fatura_xml())
    diger = istemci.post("/api/mukellefler", json={"unvan": "Diğer Ltd.", "vkn": SATICI_VKN}, headers=BASLIK).json()["id"]
    assert istemci.get(f"/api/mukellefler/{diger}/belgeler").json()["belgeler"] == []
    assert istemci.get(f"/api/mukellefler/{diger}/belgeler/ozet").json()["toplam"] == 0


def test_bos_ve_buyuk_dosya(ortam):
    istemci, m = ortam
    assert _yukle(istemci, m, b"").json()["kod"] == "dosya_bos"
    assert _yukle(istemci, m, b"x" * (21 * 1024 * 1024)).status_code == 413
