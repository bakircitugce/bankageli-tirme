"""
Mizan görünümü (T-19, K-23; Tuğçe'nin "Canlı Mizan" fikri) — dönemde Constat'ta onaylanan kayıtlardan hesap başına borç, alacak ve
bakiye. Satır yazılan her hesap ve onun üst hesapları ("600.01.001" → "600.01" → "600") çıkar; üst hesabın tutarı kendine ve bütün
altlarına yazılanların toplamıdır (alışılmış mizan). Ad: mükellefin hesap planından, yoksa satırdaki ad, yoksa Tekdüzen standart adı.
🔴 Bu, yüklenen mizan (T-2, programın dökümü) DEĞİLDİR: açılış bakiyesi ve Constat'a gelmeyen işlemler içinde yoktur — ekran bunu söyler.
Saf: kaynak.py getirir. Genel toplam ana hesaplardan (kök) toplanır; çağıran bunu yevmiye toplamıyla ve veritabanı toplamıyla karşılaştırır.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from ..oneri.plan_secici import STANDART
from .kaynak import SIFIR, Fis


def _m(d: Decimal) -> str:
    return format(d, "f")


def ustler(kod: str) -> list[str]:
    """"600.01.001" → ["600.01", "600"]; nokta yoksa []."""
    parcalar = kod.split(".")
    return [".".join(parcalar[:i]) for i in range(len(parcalar) - 1, 0, -1)]


def mizan(fisler: list[Fis], plan_adlari: dict[str, str]) -> dict[str, object]:
    borc: dict[str, Decimal] = defaultdict(lambda: SIFIR)
    alacak: dict[str, Decimal] = defaultdict(lambda: SIFIR)
    satir_adi: dict[str, str] = {}
    for f in fisler:
        for s in f.satirlar:
            for kod in (s.hesap_kodu, *ustler(s.hesap_kodu)):
                borc[kod] += s.borc
                alacak[kod] += s.alacak
            if s.hesap_adi:
                satir_adi[s.hesap_kodu] = s.hesap_adi
    kodlar = sorted(borc, key=lambda k: [p.zfill(6) for p in k.split(".")])
    satirlar = []
    for kod in kodlar:
        b, a = borc[kod], alacak[kod]
        satirlar.append({
            "kod": kod, "ad": plan_adlari.get(kod) or satir_adi.get(kod) or STANDART.get(kod, ""), "kademe": kod.count("."),
            "yaprak": not any(k.startswith(kod + ".") for k in kodlar), "borc": _m(b), "alacak": _m(a),
            "borc_bakiye": _m(max(b - a, SIFIR)), "alacak_bakiye": _m(max(a - b, SIFIR)),
        })
    kokler = [s for s in satirlar if s["kademe"] == 0]
    toplam_borc = sum((Decimal(str(s["borc"])) for s in kokler), SIFIR)
    toplam_alacak = sum((Decimal(str(s["alacak"])) for s in kokler), SIFIR)
    return {"satirlar": satirlar, "toplam_borc": _m(toplam_borc), "toplam_alacak": _m(toplam_alacak), "dengeli": toplam_borc == toplam_alacak}
