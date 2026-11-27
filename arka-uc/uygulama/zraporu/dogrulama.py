"""
Z raporu kontrolleri (iş listesi 6; Tuğçe'nin kuralları + Constat'ın iki yoldan toplam kuralı) — okunan ya da müşavirin düzelttiği
alanlar için. Her kontrol {kod, sonuc: gecti · uyari · hata, ayrinti}. Durum: zorunlu alan eksikse "eksik", hata varsa "tutmuyor",
yoksa "tutarli" — yalnız tutarlı Z raporu belge olur ve kayıt önerisine gider (api.py). Tutmayan hiçbir değer "yaklaşık" kabul edilmez.

- zorunlu: tarih, Z no, TOPLAM, TOPKDV, en az bir ödeme, en az bir KDV satırı.
- kdv_orani: her oranda KDV = brüt × oran / (100 + oran), en çok 1,00 TL fark (Tuğçe: fiş fiş yuvarlama birikir).
- dagilim_toplami / kdv_toplami / odeme_toplami: brütler = TOPLAM, KDV'ler = TOPKDV, ödemeler = TOPLAM — kuruşu kuruşuna.
- vkn: okunduysa sağlaması tutmalı ve mükellefin kimliği olmalı (başka mükellefin Z raporu bu mükellefe girmez).
- tarih: gelecekte olamaz.
- kumulatif: aynı cihazın bir önceki Z'si biliniyorsa önceki kümülatif + bugünkü TOPLAM = bugünkü kümülatif (KDV için de);
  arada Z no atlanmışsa uyarı (eksik gün raporu). Cihaz no okunamadıysa zincir kurulamaz: uyarı.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from .. import kimlik
from .cozucu import DAGILIM_PAYI, kdv_beklenen
from .model import ZRaporu

KURUS = Decimal("0.01")


def _k(kod: str, sonuc: str, **ayrinti: object) -> dict[str, object]:
    return {"kod": kod, "sonuc": sonuc, "ayrinti": {k: (format(v, "f") if isinstance(v, Decimal) else v) for k, v in ayrinti.items()}}


def eksik_alanlar(z: ZRaporu) -> list[str]:
    eksik = [a for a, d in (("tarih", z.tarih), ("z_no", z.z_no), ("toplam", z.toplam), ("topkdv", z.topkdv)) if d in (None, "")]
    if not z.odemeler:
        eksik.append("odemeler")
    if not z.kdv_dagilimi:
        eksik.append("kdv_dagilimi")
    return eksik


def kontroller(z: ZRaporu, mukellef_vkn: str, onceki: ZRaporu | None, bugun: date) -> list[dict[str, object]]:
    sonuc: list[dict[str, object]] = []
    eksik = eksik_alanlar(z)
    sonuc.append(_k("zorunlu", "hata" if eksik else "gecti", alanlar=eksik))
    for s in z.kdv_dagilimi:
        beklenen = kdv_beklenen(s.brut, s.oran)
        sonuc.append(_k("kdv_orani", "gecti" if abs(s.kdv - beklenen) <= DAGILIM_PAYI else "hata", oran=s.oran, kdv=s.kdv, beklenen=beklenen))
    if z.toplam is not None and z.kdv_dagilimi:
        brut = sum((s.brut for s in z.kdv_dagilimi), Decimal("0"))
        sonuc.append(_k("dagilim_toplami", "gecti" if brut == z.toplam else "hata", toplam=z.toplam, dagilim=brut))
    if z.topkdv is not None and z.kdv_dagilimi:
        kdv = sum((s.kdv for s in z.kdv_dagilimi), Decimal("0"))
        sonuc.append(_k("kdv_toplami", "gecti" if kdv == z.topkdv else "hata", topkdv=z.topkdv, dagilim=kdv))
    if z.toplam is not None and z.odemeler:
        odeme = sum(z.odemeler.values(), Decimal("0"))
        sonuc.append(_k("odeme_toplami", "gecti" if odeme == z.toplam else "hata", toplam=z.toplam, odemeler=odeme))
    if z.vkn:
        if kimlik.kimlik_turu(z.vkn) is None:
            sonuc.append(_k("vkn", "hata", neden="saglama", vkn=z.vkn))
        elif mukellef_vkn and z.vkn != mukellef_vkn:
            sonuc.append(_k("vkn", "hata", neden="baska_mukellef", vkn=z.vkn))
        else:
            sonuc.append(_k("vkn", "gecti"))
    else:
        sonuc.append(_k("vkn", "uyari", neden="okunamadi"))
    if z.tarih is not None:
        sonuc.append(_k("tarih", "hata" if z.tarih > bugun else "gecti", tarih=z.tarih.isoformat()))
    sonuc.append(_kumulatif(z, onceki))
    return sonuc


def _kumulatif(z: ZRaporu, onceki: ZRaporu | None) -> dict[str, object]:
    if not z.cihaz_no:
        return _k("kumulatif", "uyari", neden="cihaz_no_yok")
    if onceki is None or not onceki.z_no or not z.z_no:
        return _k("kumulatif", "gecti", neden="onceki_yok")
    atlanan = int(z.z_no) - int(onceki.z_no) - 1
    if atlanan != 0:
        return _k("kumulatif", "uyari", neden="z_atlandi", onceki_z=onceki.z_no, atlanan=atlanan)
    if None in (z.toplam, z.kumulatif_toplam, onceki.kumulatif_toplam):
        return _k("kumulatif", "uyari", neden="kumulatif_okunamadi")
    beklenen = onceki.kumulatif_toplam + z.toplam  # type: ignore[operator]
    if beklenen != z.kumulatif_toplam:
        return _k("kumulatif", "hata", neden="toplam", beklenen=beklenen, okunan=z.kumulatif_toplam)
    if None not in (z.topkdv, z.kumulatif_kdv, onceki.kumulatif_kdv) and onceki.kumulatif_kdv + z.topkdv != z.kumulatif_kdv:  # type: ignore[operator]
        return _k("kumulatif", "hata", neden="kdv", beklenen=onceki.kumulatif_kdv + z.topkdv, okunan=z.kumulatif_kdv)  # type: ignore[operator]
    return _k("kumulatif", "gecti", onceki_z=onceki.z_no)


def durum(z: ZRaporu, kontroller_: list[dict[str, object]]) -> str:
    if eksik_alanlar(z):
        return "eksik"
    return "tutmuyor" if any(k["sonuc"] == "hata" for k in kontroller_) else "tutarli"
