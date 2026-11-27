"""
Yedeğin veritabanı tarafı (T-12 b) — yedek alırken ve geri yüklerken AYNI sorgular: tablo listesi, sütunlar, içerik özeti, diziler.
İçerik özeti sunucuda hesaplanır: her satırın metni (t::text) sha256'lanır, satır özetleri sıralanıp birleştirilir, yeniden
sha256'lanır — satır sırasından bağımsız, tek fark eden hücreyi yakalar. Metin gösterimi oturum ayarlarına bağlı olduğu için
(saat dilimi, tarih biçimi, ikili veri yazımı) ayarlar iki tarafta da burada sabitlenir.
🔴 Hesap yalıtımı atlayamıyorsa (süper kullanıcı değil) satır bazlı yalıtım satırları saklar ve yedek sessizce eksik kalırdı:
yalitimi_atlar_mi bunu açıkça denetler, yedek öyle bir hesapla alınmaz.
🔴 T-31: lisans satırı (lisans_durumu) yedeğe girmez — yedek başka bilgisayara yüklenince lisans taşınmasın (orada yeni anahtar gerekir);
aynı kurulumda geri yüklemede canlı satır yeni veritabanına aktarılır (degistir.py).
"""

from __future__ import annotations

import psycopg
from psycopg import sql

from .arsiv import SEMA_TABLOSU

YEDEGE_GIRMEZ = ("lisans_durumu",)

OTURUM_AYARLARI = ("SET TIME ZONE 'UTC'", "SET DateStyle TO 'ISO, YMD'", "SET IntervalStyle TO 'postgres'", "SET extra_float_digits TO 1",
                   "SET bytea_output TO 'hex'", "SET client_encoding TO 'UTF8'")


def oturumu_sabitle(bag: psycopg.Connection) -> None:
    for ayar in OTURUM_AYARLARI:
        bag.execute(ayar)  # type: ignore[arg-type]


def yalitimi_atlar_mi(bag: psycopg.Connection) -> bool:
    satir = bag.execute("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = current_user").fetchone()
    return bool(satir and satir[0])


def tablolar(bag: psycopg.Connection) -> list[str]:
    """Veri taşıyan tablolar (public şeması), ada göre; göç kayıtları ve yedeğe girmeyen tablolar (YEDEGE_GIRMEZ) dışında."""
    satirlar = bag.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public' AND tablename <> ALL(%s) ORDER BY tablename",
                           ([SEMA_TABLOSU, *YEDEGE_GIRMEZ],))
    return [s[0] for s in satirlar.fetchall()]


def sutunlar(bag: psycopg.Connection, tablo: str) -> tuple[str, ...]:
    """Tablonun yazılabilir sütunları, sırasıyla (hesaplanan sütunlar dışında: onları veritabanı yeniden üretir)."""
    satirlar = bag.execute(
        "SELECT attname FROM pg_attribute WHERE attrelid = %s::regclass AND attnum > 0 AND NOT attisdropped AND attgenerated = '' ORDER BY attnum",
        (f"public.{sql.Identifier(tablo).as_string(bag)}",))
    return tuple(s[0] for s in satirlar.fetchall())


def icerik_ozeti(bag: psycopg.Connection, tablo: str) -> tuple[int, str]:
    """(satır sayısı, içerik özeti). Boş tabloda özet boş metnin sha256'sıdır (sabit)."""
    satir = bag.execute(sql.SQL(
        "SELECT count(*), encode(sha256(convert_to(coalesce(string_agg(o, '' ORDER BY o), ''), 'UTF8')), 'hex') "
        "FROM (SELECT encode(sha256(convert_to(t::text, 'UTF8')), 'hex') AS o FROM {} t) s").format(sql.Identifier(tablo))).fetchone()
    assert satir is not None
    return int(satir[0]), str(satir[1])


def diziler(bag: psycopg.Connection) -> dict[str, int]:
    """Kullanılmış dizilerin (sequence) son değeri; hiç kullanılmamış dizi listede yoktur (yeni veritabanında da öyle başlar)."""
    satirlar = bag.execute("SELECT sequencename, last_value FROM pg_sequences WHERE schemaname = 'public' AND last_value IS NOT NULL ORDER BY 1")
    return {s[0]: int(s[1]) for s in satirlar.fetchall()}


def goc_kayitlari(bag: psycopg.Connection) -> tuple[tuple[int, str, str], ...]:
    satirlar = bag.execute(sql.SQL("SELECT surum, ad, ozet FROM {} ORDER BY surum").format(sql.Identifier(SEMA_TABLOSU))).fetchall()
    return tuple((int(s), str(a), str(o)) for s, a, o in satirlar)
