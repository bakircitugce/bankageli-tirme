"""
Tevkifat izi (T-26 b; K-36 a, d; K-46; K-61) — bir kayıttan "bu mükellef tevkifatı hangi hesaplara yazıyor" bilgisini çıkarır. Müşavirin
onayladığı kayıt burada okunur (faturası bilinir: oran, KDV oranı, tevkifat kodu ve TL tutarlar); geçmiş defterin tevkifatlı fişi
defter/tevkifat_ogrenme.py'de (faturası yok, oran tutarlardan) ve aynı "sorumlu" kuralını (sorumlu_sec) kullanır. Saf: satır alır, iz döner.

Alış kaydı: 360 alacakta oranın tevkifat tutarı → kesinti[oran]; borçtaki 191 KODLARINDAN toplamı tevkif edilen KDV'ye eşit olan →
sorumlu[KDV oranı] (en az iki 191 kodu şart: tek kodlu kayıt olağanla sorumluyu ayırmaz); tevkifatlı kalemlerin matrahı kadar borç yazılan
hesap → matrah[tevkifat kodu] (geç gelen faturada değil: orada 689 zamanlamadan gelir, T-17 b). Satış kaydı: 136 borç / 392 alacak
tevkifat tutarı → izleme; 391 alacakta (tevkifata konu KDV − tevkifat) → hesaplanan[oran]; 600 alacakta tevkifatlı kalemlerin matrahı →
satis[oran]. Tutmayan parça öğrenilmez (uydurulmaz).
🔴 5/10'da olağan ve sorumlu KDV satırı eşittir; tutar ayırmaz. Sıra: (1) iki koddan biri zaten "sorumlu" biliniyorsa (hesap adı, defter,
önceki onay) o; (2) tevkifatsız alışlarda tek KDV hesabı olarak en az KANIT_ESIGI kez kullanılmış kod olağandır — öteki hiç
kullanılmamışsa sorumludur; (3) yoksa sorumlu öğrenilmez. Yanlış öğrenilen sorumlu olağan alışların KDV'sini başka hesaba iterdi
(öğrenilen sorumlu olağan seçimde dışarıda tutulur, tevkifat.py ayrilmis_plan) — bu yüzden ikinci yol sıkı.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from . import tevkifat_oneri

KURUS = Decimal("0.01")
PAY = Decimal("0.05")  # matrah eşleşmesinde kalem kalem yuvarlama
KANIT_ESIGI = 3  # olağan KDV hesabı sayılmak için tevkifatsız alış kaydı
_SIFIR = Decimal("0.00")
_MATRAH_DISI = {"100", "101", "102", "103", "108", "120", "136", "191", "320", "360", "391", "392", "611", "689"}


@dataclass(frozen=True)
class Satir:
    kod: str
    ad: str
    yon: str  # B · A
    tutar: Decimal

    @property
    def kok(self) -> str:
        return self.kod.split(".")[0][:3]


@dataclass(frozen=True)
class Iz:
    rol: str  # kesinti · sorumlu · matrah · satis · hesaplanan · izleme_alacak · izleme_borc
    anahtar: str  # oran yüzdesi ("50"), KDV oranı ("20"), tevkifat kodu ("627"); izlemede ""
    hesap_kodu: str
    hesap_adi: str

    def sozluk(self) -> dict[str, str]:
        return {"rol": self.rol, "anahtar": self.anahtar, "hesap_kodu": self.hesap_kodu, "hesap_adi": self.hesap_adi}


def kayit_satirlari(satirlar: Sequence[Mapping[str, object]]) -> list[Satir]:
    """Onaylanan kaydın satırları (borç / alacak metin) → Satir."""
    sonuc: list[Satir] = []
    for s in satirlar:
        borc, alacak = Decimal(str(s.get("borc") or "0")), Decimal(str(s.get("alacak") or "0"))
        if borc:
            sonuc.append(Satir(str(s.get("hesap_kodu") or ""), str(s.get("hesap_adi") or ""), "B", borc))
        if alacak:
            sonuc.append(Satir(str(s.get("hesap_kodu") or ""), str(s.get("hesap_adi") or ""), "A", alacak))
    return sonuc


def kod_toplamlari(satirlar: Sequence[Satir], kok: str | Collection[str], yon: str) -> dict[str, tuple[str, Decimal]]:
    """Kökü verilen, o yöndeki satırlar hesap kodu başına: kod → (ad, toplam)."""
    kokler = {kok} if isinstance(kok, str) else set(kok)
    toplam: dict[str, tuple[str, Decimal]] = {}
    for s in satirlar:
        if s.kok in kokler and s.yon == yon:
            ad, t = toplam.get(s.kod, (s.ad, _SIFIR))
            toplam[s.kod] = (ad or s.ad, t + s.tutar)
    return toplam


def sorumlu_sec(toplamlar: Mapping[str, Decimal], tevkif: Decimal, bilinen: Collection[str], kullanim: Mapping[str, int]) -> str | None:
    """Borçtaki 191 kodlarından (kod → toplam) tevkif edilen KDV'nin hesabı; ayırt edilemiyorsa None (modülün başındaki sıra)."""
    if len(toplamlar) < 2 or tevkif <= 0:
        return None
    adaylar = sorted(k for k, t in toplamlar.items() if abs(t - tevkif) <= KURUS)
    if len(adaylar) == 1:
        return adaylar[0]
    if len(adaylar) != 2:
        return None
    bilinenler = [k for k in adaylar if k in bilinen]
    if len(bilinenler) == 1:
        return bilinenler[0]
    if bilinenler:
        return None
    a, b = adaylar
    ka, kb = kullanim.get(a, 0), kullanim.get(b, 0)
    if ka >= KANIT_ESIGI and kb == 0:
        return b
    if kb >= KANIT_ESIGI and ka == 0:
        return a
    return None


