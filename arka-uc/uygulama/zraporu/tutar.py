"""
Görüntüden okunan tutarlar (Z raporu) — yazar kasa tutarı "*1.234,56" yazar. Gerçek fotoğraflarda (Tuğçe'nin örnek paketi, 18.11.2026,
maskeli ölçüm) motor yıldızı « “ " < > ya da rakam okudu, ayraçtan sonra boşluk koydu ("9. 999, 99"), binlik ayracı virgül okudu
("999,999,99"), tutarı birkaç sözcüğe böldü ("999." "999," "99") ve aynı rakamları üst üste binen ikinci bir kutuyla yeniden okudu.

- `tutar_oku`: SON ayracın ardından TAM İKİ rakam varsa kuruştur, öncekiler binliktir; rakam dışı her şey atılır. Kalıba uymayan yazım
  tutar sayılmaz (None) — tahmin yok.
- `obekler`: sayfanın sağ yarısındaki rakamlı sözcükler satır yüksekliğine göre öbeklenir; her öbeğin aday tutarları: sözcüklerin
  birleşimi, üst üste binen (ikinci okunuş) sözcük atılmış birleşimi ve öbeğin rakam beyaz listesiyle yeniden okunuşu (ölçüldü: biçimi
  tutan tutar 14'te 2 → 8). Hangi adayın doğru olduğuna kontroller karar verir (cozucu.py).
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from ..goruntu import hucre
from ..goruntu.motor import GoruntuHatasi, gunluk
from ..goruntu.satirlar import Satir, Sozcuk

_PARCA = re.compile(r"^[*«»“”\"'<>:;|]*[\d.,/]*\d[\d.,/]*$")
_TUTAR = re.compile(r"(\d[\d.,]*)[.,](\d{2})")
BEYAZ_LISTE = "0123456789.,*"


def tutar_oku(metin: str) -> Decimal | None:
    """OCR yazımı → tutar; kalıba uymazsa None."""
    sade = re.sub(r"\s+", "", metin)
    sade = re.sub(r"^[^\d]+", "", sade)
    eslesme = _TUTAR.fullmatch(sade)
    if eslesme is None:
        return None
    tam = re.sub(r"[.,]", "", eslesme.group(1))
    return Decimal(f"{int(tam)}.{eslesme.group(2)}")


@dataclass
class Obek:
    sozcukler: list[Sozcuk]
    adaylar: list[Decimal] = field(default_factory=list)

    @property
    def sol(self) -> int:
        return min(w.sol for w in self.sozcukler)

    @property
    def sag(self) -> int:
        return max(w.sag for w in self.sozcukler)

    @property
    def orta(self) -> float:
        return statistics.fmean(w.ust + w.yuk / 2 for w in self.sozcukler)

    @property
    def metin(self) -> str:
        return "".join(w.metin for w in self.sozcukler)


def satir_boyu(satirlar: list[Satir]) -> float:
    """Harfli sözcüklerin ortanca yüksekliği (piksel); eşleme payları bunun katıdır."""
    boylar = [w.yuk for s in satirlar for w in s.sozcukler if re.search(r"[^\W\d_]{2,}", w.metin)]
    return float(statistics.median(boylar)) if boylar else 20.0


def _ust_uste(a: Sozcuk, b: Sozcuk) -> bool:
    ortak = min(a.sag, b.sag) - max(a.sol, b.sol)
    return ortak > 0.5 * min(a.gen, b.gen)


def _adaylar(o: Obek) -> list[Decimal]:
    tekiller: list[Sozcuk] = []
    for w in sorted(o.sozcukler, key=lambda w: -w.gen):
        if not any(_ust_uste(w, t) for t in tekiller):
            tekiller.append(w)
    yazimlar = [o.metin, "".join(w.metin for w in sorted(tekiller, key=lambda w: w.sol))]
    sonuc: list[Decimal] = []
    for y in yazimlar:
        t = tutar_oku(y)
        if t is not None and t not in sonuc:
            sonuc.append(t)
    return sonuc


def obekler(satirlar: list[Satir], resim: Any, yeniden_oku: bool = True) -> list[Obek]:
    """Sayfanın sağ yarısındaki tutar öbekleri, üstten alta; aday tutarı olmayan öbek atılır."""
    sozcukler = [w for s in satirlar for w in s.sozcukler]
    if not sozcukler:
        return []
    sol_uc, sag_uc = min(w.sol for w in sozcukler), max(w.sag for w in sozcukler)
    sinir = sol_uc + 0.45 * (sag_uc - sol_uc)
    boy = satir_boyu(satirlar)
    parcalar = sorted((w for w in sozcukler if _PARCA.match(w.metin) and w.sag > sinir), key=lambda w: (w.ust + w.yuk / 2, w.sol))
    sonuc: list[Obek] = []
    for w in parcalar:
        orta = w.ust + w.yuk / 2
        hedef = next((o for o in sonuc if abs(o.orta - orta) <= 0.5 * boy and w.sol - o.sag <= 2.5 * boy and o.sol - w.sag <= 2.5 * boy), None)
        if hedef is None:
            sonuc.append(Obek([w]))
        else:
            hedef.sozcukler.append(w)
            hedef.sozcukler.sort(key=lambda s: s.sol)
    for o in sonuc:
        o.adaylar = _adaylar(o)
        if yeniden_oku:
            try:
                t = tutar_oku(hucre.hucre_yeniden_oku(resim, o.sozcukler, BEYAZ_LISTE))
            except GoruntuHatasi as hata:  # yeniden okuma yalnız yardımcı: düşerse ana okuma kalır, iz günlükte
                gunluk.warning("Z raporu: tutar hücresi yeniden okunamadı: %s", hata.kod)
                t = None
            if t is not None and t not in o.adaylar:
                o.adaylar.append(t)
    return [o for o in sonuc if o.adaylar]
