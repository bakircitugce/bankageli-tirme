"""
Alış hesabı öğrenme (T-22) — okunmuş yevmiye defterinden, her satıcı carisinin (320 alt hesabı) alışlarının hangi hesaba yazıldığını
öğrenir: ticari mal mı (153), gider mi (770, 760, 740 …), demirbaş mı (255 …). Öneri motoru carisi bulunan satıcının yeni faturasında
bu geçmişe bakar (oneri/hesap_gecmisi.py): alışların çoğu aynı hesaba yazılmışsa o hesabı önerir.

Alış fişi: tutarlı (okuyucu iki yoldan doğruladı), içinde TEK satıcı carisi var ve o cari alacakta. Fişin hesabı: borçtaki, cari /
KDV / tevkifat / iskonto / kasa-banka dışındaki en büyük satır (onay/karar.py ana_hesap ile aynı ölçü). Ödeme ve iade fişlerinde
cari borçtadır, borçta kasa ya da banka varsa satıcıdan para gelmiştir: ikisi de alış sayılmaz. Birden çok satıcılı (toplu) fiş
atlanır: hangi hesabın hangi satıcıya ait olduğu bilinmez.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..onay.karar import ANA_DISI_KOKLER
from .okuyucu import Defter

SATICI_KOKU = "320"
KASA_BANKA_KOKLERI = {"100", "101", "102", "103", "108"}


@dataclass(frozen=True)
class AlisIzi:
    cari_kodu: str
    hesap_kodu: str
    hesap_adi: str
    fis_tarihi: date
    tutar: Decimal  # fişte bu hesaba borç yazılan toplam


def ogren(defter: Defter) -> list[AlisIzi]:
    """Tutarlı alış fişi başına bir iz (defterdeki sırayla)."""
    izler: list[AlisIzi] = []
    for fis in defter.fisler:
        if not fis.tutarli:
            continue
        cariler = {s.kod for s in fis.satirlar if s.kod.startswith(SATICI_KOKU + ".")}
        if len(cariler) != 1 or not any(s.kod in cariler and s.yon == "A" for s in fis.satirlar):
            continue
        borctakiler = [s for s in fis.satirlar if s.yon == "B"]
        if any(_kok(s.kod) in KASA_BANKA_KOKLERI for s in borctakiler):
            continue  # satıcıdan para gelmiş (iade, avans dönüşü): alış değil
        borclar: dict[str, tuple[str, Decimal]] = {}  # hesap kodu → (ad, toplam)
        for s in borctakiler:
            if _kok(s.kod) not in ANA_DISI_KOKLER:
                ad, tutar = borclar.get(s.kod, (s.ad, Decimal("0")))
                borclar[s.kod] = (ad, tutar + s.tutar)
        if not borclar:
            continue
        kod, (ad, tutar) = max(borclar.items(), key=lambda x: (x[1][1], x[0]))
        if tutar > 0:
            izler.append(AlisIzi(next(iter(cariler)), kod, ad, fis.tarih, tutar))
    return izler


def _kok(kod: str) -> str:
    return kod.split(".")[0]
