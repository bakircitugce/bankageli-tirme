"""
Yedek anahtarı kaydının veritabanı tarafı (T-12 c; göç 0021) — tek satır. Okuyan: yedek aracı (şifrelemek için açık anahtar; geri
yüklerken bu bilgisayarın güncel kaydı: parola değiştiyse yeni parola eski yedeği de açar). Yazan: yöneticinin uçları (parola belirleme,
kurtarma koduyla yeni parola). Tablo yoksa (göç 0021'den önceki şema: güncelleme öncesi yedek göçlerden ÖNCE alınır) kayıt yok sayılır.
"""

from __future__ import annotations

import psycopg
from psycopg.types.json import Json

from .sifreleme import AnahtarKaydi


def oku(bag: psycopg.Connection) -> AnahtarKaydi | None:
    satir = bag.execute("SELECT to_regclass('yedek_anahtari') IS NOT NULL").fetchone()
    if not satir or not satir[0]:
        return None
    kayit = bag.execute("SELECT kayit FROM yedek_anahtari WHERE id = 1").fetchone()
    return AnahtarKaydi.sozlukten(kayit[0]) if kayit else None


def yaz(bag: psycopg.Connection, kayit: AnahtarKaydi) -> None:
    bag.execute("INSERT INTO yedek_anahtari (id, kayit) VALUES (1, %s) ON CONFLICT (id) DO UPDATE SET kayit = EXCLUDED.kayit, guncellendi = now()",
                (Json(kayit.sozluk()),))
