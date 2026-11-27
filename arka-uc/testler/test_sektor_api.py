"""
Mükellefin faaliyet kodları (T-28; K-48 a) ve sektöre göre öneri uçtan uca: kartta ana + yan NACE kodları (her biri listede; tekrar ve
ana kodun kendisi atılır), POST …/faaliyet değiştirince onay bekleyen öneriler yeni faaliyet bilgisiyle yeniden üretilir, denetim
kaydı yazılır. Bayrak SEKTOR_SINIFLANDIRMA kapalıyken uç 404, kartta yan kod alanı yok, oluşturmada alan işlenmez, öneri eskisi gibi.
Kırılırsa: listede olmayan kod karta girer; faaliyet değiştiği hâlde bekleyen öneri eski hesabı taşır; ya da kapalı özellik gövdede görünür.
"""

from __future__ import annotations

from pathlib import Path

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from nace_fikstur import nace_dosyasi
from uygulama.nace import yukleyici
from yardimci import BASLIK, calisan_uygulama

BAYRAKLAR = {"mizan_ice_aktarma": True, "efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True}
BILGISAYAR = [{"ad": "Dizüstü bilgisayar", "miktar": "1", "birim": "C62", "fiyat": "1000.00", "kdv": "20"}]


def _nace_yukle(adres: str, dizin: Path) -> None:
    with psycopg.connect(adres) as bag:
        with bag.transaction():
            yukleyici.yukle(bag, yukleyici.oku(nace_dosyasi(dizin)), "2026.03")


def _olustur(istemci, **ek):
    return istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN, "nace_kodu": "46.32.01", **ek}, headers=BASLIK)


