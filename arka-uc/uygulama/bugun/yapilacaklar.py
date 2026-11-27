"""
Bugün sayfasının yapılacaklar listesi (T-34 deneme): mükellef başına bekleyen işler — onay bekleyen belge, kararı bekleyen banka
hareketi, Luca'ya aktarılmayı bekleyen kayıt, mizanı yok ya da eski. Saf: sayılar depolardan gelir (her biri kendi modülünün "bekliyor"
tanımıyla: onay/depo, eslestirme/depo, aktarim/depo), burada birleştirilir ve sıralanır — en çok işi olan önce, eşitlikte mükellef
listesinin sırası (unvan). İşi olmayan mükellef listeye girmez, sayılır. Özelliği kapalı iş türü satırlarda alan olarak hiç yer almaz
(kural 8). Mizan "eski": yüklendiği günden bu yana MIZAN_ESKI_GUN'den fazla gün geçmiş (yeni cari kodu belirsizliğiyle aynı eşik, K-35).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime
from uuid import UUID

from ..donem.servis import TURKIYE
from ..oneri.cari_kodu import MIZAN_ESKI_GUN


@dataclass(frozen=True)
class Acik:
    """Hangi iş türlerinin özelliği açık (bayraklar)."""
    onay: bool = False
    banka: bool = False
    aktarim: bool = False
    mizan: bool = False


def mizan_durumu(yuklendi: datetime | None, bugun: date) -> str:
    """yok · eski · guncel — yükleme günü Türkiye saatiyle."""
    if yuklendi is None:
        return "yok"
    return "eski" if (bugun - yuklendi.astimezone(TURKIYE).date()).days > MIZAN_ESKI_GUN else "guncel"


def liste(mukellefler: Sequence[Mapping[str, object]], onay: Mapping[UUID, int], banka: Mapping[UUID, int], aktarim: Mapping[UUID, int],
          acik: Acik, bugun: date) -> dict[str, object]:
    """{"mukellefler": [{id, unvan, onay?, banka?, aktarim?, mizan?}], "isi_olmayan": n} — yalnız işi olan mükellefler, en çok işi olan önce."""
    satirlar: list[tuple[int, dict[str, object]]] = []
    isi_olmayan = 0
    for m in mukellefler:
        kimlik = m["id"]
        assert isinstance(kimlik, UUID)
        satir: dict[str, object] = {"id": str(kimlik), "unvan": m["unvan"]}
        is_sayisi = 0
        for ad, ac, sayilar in (("onay", acik.onay, onay), ("banka", acik.banka, banka), ("aktarim", acik.aktarim, aktarim)):
            if ac:
                satir[ad] = sayilar.get(kimlik, 0)
                is_sayisi += int(sayilar.get(kimlik, 0))
        if acik.mizan:
            yuklendi = m.get("duzen_yuklendi")
            satir["mizan"] = mizan_durumu(yuklendi if isinstance(yuklendi, datetime) else None, bugun)
            is_sayisi += 0 if satir["mizan"] == "guncel" else 1
        if is_sayisi:
            satirlar.append((is_sayisi, satir))
        else:
            isi_olmayan += 1
    satirlar.sort(key=lambda s: -s[0])  # sıralama kararlı: eşitlikte mükellef listesinin sırası (unvan) korunur
    return {"mukellefler": [s for _, s in satirlar], "isi_olmayan": isi_olmayan}
