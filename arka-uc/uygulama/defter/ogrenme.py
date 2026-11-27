"""
Cari öğrenme (T-20) — okunmuş yevmiye defterinden mükellefin carilerini öğrenir: her 120 / 320 alt hesabı için satır açıklamalarının
temizlenmiş hâli (oneri/metin.py aciklama_temizle: fatura numarası, tarih, "FT" atılır) ve fişte o kökten TEK cari varsa fiş
açıklaması (programın fişe yazdığı karşı taraf adı). Toplu tahsilat / ödeme fişinin açıklaması birden çok cariye yazılmaz: hangisine
ait olduğu bilinmez. Yalnız tutarlı fişlerden öğrenilir (okuyucu iki yoldan doğrular).

Öneri motoru yeni faturada karşı tarafın unvanını bu metinlerle karşılaştırır (oneri/cari_bulucu.py). Aynı metin aynı hesapta bir
kez tutulur; ilk ve son görüldüğü tarih saklanır (aynı defterin yeniden yüklenmesi bir şey değiştirmez).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..oneri.metin import aciklama_temizle
from .okuyucu import Defter

CARI_KOKLER = ("120", "320")


@dataclass(frozen=True)
class CariIzi:
    kok: str
    hesap_kodu: str
    hesap_adi: str
    metin: str
    ilk_tarih: date
    son_tarih: date


def ogren(defter: Defter) -> list[CariIzi]:
    """Tutarlı fişlerden (hesap kodu, metin) başına bir iz; hesap adı defterdeki en son ad."""
    izler: dict[tuple[str, str], list[object]] = {}  # (hesap kodu, metin) → [kök, ad, ilk, son]
    for fis in defter.fisler:
        if not fis.tutarli:
            continue
        for kok in CARI_KOKLER:
            cariler = {s.kod for s in fis.satirlar if s.kod.startswith(kok + ".")}
            fis_metni = aciklama_temizle(fis.aciklama) if len(cariler) == 1 else ""
            for s in fis.satirlar:
                if s.kod not in cariler:
                    continue
                for metin in {aciklama_temizle(s.aciklama), fis_metni} - {""}:
                    iz = izler.get((s.kod, metin))
                    if iz is None:
                        izler[(s.kod, metin)] = [kok, s.ad, fis.tarih, fis.tarih]
                        continue
                    iz[2] = min(iz[2], fis.tarih)  # type: ignore[type-var]
                    if fis.tarih >= iz[3]:  # type: ignore[operator]
                        iz[1], iz[3] = s.ad, fis.tarih
    return [CariIzi(str(kok), kod, str(ad), metin, ilk, son) for (kod, metin), (kok, ad, ilk, son) in sorted(izler.items())]  # type: ignore[arg-type]