def _oran(deger: object) -> int | None:
    return int(Decimal(str(deger))) if deger not in (None, "") else None


def _tek(toplamlar: Mapping[str, tuple[str, Decimal]], tutar: Decimal, pay: Decimal = KURUS) -> tuple[str, str] | None:
    """Toplamı tutara eşit olan TEK kod: (kod, ad)."""
    tutan = [(k, ad) for k, (ad, t) in toplamlar.items() if abs(t - tutar) <= pay]
    return tutan[0] if len(tutan) == 1 else None


def _tevkifatli_matrah(f: dict) -> Decimal:
    """Tevkifatlı kalemlerin TL matrahı (kalem bilgisi yoksa belgenin matrahı)."""
    kalemler = tevkifat_oneri.tevkifatli_kalemler(f)
    return tevkifat_oneri.kalem_paylari(f, Decimal(f["toplamlar"]["vergiler_haric"]), kalemler)[0]


def alis_izi(f: dict, satirlar: Sequence[Satir], gec: bool, bilinen: Collection[str], kullanim: Mapping[str, int]) -> list[Iz]:
    """Onaylanan tevkifatlı alış kaydından izler (f: faturanın TL hâli)."""
    tevkifat = Decimal(f["toplamlar"]["tevkifat"])
    if tevkifat <= 0:
        return []
    izler: list[Iz] = []
    oranlar: dict[int, Decimal] = {}
    for tv in f.get("tevkifatlar") or []:
        if (o := _oran(tv.get("oran"))) is not None:
            oranlar[o] = oranlar.get(o, _SIFIR) + Decimal(str(tv["tutar"]))
    kesintiler = kod_toplamlari(satirlar, "360", "A")
    for oran, tutar in sorted(oranlar.items()):
        if (bulunan := _tek(kesintiler, tutar)) is not None:
            izler.append(Iz("kesinti", str(oran), *bulunan))
    kdv_orani = tevkifat_oneri.tevkifat_kdv_orani(f, tevkifat_oneri.tevkifatli_kalemler(f))
    kdvler = kod_toplamlari(satirlar, "191", "B")
    if kdv_orani is not None:
        kod = sorumlu_sec({k: t for k, (_, t) in kdvler.items()}, tevkifat, bilinen, kullanim)
        if kod is not None:
            izler.append(Iz("sorumlu", str(int(kdv_orani)), kod, kdvler[kod][0]))
    kodlar = {str(tv.get("kod")) for tv in f.get("tevkifatlar") or []}
    if not gec and len(kodlar) == 1:
        adaylar = {k: v for k, v in kod_toplamlari(satirlar, {s.kok for s in satirlar if s.kok not in _MATRAH_DISI}, "B").items()}
        bulunan = _tek(adaylar, _tevkifatli_matrah(f), PAY) or (next((k, ad) for k, (ad, _) in adaylar.items()) if len(adaylar) == 1 else None)
        if bulunan is not None:
            izler.append(Iz("matrah", next(iter(kodlar)), *bulunan))
    return izler


def satis_izi(f: dict, satirlar: Sequence[Satir]) -> list[Iz]:
    """Onaylanan tevkifatlı satış kaydından izler (tek tevkifat oranlı belge; motor da yalnız onu tabloyla yazar)."""
    tevkifat = Decimal(f["toplamlar"]["tevkifat"])
    tevkifatlar = list(f.get("tevkifatlar") or [])
    oranlar = {o for tv in tevkifatlar if (o := _oran(tv.get("oran"))) is not None}
    if tevkifat <= 0 or len(oranlar) != 1:
        return []
    oran = str(oranlar.pop())
    izler: list[Iz] = []
    for rol, kok, yon in (("izleme_alacak", "136", "B"), ("izleme_borc", "392", "A")):
        if (bulunan := _tek(kod_toplamlari(satirlar, kok, yon), tevkifat)) is not None:
            izler.append(Iz(rol, "", *bulunan))
    konu = sum((Decimal(str(tv.get("matrah") or "0")) for tv in tevkifatlar), _SIFIR)
    if konu > tevkifat and (bulunan := _tek(kod_toplamlari(satirlar, "391", "A"), konu - tevkifat)) is not None:
        izler.append(Iz("hesaplanan", oran, *bulunan))
    satislar = kod_toplamlari(satirlar, "600", "A")
    bulunan = _tek(satislar, _tevkifatli_matrah(f), PAY) or (next((k, ad) for k, (ad, _) in satislar.items()) if len(satislar) == 1 else None)
    if bulunan is not None:
        izler.append(Iz("satis", oran, *bulunan))
    return izler


def kayit_izleri(f: dict, yon: str, satirlar: Sequence[Satir], gec: bool, bilinen: Collection[str], kullanim: Mapping[str, int]) -> list[Iz]:
    """Yöne göre alış ya da satış izi; başka yön ya da tevkifatsız belgede boş."""
    if yon == "gelen":
        return alis_izi(f, satirlar, gec, bilinen, kullanim)
    if yon == "giden":
        return satis_izi(f, satirlar)
    return []