def _ana_hesap(istemci, m: str, belge_id: str) -> tuple[str, str]:
    o = istemci.get(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri").json()
    ana = [s["hesap_kodu"] for s in o["satirlar"] if s["borc"] != "0.00" and not s["hesap_kodu"].startswith(("191", "320"))]
    assert len(ana) == 1, o["satirlar"]
    return ana[0], o["kaynak"]


def test_bayrak_kapaliyken_uc_yok_alan_yok(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        _nace_yukle(bos_veritabani, tmp_path)
        kart = _olustur(istemci, nace_kodu="62.01.01", yan_nace_kodlari=["46.32.01"]).json()
        assert "yan_nace_kodlari" not in kart and "yan_etiketler" not in kart, "kapalıyken gövdede alan yok (kural 8)"
        yukleme = istemci.post(f"/api/mukellefler/{kart['id']}/belgeler", content=fatura_xml(kalemler=[{**BILGISAYAR[0], "ad": "Veri seti"}]),
                               headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}).json()
        assert _ana_hesap(istemci, kart["id"], yukleme["belgeler"][0]["id"]) == ("770", "varsayilan"), "kapalıyken hizmet firmasında da eskisi gibi gider"
        assert all("yan_nace_kodlari" not in k for k in istemci.get("/api/mukellefler").json()["mukellefler"])
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT yan_nace_kodlari FROM mukellefler").fetchone()[0] == [], "kapalıyken alan işlenmez"
        cevap = istemci.post(f"/api/mukellefler/{kart['id']}/faaliyet", json={"nace_kodu": "62.01.01"}, headers=BASLIK)
        assert cevap.status_code == 404
        assert istemci.get("/api/oturum").json()["ozellikler"]["sektor_siniflandirma"] is False


def test_yan_kodlar_listede_olmali_tekrar_ve_ana_kod_atilir(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani, sektor_siniflandirma=True, **BAYRAKLAR) as istemci:
        _nace_yukle(bos_veritabani, tmp_path)
        hatali = _olustur(istemci, yan_nace_kodlari=["62.01.01", "99.99.99"])
        assert hatali.status_code == 400 and (hatali.json()["kod"], hatali.json()["alan"]) == ("nace_bulunamadi", "yan_nace_kodlari")
        assert _olustur(istemci, yan_nace_kodlari=[f"62.01.{i:02d}" for i in range(11)]).status_code == 422, "en çok 10 yan kod"
        kart = _olustur(istemci, yan_nace_kodlari=["62.01.01", " 62.01.01 ", "46.32.01", ""]).json()
        assert kart["yan_nace_kodlari"] == ["62.01.01"], "tekrar, boş ve ana kodun kendisi atılır"
        assert kart["yan_etiketler"][0]["nace_tanim"] == "Bilgisayar programlama faaliyetleri"
        assert istemci.get("/api/oturum").json()["ozellikler"]["sektor_siniflandirma"] is True
        with psycopg.connect(bos_veritabani) as bag:
            ayrinti = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'mukellef_olustur'").fetchone()[0]
        assert ayrinti["yan_nace_kodlari"] == ["62.01.01"]


def test_faaliyet_degisince_bekleyen_oneri_yenilenir(bos_veritabani: str, tmp_path: Path):
    """Ticaret firması (46.32.01) bilgisayar alıyor: demirbaş. Yan faaliyet bilgisayar işi (62.01.01) eklenince bilgisayar faaliyet
    konusuna girer; ana kod ticaret olduğundan alış ticari mal (153) olur — bekleyen öneri kendiliğinden yenilenir."""
    with calisan_uygulama(bos_veritabani, sektor_siniflandirma=True, **BAYRAKLAR) as istemci:
        _nace_yukle(bos_veritabani, tmp_path)
        m = _olustur(istemci).json()["id"]
        yukleme = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(kalemler=BILGISAYAR),
                               headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}).json()
        belge_id = yukleme["belgeler"][0]["id"]
        assert _ana_hesap(istemci, m, belge_id) == ("255", "kelime"), "faaliyet konusu dışında: demirbaş"
        cevap = istemci.post(f"/api/mukellefler/{m}/faaliyet", json={"nace_kodu": "46.32.01", "yan_nace_kodlari": ["62.01.01"]}, headers=BASLIK)
        assert cevap.status_code == 200, cevap.text
        assert cevap.json()["yenilenen_oneri"] == 1 and cevap.json()["yan_nace_kodlari"] == ["62.01.01"]
        assert _ana_hesap(istemci, m, belge_id) == ("153", "sektor"), "yan faaliyetin tanımı da faaliyet konusu"
        with psycopg.connect(bos_veritabani) as bag:
            kayitlar = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'mukellef_faaliyet'").fetchall()
        assert len(kayitlar) == 1 and kayitlar[0][0]["onceki"] == {"nace_kodu": "46.32.01", "yan_nace_kodlari": []}
        assert kayitlar[0][0]["yenilenen_oneri"] == 1
        ayni = istemci.post(f"/api/mukellefler/{m}/faaliyet", json={"nace_kodu": "46.32.01", "yan_nace_kodlari": ["62.01.01"]}, headers=BASLIK)
        assert ayni.json()["yenilenen_oneri"] == 0, "değişmeyen faaliyet öneriyi yenilemez"
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'mukellef_faaliyet'").fetchone()[0] == 1
        hatali = istemci.post(f"/api/mukellefler/{m}/faaliyet", json={"nace_kodu": "99.99.99"}, headers=BASLIK)
        assert hatali.status_code == 400 and hatali.json()["alan"] == "nace_kodu"


@pytest.mark.parametrize("kod", ["62.01.01"])
def test_ana_kod_degisince_hizmet_firmasinda_bilgisayar_demirbas_kalir(bos_veritabani: str, tmp_path: Path, kod: str):
    """Ana kod hizmet (62.01.01) olunca bilgisayar faaliyet tanımıyla örtüşse de demirbaş kalır: o malı satmıyor (K-49 b)."""
    with calisan_uygulama(bos_veritabani, sektor_siniflandirma=True, **BAYRAKLAR) as istemci:
        _nace_yukle(bos_veritabani, tmp_path)
        m = _olustur(istemci, nace_kodu=kod).json()["id"]
        yukleme = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(kalemler=BILGISAYAR),
                               headers={**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}).json()
        assert _ana_hesap(istemci, m, yukleme["belgeler"][0]["id"]) == ("255", "kelime")
