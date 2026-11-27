"""
Plan seçici — kayıt satırı için hesabı MÜKELLEFİN KENDİ hesap planından seçer (T-2/T-3: mizandan okunan hesaplar ve düzen).

Cari: 120/320 yaprakları arasında ada göre eşleşme (eşleşti ≥ 0,85 · benzer ≥ 0,50 · yoksa yeni); yeni cari kodu mükellefin
düzeniyle üretilir (cari_kodu.py: harf grubu ya da düz sıra; T-25). KDV: 191/391 alt hesabı orana göre (düzen.kdv); satış: 600
alt hesabı orana göre (ikili düzende en çok kullanılan; orana uyan yoksa oran yazmayan yaprak, o da yoksa üst hesap — T-36); gider: 7xx yaprakları adındaki kelimeye göre, yoksa maliyet seçeneğine
göre üst hesap. Plan yoksa (mizan yüklenmemiş) Tekdüzen'in standart kodları, düşük güvenle. Hiçbir seçim sessiz değildir: her
Secim durumunu taşır, motor bunu nedene ve güvene çevirir.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

import psycopg

from ..mukellef import depo as mukellef_depo
from .cari_kodu import mizansiz_cari_kodu, yeni_cari_kodu
from .metin import benzerlik, buyut, kucult

STANDART = {
    "100": "Kasa", "108": "Diğer Hazır Değerler", "120": "Alıcılar", "153": "Ticari Mallar", "191": "İndirilecek KDV", "253": "Tesis, Makine ve Cihazlar",
    "254": "Taşıtlar", "255": "Demirbaşlar", "320": "Satıcılar", "360": "Ödenecek Vergi ve Fonlar", "391": "Hesaplanan KDV",
    "600": "Yurtiçi Satışlar", "611": "Satış İskontoları (-)", "740": "Hizmet Üretim Maliyeti", "760": "Pazarlama, Satış ve Dağıtım Giderleri",
    "770": "Genel Yönetim Giderleri", "793": "Dışarıdan Sağlanan Fayda ve Hizmetler", "794": "Çeşitli Giderler",
    "689": "Diğer Olağandışı Gider ve Zararlar (-)",
}
ESLESME_ESIGI, BENZER_ESIGI = Decimal("0.85"), Decimal("0.50")
GIDER_KELIMELERI: dict[str, tuple[str, ...]] = {
    "akaryakit": ("akaryakıt", "yakıt"), "nakliye": ("nakliye", "nakliyat", "kargo", "taşıma"), "kira": ("kira",),
    "enerji": ("elektrik", "doğalgaz", "enerji"), "iletisim": ("telefon", "internet", "haberleşme"), "bakim": ("bakım", "onarım", "tamir"),
    "ofis": ("kırtasiye", "sarf", "ofis"), "yemek": ("yemek",), "reklam": ("reklam", "tanıtım"), "danismanlik": ("danışmanlık", "müşavir", "muhasebe", "hukuk"),
    "sigorta": ("sigorta",), "hizmet": ("hizmet",),
}
DEMIRBAS_KOKLERI = {"demirbas": "255", "tasit": "254", "makine": "253"}


@dataclass(frozen=True)
class Hesap:
    kod: str
    ad: str
    ust: str | None
    yaprak: bool
    borc: Decimal
    alacak: Decimal

    @property
    def son_parca(self) -> str:
        return self.kod.rsplit(".", 1)[-1]

    @property
    def hareket(self) -> Decimal:
        return self.borc + self.alacak


@dataclass(frozen=True)
class Secim:
    kod: str
    ad: str
    durum: str  # eslesti · benzer · yeni · oransiz (T-36: satışta oran yazmayan yaprak) · ust · standart
    benzerlik: Decimal | None = None
    yeni: bool = False  # hesap planında yok: kayıt öncesi açılmalı
    grup_yeni: bool = False  # harf grubu da yok
    ikili: bool = False  # aynı oran iki ayrı düzende (oransızda: birden çok aday); en çok kullanılan seçildi


class Plan:
    """Mükellefin hesap planı + mizandan okunan düzen (cozum)."""

    def __init__(self, hesaplar: Iterable[Hesap], cozum: Mapping[str, object] | None, yuklendi: date | None = None) -> None:
        self.hesaplar: dict[str, Hesap] = {h.kod: h for h in hesaplar}
        self.cozum: Mapping[str, object] = cozum or {}
        self.yuklendi = yuklendi  # mizanın yüklendiği gün; bilinmiyorsa None (K-35: eski mizanda yeni kod uyarısı)
        self.tevkifat_ayrilmis: frozenset[str] = frozenset()  # T-26 b: öğrenilen "sorumlu sıfatıyla" hesaplar (olağan seçimde dışarıda)

    @classmethod
    def satirlardan(cls, satirlar: Iterable[Mapping[str, object]], cozum: Mapping[str, object] | None, yuklendi: date | None = None) -> Plan:
        return cls((Hesap(str(s["kod"]), str(s["ad"]), str(s["ust"]) if s.get("ust") else None, bool(s["yaprak"]),
                          Decimal(str(s.get("borc") or 0)), Decimal(str(s.get("alacak") or 0))) for s in satirlar), cozum, yuklendi)

    def var(self, kod: str) -> bool:
        return kod in self.hesaplar

    def ayrilmis_ile(self, kodlar: frozenset[str]) -> Plan:
        """Aynı plan (hesaplar paylaşılır), olağan seçimde dışarıda tutulacak ek kodlarla (T-26 b; tevkifat.ayrilmis_plan)."""
        yeni = Plan((), self.cozum, self.yuklendi)
        yeni.hesaplar = self.hesaplar
        yeni.tevkifat_ayrilmis = self.tevkifat_ayrilmis | kodlar
        return yeni

    def altindakiler(self, kod: str) -> list[Hesap]:
        return [h for h in self.hesaplar.values() if h.ust == kod]

    def yapraklar_altinda(self, kok: str) -> list[Hesap]:
        return [h for h in self.hesaplar.values() if h.yaprak and h.kod.startswith(kok + ".")]

    def en_cok_kullanilan(self, adaylar: list[Hesap]) -> Hesap | None:
        return max(adaylar, key=lambda h: (h.hareket, h.kod), default=None) if adaylar else None


def plan_yukle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> Plan | None:
    satirlar = mukellef_depo.hesaplar(bag, buro_id, mukellef_id)
    if not satirlar:
        return None
    duzen = mukellef_depo.duzen(bag, buro_id, mukellef_id)
    yuklendi = duzen["yuklendi"].date() if duzen and duzen.get("yuklendi") else None  # type: ignore[union-attr]
    return Plan.satirlardan(satirlar, duzen["cozum"] if duzen else None, yuklendi)  # type: ignore[arg-type]


def _ust_ya_da_standart(plan: Plan | None, kok: str) -> Secim:
    if plan is not None and plan.var(kok):
        return Secim(kok, plan.hesaplar[kok].ad, "ust", yeni=True)
    return Secim(kok, STANDART.get(kok, kok), "standart", yeni=True)


def cari_sec(plan: Plan | None, kok: str, ad: str, dolu: Mapping[str, str] | None = None) -> Secim:
    """120 (alıcı) ya da 320 (satıcı) altında karşı tarafı bulur; yoksa düzenle yeni kod önerir. `dolu`: plan dışında bilinen
    cari kodları (kod → ad; K-35) — yeni kod bunların da üstünden verilir. 🔴 T-45: mizan (ya da plandaki kök) yokken de her karşı
    tarafa ayrı, sıralı bir kod verilir; eskiden hepsine kökün kendisi (120 / 320) veriliyordu ve ikinci firma onayda reddediliyordu."""
    if plan is None or not plan.var(kok):
        return Secim(mizansiz_cari_kodu(kok, dolu or {}), buyut(ad.strip()), "yeni", yeni=True)
    en_iyi, puan = None, Decimal("0")
    for h in plan.yapraklar_altinda(kok):
        p = benzerlik(ad, h.ad)
        if p > puan or (p == puan and en_iyi is not None and h.hareket > en_iyi.hareket):
            en_iyi, puan = h, p
    if en_iyi is not None and puan >= ESLESME_ESIGI:
        return Secim(en_iyi.kod, en_iyi.ad, "eslesti", puan)
    if en_iyi is not None and puan >= BENZER_ESIGI:
        return Secim(en_iyi.kod, en_iyi.ad, "benzer", puan)
    kod, grup_yeni = yeni_cari_kodu(plan, kok, ad, dolu)
    return Secim(kod, buyut(ad.strip()), "yeni", puan if en_iyi else None, yeni=True, grup_yeni=grup_yeni)


def tevkifata_ayrilmis(plan: Plan, h: Hesap) -> bool:
    """Hesap tevkifata ayrılmış mı (T-26): 191'de "sorumlu sıfatıyla" (kendi ya da üst hesabının adında), 391 / 600'de adında tevkifat
    ("tevkifatsız" değil). Olağan KDV ve satış seçiminde dışarıda tutulur; onları tevkifat tablosu seçer (tevkifat.py). 🔴 Gerçek planda
    olağan ve sorumlu KDV hesabı aynı oranı taşıyor (191.108.20 / 191.109.20); ikisi de defterden gelmiş, tutarı 0 olunca (T-24) seçim kod
    sırasına kalıyor ve olağan alışın KDV'si sorumlu hesabına gidebiliyordu. T-26 b: öğrenilen sorumlu hesaplar da (adında yazmasa da)."""
    if h.kod in plan.tevkifat_ayrilmis:
        return True
    ad = kucult(h.ad)
    if h.kod.startswith("191"):
        ust = plan.hesaplar.get(h.ust) if h.ust else None
        return "sorumlu" in ad or (ust is not None and "sorumlu" in kucult(ust.ad))
    return "tevkif" in ad and "tevkifatsız" not in ad and "tevkifatsiz" not in ad


