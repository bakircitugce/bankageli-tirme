"""
Tevkifat izleri (T-26 b; K-36 a, K-46) — okunmuş yevmiye defterinin TUTARLI tevkifatlı fişlerinden mükellefin tevkifat tablosu: oran →
360 kırılımı, KDV oranı → "sorumlu sıfatıyla" 191; satışta oran → tevkifatlı satış ve hesaplanan KDV kırılımı, izleme çifti 136 / 392.
Fişte fatura yoktur: oran tutarlardan çıkar (tevkifat ÷ KDV = N/10, N 1–9); tutmayan fiş alınmaz. Hesap ADINA bakılmaz: adına oran ya da
"sorumlu" yazmayan büroda da öğrenir (ölçüm 22.11: adları silinmiş planda 360 ve KDV satırları 7 faturanın 7'sinde doğru).

Alış kalıbı (gerçek defterde tevkifatlı 19 fişin hepsi): alacakta TEK 360 satırı (tevkifat), borçta iki ya da daha çok farklı 191 kodu
(birinin toplamı tevkifata eşit: sorumlu), alacakta 320. Kalem kalem bölünmüş fişte (tevkifatlı kısım tevkifat hesabına, kalanı mala)
olağan KDV birden çok satırdadır: oran satır satır aranır (olağan satırı l: tevkifat ÷ (l + tevkifat) = N/10). 360 alacakta ama 191'i
olmayan fiş (stopaj: kira, serbest meslek) kalıba girmez. KDV oranı fişin matrahından (borçtaki 191 dışı satırlar); tutmazsa yalnız 360
öğrenilir. Satış kalıbı: borçta 120 ve 136, alacakta 392 (136 = 392 = tevkifat), 391 (KDV − tevkifat) ve 600.
"Sorumlu" ayrımı oneri/tevkifat_izi.py sorumlu_sec ile: tutar; 5/10'da (iki satır eşit) aynı defterde tutarla ayrılmış kod, sonra
tevkifatsız alışlardaki kullanım. Aynı fiş iki kez sayılmaz: depo anahtarı içerikten (rol, anahtar, hesap, fiş tarihi, tevkifat tutarı).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..oneri.tevkifat_izi import KURUS, Satir, kod_toplamlari, sorumlu_sec
from .okuyucu import Defter, Fis

KDV_ORANLARI = (1, 8, 10, 18, 20)
_SIFIR = Decimal("0.00")


@dataclass(frozen=True)
class TevkifatIzi:
    rol: str  # kesinti · sorumlu · satis · hesaplanan · izleme_alacak · izleme_borc
    anahtar: str  # oran yüzdesi ("50") ya da KDV oranı ("20"); izlemede ""
    hesap_kodu: str
    hesap_adi: str
    fis_tarihi: date
    tutar: Decimal  # fişin tevkifat tutarı (anahtarın parçası)


@dataclass(frozen=True)
class _Alis:
    fis: Fis
    oran: int
    kdv_orani: int | None
    tevkifat: Decimal
    kesinti: tuple[str, str]
    kdvler: dict[str, tuple[str, Decimal]]


def _satirlar(fis: Fis) -> list[Satir]:
    return [Satir(s.kod, s.ad, s.yon, s.tutar) for s in fis.satirlar]


def _n(tevkifat: Decimal, kdv: Decimal) -> int | None:
    """tevkifat ÷ kdv = N/10 (N 1–9, iki kuruş payla); değilse None."""
    if kdv <= 0:
        return None
    n = int((tevkifat * 10 / kdv).to_integral_value())
    return n if 1 <= n <= 9 and abs(kdv * n / 10 - tevkifat) <= KURUS * 2 else None


def _kdv_orani(satirlar: list[Satir], kdv: Decimal) -> int | None:
    matrah = sum((s.tutar for s in satirlar if s.yon == "B" and s.kok != "191"), _SIFIR)
    pay = KURUS * max(5, len(satirlar))
    return next((r for r in KDV_ORANLARI if abs(matrah * r / 100 - kdv) <= pay), None)


def _alis(fis: Fis) -> _Alis | None:
    satirlar = _satirlar(fis)
    kesintiler = [s for s in satirlar if s.kok == "360" and s.yon == "A"]
    if len(kesintiler) != 1 or any(s.kok == "360" and s.yon == "B" for s in satirlar) or not any(s.kok == "320" and s.yon == "A" for s in satirlar):
        return None
    kdvler = kod_toplamlari(satirlar, "191", "B")
    tevkifat = kesintiler[0].tutar
    if len(kdvler) < 2 or tevkifat <= 0:
        return None
    esit = [k for k, (_, t) in kdvler.items() if abs(t - tevkifat) <= KURUS]
    if not esit:
        return None
    oranlar = {n for s in satirlar if s.kok == "191" and s.yon == "B" and (len(esit) > 1 or s.kod not in esit)
               and (n := _n(tevkifat, s.tutar + tevkifat)) is not None}
    if len(oranlar) != 1:
        return None
    kdv = sum((t for _, t in kdvler.values()), _SIFIR)
    return _Alis(fis, oranlar.pop() * 10, _kdv_orani(satirlar, kdv), tevkifat, (kesintiler[0].kod, kesintiler[0].ad), kdvler)


def olagan_kullanim(defter: Defter) -> Counter[str]:
    """Tevkifatsız alış fişlerinde (alacakta 320, 360 yok) TEK 191 kodu olarak kullanılan hesaplar: olağan KDV'nin kanıtı."""
    sayac: Counter[str] = Counter()
    for fis in defter.fisler:
        if not fis.tutarli or any(s.kod.startswith("360") for s in fis.satirlar):
            continue
        kodlar = {s.kod for s in fis.satirlar if s.kod.startswith("191") and s.yon == "B"}
        if len(kodlar) == 1 and any(s.kod.startswith("320") and s.yon == "A" for s in fis.satirlar):
            sayac[next(iter(kodlar))] += 1
    return sayac


