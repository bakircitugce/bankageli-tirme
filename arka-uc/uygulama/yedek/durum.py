"""
Yedeklerin durumu (T-12 c; göç 0022) — yedeği alan parça (süper hesap) yazar, uygulama (sınırlı hesap) okur ve yalnız istek bırakır:
yedek_kayitlari (alınan her yedek), yedek_istekleri ("Şimdi yedek al"), yedek_calisma (yedekcinin son bakışı, son hatası, ikinci yer
gösterildi mi). Tablolar yoksa (göç 0022'den önceki şema: güncelleme öncesi yedek göçlerden ÖNCE alınır) yazma atlanır — yedek yine alınır.
"Bugün" Türkiye saatiyle (kutunun saati UTC).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date
from pathlib import Path

import psycopg


def var_mi(bag: psycopg.Connection) -> bool:
    satir = bag.execute("SELECT to_regclass('yedek_kayitlari') IS NOT NULL").fetchone()
    return bool(satir and satir[0])


def kayit_ekle(bag: psycopg.Connection, dosya: Path, dogrulandi: bool, sifreli: bool, neden: str) -> None:
    if var_mi(bag):
        bag.execute("INSERT INTO yedek_kayitlari (dosya, bayt, dogrulandi, sifreli, neden) VALUES (%s, %s, %s, %s, %s) ON CONFLICT (dosya) DO NOTHING",
                    (dosya.name, dosya.stat().st_size, dogrulandi, sifreli, neden))


def ikinci_yere_kopyalandi(bag: psycopg.Connection, ad: str) -> None:
    bag.execute("UPDATE yedek_kayitlari SET ikinci_yer = true WHERE dosya = %s", (ad,))


def silindi(bag: psycopg.Connection, adlar: Iterable[str]) -> None:
    bag.execute("UPDATE yedek_kayitlari SET silindi = now() WHERE dosya = ANY(%s) AND silindi IS NULL", (list(adlar),))


def bugun_alindi_mi(bag: psycopg.Connection, bugun: date) -> bool:
    satir = bag.execute("SELECT 1 FROM yedek_kayitlari WHERE (alindi AT TIME ZONE 'Europe/Istanbul')::date = %s AND dogrulandi LIMIT 1",
                        (bugun,)).fetchone()
    return satir is not None


def bekleyen_istekler(bag: psycopg.Connection) -> list[int]:
    return [int(r[0]) for r in bag.execute("SELECT id FROM yedek_istekleri WHERE durum = 'bekliyor' ORDER BY id").fetchall()]


def istekleri_kapat(bag: psycopg.Connection, kimlikler: list[int], durum: str, sonuc: str) -> None:
    if kimlikler:
        bag.execute("UPDATE yedek_istekleri SET durum = %s, sonuc = %s, bitti = now() WHERE id = ANY(%s) AND durum = 'bekliyor'",
                    (durum, sonuc[:300], kimlikler))


def calisma_yaz(bag: psycopg.Connection, ikinci_yer: bool, hata: str | None = None) -> None:
    """Son bakış şimdi; hata None ise son hata korunur, "" ise temizlenir (başarılı yedek), metinse yazılır."""
    bag.execute(
        "INSERT INTO yedek_calisma (id, son_bakis, ikinci_yer, son_hata, hata_zamani) VALUES (1, now(), %s, coalesce(%s, ''), "
        "CASE WHEN coalesce(%s, '') = '' THEN NULL ELSE now() END) ON CONFLICT (id) DO UPDATE SET son_bakis = now(), ikinci_yer = EXCLUDED.ikinci_yer, "
        "son_hata = CASE WHEN %s::text IS NULL THEN yedek_calisma.son_hata ELSE EXCLUDED.son_hata END, "
        "hata_zamani = CASE WHEN %s::text IS NULL THEN yedek_calisma.hata_zamani ELSE EXCLUDED.hata_zamani END",
        (ikinci_yer, hata, hata, hata, hata))