def kdv_hesabi(plan: Plan | None, kok: str, oran: Decimal) -> Secim:
    """191 (indirilecek) ya da 391 (hesaplanan) altında orana göre alt hesap (tevkifata ayrılmış hesap hariç); yoksa üst hesap."""
    if plan is None:
        return Secim(kok, STANDART[kok], "standart", yeni=True)
    tur = "indirilecek" if kok == "191" else "hesaplanan"
    adaylar = [plan.hesaplar[str(k["kod"])] for k in plan.cozum.get("kdv", [])  # type: ignore[union-attr]
               if k.get("tur") == tur and k.get("oran") is not None and Decimal(str(k["oran"])) == oran and str(k["kod"]) in plan.hesaplar]
    secilen = plan.en_cok_kullanilan([h for h in adaylar if not tevkifata_ayrilmis(plan, h)])
    if secilen is not None:
        return Secim(secilen.kod, secilen.ad, "eslesti")
    return _ust_ya_da_standart(plan, kok)


def satis_hesabi(plan: Plan | None, oran: Decimal) -> Secim:
    """600 altında orana göre; aynı oran iki düzende yaşıyorsa en çok kullanılan (ikili işaretli). Orana uyan yoksa oran yazmayan 600
    yaprağı (birden çoksa en çok kullanılan, ikili işaretli; başka oranın hesabı seçilmez); o da yoksa üst hesap. Tevkifata ayrılmış
    hesap hiçbir adımda seçilmez. 🔴 T-36: orana uyan yoksa doğrudan üst hesaba (600) yazılıyor ve neden söylenmiyordu (T-35 tarayıcı
    denemesi, 22.11): planında yalnız "600.01.001 YURT İÇİ SATIŞLAR" olan mükellefin her satışı alt hesabı olan üst hesaba düşüyordu."""
    if plan is None:
        return Secim("600", STANDART["600"], "standart", yeni=True)
    satislar = [(plan.hesaplar[str(s["kod"])], s.get("oran")) for s in plan.cozum.get("satis", [])  # type: ignore[union-attr]
                if s.get("kok") == "600" and str(s["kod"]) in plan.hesaplar and not tevkifata_ayrilmis(plan, plan.hesaplar[str(s["kod"])])]
    adaylar = [h for h, o in satislar if o is not None and Decimal(str(o)) == oran]
    secilen = plan.en_cok_kullanilan(adaylar)
    if secilen is not None:
        return Secim(secilen.kod, secilen.ad, "eslesti", ikili=len(adaylar) > 1)
    oransiz = [h for h, o in satislar if o is None]
    secilen = plan.en_cok_kullanilan(oransiz)
    if secilen is not None:
        return Secim(secilen.kod, secilen.ad, "oransiz", ikili=len(oransiz) > 1)
    return _ust_ya_da_standart(plan, "600")


