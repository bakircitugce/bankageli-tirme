"""
NACE listesi: okuma, yükleme (tekrar güvenli), etiket ve arama. Kırılırsa: mükellefe yanlış meslek/sektör etiketi gider ya da
liste yüklenmemişken ekran sessiz boş liste görür.
"""

from __future__ import annotations

from pathlib import Path

import psycopg
import pytest

from uygulama.nace import yukleyici
from uygulama.nace.etiket import etiket
from nace_fikstur import nace_dosyasi
from yardimci import calisan_uygulama, kur

BASLIK = {"X-Istek-Kaynagi": "constat-arayuz"}


def test_dosya_iki_tabloyu_okur(tmp_path: Path):
    veri = yukleyici.oku(nace_dosyasi(tmp_path))
    assert len(veri.guncel) == 5 and len(veri.meslekler) == 3 and len(veri.nace_meslek) == 3
    assert veri.meslekler["D.23"] == ("Tavukçuluk", "D", "GIDA, TARIM")
    assert veri.nace_meslek["96.02.01"][0] == "G.09"


def test_basliksiz_dosya_acik_hata(tmp_path: Path):
    import openpyxl
    kitap = openpyxl.Workbook()
    kitap.active.cell(1, 1, "x")
    yol = tmp_path / "bos.xlsx"
    kitap.save(yol)
    with pytest.raises(yukleyici.NaceOkumaHatasi):
        yukleyici.oku(yol)


def test_yukleme_tekrar_guvenli_ve_etiket(bos_veritabani: str, tmp_path: Path):
    kur(bos_veritabani)
    veri = yukleyici.oku(nace_dosyasi(tmp_path))
    with psycopg.connect(bos_veritabani) as bag:
        with bag.transaction():
            assert yukleyici.yukle(bag, veri, "2026.03") == {"nace": 5, "meslek": 3, "eslesme": 3}
        with bag.transaction():
            assert yukleyici.yukle(bag, veri, "2026.03") == {"nace": 5, "meslek": 3, "eslesme": 3}
        assert bag.execute("SELECT count(*) FROM nace_kodlari").fetchone()[0] == 5
        e = etiket(bag, "46.32.01")
        assert (e["meslek_tanim"], e["sektor_kodu"]) == ("Tavukçuluk", "D")
        assert etiket(bag, "62.01.01")["nace_tanim"] and etiket(bag, "62.01.01")["meslek_kodu"] is None
        assert etiket(bag, "99.99.99")["nace_tanim"] is None and etiket(bag, None)["nace_kodu"] is None


def test_arama_adresi(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.get("/api/nace", params={"ara": "tavuk"}).json() == {"yuklu": False, "kodlar": []}
        with psycopg.connect(bos_veritabani) as bag:
            with bag.transaction():
                yukleyici.yukle(bag, yukleyici.oku(nace_dosyasi(tmp_path)), "2026.03")
        tavuk = istemci.get("/api/nace", params={"ara": "TAVUK"}).json()
        assert tavuk["yuklu"] is True and [k["kod"] for k in tavuk["kodlar"]] == ["46.32.01"]
        assert tavuk["kodlar"][0]["meslek_tanim"] == "Tavukçuluk"
        assert [k["kod"] for k in istemci.get("/api/nace", params={"ara": "96.02"}).json()["kodlar"]] == ["96.02.01"]
        assert istemci.get("/api/nace", params={"ara": ""}).json()["kodlar"] == []
