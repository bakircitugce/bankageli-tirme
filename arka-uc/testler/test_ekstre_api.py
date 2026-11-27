"""
Ekstre uçları: bayrak kapalıyken 404; yükleme (Excel) → ekstre + hareketler, 102 hesabı IBAN'dan; aynı dosya mükerrer; örtüşen
döküm aynı hareketleri yeniden eklemez; eşleşmeyen ekstre saklanır ve elle hesap atanır; verilen hesap kodu önce gelir;
okunamayan ve desteklenmeyen dosya açık hata; liste / özet / tek ekstre; denetim kayıtları; PDF yalnız EKSTRE_PDF bayrağıyla (T-5 b).
Kırılırsa: aynı hareket iki kez muhasebeye girer, ekstre yanlış bankaya bağlanır ya da kapalı özellik çalışır.
"""

from __future__ import annotations

import psycopg
import pytest

import ykb_pdf_fikstur
from efatura_fikstur import MUKELLEF_VKN
from ekstre_fikstur import YKB_IBAN, ZIRAAT_IBAN, halkbank_gibi_csv, maskeye_uyan_iban, mt940_metni, ykb_gibi_xlsx, ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi
from pdf_yazici import pdf_yaz
from yardimci import BASLIK, calisan_uygulama

MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
YOK = "00000000-0000-0000-0000-000000000000"


def _baslik(ad: str) -> dict[str, str]:
    return {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": ad}


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True, ekstre_okuma=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        yield istemci, m


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["ekstre_okuma"] is False
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(), headers=_baslik("e.xlsx")).status_code == 404
        assert istemci.get(f"/api/mukellefler/{m}/ekstreler").status_code == 404


def test_yukleme_eslesme_ve_mukerrer(ortam, bos_veritabani: str):
    istemci, m = ortam
    assert istemci.get("/api/oturum").json()["ozellikler"]["ekstre_okuma"] is True
    cevap = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(), headers=_baslik("ziraat_ekim.xlsx"))
    assert cevap.status_code == 200, cevap.text
    s = cevap.json()
    assert (s["okunan"], s["eklenen"], s["mukerrer"], s["hareket_eklenen"], s["hareket_mukerrer"]) == (1, 1, 0, 3, 0)
    e = s["ekstreler"][0]
    assert (e["hesap_kodu"], e["eslesme_yolu"], e["banka"], e["iban"], e["tutarli"], e["hareket_sayisi"]) == ("102.01.001", "iban", "Ziraat Bankası", ZIRAAT_IBAN, True, 3)
    assert (e["acilis"], e["kapanis"], e["borc_toplami"], e["alacak_toplami"], e["donem_basi"], e["donem_sonu"]) == ("10000.00", "9200.00", "1300.00", "500.00", "2026-10-01", "2026-10-31")
    tek = istemci.get(f"/api/mukellefler/{m}/ekstreler/{e['id']}").json()
    assert [(h["islem_tarihi"], h["tutar"], h["bakiye"], h["eslesme_durumu"]) for h in tek["hareketler"]] == [
        ("2026-10-05", "-1234.56", "8765.44", "bekliyor"), ("2026-10-07", "500.00", "9265.44", "bekliyor"), ("2026-10-12", "-65.44", "9200.00", "bekliyor")]
    # Aynı dosya ikinci kez: ekstre de hareketler de eklenmez
    tekrar = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(), headers=_baslik("ziraat_ekim.xlsx")).json()
    assert (tekrar["eklenen"], tekrar["mukerrer"], tekrar["hareket_eklenen"]) == (0, 1, 0)
    # Örtüşen döküm (aynı üç hareket + bir yeni): yalnız yenisi eklenir
    ek = [("05.10.2026", "F001", "-1.234,56", "8.765,44", "POS ÖDEMESİ"), ("07.10.2026", "F002", "+500,00", "9.265,44", "HAVALE GELEN"),
          ("12.10.2026", "F003", "-65,44", "9.200,00", "EFT ÜCRETİ"), ("15.10.2026", "F004", "-100,00", "9.100,00", "KİRA")]
    ortusen = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(hareketler=ek), headers=_baslik("ziraat_ekim2.xlsx")).json()
    assert (ortusen["eklenen"], ortusen["hareket_eklenen"], ortusen["hareket_mukerrer"]) == (1, 1, 3)
    liste = istemci.get(f"/api/mukellefler/{m}/ekstreler").json()["ekstreler"]
    assert len(liste) == 2 and all(x["hesap_kodu"] == "102.01.001" for x in liste)
    ozet = istemci.get(f"/api/mukellefler/{m}/ekstreler/ozet").json()
    assert (ozet["toplam"], ozet["hesap"], ozet["eslesmemis"], ozet["tutarsiz"], ozet["hareket"], ozet["ilk_gun"], ozet["son_gun"]) == (2, 1, 0, 0, 7, "2026-10-01", "2026-10-31")
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM ekstre_hareketleri").fetchone()[0] == 4, "mükerrer hareket veritabanına girmez"
        assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'ekstre_yukle'").fetchone()[0] == 2


