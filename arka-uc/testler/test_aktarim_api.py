"""
Luca aktarım uçları (T-8): bayrak kapalıyken 404; bekleyen kayıtlardan dosya hazırlanır, indirilir (xlsx, ek), aynı kayıt ikinci
dosyaya girmez; iptal kayıtları serbest bırakır; "Luca'ya aldım" kayıtları aktarıldı yapar, ikinci karar 409; aktarılmış kaydın ters
kaydı sonraki dosyaya girer; fiş tarihi olmayan kayıt aktarılmaz (tarihsiz); dosya doğrulanamazsa hiçbir şey yazılmaz (500);
denetim kayıtları. Kırılırsa: aynı kayıt Luca'ya iki kez gider, iptal edilen dosyanın kayıtları kaybolur ya da yanlış dosya üretilir.
"""

from __future__ import annotations

import io

import openpyxl
import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.aktarim import luca
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True}


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, luca_aktarim=True, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
        for numara, tarih in (("ABC2026000000001", "2026-08-10"), ("ABC2026000000002", "2026-08-12")):
            sonuc = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih=tarih), headers=HAM).json()
            oneri = next(o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == sonuc["belgeler"][0]["id"])
            assert istemci.post(f"/api/onay/{oneri['id']}/onayla", headers=BASLIK).status_code == 200
        yield istemci, m


def _durum(istemci, m: str) -> dict:
    return istemci.get(f"/api/mukellefler/{m}/aktarim").json()


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["luca_aktarim"] is False
        m = istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        assert istemci.get(f"/api/mukellefler/{m}/aktarim").status_code == 404
        assert istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK).status_code == 404


def test_hazirla_indir_iptal_onayla(ortam, bos_veritabani: str):
    istemci, m = ortam
    assert (_durum(istemci, m)["bekleyen"], _durum(istemci, m)["tarihsiz"]) == (2, 0)
    cevap = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK)
    assert cevap.status_code == 200, cevap.text
    a = cevap.json()["aktarimlar"][0]
    assert (a["durum"], a["kayit_sayisi"], a["ilk_fis_tarihi"], a["son_fis_tarihi"], cevap.json()["bekleyen"]) == ("hazir", 2, "2026-08-10", "2026-08-12", 0)
    assert a["borc_toplami"] == a["alacak_toplami"] and a["satir_sayisi"] >= 4 and a["dosya_adi"] == "luca_fis_2026-08-10_2026-08-12_2_kayit.xlsx"
    dosya = istemci.get(f"/api/mukellefler/{m}/aktarim/{a['id']}/dosya")
    assert dosya.status_code == 200 and dosya.headers["content-type"].startswith("application/vnd.openxmlformats")
    assert 'attachment; filename="luca_fis_2026-08-10_2026-08-12_2_kayit.xlsx"' == dosya.headers["content-disposition"]
    sayfa = openpyxl.load_workbook(io.BytesIO(dosya.content)).worksheets[0]
    assert [h.value for h in sayfa[1]] == list(luca.SUTUNLAR) and sayfa.max_row == a["satir_sayisi"] + 1
    ikinci = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK)
    assert (ikinci.status_code, ikinci.json()["kod"]) == (409, "aktarilacak_kayit_yok"), "hazır dosyadaki kayıt ikinci dosyaya girmez"
    iptal = istemci.post(f"/api/mukellefler/{m}/aktarim/{a['id']}/iptal", json={"gerekce": "yanlış dönem"}, headers=BASLIK).json()
    assert (iptal["aktarimlar"][0]["durum"], iptal["aktarimlar"][0]["gerekce"], iptal["bekleyen"]) == ("iptal", "yanlış dönem", 2), "iptal kayıtları serbest bırakır"
    b = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK).json()["aktarimlar"][0]
    onay = istemci.post(f"/api/mukellefler/{m}/aktarim/{b['id']}/onayla", headers=BASLIK)
    assert onay.status_code == 200 and onay.json()["aktarimlar"][0]["durum"] == "aktarildi"
    tekrar = istemci.post(f"/api/mukellefler/{m}/aktarim/{b['id']}/onayla", headers=BASLIK)
    assert (tekrar.status_code, tekrar.json()["kod"]) == (409, "aktarim_kapandi")
    assert istemci.post(f"/api/mukellefler/{m}/aktarim/{a['id']}/iptal", json={"gerekce": "ikinci kez"}, headers=BASLIK).json()["kod"] == "aktarim_kapandi"
    kayitlar = istemci.get("/api/onay/kayitlar").json()["kayitlar"]
    assert {k["aktarim_durumu"] for k in kayitlar} == {"aktarildi"}
    # Aktarılmış kaydın düzeltmesi: ters kayıt bekler, sonraki dosyaya girer
    assert istemci.post(f"/api/onay/kayitlar/{kayitlar[0]['id']}/ters", json={"gerekce": "yanlış hesap"}, headers=BASLIK).status_code == 200
    assert _durum(istemci, m)["bekleyen"] == 1
    c = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK).json()["aktarimlar"][0]
    sayfa = openpyxl.load_workbook(io.BytesIO(istemci.get(f"/api/mukellefler/{m}/aktarim/{c['id']}/dosya").content)).worksheets[0]
    assert c["kayit_sayisi"] == 1 and str(sayfa.cell(row=2, column=3).value).startswith("Ters kayıt: ")
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT islem, count(*) FROM denetim_kaydi WHERE islem LIKE 'aktarim_%' GROUP BY islem ORDER BY islem").fetchall() == [
            ("aktarim_hazirla", 3), ("aktarim_iptal", 1), ("aktarim_onayla", 1)]


def test_tarihsiz_kayit_aktarilmaz(ortam, bos_veritabani: str):
    istemci, m = ortam
    with psycopg.connect(bos_veritabani) as bag:  # T-17 öncesi onaylanmış kayıt gibi: fiş tarihi yok
        bag.execute("UPDATE kayitlar SET fis_tarihi = NULL WHERE id = (SELECT id FROM kayitlar ORDER BY olusturuldu LIMIT 1)")
    assert (_durum(istemci, m)["bekleyen"], _durum(istemci, m)["tarihsiz"]) == (1, 1)
    a = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK).json()["aktarimlar"][0]
    assert a["kayit_sayisi"] == 1, "tarihsiz kayıt dosyaya girmez"


def test_dogrulanamayan_dosya_yazilmaz(ortam, bos_veritabani: str, monkeypatch: pytest.MonkeyPatch):
    istemci, m = ortam
    gercek = luca.dosya_yaz
    monkeypatch.setattr(luca, "dosya_yaz", lambda satirlar: gercek([*satirlar[:-1], luca.AktarimSatiri(**{**satirlar[-1].__dict__, "alacak": satirlar[-1].alacak + 1})]))
    cevap = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK)
    assert (cevap.status_code, cevap.json()["kod"]) == (500, "aktarim_dogrulanamadi")
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM aktarimlar").fetchone()[0] == 0, "doğrulanamayan dosya saklanmaz, kayıtlar bağlanmaz"
    assert _durum(istemci, m)["bekleyen"] == 2
