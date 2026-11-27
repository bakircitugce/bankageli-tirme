"""
Geçmiş defter uçları (T-20): bayrak kapalıyken 404 ve motor öğrenilenlere bakmaz; yükleme → fiş, tutmayan fiş, öğrenilen cari ve
metin; aynı defter ikinci kez hiçbir şey değiştirmez; örtüşen defter yalnız yeni metni ekler, tarihleri genişletir; okunamayan dosya
açık hata; denetim kaydı; yüklenen defterden sonra gelen faturanın önerisi cariyi geçmişten bulur.
Kırılırsa: aynı defter iki kez sayılır, kapalı özellik öneriyi değiştirir ya da defterde bilinen satıcıya yeni cari açılır.
"""

from __future__ import annotations

from dataclasses import replace

import psycopg
import pytest

from defter_fikstur import ALIS, SATIS, TOPLU_ODEME, Fis, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from ekstre_fikstur import xlsx_bayt
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

BOZUK = Fis("26/09/2026", [("320.09.009", "SAHTE", "A", "10.00", "FT X 26/09 BOZUK CARI"), ("770.01.001", "GİDER", "B", "10.00", "")], toplam_farki="5.00")


def _baslik(ad: str) -> dict[str, str]:
    return {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": ad}


def _mukellef(istemci) -> str:
    return istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]


def _oneri_carisi(istemci, m: str) -> tuple[str, list[str]]:
    sonuc = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(), headers=_baslik("fatura.xml")).json()
    assert sonuc["oneri"] == 1, sonuc
    oneri = istemci.get(f"/api/mukellefler/{m}/belgeler/{sonuc['belgeler'][0]['id']}/oneri").json()
    return next(s["hesap_kodu"] for s in oneri["satirlar"] if s["hesap_kodu"].startswith("320")), [n["kod"] for n in oneri["nedenler"]]


def test_bayrak_kapaliyken(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["defter_ice_aktarma"] is False
        m = _mukellef(istemci)
        assert istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ALIS]), headers=_baslik("defter.xlsx")).status_code == 404
        assert istemci.get(f"/api/mukellefler/{m}/defter/ozet").status_code == 404


def test_yukleme_mukerrer_ortusen_ve_denetim(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, defter_ice_aktarma=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["defter_ice_aktarma"] is True
        m = _mukellef(istemci)
        cevap = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ALIS, SATIS, TOPLU_ODEME, BOZUK]), headers=_baslik("yevmiye_eylul.xlsx"))
        assert cevap.status_code == 200, cevap.text
        s = cevap.json()
        assert (s["mukerrer"], s["fis"], s["tutmayan_fis"], s["cari_hesap"], s["metin"], s["yeni_metin"]) == (False, 4, 1, 2, 3, 3)
        assert [(t["madde"], t["satir"], t["sorunlar"]) for t in s["tutmayanlar"]] == [(4, 45, ["toplam_tutmuyor", "denge_yok"])], "satır = fiş başlığının dosyadaki yeri (4 üst satır + üç fişin 14+13+13 satırı)"
        assert (s["donem_basi"], s["donem_sonu"], s["ozet"]["yukleme_sayisi"], s["ozet"]["cari_hesap"], s["ozet"]["metin"]) == ("2026-09-03", "2026-09-26", 1, 2, 3)
        assert s["ozet"]["son_yukleme"]["kaynak_dosya"] == "yevmiye_eylul.xlsx"
        tekrar = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ALIS, SATIS, TOPLU_ODEME, BOZUK]), headers=_baslik("kopya.xlsx")).json()
        assert (tekrar["mukerrer"], tekrar["yeni_metin"], tekrar["ozet"]["yukleme_sayisi"]) == (True, 0, 1), "aynı defter ikinci kez hiçbir şey değiştirmez"
        # Örtüşen defter (aynı alış Ekim'de yeniden + yeni bir satış): yalnız yeni metin eklenir, eski metnin son tarihi genişler
        ekim = replace(ALIS, tarih="02/10/2026")
        yeni_satis = replace(SATIS, tarih="05/10/2026", satirlar=[("120.01.0002", "BEREKET MARKET", "B", "120.00", "FT ORN2026000000150 05/10 BEREKET MARKET"),
                                              ("600.01", "YURT İÇİ SATIŞ", "A", "100.00", ""), ("391.01.020", "KDV %20", "A", "20.00", "")], aciklama="")
        ortusen = istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ekim, yeni_satis]), headers=_baslik("ekim.xlsx")).json()
        assert (ortusen["mukerrer"], ortusen["metin"], ortusen["yeni_metin"], ortusen["ozet"]["metin"], ortusen["ozet"]["donem_basi"], ortusen["ozet"]["donem_sonu"]) == (
            False, 3, 1, 4, "2026-09-03", "2026-10-05"), "dönem: yüklenen defterlerin ilk ve son fişi"
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT count(*) FROM defter_yuklemeleri").fetchone()[0] == 2
            assert bag.execute("SELECT min(ilk_tarih)::text, max(son_tarih)::text FROM cari_gecmisi WHERE metin = 'YILDIZ YEM SAN'").fetchone() == ("2026-09-03", "2026-10-02")
            assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'defter_yukle'").fetchone()[0] == 2, "mükerrer yükleme kayıt yazmaz"


