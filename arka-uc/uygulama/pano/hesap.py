"""
Pano hesapları (T-54; K-86) — saf, veritabanı yok: dönem sınırları ve önceki döneme göre değişim.
Dönem "son N gün", bugün dahil (Türkiye günü; ölçüm sayfasının "son 30 gün"üyle aynı tanım — arayuz/src/olcum/donem.ts). Önceki
dönem hemen öncesindeki aynı uzunlukta aralıktır. Değişim tam sayı yüzde (yarım yukarı, sıfırdan uzağa); önceki dönemde hiç yoksa
None: "sonsuz artış" ya da "%100" uydurulmaz (K-86 d). Değişim yalnız akış sayılarında (işlenen fatura, onaylanan fiş): onay bekleyen
ve kontrol gerekli anlık sayıdır, geçmişi tutulmaz.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from ..donem.servis import TURKIYE

GUNLER = (7, 30, 90)  # dönem seçimi: son 7 / 30 / 90 gün
VARSAYILAN_GUN = 30


@dataclass(frozen=True)
class Donem:
    bas: date
    bit: date
    onceki_bas: date
    onceki_bit: date

    def sinirlar(self) -> tuple[datetime, datetime, datetime]:
        """(önceki dönemin başı, bu dönemin başı, yarının başı) — Türkiye gece yarısı; sorgular zaman damgasını bunlarla süzer."""
        return _gece(self.onceki_bas), _gece(self.bas), _gece(self.bit + timedelta(days=1))


def _gece(gun: date) -> datetime:
    return datetime.combine(gun, time(0), tzinfo=TURKIYE)


def donem(gun: int, bugun: date) -> Donem:
    """Son `gun` gün (bugün dahil) ve hemen önceki aynı uzunlukta dönem."""
    bas = bugun - timedelta(days=gun - 1)
    onceki_bit = bas - timedelta(days=1)
    return Donem(bas, bugun, onceki_bit - timedelta(days=gun - 1), onceki_bit)


def degisim(sayi: int, onceki: int) -> int | None:
    """Önceki döneme göre yüzde değişim (tam sayı); önceki dönemde hiç yoksa None (K-86 d)."""
    if onceki <= 0:
        return None
    return int((Decimal(sayi - onceki) * 100 / Decimal(onceki)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def akis(sayi: int, onceki: int) -> dict[str, int | None]:
    """Kartın gövdesi: bu dönem, önceki dönem, değişim."""
    return {"sayi": sayi, "onceki": onceki, "degisim": degisim(sayi, onceki)}
