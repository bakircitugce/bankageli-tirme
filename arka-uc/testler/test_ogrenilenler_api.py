"""
Öğrenilenler ekranının ucu (T-35 deneme): bayrak kapalıyken 404 ve oturumda özellik kapalı; açıkken müşavirin düzeltmesinden öğrenilen
cari eşlemesi (karşı tarafın adıyla) ve KDV dışı vergi hesabı, hesap adlarından gelen tevkifat satırı (kaynak "ad"), banka hareketinin
elle bağlandığı hesap (açıklama kalıbıyla); tevkifat bölümü motorun kullandığı tablo (TEVKIFAT_OGRENME açıksa onaydan öğrenilenle, kapalıyken
yalnız adlardan); her bölüm yalnız kendi özelliği açıkken gövdede; başka mükellefin öğrenileni görünmez; bilinmeyen mükellef 404.
Kırılırsa: ekran programın gerçekte kullanmadığı bir şeyi "öğrenildi" diye gösterir, öğrenileni göstermez ya da kapalı özellik sızar.
"""

from __future__ import annotations

import uuid

import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_xml
from ekstre_fikstur import ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
YAPRAKLAR = [("153.01.001", "TİCARİ MAL A", "300.000,00", "120.000,00"), ("191.01.020", "%20 İNDİRİLECEK KDV", "9.000,00", "9.000,00"),
             ("320.01.001", "YILDIZ YEM SAN. A.Ş.", "50.000,00", "120.000,00"), ("360.01.005", "TEVKİF EDİLEN KDV 5/10", "0,00", "100,00"),
             ("770.01.007", "MUHTELİF GİDERLER", "800,00", "0,00"), ("770.01.024", "ELEKTRİK GİDERLERİ", "5.000,00", "0,00")]
ELEKTRIK = [{"ad": "Elektrik enerjisi", "miktar": "1", "birim": "C62", "fiyat": "1000.00", "kdv": "20"}]
ETV = [{"kod": "4071", "oran": "1", "matrah": "1000.00", "tutar": "10.00", "ad": "ELEKTRİK TÜKETİM VERGİSİ"}]
AYRI = [{"hesap_kodu": "770.01.024", "hesap_adi": "ELEKTRİK GİDERLERİ", "borc": "1000.00", "alacak": "0.00"},
        {"hesap_kodu": "770.01.007", "hesap_adi": "MUHTELİF GİDERLER", "borc": "10.00", "alacak": "0.00"},
        {"hesap_kodu": "191.01.020", "hesap_adi": "%20 İNDİRİLECEK KDV", "borc": "200.00", "alacak": "0.00"},
        {"hesap_kodu": "320.01.001", "hesap_adi": "YILDIZ YEM SAN. A.Ş.", "borc": "0.00", "alacak": "1210.00"}]
# Tevkifat: planın adlarında tevkifat işareti yok (tablo adlardan boş); müşavir 3/10 tevkifatlı faturayı büronun kalıbıyla düzeltir
# (test_tevkifat_ogrenme_api.py ile aynı kalıp): kesinti 360.01.005, sorumlu 191.02.020, matrah 740.01.001 öğrenilir.
TEV_YAPRAKLAR = [("153.01.001", "TİCARİ MAL A", "300.000,00", "120.000,00"), ("191.01.020", "%20 İNDİRİLECEK KDV", "9.000,00", "9.000,00"),
                 ("191.02.020", "%20 İNDİRİLECEK KDV (2)", "100,00", "100,00"), ("320.01.001", "YILDIZ YEM SAN. A.Ş.", "50.000,00", "120.000,00"),
                 ("360.01.005", "ÖDENECEK KDV A", "500,00", "500,00"), ("360.01.006", "ÖDENECEK KDV B", "900,00", "900,00"),
                 ("740.01.001", "DEMİR ÇELİK", "1.000,00", "0,00")]
DEMIR = [{"ad": "İnşaat demiri", "miktar": "10", "birim": "C62", "fiyat": "100.00", "kdv": "20"}]
TEV_DUZELTME = [{"hesap_kodu": "740.01.001", "hesap_adi": "DEMİR ÇELİK", "borc": "1000.00", "alacak": "0.00"},
                {"hesap_kodu": "191.01.020", "hesap_adi": "%20 İNDİRİLECEK KDV", "borc": "140.00", "alacak": "0.00"},
                {"hesap_kodu": "191.02.020", "hesap_adi": "%20 İNDİRİLECEK KDV (2)", "borc": "60.00", "alacak": "0.00"},
                {"hesap_kodu": "360.01.005", "hesap_adi": "ÖDENECEK KDV A", "borc": "0.00", "alacak": "60.00"},
                {"hesap_kodu": "320.01.001", "hesap_adi": "YILDIZ YEM SAN. A.Ş.", "borc": "0.00", "alacak": "1140.00"}]
HEPSI = {"ogrenilenler": True, "efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True,
         "tevkifat_tablosu": True, "tevkifat_ogrenme": True, "vergi_ogrenme": True, "ekstre_okuma": True, "banka_eslestirme": True, "banka_karsi_hesap": True}


def _mukellef(istemci, kitap: bytes) -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=kitap, headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    return m