def test_okunamayan_dosya(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, defter_ice_aktarma=True) as istemci:
        m = _mukellef(istemci)
        csv = istemci.post(f"/api/mukellefler/{m}/defter", content="Tarih;Tutar\n".encode(), headers=_baslik("defter.csv"))
        assert (csv.status_code, csv.json()["kod"]) == (400, "bicim_desteklenmiyor")
        mizan_gibi = istemci.post(f"/api/mukellefler/{m}/defter", content=xlsx_bayt([["HESAP KODU", "HESAP ADI", "BORÇ", "ALACAK"]]), headers=_baslik("m.xlsx"))
        assert (mizan_gibi.status_code, mizan_gibi.json()["kod"], mizan_gibi.json()["neden"]) == (400, "defter_okunamadi", "baslik")
        bos = istemci.post(f"/api/mukellefler/{m}/defter", content=b"", headers=_baslik("bos.xlsx"))
        assert (bos.status_code, bos.json()["kod"]) == (400, "dosya_bos")
        assert istemci.get(f"/api/mukellefler/{m}/defter/ozet").json()["yukleme_sayisi"] == 0


@pytest.mark.parametrize("defter_acik", [True, False])
def test_oneri_cariyi_gecmisten_bulur(bos_veritabani: str, defter_acik: bool):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True, efatura_okuma=True, kayit_onerisi=True, defter_ice_aktarma=defter_acik) as istemci:
        m = _mukellef(istemci)
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=_baslik("mizan.xlsx")).status_code == 200
        if defter_acik:
            assert istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ALIS]), headers=_baslik("defter.xlsx")).status_code == 200
        else:  # bayrak açıkken yüklenmiş, sonra kapatılmış gibi: veri durur ama motor bakmaz
            with psycopg.connect(bos_veritabani) as bag:
                buro = bag.execute("SELECT buro_id FROM mukellefler WHERE id = %s", (m,)).fetchone()[0]
                bag.execute("INSERT INTO cari_gecmisi (buro_id, mukellef_id, kok, hesap_kodu, hesap_adi, metin, ilk_tarih, son_tarih) "
                            "VALUES (%s, %s, '320', '320.03.001', 'CAN AMBALAJ', 'YILDIZ YEM SAN', '2026-09-03', '2026-09-03')", (buro, m))
        cari, nedenler = _oneri_carisi(istemci, m)
        if defter_acik:
            assert cari == "320.03.001" and "cari_gecmis" in nedenler, "defterden öğrenilen cari"
        else:
            assert cari != "320.03.001" and "cari_yeni" in nedenler, "bayrak kapalıyken motor geçmişe bakmaz"
