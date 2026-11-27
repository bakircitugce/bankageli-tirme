"""
Sınırlı uygulama hesabı (T-12 b): kurulum adımı hesabı açar; hesap süper kullanıcı değildir, yalıtımı atlayamaz, tablo sahibi
değildir. Yalıtım bu hesapta gerçekten çalışır (büro bağlamı yokken hiçbir satır; başka büronun satırı görünmez ve yazılamaz) — süper
hesapta çalışmaz, test ikisini yan yana gösterir. Hesap şemayı değiştiremez, yalıtımı kapatamaz, tabloyu boşaltamaz, kendine yetki
veremez; denetim kaydına yalnız ekler; göç kayıtlarını yalnız okur. Kurulum yinelenince yeni tablo da yetkilenir ve şifre güncellenir.
Uygulama SINIRLI_HESAP_ZORUNLU açıkken sınırsız hesapla açılmaz (hata metni şifre taşımaz), kapalıyken uyarıyla açılır.
Kırılırsa: uygulama süper hesapla çalışır ve satır bazlı yalıtım sessizce devre dışı kalır (tek koruma koddaki süzgeç olur); denetim
kaydı silinebilir; yeni göçün tablosuna uygulama erişemez; paket yanlış hesapla açılır ve kimse fark etmez.
"""

from __future__ import annotations

import logging

import psycopg
import pytest
from fastapi.testclient import TestClient
from psycopg import sql

from uygulama import uygulama_hesabi
from uygulama.ana import AcilisHatasi, uygulama_olustur
from uygulama.ayarlar import Ayarlar, ayarlari_oku
from uygulama.yalitim import buro_ayarla
from yardimci import UYGULAMA_HESABI, UYGULAMA_SIFRESI, kur, uygulama_adresi

YETKISIZ = psycopg.errors.InsufficientPrivilege


def _unvanlar(bag: psycopg.Connection) -> list[str]:
    return [s[0] for s in bag.execute("SELECT unvan FROM mukellefler ORDER BY unvan").fetchall()]


def _iki_buro(url: str) -> tuple[str, str]:
    with psycopg.connect(url) as sahip:
        a = sahip.execute("INSERT INTO burolar (ad) VALUES ('A Bürosu') RETURNING id").fetchone()[0]
        b = sahip.execute("INSERT INTO burolar (ad) VALUES ('B Bürosu') RETURNING id").fetchone()[0]
        sahip.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'A Ltd', '1111111111'), (%s, 'B Ltd', '2222222222')", (a, b))
        assert _unvanlar(sahip) == ["A Ltd", "B Ltd"], "süper hesap politikayı atlar: bağlam yokken iki büronun satırı da görünür"
        assert uygulama_hesabi.sinirsiz_nedeni(sahip) == "süper kullanıcı"
    return str(a), str(b)


def test_hesap_sinirli_ve_yalitim_bu_hesapta_gercekten_calisir(bos_veritabani: str):
    kur(bos_veritabani)
    a, b = _iki_buro(bos_veritabani)
    with psycopg.connect(uygulama_adresi(bos_veritabani)) as bag:
        assert uygulama_hesabi.sinirsiz_nedeni(bag) is None
        nitelik = bag.execute("SELECT rolname, rolsuper, rolbypassrls, rolcreatedb, rolcreaterole, rolreplication FROM pg_roles "
                              "WHERE rolname = current_user").fetchone()
        assert nitelik == (UYGULAMA_HESABI, False, False, False, False, False)
        with bag.transaction():
            assert _unvanlar(bag) == [], "büro bağlamı yokken hiçbir satır görünmez (fail-closed)"
        with bag.transaction():
            buro_ayarla(bag, a)
            assert _unvanlar(bag) == ["A Ltd"], "yalnız kendi bürosu"
            assert bag.execute("UPDATE mukellefler SET unvan = 'Ele geçti' WHERE vkn = '2222222222'").rowcount == 0
            assert bag.execute("DELETE FROM mukellefler WHERE vkn = '2222222222'").rowcount == 0
            with pytest.raises(YETKISIZ), bag.transaction():
                bag.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'Sahte', '3333333333')", (b,))
    with psycopg.connect(bos_veritabani) as sahip:
        assert _unvanlar(sahip) == ["A Ltd", "B Ltd"], "başka büronun satırı değişmedi, silinmedi"


