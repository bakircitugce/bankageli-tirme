"""
Hesap planını geçmiş defterle tamamlama (T-24, K-34 b) — mizan yalnız bakiyesi olan hesapları taşıyabilir (bakiyesi sıfırlanan hesaplar
listede yok; gerçek örnekte defterin üç ayında kullanılan 351 hesabın 279'u bakiyeli mizanda yoktu). Geçmiş yevmiye defterinde görülüp
planda olmayan hesaplar plana "defterden" (mukellef_hesaplari.kaynak) diye eklenir; düzen (KDV, satış, gider, cari düzeni) birleşik
plandan yeniden çıkarılır. Müşavir ek bir şey yapmaz.

- Her çağrıda baştan kurulur (tekrarlanabilir): plan mizanın satırları + defterin bugünkü hesap listesiyle yeniden yazılır.
- Defterden gelen hesabın tutarı yoktur (0): tutarlar mizana aittir; "en çok kullanılan" seçimi defter hesabını öne almaz.
- Mizan yoksa plan kurulmaz (plan mizanla başlar; defterin hesapları saklıdır, mizan yüklenince eklenir).
- Bayrak HESAP_PLANI_DEFTERDEN kapalıyken çağıran bunu hiç çağırmaz.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

import psycopg

from ..defter import depo as defter_depo
from ..mizan.cozumle import birlesik_duzen
from ..mizan.excel_okuyucu import MizanBelgesi, MizanSatiri
from ..mizan.hesap_plani import kur
from . import depo

_SIFIR = Decimal("0.00")


@dataclass(frozen=True)
class Tamamlama:
    eklenen: int  # plana defterden eklenen hesap
    degisti: bool  # plan (kod, ad, kaynak) bir önceki hâlinden farklı mı — bekleyen öneriler buna göre yenilenir
    kokler: dict[str, int]  # eklenen hesapların 3 haneli kökü → sayı (ölçüm ve ekran)


def tamamla(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> Tamamlama | None:
    """Planı defterle tamamlar; mizan yoksa None."""
    duzen = depo.duzen(bag, buro_id, mukellef_id)
    if duzen is None:
        return None
    once = depo.hesaplar(bag, buro_id, mukellef_id)
    mizan = [h for h in once if h["kaynak"] == "mizan"]
    bilinen = {str(h["kod"]) for h in mizan}
    eklenecek = [h for h in defter_depo.defter_hesaplari(bag, buro_id, mukellef_id) if str(h["kod"]) not in bilinen]
    satirlar = [MizanSatiri(str(h["kod"]), str(h["ad"]), h["para_birimi"], Decimal(str(h["borc"])), Decimal(str(h["alacak"])),  # type: ignore[arg-type]
                            Decimal(str(h["borc_bakiyesi"])), Decimal(str(h["alacak_bakiyesi"]))) for h in mizan]
    satirlar += [MizanSatiri(str(h["kod"]), str(h["ad"]), None, _SIFIR, _SIFIR, _SIFIR, _SIFIR) for h in eklenecek]
    satirlar.sort(key=lambda s: s.kod)  # metin sırası kademe sırasıdır: 120 < 120.01 < 120.01.001 < 121
    plan = kur(MizanBelgesi("", "", None, None, satirlar, None, "", 0))
    defterden = {str(h["kod"]) for h in eklenecek}
    yeni = [{"kod": h.kod, "ad": h.ad, "kademe": h.kademe, "derinlik": h.derinlik, "ust": h.ust, "yaprak": h.yaprak, "para_birimi": h.para_birimi,
             "borc": h.borc, "alacak": h.alacak, "borc_bakiyesi": h.borc_bakiyesi, "alacak_bakiyesi": h.alacak_bakiyesi,
             "kaynak": "defter" if h.kod in defterden else "mizan"} for h in plan.hesaplar.values()]
    degisti = {(str(h["kod"]), str(h["ad"]), str(h["kaynak"])) for h in once} != {(str(h["kod"]), str(h["ad"]), str(h["kaynak"])) for h in yeni}
    kokler: dict[str, int] = {}
    for kod in sorted(defterden):
        kokler[kod.split(".")[0][:3]] = kokler.get(kod.split(".")[0][:3], 0) + 1
    if degisti:
        depo.hesaplari_kaydet(bag, buro_id, mukellef_id, yeni)
    cozum = birlesik_duzen(duzen["cozum"], plan, {"hesap": len(defterden), "kokler": kokler})  # type: ignore[arg-type]
    depo.cozum_guncelle(bag, buro_id, mukellef_id, cozum)
    return Tamamlama(len(defterden), degisti, kokler)
