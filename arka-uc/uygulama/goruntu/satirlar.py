"""
Sözcükler ve satırlar (T-18; Parity ocr.py `_satirlar`) — motorun TSV çıktısı (her sözcük: metin, kutu, güven) satırlara gruplanır.
Satır anahtarı motorun kendi blok / paragraf / satır numarasıdır; satırlar üstten alta, sözcükler soldan sağa dizilir. Konumlar
görüntünün pikselidir (PDF'ten çizilen sayfada 300 dpi: 1 PDF noktası = 300/72 piksel); okuyucular sütunu konumdan bulur.

`oku(icerik)`: belgenin (PDF ya da fotoğraf) bütün sayfaları → SayfaOkumasi: yönü düzeltilmiş görüntü, satırlar, uygulanan açı, ortalama
sözcük güveni, uyarılar. Döndürülmüş görüntü okumayla birlikte döner ki okuyucu hücreyi aynı koordinatlarda yeniden okusun (hucre.py).
Açı, güven ve uyarılar okuyucunun sakladığı sonuca girer: yön düzeltmesinin ve düşük güvenin kaç kez görüldüğü sayılabilir (kural 22).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from . import motor, sayfa, yon

DIL = "tur"
PSM = 6  # sayfa tek düzgün yazı bloğu: satır sırası ve sözcük kutuları korunur (Parity'nin banka taramalarında ölçülen kip)


@dataclass(frozen=True)
class Sozcuk:
    metin: str
    sol: int
    ust: int
    gen: int
    yuk: int
    guven: float  # motorun güveni, 0–100

    @property
    def sag(self) -> int:
        return self.sol + self.gen

    @property
    def alt(self) -> int:
        return self.ust + self.yuk


@dataclass(frozen=True)
class Satir:
    sayfa: int  # 1'den
    no: int  # sayfadaki satır sırası, 1'den
    sozcukler: tuple[Sozcuk, ...]

    @property
    def metin(self) -> str:
        return " ".join(s.metin for s in self.sozcukler)


@dataclass(frozen=True)
class SayfaOkumasi:
    no: int  # 1'den
    resim: Any  # PIL görüntüsü, yönü düzeltilmiş
    satirlar: tuple[Satir, ...]
    aci: int  # sayfayı dik okumak için uygulanan saat yönü dönüş: 0 · 90 · 180 · 270
    guven: float | None  # 3+ harfli sözcüklerin ortalama güveni (0–100); sözcük azsa None
    uyarilar: tuple[str, ...]  # yon_tespiti_calismadi · yon_duzelmedi (yon.py)


def tsv_coz(tsv: str, sayfa_no: int) -> list[Satir]:
    """Motorun TSV çıktısı → satırlar. Başlık satırı ve metinsiz satırlar (sayfa, blok, satır kayıtları) atlanır. Sayıya çevrilemeyen
    satır (motor yazmaz; yine de) bütün sayfayı düşürmez: atlanır ve günlüğe yazılır."""
    gruplar: dict[tuple[int, int, int], list[Sozcuk]] = {}
    for satir in tsv.splitlines()[1:]:
        p = satir.split("\t")
        if len(p) < 12 or not p[11].strip():
            continue
        try:
            gruplar.setdefault((int(p[2]), int(p[3]), int(p[4])), []).append(
                Sozcuk(p[11].strip(), int(p[6]), int(p[7]), int(p[8]), int(p[9]), float(p[10])))
        except ValueError:
            motor.gunluk.warning("görüntüden okuma: sayfa %d'de çözülemeyen motor satırı atlandı", sayfa_no)
    sirali = sorted(gruplar.values(), key=lambda s: (min(w.ust for w in s), min(w.sol for w in s)))
    return [Satir(sayfa_no, no, tuple(sorted(s, key=lambda w: w.sol))) for no, s in enumerate(sirali, start=1)]


def sayfayi_oku(resim: Any, sayfa_no: int, psm: int = PSM) -> list[Satir]:
    """Görüntüyü motorla okur (Türkçe model, sözcük kutularıyla)."""
    return tsv_coz(motor.oku(sayfa.png(resim), ["-l", DIL, "--psm", str(psm), "tsv"]), sayfa_no)


def _yon_tespiti(resim: Any) -> str:
    return motor.oku(sayfa.png(resim), ["--psm", "0"])


def sayfa_okumasi(resim: Any, sayfa_no: int) -> SayfaOkumasi:
    """Tek görüntü: okunur, yönü şüpheliyse düzeltilir (yon.py)."""
    sonuc = yon.yonu_duzelt(resim, sayfayi_oku(resim, sayfa_no), sayfa_no, sayfayi_oku, _yon_tespiti)
    return SayfaOkumasi(sayfa_no, sonuc.resim, tuple(sonuc.satirlar), sonuc.aci, yon.ortalama_guven(sonuc.satirlar), sonuc.uyarilar)


def oku(icerik: bytes) -> list[SayfaOkumasi]:
    """Belgenin (PDF, JPEG, PNG) bütün sayfaları, sayfa sırasıyla. Okunamazsa GoruntuHatasi (motor.py)."""
    return [sayfa_okumasi(resim, no) for no, resim in enumerate(sayfa.goruntuler(icerik), start=1)]