def test_hesap_semayi_degistiremez_yalitimi_kapatamaz_kendine_yetki_veremez(bos_veritabani: str):
    kur(bos_veritabani)
    with psycopg.connect(uygulama_adresi(bos_veritabani), autocommit=True) as bag:
        for komut in ("CREATE TABLE yeni_tablo (x int)", "DROP TABLE mukellefler", "TRUNCATE mukellefler",
                      "ALTER TABLE mukellefler DISABLE ROW LEVEL SECURITY", "ALTER TABLE mukellefler NO FORCE ROW LEVEL SECURITY",
                      "DROP POLICY buro_yalitimi ON mukellefler", "ALTER TABLE denetim_kaydi DISABLE TRIGGER denetim_degismez",
                      "CREATE ROLE baska_hesap", f"ALTER ROLE {UYGULAMA_HESABI} SUPERUSER", f"ALTER ROLE {UYGULAMA_HESABI} BYPASSRLS",
                      f"SET ROLE {uygulama_hesabi.hesap_adi(bos_veritabani)}", "COPY mukellefler TO PROGRAM 'cat'"):
            with pytest.raises(YETKISIZ):
                bag.execute(komut)  # type: ignore[arg-type]
        assert uygulama_hesabi.sinirsiz_nedeni(bag) is None


def test_denetim_kaydina_yalniz_eklenir_goc_kayitlari_yalniz_okunur(bos_veritabani: str):
    kur(bos_veritabani)
    with psycopg.connect(uygulama_adresi(bos_veritabani), autocommit=True) as bag:
        once = bag.execute("SELECT count(*) FROM denetim_kaydi").fetchone()[0]
        bag.execute("INSERT INTO denetim_kaydi (kim, islem, hedef) VALUES ('deneme', 'deneme', 'x')")
        for komut in ("UPDATE denetim_kaydi SET kim = 'başkası'", "DELETE FROM denetim_kaydi", "TRUNCATE denetim_kaydi"):
            with pytest.raises(YETKISIZ):
                bag.execute(komut)  # type: ignore[arg-type]
        assert bag.execute("SELECT count(*) FROM denetim_kaydi").fetchone()[0] == once + 1
        assert bag.execute("SELECT count(*) FROM sema_gocleri").fetchone()[0] >= 14
        for komut in ("INSERT INTO sema_gocleri (surum, ad, ozet) VALUES (9999, 'sahte', 'x')", "UPDATE sema_gocleri SET ozet = 'x'",
                      "DELETE FROM sema_gocleri"):
            with pytest.raises(YETKISIZ):
                bag.execute(komut)  # type: ignore[arg-type]


def test_kurulum_yinelenince_yeni_tablo_yetkilenir_ve_sifre_guncellenir(bos_veritabani: str):
    kur(bos_veritabani)
    with psycopg.connect(bos_veritabani, autocommit=True) as sahip:
        sahip.execute("CREATE TABLE sonradan_gelen (x int)")  # yeni göçün tablosu gibi
    with psycopg.connect(uygulama_adresi(bos_veritabani), autocommit=True) as bag, pytest.raises(YETKISIZ):
        bag.execute("SELECT * FROM sonradan_gelen")
    with psycopg.connect(bos_veritabani, autocommit=True) as sahip:  # elle verilmiş fazla yetki: kurulum geri alır
        sahip.execute(sql.SQL("GRANT TRUNCATE ON mukellefler TO {}").format(sql.Identifier(UYGULAMA_HESABI)))
    kur(bos_veritabani)
    with psycopg.connect(uygulama_adresi(bos_veritabani), autocommit=True) as bag:
        assert bag.execute("SELECT count(*) FROM sonradan_gelen").fetchone()[0] == 0
        with pytest.raises(YETKISIZ):
            bag.execute("TRUNCATE mukellefler")
    yeni = uygulama_adresi(bos_veritabani).replace(UYGULAMA_SIFRESI, "Yeni-Uygulama-2027")
    try:
        assert uygulama_hesabi.kur(bos_veritabani, yeni) == UYGULAMA_HESABI
        with pytest.raises(psycopg.OperationalError):
            psycopg.connect(uygulama_adresi(bos_veritabani), connect_timeout=5).close()
        psycopg.connect(yeni, connect_timeout=5).close()
    finally:
        uygulama_hesabi.kur(bos_veritabani, uygulama_adresi(bos_veritabani))  # hesap sunucu genelinde: öteki testlerin şifresi geri


