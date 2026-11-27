"""
Hesap planı yapısı — mizan satırlarından kademeler, üst-alt ilişkisi, yapraklar, ana grup toplamları ve tutarlılık.

Tek Düzen Hesap Planı kademeleri: 1 hane sınıf (1 Dönen Varlıklar), 2 hane grup (10 Hazır Değerler), 3 hane hesap
(100 Kasa), noktadan sonrası alt hesap (100.01, 100.01.001). Üst hesap, kodun bir kısa önekidir; yoksa en yakın var
olan önek alınır. Yaprak = altında hesap olmayan.
Toplamlar iki bağımsız yoldan (kural 5): sınıf toplamları ve 3 haneli hesap toplamları; dosyanın TOPLAM satırı varsa
üçüncü. Tutmayan toplam gizlenmez, `tutarli` ve `fark` ile raporlanır. Ayrıca her üst hesap altlarının toplamıyla karşılaştırılır
(hareket ve net bakiye ayrı): yalnız bakiyesi olan hesapları taşıyan mizan böyle tanınır (K-34, `yalniz_bakiyeli`).
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from decimal import Decimal

from ..para import toplam
from .excel_okuyucu import MizanBelgesi, MizanSatiri

KADEME_ADLARI = {1: "sinif", 2: "grup", 3: "hesap"}


@dataclass
class Hesap:
    kod: str
    ad: str
    para_birimi: str | None
    borc: Decimal
    alacak: Decimal
    borc_bakiyesi: Decimal
    alacak_bakiyesi: Decimal
    kademe: str  # sinif · grup · hesap · alt
    derinlik: int  # alt hesapta noktadan sonraki parça sayısı (100.01 → 1, 100.01.001 → 2); diğerlerinde 0
    ust: str | None = None
    yaprak: bool = True

    @property
    def kok(self) -> str:
        """3 haneli büyük defter hesabı (100.01.001 → 100); sınıf ve grupta kodun kendisi."""
        return self.kod.split(".")[0][:3]

    @property
    def son_parca(self) -> str:
        return self.kod.rsplit(".", 1)[-1] if "." in self.kod else self.kod

    @property
    def hareket(self) -> Decimal:
        return self.borc + self.alacak


@dataclass
class HesapPlani:
    hesaplar: dict[str, Hesap]
    cocuklar: dict[str, list[str]] = field(default_factory=dict)
    toplam_satiri: tuple[Decimal, Decimal, Decimal, Decimal] | None = None

    def hesap(self, kod: str) -> Hesap | None:
        return self.hesaplar.get(kod)

    def altindakiler(self, kod: str) -> list[Hesap]:
        """Doğrudan alt hesaplar, dosya sırasıyla."""
        return [self.hesaplar[k] for k in self.cocuklar.get(kod, [])]

    def yapraklar_altinda(self, kod: str) -> list[Hesap]:
        """Hesabın altındaki bütün yapraklar (120 → 120.01.0001 …); üst zinciri izlenir, metin öneki değil."""
        return [h for h in self.hesaplar.values() if h.yaprak and h.kod != kod and kod in self.ustler(h.kod)]

    def ustler(self, kod: str) -> list[str]:
        """Üst zinciri: 100.01.001 → [100.01, 100, 10, 1]."""
        zincir: list[str] = []
        ust = self.hesaplar[kod].ust if kod in self.hesaplar else None
        while ust is not None:
            zincir.append(ust)
            ust = self.hesaplar[ust].ust
        return zincir

    def ikinci_kademe(self, kod: str, kok: str) -> str | None:
        """Kökün doğrudan altındaki ata (600.99.001, 600 → 600.99)."""
        for ust in self.ustler(kod):
            if self.hesaplar[ust].ust == kok:
                return ust
        return None

    def siniflar(self) -> list[Hesap]:
        return [h for h in self.hesaplar.values() if h.kademe == "sinif"]

    def kademe_sayilari(self) -> dict[str, int]:
        sayac = Counter(h.kademe if h.kademe != "alt" else f"alt{h.derinlik}" for h in self.hesaplar.values())
        return dict(sorted(sayac.items()))

    def alt_toplam_denetimi(self) -> dict[str, object]:
        """Üst hesap = altlarının toplamı mı: hareket (borç ve alacak) ve net bakiye ayrı ayrı sayılır; sıfır bakiyeli yaprak sayısı.
        🔴 Yalnız bakiyesi olan hesapları taşıyan mizanda (K-34; müşavirin gerçek dosyası, 19.11) bakiyesi sıfırlanan hesaplar satır olarak
        yoktur: üstün hareketi altlarının toplamından büyük kalır, net bakiye yine tutar (eksik hesapların bakiyesi sıfırdır) ve hiç sıfır
        bakiyeli yaprak görünmez. Gerçek dosyada: hareketi tutmayan üst 15 / 87, net bakiyesi tutmayan 0, sıfır bakiyeli yaprak 0;
        aynı firmanın açık mizanında üçü de tutarlı ve 568 sıfır bakiyeli yaprak."""
        hareket: list[str] = []
        net: list[str] = []
        for ust, kodlar in self.cocuklar.items():
            u, altlar = self.hesaplar[ust], [self.hesaplar[k] for k in kodlar]
            if toplam([h.borc for h in altlar]) != u.borc or toplam([h.alacak for h in altlar]) != u.alacak:
                hareket.append(ust)
            if toplam([h.borc_bakiyesi - h.alacak_bakiyesi for h in altlar]) != u.borc_bakiyesi - u.alacak_bakiyesi:
                net.append(ust)
        sifir = sum(1 for h in self.hesaplar.values() if h.yaprak and h.borc_bakiyesi == h.alacak_bakiyesi)
        return {"hareket_tutmayan_ust": hareket, "net_tutmayan_ust": net, "sifir_bakiyeli_yaprak": sifir}

    def toplamlar(self) -> dict[str, object]:
        """İki bağımsız yol + dosyanın TOPLAM satırı; tutuyor mu (borç = alacak) ve yollar birbirini tutuyor mu; mizan yalnız bakiyesi
        olan hesapları mı taşıyor (hareketi altlarını tutmayan üst var, net bakiyesi tutmayan yok, sıfır bakiyeli yaprak yok)."""
        siniflar = self.siniflar()
        hesaplar3 = [h for h in self.hesaplar.values() if h.kademe == "hesap"]
        yol1 = (toplam([h.borc for h in siniflar]), toplam([h.alacak for h in siniflar]))
        yol2 = (toplam([h.borc for h in hesaplar3]), toplam([h.alacak for h in hesaplar3]))
        yollar = [yol1, yol2]
        if self.toplam_satiri is not None:
            yollar.append((self.toplam_satiri[0], self.toplam_satiri[1]))
        tutarli = all(y == yol1 for y in yollar)
        alt = self.alt_toplam_denetimi()
        hareket, net = alt["hareket_tutmayan_ust"], alt["net_tutmayan_ust"]
        assert isinstance(hareket, list) and isinstance(net, list)
        yalniz_bakiyeli = bool(hareket) and not net and alt["sifir_bakiyeli_yaprak"] == 0
        return {
            "borc": yol1[0], "alacak": yol1[1], "fark": yol1[0] - yol1[1], "tutuyor": yol1[0] == yol1[1],
            "yollar_tutarli": tutarli, "uc_haneli_borc": yol2[0], "uc_haneli_alacak": yol2[1],
            "toplam_satiri_borc": self.toplam_satiri[0] if self.toplam_satiri else None,
            "toplam_satiri_alacak": self.toplam_satiri[1] if self.toplam_satiri else None,
            "yalniz_bakiyeli": yalniz_bakiyeli, "hareketi_tutmayan_ust": len(hareket), "bakiyesi_tutmayan_ust": len(net),
            "alt_tutmayan_ornek": sorted(set(net) | set(hareket))[:5],
        }


def _kademe(kod: str) -> tuple[str, int]:
    if "." in kod:
        return "alt", kod.count(".")
    return KADEME_ADLARI.get(len(kod), "alt"), 0


def _ust_kodu(kod: str, varolan: set[str]) -> str | None:
    """Kodun en yakın var olan öneki: 100.01.001 → 100.01 → 100 → 10 → 1."""
    aday = kod
    while True:
        if "." in aday:
            aday = aday.rsplit(".", 1)[0]
        elif len(aday) > 1:
            aday = aday[:-1]
        else:
            return None
        if aday in varolan:
            return aday


def kur(belge: MizanBelgesi) -> HesapPlani:
    """Mizan satırlarından planı kurar; çift kod gelirse ilki kalır, ikincisi uyarıya yazılır."""
    hesaplar: dict[str, Hesap] = {}
    for s in belge.satirlar:
        if s.kod in hesaplar:
            belge.uyarilar.append(f"hesap kodu iki kez geçiyor: {s.kod} ({s.ad!r}); ilki alındı")
            continue
        kademe, derinlik = _kademe(s.kod)
        hesaplar[s.kod] = _hesap(s, kademe, derinlik)
    plan = HesapPlani(hesaplar, toplam_satiri=belge.toplam_satiri)
    varolan = set(hesaplar)
    for h in hesaplar.values():
        h.ust = _ust_kodu(h.kod, varolan)
        if h.ust is not None:
            plan.cocuklar.setdefault(h.ust, []).append(h.kod)
    for h in hesaplar.values():
        h.yaprak = h.kod not in plan.cocuklar
    return plan


def _hesap(s: MizanSatiri, kademe: str, derinlik: int) -> Hesap:
    return Hesap(s.kod, s.ad, s.para_birimi, s.borc, s.alacak, s.borc_bakiyesi, s.alacak_bakiyesi, kademe, derinlik)
