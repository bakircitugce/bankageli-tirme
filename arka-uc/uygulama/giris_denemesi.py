"""
Giriş denemesi kilidi — aynı kullanıcı adına ardışık N başarısız deneme (GIRIS_KILIT_ESIGI) pencere içinde (GIRIS_KILIT_DAKIKA)
gelirse hesap kilitlenir; kilit son başarısız denemeden itibaren pencere kadar sürer. Başarılı giriş zinciri sıfırlar.
Var olmayan kullanıcı adı da kilitlenir (sözlük saldırısı aynı şekilde yavaşlar); ekrana yalnız kalan dakika söylenir.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

import psycopg


def kaydet(bag: psycopg.Connection, kullanici_adi: str, basarili: bool, kaynak: str = "") -> None:
    bag.execute("INSERT INTO giris_denemeleri (kullanici_adi, basarili, kaynak) VALUES (%s, %s, %s)", (kullanici_adi, basarili, kaynak[:120]))


def kilit_kalan_dk(bag: psycopg.Connection, kullanici_adi: str, esik: int, sure_dk: int, simdi: datetime | None = None) -> int:
    """Kilitliyse kalan dakika (en az 1), değilse 0. Son `esik` deneme pencere içinde ve hepsi başarısızsa kilitli."""
    simdi = simdi or datetime.now(timezone.utc)
    pencere = simdi - timedelta(minutes=sure_dk)
    satirlar = bag.execute(
        "SELECT zaman, basarili FROM giris_denemeleri WHERE kullanici_adi = %s AND zaman > %s ORDER BY zaman DESC LIMIT %s",
        (kullanici_adi, pencere, esik),
    ).fetchall()
    if len(satirlar) < esik or any(basarili for _, basarili in satirlar):
        return 0
    son_basarisiz = max(zaman for zaman, _ in satirlar)
    kalan = son_basarisiz + timedelta(minutes=sure_dk) - simdi
    return max(1, math.ceil(kalan.total_seconds() / 60))
