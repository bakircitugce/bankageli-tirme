"""
Dosyadan Z raporlarına (T-21 c, K-40 a) — yüklenen dosyanın (fotoğraf ya da PDF) HER sayfası ayrı bir Z raporudur: sayfa görüntüye
çevrilir, görüntüden okunur, çözülür. 🔴 Eskiden PDF'in yalnız ilk sayfası okunuyor, ötekiler sessizce atlanıyordu: 30 sayfalık
taramadan tek rapor çıkıyordu ve kimse fark etmiyordu (kural 9: sessiz hata yok).

- Sayfalar birbirinden bağımsızdır: motor bir sayfada çalışmazsa (ya da hiç yoksa) o sayfa boş alanlarla ve okuma.hata ile döner,
  öteki sayfalar düşmez. Sayfanın görüntüsü her durumda saklanır; alanlarını müşavir doldurur.
- Saklanan görüntü: fotoğrafta dosyanın kendisi; PDF'te sayfanın görüntüsü (JPEG) — her Z raporu ayrıntıda KENDİ sayfasını gösterir
  (ekran <img> çizer; PDF baytı orada görünmez). Okuma başarılıysa yönü düzeltilmiş görüntü saklanır.
- Okuma saniyeler sürer (sayfa başına bir tam okuma + tutar hücrelerinin yeniden okunuşu). Sayfalar PARALEL_SAYFA iş parçacığında yan
  yana okunur: motor ayrı süreçtir, iş parçacıkları yalnız bekler.
Görüntü olmayan dosyada GoruntuHatasi yükselir (bicim / dosya / cok_buyuk): çağıran 400 verir.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from typing import Any

from ..goruntu import satirlar as goruntu_satirlari
from ..goruntu import sayfa as goruntu_sayfa
from ..goruntu.motor import GoruntuHatasi
from . import cozucu, okuyucu
from .model import ZRaporu

gunluk = logging.getLogger("constat.zraporu")
PARALEL_SAYFA = 4  # aynı anda okunan sayfa; kutuda ölçüldü (docs/gorevler.md T-21 c)
SURUM = "z2"  # okuma.surum — z1: çok sayfalı PDF'in yalnız ilk sayfası okunurdu
_FOTOGRAF_TURU = {"jpeg": "image/jpeg", "png": "image/png"}


@dataclass(frozen=True)
class Sayfa:
    """Dosyanın bir sayfasından okunan Z raporu ve saklanacak görüntüsü."""

    no: int  # 1'den
    rapor: ZRaporu
    okuma: dict[str, object]
    gorsel: bytes
    gorsel_turu: str


def _coz(resim: Any, no: int, adet: int) -> tuple[ZRaporu, dict[str, object], Any]:
    """Tek sayfa → (rapor, okuma bilgisi, saklanacak görüntü). Motor hatası bu sayfada kalır: boş rapor + okuma.hata."""
    try:
        okunan = goruntu_satirlari.sayfa_okumasi(resim, no)
        rapor, tutanlar = cozucu.coz(okuyucu.adaylar(okunan))
    except GoruntuHatasi as hata:
        gunluk.warning("Z raporu görüntüden okunamadı (sayfa %d / %d: %s); alanlar müşaviri bekliyor", no, adet, hata.kod)
        return ZRaporu(), {"hata": hata.kod, "tutanlar": [], "okunan": [], "sayfa": no, "sayfa_sayisi": adet, "surum": SURUM}, resim
    dolu = [k for k, v in rapor.sozluk().items() if v not in (None, "", [], {})]
    return rapor, {"aci": okunan.aci, "guven": okunan.guven, "uyarilar": list(okunan.uyarilar), "sayfa": no, "sayfa_sayisi": adet, "tutanlar": tutanlar,
                   "okunan": dolu, "hata": None, "surum": SURUM, "birden_cok_rapor": okuyucu.birden_cok_rapor(okunan)}, okunan.resim


def oku(veri: bytes) -> list[Sayfa]:
    """Dosyanın sayfaları, sayfa sırasıyla; her biri ayrı Z raporu. İş parçacığında çağrılır (saniyeler sürer)."""
    bicim = goruntu_sayfa.bicim_bul(veri)
    resimler = goruntu_sayfa.goruntuler(veri)
    adet = len(resimler)
    if not adet:
        raise GoruntuHatasi("dosya", "Dosyada sayfa yok")
    with ThreadPoolExecutor(max_workers=min(PARALEL_SAYFA, adet), thread_name_prefix="z-sayfa") as havuz:
        cozumler = list(havuz.map(lambda sirali: _coz(sirali[1], sirali[0], adet), enumerate(resimler, start=1)))
    sayfalar: list[Sayfa] = []
    for no, (rapor, okuma, resim) in enumerate(cozumler, start=1):
        if bicim == "pdf":
            sayfalar.append(Sayfa(no, rapor, okuma, goruntu_sayfa.jpeg(resim), "image/jpeg"))
        else:
            sayfalar.append(Sayfa(no, rapor, okuma, veri, _FOTOGRAF_TURU[str(bicim)]))
    return sayfalar