def test_tek_hesapta_dokunulmaz_sifresiz_hesap_acilmaz(bos_veritabani: str):
    kur(bos_veritabani)
    assert uygulama_hesabi.kur(bos_veritabani, bos_veritabani) is None, "uygulama göç hesabıyla bağlanıyorsa hesap açılmaz"
    sifresiz = uygulama_adresi(bos_veritabani).replace(f"{UYGULAMA_HESABI}:{UYGULAMA_SIFRESI}@", "sifresiz_hesap@")
    with pytest.raises(ValueError, match="şifresi yok"):
        uygulama_hesabi.kur(bos_veritabani, sifresiz)
    with psycopg.connect(bos_veritabani) as sahip:
        assert sahip.execute("SELECT count(*) FROM pg_roles WHERE rolname = 'sifresiz_hesap'").fetchone()[0] == 0


def test_tablo_sahibi_hesap_sinirli_sayilmaz(bos_veritabani: str):
    kur(bos_veritabani)
    with psycopg.connect(bos_veritabani, autocommit=True) as sahip:
        sahip.execute(sql.SQL("ALTER TABLE kurulum OWNER TO {}").format(sql.Identifier(UYGULAMA_HESABI)))
    with psycopg.connect(uygulama_adresi(bos_veritabani)) as bag:
        assert uygulama_hesabi.sinirsiz_nedeni(bag) == "tablo sahibi", "sahip yalıtımı ve tetikleyiciyi kapatabilir"


def test_sinirsiz_hesapla_zorunluyken_acilmaz_degilken_uyarir(bos_veritabani: str, caplog: pytest.LogCaptureFixture):
    kur(bos_veritabani)
    with pytest.raises(AcilisHatasi, match="sınırlı değil \\(süper kullanıcı\\)") as kayit:
        with TestClient(uygulama_olustur(Ayarlar(veritabani_url=bos_veritabani, sinirli_hesap_zorunlu=True))):
            pass
    assert bos_veritabani.split(":")[2].split("@")[0] not in str(kayit.value), "hata metni şifre taşımaz"
    with caplog.at_level(logging.WARNING, logger="constat.ana"):
        with TestClient(uygulama_olustur(Ayarlar(veritabani_url=bos_veritabani))) as istemci:
            assert istemci.get("/api/saglik").status_code == 200
    assert "veritabanı hesabı sınırlı değil (süper kullanıcı)" in caplog.text
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="constat.ana"):
        with TestClient(uygulama_olustur(Ayarlar(veritabani_url=uygulama_adresi(bos_veritabani), sinirli_hesap_zorunlu=True))) as istemci:
            assert istemci.get("/api/saglik").status_code == 200
    assert "sınırlı değil" not in caplog.text


def test_ayar_ortamdan_okunur_ve_kapali_baslar():
    assert ayarlari_oku({"VERITABANI_URL": "postgresql://x/y"}).sinirli_hesap_zorunlu is False
    assert ayarlari_oku({"VERITABANI_URL": "postgresql://x/y", "SINIRLI_HESAP_ZORUNLU": "true"}).sinirli_hesap_zorunlu is True