def test_eslesmeyen_ekstre_elle_atanir(ortam):
    istemci, m = ortam
    s = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ykb_gibi_xlsx(), headers=_baslik("ykb.xlsx")).json()
    e = s["ekstreler"][0]
    assert (e["hesap_kodu"], e["eslesme_yolu"], e["banka"], e["iban"]) == ("", "", "Yapı Kredi", YKB_IBAN)
    assert {u["kod"] for u in e["uyarilar"]} >= {"hesap_eslesmedi"}, "planda Yapı Kredi hesabı yok: ekstre saklanır, hesap elle seçilir"
    assert istemci.get(f"/api/mukellefler/{m}/ekstreler/ozet").json()["eslesmemis"] == 1
    yanlis = istemci.post(f"/api/mukellefler/{m}/ekstreler/{e['id']}/hesap", json={"hesap_kodu": "120.01.0001"}, headers=BASLIK)
    assert yanlis.status_code == 400 and yanlis.json()["kod"] == "hesap_gecersiz"
    dogru = istemci.post(f"/api/mukellefler/{m}/ekstreler/{e['id']}/hesap", json={"hesap_kodu": "102.01.002"}, headers=BASLIK).json()
    assert (dogru["hesap_kodu"], dogru["hesap_adi"], dogru["eslesme_yolu"]) == ("102.01.002", "AKBANK T.A.Ş. " + dogru["hesap_adi"].split(" ", 2)[2], "elle")
    assert istemci.post(f"/api/mukellefler/{m}/ekstreler/{YOK}/hesap", json={"hesap_kodu": "102.01.002"}, headers=BASLIK).status_code == 404
    # Yüklerken hesap kodu verilirse eşleme aranmaz
    verilen = istemci.post(f"/api/mukellefler/{m}/ekstreler?hesap_kodu=102.01.005", content=mt940_metni(), headers=_baslik("teb.sta")).json()["ekstreler"][0]
    assert (verilen["hesap_kodu"], verilen["eslesme_yolu"], verilen["bicim"], verilen["okuyucu"]) == ("102.01.005", "elle", "mt940", "mt940/1")
    assert istemci.post(f"/api/mukellefler/{m}/ekstreler?hesap_kodu=999", content=mt940_metni(), headers=_baslik("teb.sta")).json()["kod"] == "hesap_gecersiz"


def test_maskeli_iban_ve_csv(ortam):
    istemci, m = ortam
    iban = maskeye_uyan_iban("TR56000120000123******4455")
    e = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=halkbank_gibi_csv(iban), headers=_baslik("halk.csv")).json()["ekstreler"][0]
    assert (e["hesap_kodu"], e["eslesme_yolu"], e["bicim"], e["acilis"], e["kapanis"]) == ("102.01.003", "iban_maskeli", "csv", None, None)
    assert {u["kod"] for u in e["uyarilar"]} == {"bakiye_yok"} and e["tutarli"] is True


def test_okunamayan_ve_desteklenmeyen(ortam):
    istemci, m = ortam
    bozuk = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=b"Kod;Ad\n100;KASA\n", headers=_baslik("x.csv"))
    assert bozuk.status_code == 400 and (bozuk.json()["kod"], bozuk.json()["neden"], bozuk.json()["dosya"]) == ("ekstre_okunamadi", "baslik", "x.csv")
    xls = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64, headers=_baslik("eski.xls"))
    assert xls.status_code == 400 and xls.json()["kod"] == "bicim_desteklenmiyor" and ".xlsx" in xls.json()["mesaj"]
    assert istemci.post(f"/api/mukellefler/{m}/ekstreler", content=b"", headers=_baslik("bos.csv")).json()["kod"] == "dosya_bos"
    assert istemci.get(f"/api/mukellefler/{m}/ekstreler/{YOK}").status_code == 404
    assert istemci.get(f"/api/mukellefler/{m}/ekstreler").json()["ekstreler"] == [], "hatalı istek hiçbir şey yazmaz"


def test_pdf_bayrak_kapaliyken_okunmaz(ortam):
    istemci, m = ortam
    assert istemci.get("/api/oturum").json()["ozellikler"]["ekstre_pdf"] is False
    cevap = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ykb_pdf_fikstur.belge(), headers=_baslik("hareketler.pdf"))
    assert cevap.status_code == 400 and cevap.json()["kod"] == "bicim_desteklenmiyor"
    assert istemci.get(f"/api/mukellefler/{m}/ekstreler").json()["ekstreler"] == []


def test_pdf_bayrak_acikken_okunur(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, ekstre_okuma=True, ekstre_pdf=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["ekstre_pdf"] is True
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        cevap = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ykb_pdf_fikstur.belge(), headers=_baslik("hareketler.pdf"))
        assert cevap.status_code == 200, cevap.text
        s = cevap.json()
        assert (s["okunan"], s["eklenen"], s["hareket_eklenen"]) == (1, 1, 5)
        e = s["ekstreler"][0]
        assert (e["bicim"], e["okuyucu"], e["banka"], e["iban"], e["tutarli"], e["hareket_sayisi"]) == (
            "pdf", "yapikredi_hesap_hareketleri_pdf/1", "Yapı Kredi", YKB_IBAN, True, 5)
        assert (e["acilis"], e["kapanis"], e["donem_basi"], e["donem_sonu"]) == ("10000.00", "10000.00", "2026-07-01", "2026-09-30")
        assert {u["kod"] for u in e["uyarilar"]} == {"sira_ters_cevrildi", "hesap_eslesmedi"}, "planda Yapı Kredi hesabı yok"
        tek = istemci.get(f"/api/mukellefler/{m}/ekstreler/{e['id']}").json()
        assert [h["tutar"] for h in tek["hareketler"]] == ["-1250.00", "3000.00", "-45.90", "500.00", "-2204.10"], "eskiden yeniye"
        taninmayan = istemci.post(f"/api/mukellefler/{m}/ekstreler", content=pdf_yaz([[(50, 800, "Hesap Ozeti")]]), headers=_baslik("ozet.pdf"))
        assert taninmayan.status_code == 400 and (taninmayan.json()["kod"], taninmayan.json()["neden"]) == ("ekstre_okunamadi", "pdf_taninmadi")
