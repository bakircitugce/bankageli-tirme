"""
Satır bazlı yalıtım ve denetim kaydının değişmezliği, sınırlı (süper olmayan) bir rolle. Kırılırsa: bir büro başka büronun
mükellefini görür ya da yazar; denetim kaydı silinebilir. Süper kullanıcı politikayı atladığı için test kendi rolünü açar.
"""

from __future__ import annotations

import uuid
from urllib.parse import quote, urlsplit, urlunsplit

import psycopg
import pytest
from psycopg import sql

from uygulama.yalitim import buro_ayarla
from yardimci import kur


def _sinirli_adres(sahip_url: str, rol: str, sifre: str) -> str:
    parca = urlsplit(sahip_url)
    sunucu = f"{parca.hostname}:{parca.port}" if parca.port else str(parca.hostname)
    return urlunsplit(parca._replace(netloc=f"{rol}:{quote(sifre, safe='')}@{sunucu}"))


def _say(bag: psycopg.Connection) -> int:
    return bag.execute("SELECT count(*) FROM mukellefler").fetchone()[0]


def test_baska_buronun_satirlari_gorunmez_ve_yazilamaz(bos_veritabani: str):
    kur(bos_veritabani)
    rol, sifre = f"constat_t_{uuid.uuid4().hex[:8]}", uuid.uuid4().hex
    with psycopg.connect(bos_veritabani, autocommit=True) as sahip:
        sahip.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(sql.Identifier(rol), sql.Literal(sifre)))
        for yetki in ("GRANT USAGE ON SCHEMA public TO {}", "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO {}",
                      "GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {}"):
            sahip.execute(sql.SQL(yetki).format(sql.Identifier(rol)))
        a = sahip.execute("INSERT INTO burolar (ad) VALUES ('A Bürosu') RETURNING id").fetchone()[0]
        b = sahip.execute("INSERT INTO burolar (ad) VALUES ('B Bürosu') RETURNING id").fetchone()[0]
    try:
        with psycopg.connect(_sinirli_adres(bos_veritabani, rol, sifre)) as bag:
            with bag.transaction():
                buro_ayarla(bag, a)
                bag.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'A Ltd', '1111111111')", (str(a),))
                assert _say(bag) == 1
            with bag.transaction():
                buro_ayarla(bag, b)
                assert _say(bag) == 0, "B bağlamında A'nın mükellefi görünmemeli"
                with pytest.raises(psycopg.errors.InsufficientPrivilege):
                    with bag.transaction():
                        bag.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'Sahte', '2222222222')", (str(a),))
            with bag.transaction():
                assert _say(bag) == 0, "büro bağlamı yokken hiçbir satır görünmemeli (fail-closed)"
    finally:
        with psycopg.connect(bos_veritabani, autocommit=True) as sahip:
            sahip.execute(sql.SQL("DROP OWNED BY {}").format(sql.Identifier(rol)))
            sahip.execute(sql.SQL("DROP ROLE {}").format(sql.Identifier(rol)))


def test_denetim_kaydi_degistirilemez_silinemez(bos_veritabani: str):
    kur(bos_veritabani)
    with psycopg.connect(bos_veritabani, autocommit=True) as bag:
        bag.execute("INSERT INTO denetim_kaydi (kim, islem, hedef) VALUES ('test', 'deneme', 'x')")
        with pytest.raises(psycopg.errors.RaiseException):
            bag.execute("UPDATE denetim_kaydi SET islem = 'degisti'")
        with pytest.raises(psycopg.errors.RaiseException):
            bag.execute("DELETE FROM denetim_kaydi")
        assert bag.execute("SELECT count(*) FROM denetim_kaydi").fetchone()[0] == 1


def test_kurulum_varsayilan_buroyu_bir_kez_acar(bos_veritabani: str):
    kur(bos_veritabani)
    kur(bos_veritabani)
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM burolar").fetchone()[0] == 1


# Bilerek yalıtım dışında: giriş büro bağlamı kurulmadan önce kullanıcıyı ve oturumu okur (K-13); denetim kaydı yalnız eklenir
# (tetikleyici), sistem olayında büro yoktur ve okuyan uç yoktur — okuyan ekran gelince yalıtımı o işte düşünülür.
YALITIM_DISI = {"kullanicilar", "oturumlar", "giris_denemeleri", "denetim_kaydi"}


def test_buro_id_tasiyan_her_tablo_yalitimli(bos_veritabani: str):
    """Kuruma ait veri tutan (buro_id sütunlu) her tablo satır bazlı yalıtımla gelir: açık, zorlanmış, politikalı (kural 19).
    Kırılırsa: yeni bir tabloda bir büro ötekinin verisini görür ve hiçbir test fark etmez."""
    kur(bos_veritabani)
    with psycopg.connect(bos_veritabani) as bag:
        satirlar = bag.execute(
            "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity, (SELECT count(*) FROM pg_policies p WHERE p.tablename = c.relname) "
            "FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace JOIN information_schema.columns s "
            "ON s.table_schema = n.nspname AND s.table_name = c.relname AND s.column_name = 'buro_id' "
            "WHERE n.nspname = 'public' AND c.relkind = 'r'").fetchall()
    tablolar = {ad for ad, *_ in satirlar}
    assert {"defter_yuklemeleri", "cari_gecmisi", "mukellefler"} <= tablolar
    eksik = sorted(ad for ad, acik, zorla, politika in satirlar if ad not in YALITIM_DISI and not (acik and zorla and politika))
    assert not eksik, f"yalıtımsız tablo: {eksik}"
