"""
Geçmiş defterin banka izleri (T-9 c ikinci kısım (3), K-43 b) — okunmuş yevmiye defterinin TUTARLI banka fişlerindeki (içinde 102
satırı olan fiş) 102 dışı her yaprak satırı: hesap, ad, temizlenmiş açıklama (satırın kendi açıklaması, yoksa fişinki; rakamlı parçalar
ve işlem kelimeleri atılır — oneri/metin.py aciklama_temizle), ilk ve son tarih. Banka hareketinin karşı hesabını öğrenmenin belleğine
girer (eslestirme/ogrenme.py, eslestirme/depo.py ogrenme_bellegi). Tutmayan fiş öğrenmeye alınmaz (T-20 ile aynı).
Gerçek defter ölçümü (22.11, örnek paket): 640 satır; tek başına (ilk ay, müşavirin seçimi yokken) tanınmayan 210 hareketin 11'ine öneri:
9 doğru · 2 ana hesabı doğru · 0 yanlış — büronun defter açıklaması çoğunlukla bankanınkinden farklı; asıl öğrenme müşavirin seçimlerinden.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from ..oneri.metin import aciklama_temizle
from .okuyucu import Defter

BANKA_KOKU = "102"


@dataclass(frozen=True)
class BankaIzi:
    hesap_kodu: str
    hesap_adi: str
    metin: str
    ilk_tarih: date
    son_tarih: date


def _kok(kod: str) -> str:
    return kod.split(".")[0]


def banka_izleri(defter: Defter) -> list[BankaIzi]:
    """Tutarlı banka fişlerinin 102 dışı satırları; hesap + metin başına bir iz (ad en son görüldüğü fiştekidir), sıralı."""
    gorulen: dict[tuple[str, str], list[object]] = {}  # (kod, metin) → [ad, ilk, son]
    for fis in defter.fisler:
        if not fis.tutarli or not any(_kok(s.kod) == BANKA_KOKU for s in fis.satirlar):
            continue
        for s in fis.satirlar:
            metin = aciklama_temizle(s.aciklama or fis.aciklama)
            if _kok(s.kod) == BANKA_KOKU or not metin:
                continue
            kayit = gorulen.setdefault((s.kod, metin), [s.ad, fis.tarih, fis.tarih])
            if fis.tarih < kayit[1]:  # type: ignore[operator]
                kayit[1] = fis.tarih
            if fis.tarih >= kayit[2]:  # type: ignore[operator]
                kayit[0], kayit[2] = (s.ad or kayit[0]), fis.tarih
    return [BankaIzi(kod, str(ad), metin, ilk, son) for (kod, metin), (ad, ilk, son) in sorted(gorulen.items())]  # type: ignore[misc]
