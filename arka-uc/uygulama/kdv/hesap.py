"""
Ay sonu KDV durumu hesabı (T-30 ilk kısım; K-50) — saf, veritabanı yok. Kaynak: Constat'ta ONAYLANAN kayıtların satırları, kaydın KDV
dönemine göre (T-17). Muhasebe programına doğrudan girilen kayıtlar burada yoktur: rakam "yalnız Constat'tan geçenler"dir (K-50 b).
- hesaplanan KDV: 391 satırları, alacak − borç
- indirilecek KDV: 191 satırları (sorumlu sıfatıyla olanlar hariç), borç − alacak
- sorumlu sıfatıyla indirilecek KDV: 191'in "sorumlu" kırılımları (T-26) — öteki indirilecekle TOPLANMAZ: büro 2 No'lu beyannamenin vergisi
  ödenmediyse bu tutarı ay sonunda 192'ye alıyor (T-30 görev satırı); farka girmez, ayrıca gösterilir
- sorumlu sıfatıyla ödenecek KDV (2 No'lu): 360'ın KDV tevkifatı kırılımları (T-26), alacak − borç
- fark = hesaplanan − indirilecek − önceki aydan devreden; artıysa ödenecek, eksiyse sonraki aya devreden.
Önceki aydan devreden zincirle gelir: zincirin ilk ayında mizandaki 190 bakiyesinden, ama yalnız mizanın bitişi o ayın bir önceki ayının
son günüyse; değilse bilinmiyor (kesin değil) — uydurulmaz, sıfır gibi gösterilmez (kural 9). Sonraki aylar bir öncekinin sonucundan.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

SIFIR = Decimal("0.00")


def _tutar(deger: object) -> Decimal:
    return Decimal(str(deger or "0")).quantize(Decimal("0.01"))


@dataclass(frozen=True)
class AyToplami:
    hesaplanan: Decimal = SIFIR
    indirilecek: Decimal = SIFIR
    sorumlu_indirilecek: Decimal = SIFIR
    sorumlu_odenecek: Decimal = SIFIR
    kayit: int = 0


def topla(kayitlar: Iterable[Sequence[Mapping[str, object]]], sorumlu_kodlari: frozenset[str], kesinti_kodlari: frozenset[str]) -> AyToplami:
    """Bir ayın kayıtları (her biri satır listesi) → KDV toplamları."""
    h = i = si = so = SIFIR
    sayi = 0
    for satirlar in kayitlar:
        sayi += 1
        for s in satirlar:
            kod = str(s.get("hesap_kodu") or "").strip()
            borc, alacak = _tutar(s.get("borc")), _tutar(s.get("alacak"))
            kok = kod.split(".")[0][:3]
            if kok == "391":
                h += alacak - borc
            elif kok == "191" and kod in sorumlu_kodlari:
                si += borc - alacak
            elif kok == "191":
                i += borc - alacak
            elif kok == "360" and kod in kesinti_kodlari:
                so += alacak - borc
    return AyToplami(h, i, si, so, sayi)


@dataclass(frozen=True)
class AySonucu:
    ay: date
    toplam: AyToplami
    devreden_onceki: Decimal | None  # None: bilinmiyor (zincirin ilk ayı, mizan o aya uymuyor)
    devreden_kaynagi: str | None  # mizan · onceki_ay · None
    devreden_kesin: bool  # zincir bilinen bir başlangıçtan mı geliyor
    fark: Decimal  # hesaplanan − indirilecek − devreden (bilinmiyorsa devredensiz)
    odenecek: Decimal
    sonraki_devreden: Decimal


def sonraki_ay(ay: date) -> date:
    return date(ay.year + 1, 1, 1) if ay.month == 12 else date(ay.year, ay.month + 1, 1)


def aylar(bas: date, bit: date) -> list[date]:
    """bas ve bit ayın ilk günü; bas'tan bit'e (ikisi dahil) bütün aylar."""
    sonuc, ay = [], bas
    while ay <= bit:
        sonuc.append(ay)
        ay = sonraki_ay(ay)
    return sonuc


def zincir(sira: Sequence[date], toplamlar: Mapping[date, AyToplami], ilk_devreden: Decimal | None) -> list[AySonucu]:
    """Aylar sırayla: her ayın sonucu ve sonraki aya devreden. ilk_devreden None ise zincir kesin değil (ekran söyler)."""
    sonuc: list[AySonucu] = []
    devreden, kaynak, kesin = ilk_devreden, ("mizan" if ilk_devreden is not None else None), ilk_devreden is not None
    for ay in sira:
        t = toplamlar.get(ay, AyToplami())
        fark = t.hesaplanan - t.indirilecek - (devreden or SIFIR)
        odenecek, sonraki = max(fark, SIFIR), max(-fark, SIFIR)
        sonuc.append(AySonucu(ay, t, devreden, kaynak, kesin, fark, odenecek, sonraki))
        devreden, kaynak = sonraki, "onceki_ay"
    return sonuc