def test_bayrak_kapaliyken_404(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, onay_kuyrugu=True, mizan_ice_aktarma=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["ogrenilenler"] is False
        m = _mukellef(istemci, mizan_calisma_kitabi())
        assert istemci.get(f"/api/mukellefler/{m}/ogrenilenler").status_code == 404


def test_duzeltmeden_ogrenilen_cari_vergi_ve_adlardan_tevkifat(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **HEPSI) as istemci:
        m = _mukellef(istemci, mizan_calisma_kitabi(YAPRAKLAR, donem="01/01/2026 - 30/09/2026"))
        bos = istemci.get(f"/api/mukellefler/{m}/ogrenilenler").json()
        assert (bos["cariler"], bos["vergi"]) == ([], []), "henüz karar yok: öğrenilen yok"
        assert [(s["rol"], s["anahtar"], s["hesap_kodu"], s["kaynak"]) for s in bos["tevkifat"]] == [("kesinti", "50", "360.01.005", "ad")]
        assert bos["banka"] == {"kararlar": [], "karar_sayisi": 0, "defter_kalibi": 0}
        assert istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara="ELK2026000000001", kalemler=ELEKTRIK, diger_vergiler=ETV),
                            headers={**HAM, "X-Dosya-Adi": "f.xml"}).json()["oneri"] == 1
        oneri = istemci.get("/api/onay/kuyruk").json()["oneriler"][0]
        assert istemci.post(f"/api/onay/{oneri['id']}/duzelt", json={"satirlar": AYRI}, headers=BASLIK).status_code == 200
        sonra = istemci.get(f"/api/mukellefler/{m}/ogrenilenler").json()
        assert [(c["karsi_taraf_kimlik"], c["karsi_taraf_unvan"], c["kok"], c["hesap_kodu"], c["kaynak"]) for c in sonra["cariler"]] == [
            (SATICI_VKN, "Yıldız Yem San. A.Ş.", "320", "320.01.001", "duzeltme")]
        assert [(v["tur"], v["tur_adi"], v["hesap_kodu"], v["ana"], v["kaynak"]) for v in sonra["vergi"]] == [
            ("4071", "ELEKTRİK TÜKETİM VERGİSİ", "770.01.007", False, "onay")], "türün adı faturadan (resmî listede 4071 yok)"
        diger = istemci.post("/api/mukellefler", json={"unvan": "Başka Ltd.", "vkn": BASKA_VKN}, headers=BASLIK).json()["id"]
        dg = istemci.get(f"/api/mukellefler/{diger}/ogrenilenler").json()
        assert (dg["cariler"], dg["vergi"]) == ([], []), "başka mükellefin öğrenileni görünmez"
        assert istemci.get(f"/api/mukellefler/{uuid.uuid4()}/ogrenilenler").status_code == 404


@pytest.mark.parametrize("acik", [True, False])
def test_tevkifat_bolumu_motorun_tablosu(bos_veritabani: str, acik: bool):
    with calisan_uygulama(bos_veritabani, **{**HEPSI, "tevkifat_ogrenme": acik}) as istemci:
        m = _mukellef(istemci, mizan_calisma_kitabi(TEV_YAPRAKLAR, donem="01/01/2026 - 30/09/2026"))
        assert istemci.get(f"/api/mukellefler/{m}/ogrenilenler").json()["tevkifat"] == [], "ön koşul: adlarda tevkifat işareti yok"
        cevap = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara="TEV2026000000001", kalemler=DEMIR,
                             tevkifat={"kod": "625", "oran": "30"}), headers={**HAM, "X-Dosya-Adi": "f.xml"})
        assert cevap.status_code == 200 and cevap.json()["oneri"] == 1, cevap.text
        oneri = istemci.get("/api/onay/kuyruk").json()["oneriler"][0]
        assert istemci.post(f"/api/onay/{oneri['id']}/duzelt", json={"satirlar": TEV_DUZELTME}, headers=BASLIK).status_code == 200
        tevkifat = istemci.get(f"/api/mukellefler/{m}/ogrenilenler").json()["tevkifat"]
        beklenen = [("kesinti", "30", "360.01.005", "onay"), ("sorumlu", "20", "191.02.020", "onay"), ("matrah", "625", "740.01.001", "onay")]
        assert [(s["rol"], s["anahtar"], s["hesap_kodu"], s["kaynak"]) for s in tevkifat] == (beklenen if acik else []), \
            "öğrenme açıkken motorun kullandığı tablo; kapalıyken motor öğrenileni kullanmaz, ekran da göstermez"


def test_bankada_elle_baglanan_hesap_kalibiyla(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **HEPSI) as istemci:
        m = _mukellef(istemci, mizan_calisma_kitabi())
        hareketler = [("07.10.2026", "F1", "-3.000,00", "17.000,00", "GIDEN EFT SGK PRIM ODEMESI 0012")]
        assert istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(devir="20.000,00", hareketler=hareketler),
                            headers={**HAM, "X-Dosya-Adi": "ekim.xlsx"}).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).status_code == 200
        e = istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"][0]
        cevap = istemci.post(f"/api/mukellefler/{m}/hareketler/{e['hareket_id']}/esle", json={"tur": "hesap", "belge_ids": [], "hesap_kodu": "100.01.001"},
                             headers=BASLIK)
        assert cevap.status_code == 200, cevap.text
        banka = istemci.get(f"/api/mukellefler/{m}/ogrenilenler").json()["banka"]
        assert (banka["karar_sayisi"], [k["hesap_kodu"] for k in banka["kararlar"]]) == (1, ["100.01.001"])
        assert "SGK PRIM ODEMESI" in banka["kararlar"][0]["metin"], "açıklama kalıbı (rakamlar ve işlem kelimesi temizlenmiş)"


def test_bolum_yalniz_kendi_ozelligi_acikken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, ogrenilenler=True, onay_kuyrugu=True, mizan_ice_aktarma=True) as istemci:
        m = _mukellef(istemci, mizan_calisma_kitabi())
        assert istemci.get(f"/api/mukellefler/{m}/ogrenilenler").json() == {"cariler": []}
