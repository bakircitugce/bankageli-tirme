"""
Göç düzeni (gerçek PostgreSQL). Kırılırsa: değiştirilmiş ya da eksik göçle uygulama sessizce açılır (fail-closed bozulur)
ya da göçler yanlış sırayla uygulanır.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import psycopg
import pytest

from uygulama import goc

GERCEK = goc.GOC_DIZINI


def _kopyala(hedef: Path, kac: int = 1) -> Path:
    hedef.mkdir(exist_ok=True)
    for yol in sorted(GERCEK.glob("*.sql"))[:kac]:
        shutil.copy(yol, hedef / yol.name)
    return hedef


def test_gercek_gocler_siralidir():
    goclar = goc.goclari_oku()
    assert goclar and goclar[0].surum == 1
    assert [g.surum for g in goclar] == list(range(1, len(goclar) + 1))


def test_bosluklu_numara_acik_hata(tmp_path: Path):
    (tmp_path / "0001_a.sql").write_text("SELECT 1;", encoding="utf-8")
    (tmp_path / "0003_b.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(goc.GocHatasi, match="sıralı değil"):
        goc.goclari_oku(tmp_path)


def test_gecersiz_dosya_adi_acik_hata(tmp_path: Path):
    (tmp_path / "ilk.sql").write_text("SELECT 1;", encoding="utf-8")
    with pytest.raises(goc.GocHatasi, match="geçersiz göç dosyası adı"):
        goc.goclari_oku(tmp_path)


def test_ozet_satir_sonundan_bagimsiz(tmp_path: Path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir(); b.mkdir()
    (a / "0001_x.sql").write_bytes(b"SELECT 1;\nSELECT 2;\n")
    (b / "0001_x.sql").write_bytes(b"\xef\xbb\xbfSELECT 1;\r\nSELECT 2;\r\n")
    assert goc.goclari_oku(a)[0].ozet == goc.goclari_oku(b)[0].ozet


def test_uygula_sonra_denetle(bos_veritabani: str):
    """Gerçek göçler boş veritabanına uygulanır; denetim aynı sürümü döner; kayıt tablosu doludur."""
    surum = goc.uygula(bos_veritabani)
    assert surum >= 1
    assert goc.denetle(bos_veritabani) == surum
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM sema_gocleri").fetchone()[0] == surum
        assert bag.execute("SELECT count(*) FROM kurulum").fetchone()[0] == 2


def test_kurulmamis_sema_acilisi_durdurur(bos_veritabani: str):
    with pytest.raises(goc.GocHatasi, match="kurulmamış"):
        goc.denetle(bos_veritabani)


def test_degistirilmis_goc_acilisi_durdurur(bos_veritabani: str, tmp_path: Path):
    dizin = _kopyala(tmp_path / "gocler")
    goc.uygula(bos_veritabani, dizin)
    dosya = next(dizin.glob("0001_*.sql"))
    dosya.write_text(dosya.read_text(encoding="utf-8") + "\n-- sonradan eklendi\n", encoding="utf-8")
    with pytest.raises(goc.GocHatasi, match="değiştirilmiş"):
        goc.denetle(bos_veritabani, dizin)
    with pytest.raises(goc.GocHatasi, match="değiştirilmiş"):
        goc.uygula(bos_veritabani, dizin)


def test_uygulanmamis_goc_denetlemede_yakalanir(bos_veritabani: str, tmp_path: Path):
    dizin = _kopyala(tmp_path / "gocler")
    goc.uygula(bos_veritabani, dizin)
    (dizin / "0002_yeni.sql").write_text("CREATE TABLE deneme (a int);", encoding="utf-8")
    with pytest.raises(goc.GocHatasi, match="uygulanmamış göç"):
        goc.denetle(bos_veritabani, dizin)
    assert goc.uygula(bos_veritabani, dizin) == 2
    assert goc.denetle(bos_veritabani, dizin) == 2


def test_silinmis_goc_dosyasi_acilisi_durdurur(bos_veritabani: str, tmp_path: Path):
    dizin = _kopyala(tmp_path / "gocler")
    (dizin / "0002_yeni.sql").write_text("CREATE TABLE deneme (a int);", encoding="utf-8")
    goc.uygula(bos_veritabani, dizin)
    (dizin / "0002_yeni.sql").unlink()
    with pytest.raises(goc.GocHatasi, match="dosyası olmayan göç"):
        goc.denetle(bos_veritabani, dizin)


def test_bozuk_goc_iz_birakmaz(bos_veritabani: str, tmp_path: Path):
    """Hatalı SQL'li göç uygulanmaz ve kayda geçmez; sonraki düzeltme temiz başlar."""
    dizin = _kopyala(tmp_path / "gocler")
    (dizin / "0002_bozuk.sql").write_text("CREATE TABLE deneme (a int); BU SQL DEGIL;", encoding="utf-8")
    with pytest.raises(goc.GocHatasi, match="0002_bozuk.sql uygulanamadı"):
        goc.uygula(bos_veritabani, dizin)
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT max(surum) FROM sema_gocleri").fetchone()[0] == 1
        assert bag.execute("SELECT to_regclass('deneme') IS NULL").fetchone()[0] is True
