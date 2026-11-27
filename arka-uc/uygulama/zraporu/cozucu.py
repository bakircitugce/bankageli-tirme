"""
Z raporu çözücüsü (iş listesi 6) — okuyucunun adaylarından (okuyucu.py) kontrolleri en çok tutturan seçim. Z raporu kendi içinde üç
bağımsız toplam taşır: TOPLAM = ödemelerin toplamı = KDV dağılımındaki KDV dahil tutarların toplamı; TOPKDV = dağılımdaki KDV'lerin
toplamı. Bu toplamlar kuruşu kuruşuna tutan seçim, tek tek rakamlardan çok daha güvenilirdir (kural 5: iki bağımsız yol).

KDV dağılımı: "%" işareti okunmadığı için (T-18 a) oran yazıdan değil matematikten bulunur — etiketsiz iki tutar (brüt, KDV) için KDV =
brüt × oran / (100 + oran) en çok DAGILIM_PAYI farkla tutan oran (1, 8, 10, 18, 20). Bu tek başına zayıf bir işarettir (küçük tutarda
birden çok oran tutar); dağılım ancak brütlerin toplamı TOPLAM'a ve KDV'lerin toplamı TOPKDV'ye kuruşu kuruşuna eşitse kabul edilir.
Kontrolleri tutturan seçim yoksa her alanın ilk adayı kalır ve dağılım boş kalır: rapor insana düşer (dogrulama.py söyler).
"""

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from .model import KdvSatiri, ZRaporu
from .okuyucu import ZAdaylari
from .tutar import Obek

KURUS = Decimal("0.01")
DAGILIM_PAYI = Decimal("1.00")  # Tuğçe'nin kuralı: Z raporunda KDV fiş fiş yuvarlanıp toplandığı için fark birikir
_ORANLAR = (1, 8, 10, 18, 20)
_EN_COK_SECIM = 5000


def kdv_beklenen(brut: Decimal, oran: int) -> Decimal:
    return (brut * oran / (100 + oran)).quantize(KURUS, rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class Uclu:
    brut_obek: int
    kdv_obek: int
    oran: int
    brut: Decimal
    kdv: Decimal


def uclular(serbest: list[Obek]) -> list[Uclu]:
    """Etiketsiz öbek çiftlerinden (brüt, KDV, oran) adayları: KDV < brüt ve formül payın içinde."""
    sonuc = []
    for (i, a), (j, b) in itertools.permutations(enumerate(serbest), 2):
        for brut in a.adaylar:
            for kdv in b.adaylar:
                if 0 < kdv < brut:
                    sonuc.extend(Uclu(i, j, oran, brut, kdv) for oran in _ORANLAR if abs(kdv - kdv_beklenen(brut, oran)) <= DAGILIM_PAYI)
    return sonuc


def dagilim_bul(uclular_: list[Uclu], toplam: Decimal, topkdv: Decimal) -> list[Uclu] | None:
    """Öbekleri ve oranları ayrık, brütleri TOPLAM'a ve KDV'leri TOPKDV'ye eşit tek seçim; yoksa ya da birden çoksa None."""
    bulunan: list[list[Uclu]] = []

    def ara(baslangic: int, secilen: list[Uclu], brut: Decimal, kdv: Decimal) -> None:
        if len(bulunan) > 1:
            return
        if brut == toplam and kdv == topkdv and secilen:
            bulunan.append(list(secilen))
            return
        for n in range(baslangic, len(uclular_)):
            u = uclular_[n]
            kullanilan = {x for s in secilen for x in (s.brut_obek, s.kdv_obek)}
            if u.brut_obek in kullanilan or u.kdv_obek in kullanilan or u.oran in {s.oran for s in secilen}:
                continue
            if brut + u.brut <= toplam and kdv + u.kdv <= topkdv:
                secilen.append(u)
                ara(n + 1, secilen, brut + u.brut, kdv + u.kdv)
                secilen.pop()

    ara(0, [], Decimal("0"), Decimal("0"))
    farkli = {tuple(sorted((u.oran, u.brut, u.kdv) for u in s)) for s in bulunan}
    return bulunan[0] if len(farkli) == 1 else None


def _secimler(z: ZAdaylari) -> Iterator[dict[str, Decimal]]:
    alanlar = [a for a in z.tutarlar if z.tutarlar[a]]
    for n, degerler in enumerate(itertools.product(*(z.tutarlar[a] for a in alanlar))):
        if n >= _EN_COK_SECIM:
            return
        yield dict(zip(alanlar, degerler))


def coz(z: ZAdaylari) -> tuple[ZRaporu, list[str]]:
    """(Z raporu, kontrolleri tutturan toplamlar: "odemeler" · "dagilim"). Hiçbir seçim tutmazsa ilk adaylar, dağılım boş."""
    uc = uclular(z.serbest)
    en_iyi: tuple[int, dict[str, Decimal], list[Uclu] | None] | None = None
    for secim in _secimler(z):
        tutan = 0
        odeme = sum((secim[a] for a in ("nakit", "kredi_karti", "yemek_karti") if a in secim), Decimal("0"))
        if "toplam" in secim and odeme == secim["toplam"]:
            tutan += 1
        dagilim = dagilim_bul(uc, secim["toplam"], secim["topkdv"]) if "toplam" in secim and "topkdv" in secim else None
        tutan += dagilim is not None
        if en_iyi is None or tutan > en_iyi[0]:
            en_iyi = (tutan, secim, dagilim)
    secim, dagilim = (en_iyi[1], en_iyi[2]) if en_iyi else ({}, None)
    tutanlar = []
    odeme = sum((secim[a] for a in ("nakit", "kredi_karti", "yemek_karti") if a in secim), Decimal("0"))
    if "toplam" in secim and odeme == secim["toplam"]:
        tutanlar.append("odemeler")
    if dagilim is not None:
        tutanlar.append("dagilim")
    rapor = ZRaporu(tarih=z.tarih, saat=z.saat, z_no=z.z_no, fis_no=z.fis_no, cihaz_no=z.cihaz_no, vkn=z.vkn,
                    toplam=secim.get("toplam"), topkdv=secim.get("topkdv"),
                    kdv_dagilimi=sorted((KdvSatiri(u.oran, u.brut, u.kdv) for u in dagilim or []), key=lambda s: s.oran),
                    odemeler={a: secim[a] for a in ("nakit", "kredi_karti", "yemek_karti") if a in secim},
                    kumulatif_toplam=secim.get("kumulatif_toplam"), kumulatif_kdv=secim.get("kumulatif_kdv"), mali_fis_sayisi=z.mali_fis_sayisi)
    return rapor, tutanlar