def satis_nedeni(secim: Secim) -> str | None:
    """Satış seçiminin neden kodu — fatura önerisi ve Z raporu ortak (T-36): üst hesap · oran yazmayan yaprak (tek / birden çok) · ikili
    düzen; orana uyan tek düzendeki hesapta ve kuraldan gelen seçimde neden yok."""
    if secim.durum in ("ust", "standart"):
        return "satis_ust"
    if secim.durum == "oransiz":
        return "satis_oransiz_coklu" if secim.ikili else "satis_oransiz"
    return "ikili_duzen" if secim.ikili else None


def gider_hesabi(plan: Plan | None, kategori: str | None, maliyet: str | None) -> Secim:
    """7xx yaprağı: adında kategori kelimesi geçen (en çok kullanılan); yoksa maliyet seçeneğine göre üst hesap."""
    kok = "794" if maliyet == "7B" else "770"
    if plan is None:
        return Secim(kok, STANDART[kok], "standart", yeni=True)
    if kategori and kategori in GIDER_KELIMELERI:
        adaylar = [plan.hesaplar[str(g["kod"])] for g in plan.cozum.get("giderler", [])  # type: ignore[union-attr]
                   if str(g["kod"]) in plan.hesaplar and any(k in kucult(str(g["ad"])) for k in GIDER_KELIMELERI[kategori])]
        secilen = plan.en_cok_kullanilan(adaylar)
        if secilen is not None:
            return Secim(secilen.kod, secilen.ad, "eslesti")
    return _ust_ya_da_standart(plan, kok)


def yaprak_sec(plan: Plan | None, kok: str) -> Secim:
    """Kök altındaki en çok kullanılan yaprak (153 ticari mal, 255 demirbaş, 611 iskonto…); yoksa üst/standart."""
    if plan is not None:
        secilen = plan.en_cok_kullanilan(plan.yapraklar_altinda(kok))
        if secilen is not None:
            return Secim(secilen.kod, secilen.ad, "eslesti")
    return _ust_ya_da_standart(plan, kok)


def tevkifat_hesabi(plan: Plan | None) -> Secim:
    """360 altında tevkif edilen KDV yaprağı (adında tevkif/kdv); yoksa 360."""
    if plan is not None:
        adaylar = [h for h in plan.yapraklar_altinda("360") if "tevkif" in kucult(h.ad) or "kdv" in kucult(h.ad)]
        secilen = plan.en_cok_kullanilan(adaylar)
        if secilen is not None:
            return Secim(secilen.kod, secilen.ad, "eslesti")
    return _ust_ya_da_standart(plan, "360")