def _satis(fis: Fis) -> list[TevkifatIzi]:
    satirlar = _satirlar(fis)
    alacaklar, borclar = kod_toplamlari(satirlar, "136", "B"), kod_toplamlari(satirlar, "392", "A")
    hesaplananlar, satislar = kod_toplamlari(satirlar, "391", "A"), kod_toplamlari(satirlar, "600", "A")
    if len(alacaklar) != 1 or len(borclar) != 1 or not hesaplananlar or not satislar or not any(s.kok == "120" and s.yon == "B" for s in satirlar):
        return []
    (a_kod, (a_ad, tevkifat)), (b_kod, (b_ad, b_tutar)) = next(iter(alacaklar.items())), next(iter(borclar.items()))
    if tevkifat <= 0 or abs(tevkifat - b_tutar) > KURUS:
        return []
    uyan = [(k, ad, t, n) for k, (ad, t) in hesaplananlar.items() if (n := _n(tevkifat, t + tevkifat)) is not None]
    if len(uyan) != 1:
        return []
    h_kod, h_ad, h_tutar, n = uyan[0]
    izler = [TevkifatIzi("izleme_alacak", "", a_kod, a_ad, fis.tarih, tevkifat), TevkifatIzi("izleme_borc", "", b_kod, b_ad, fis.tarih, tevkifat),
             TevkifatIzi("hesaplanan", str(n * 10), h_kod, h_ad, fis.tarih, tevkifat)]
    kdv = h_tutar + tevkifat
    satis = [(k, ad) for k, (ad, t) in satislar.items() if any(abs(t * r / 100 - kdv) <= KURUS * 5 for r in KDV_ORANLARI)]
    if len(satis) == 1 or len(satislar) == 1:
        kod, ad = satis[0] if len(satis) == 1 else next((k, ad) for k, (ad, _) in satislar.items())
        izler.append(TevkifatIzi("satis", str(n * 10), kod, ad, fis.tarih, tevkifat))
    return izler


def izler(defter: Defter) -> list[TevkifatIzi]:
    """Defterin tevkifat izleri (defterdeki sırayla): alış fişi başına 360 ve — ayırt edilebildiyse — sorumlu 191; satış fişi başına
    hesaplanan, satış ve izleme çifti."""
    alislar = [a for fis in defter.fisler if fis.tutarli and (a := _alis(fis)) is not None]
    tutarla: set[str] = set()  # tutarla ayrılmış sorumlu kodları (3/10 gibi): 5/10'daki eşitliği aynı defterde çözer
    for a in alislar:
        esit = [k for k, (_, t) in a.kdvler.items() if abs(t - a.tevkifat) <= KURUS]
        if len(esit) == 1:
            tutarla.add(esit[0])
    kullanim = olagan_kullanim(defter)
    sonuc: list[TevkifatIzi] = []
    for a in alislar:
        sonuc.append(TevkifatIzi("kesinti", str(a.oran), *a.kesinti, a.fis.tarih, a.tevkifat))
        kod = sorumlu_sec({k: t for k, (_, t) in a.kdvler.items()}, a.tevkifat, tutarla, kullanim)
        if kod is not None and a.kdv_orani is not None:
            sonuc.append(TevkifatIzi("sorumlu", str(a.kdv_orani), kod, a.kdvler[kod][0], a.fis.tarih, a.tevkifat))
    for fis in defter.fisler:
        if fis.tutarli:
            sonuc += _satis(fis)
    return sonuc
