"""
Defterde görülen hesaplar (T-24, K-34 b) — okunmuş yevmiye defterinin TUTARLI fişlerinde geçen bütün hesaplar (ana hesap, ara hesap,
yaprak): kod, en son görüldüğü fişteki ad, ilk ve son tarih. Mizan yalnız bakiyesi olan hesapları taşıyabilir; defterde görülen hesap
muhasebe programında gerçekten vardır, plan bununla tamamlanır (mukellef/plan_tamamlama.py). Tutmayan fiş öğrenmeye alınmaz (kural:
okuyucu iki yoldan doğrular; T-20 ile aynı).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from .okuyucu import Defter


@dataclass(frozen=True)
class DefterHesabi:
    kod: str
    ad: str
    ilk_tarih: date
    son_tarih: date


def hesap_listesi(defter: Defter) -> list[DefterHesabi]:
    """Tutarlı fişlerde görülen hesaplar, kod sırasıyla; adı boş gelen satır başka fişteki adı silmez."""
    gorulen: dict[str, list[object]] = {}  # kod → [ad, ilk, son]
    for fis in defter.fisler:
        if not fis.tutarli:
            continue
        for kod, ad in fis.hesaplar.items():
            kayit = gorulen.setdefault(kod, [ad, fis.tarih, fis.tarih])
            if fis.tarih < kayit[1]:  # type: ignore[operator]
                kayit[1] = fis.tarih
            if fis.tarih >= kayit[2] and ad:  # type: ignore[operator]
                kayit[0], kayit[2] = ad, fis.tarih
            elif fis.tarih > kayit[2]:  # type: ignore[operator]
                kayit[2] = fis.tarih
            if not kayit[0] and ad:
                kayit[0] = ad
    return [DefterHesabi(kod, str(ad), ilk, son) for kod, (ad, ilk, son) in sorted(gorulen.items())]  # type: ignore[misc]
