"""
Yön düzeltmesi (T-18; Parity ocr_yon.py, T-117) — 🔴 Parity'de gerçek banka taramaları 180° ters geldi: motor ters sayfayı okuyup anlamsız
harf yığını üretir ve her sözcüğe düşük güven verir. Düz okumanın ortalama sözcük güveni SUPHE_GUVENI'nin altındaysa yön, motorun yön
tespitiyle (OSD, "Rotate: N") bulunur; görüntü döndürülür, sayfa yeniden okunur; yeni okuma daha güvenliyse o kalır — döndürülmüş
görüntüyle birlikte, okuyucu hücreyi aynı koordinatlarda yeniden okusun diye. Dik sayfada yön tespiti hiç çalışmaz (ek süre yok).

Yön tespiti çalışmazsa ya da döndürme okumayı düzeltmezse düz okuma kalır ve sonuca uyarı düşer (yon_tespiti_calismadi · yon_duzelmedi):
sessiz değil. Uygulanan açı da sonuçta: kaç kez devreye girdiği okuyucunun sakladığı sonuçtan sayılır (kural 22).
Ölçüm (Parity, 02.10.2026; 3+ harfli sözcüklerin ortalama güveni): dik sayfalar 87–94, ters taranmış gerçek sayfalar 17–28; eşik ortada.
🔴 Sözcük biçimine bakan ölçüt (harf + rakam karışık, temiz sözcük oranı) ters sayfayı ayırmıyordu: ters yazı da yalnız harften sözcükler
üretiyor. Okuma ve yön tespiti parametre olarak gelir (satirlar.py verir): döngüsel içe aktarma yok, sınaması kolay.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

from .motor import GoruntuHatasi, gunluk

if TYPE_CHECKING:
    from .satirlar import Satir

SUPHE_GUVENI = 50.0  # ortalama sözcük güveni bunun altındaysa yazı muhtemelen ters ya da yan
_EN_AZ_SOZCUK = 8  # bundan az sözcüklü (boş ya da neredeyse boş) sayfada ölçüm anlamsız: yön tespiti çalışmaz


@dataclass(frozen=True)
class YonSonucu:
    resim: Any  # PIL görüntüsü: döndürüldüyse döndürülmüş hâli
    satirlar: list[Satir]
    aci: int  # uygulanan saat yönü dönüş: 0 · 90 · 180 · 270
    uyarilar: tuple[str, ...]


def ortalama_guven(satirlar: Sequence[Satir]) -> float | None:
    """3+ harfli sözcüklerin ortalama güveni (0–100); yeterli sözcük yoksa None."""
    guvenler = [w.guven for s in satirlar for w in s.sozcukler if len(w.metin) >= 3]
    return sum(guvenler) / len(guvenler) if len(guvenler) >= _EN_AZ_SOZCUK else None


def yon_acisi(osd_ciktisi: str) -> int:
    """Yön tespiti çıktısındaki "Rotate: N" — sayfayı dik okumak için SAAT YÖNÜNDE döndürülecek açı (0/90/180/270); yoksa 0."""
    eslesme = re.search(r"Rotate:\s*(\d+)", osd_ciktisi)
    return int(eslesme.group(1)) % 360 if eslesme else 0


def yonu_duzelt(resim: Any, satirlar: list[Satir], sayfa_no: int, sayfayi_oku: Callable[[Any, int], list[Satir]],
                osd: Callable[[Any], str]) -> YonSonucu:
    """Düz okuma şüpheliyse yön bulunur, görüntü döndürülüp `sayfayi_oku` ile yeniden okunur; daha güvenli okuma kalır."""
    guven = ortalama_guven(satirlar)
    if guven is None or guven >= SUPHE_GUVENI:
        return YonSonucu(resim, satirlar, 0, ())
    try:
        aci = yon_acisi(osd(resim))
    except GoruntuHatasi as hata:
        gunluk.warning("görüntüden okuma: sayfa %d şüpheli (güven %.0f) ama yön tespiti çalışmadı: %s", sayfa_no, guven, hata.kod)
        return YonSonucu(resim, satirlar, 0, ("yon_tespiti_calismadi",))
    if aci == 0:
        return YonSonucu(resim, satirlar, 0, ())
    # 🔴 Motorun açısı saat yönüdür, PIL rotate saat yönünün tersine döndürür: açı eksiyle verilir (90/270'te fark eder, 180'de etmez)
    donuk = resim.rotate(-aci, expand=True)
    yeni = sayfayi_oku(donuk, sayfa_no)
    yeni_guven = ortalama_guven(yeni)
    if yeni_guven is None or yeni_guven <= guven:
        gunluk.warning("görüntüden okuma: sayfa %d %d° döndürüldü ama okuma düzelmedi (güven %.0f → %s); düz okuma kaldı",
                       sayfa_no, aci, guven, "yok" if yeni_guven is None else f"{yeni_guven:.0f}")
        return YonSonucu(resim, satirlar, 0, ("yon_duzelmedi",))
    gunluk.info("görüntüden okuma: sayfa %d %d° döndürüldü (güven %.0f → %.0f)", sayfa_no, aci, guven, yeni_guven)
    return YonSonucu(donuk, yeni, aci, ())
