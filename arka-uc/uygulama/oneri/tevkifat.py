"""
Tevkifat tablosu (T-26; K-36 alış, K-46 satış) — mükellef başına "tevkifat türü → hangi hesaplar". Hesap kodları büroya özeldir, koda
sabit yazılmaz: tablo mükellefin planındaki (mizan + geçmiş defterden tamamlanan plan, T-24) hesap ADLARINDAN çıkarılır. Gerçek
örnekte (19.11, bütün hesaplı mizan) adlar şöyle: 360 "5/10 TEVKİFALI ÜRÜNLER", "TEVKİFATLI KDV 3/10"; 191 "%20 İndirilecek KDV -
Sorumlu Sıfatıyla Alımlar İçin Ödenen"; matrah "DEMİR ÇELİK 627", "TEVKİFATLI İNTERNET REKLAM 625"; satış "YURTİÇİ SATIŞLAR 7/10
TEVKİFATLI"; hesaplanan KDV "HESAPLANAN KDV 4/10 TEVKİFATLI"; izleme çifti "TEVKİFATLI KDV ALACAĞI" (136) ve "DİĞER KDV TEVKİFATLARDAN
DOĞAN" (392).

- kesinti: tevkifat oranı (yüzde: 50 = 5/10) → 360 yaprağı (adında "tevkif" ve "N/10")
- sorumlu: KDV oranı → 191 yaprağı (kendi adında ya da üst hesabının adında "sorumlu"; oran adındaki "%N"den)
- matrah: e-fatura tevkifat kodu (601–627) → adında o kod geçen 6xx / 7xx yaprağı
- satis / hesaplanan: tevkifat oranı → 600 / 391 yaprağı (adında "tevkif" ve "N/10")
- izleme: 136 ve 392 yaprağı (adında "tevkif"; 392'nin kendisi ya da üstü "tevkif" diyebilir)
Aynı anahtara birden çok hesap düşerse en çok kullanılan seçilir ve `ikili` işaretlenir (öneri bunu nedene çevirir). Tabloda karşılığı
olmayan tevkifat türünde program uydurmaz (K-36 c): motor bugünkü gibi yazar, nedenini söyler, güveni düşürür.
T-26 b (K-36 a, d; K-61; bayrak TEVKIFAT_OGRENME): adların üstüne öğrenilen hesaplar (oneri/tevkifat_ogrenme.py: geçmiş defter, üstüne
müşavirin onayları) — `ogrenilenle`; her kaydın kaynağı (ad · defter · onay) öneriye neden olarak yazılır. Öğrenilen "sorumlu sıfatıyla"
hesap olağan KDV seçiminde dışarıda tutulur (`ayrilmis_plan`): adında "sorumlu" yazmayan planda olağan alışın KDV'si oraya kaymasın
(ölçüm 22.11: adları silinmiş planda tevkifatsız 59 alışın 57'si).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from decimal import Decimal

from .metin import kucult
from .plan_secici import Hesap, Plan

_ORAN_ONDA = re.compile(r"(?<!\d)(10|[1-9])\s*/\s*10(?!\d)")
_KDV_ORANI = re.compile(r"%\s*(\d{1,2})(?!\d)")
_TEVKIFAT_KODU = re.compile(r"(?<!\d)(6[0-2]\d)(?!\d)")


@dataclass(frozen=True)
class Kayit:
    hesap: Hesap
    ikili: bool = False  # aynı anahtarda birden çok aday vardı; en çok kullanılan seçildi
    kaynak: str = "ad"  # ad · defter · onay (T-26 b)


@dataclass(frozen=True)
class Ogrenilen:
    """Öğrenilen bir tablo kaydı (T-26 b): rol + anahtar → hesap, kaynağıyla."""

    hesap_kodu: str
    hesap_adi: str
    kaynak: str  # defter · onay


ORANLI_ROLLER = ("kesinti", "sorumlu", "satis", "hesaplanan")  # anahtar tevkifat oranı ya da KDV oranı (tam sayı)


@dataclass
class TevkifatTablosu:
    kesinti: dict[int, Kayit] = field(default_factory=dict)  # tevkifat oranı (%) → 360
    sorumlu: dict[int, Kayit] = field(default_factory=dict)  # KDV oranı (%) → 191 "sorumlu sıfatıyla"
    matrah: dict[str, Kayit] = field(default_factory=dict)  # tevkifat kodu → matrah hesabı
    satis: dict[int, Kayit] = field(default_factory=dict)  # tevkifat oranı (%) → 600
    hesaplanan: dict[int, Kayit] = field(default_factory=dict)  # tevkifat oranı (%) → 391
    izleme_alacak: Kayit | None = None  # 136: tevkifatlı KDV alacağı
    izleme_borc: Kayit | None = None  # 392: tevkifatlardan doğan diğer KDV
    sorumlu_kodlari: frozenset[str] = frozenset()  # olağan KDV seçiminde dışarıda tutulur

    def bos_mu(self) -> bool:
        return not (self.kesinti or self.sorumlu or self.matrah or self.satis or self.hesaplanan or self.izleme_alacak or self.izleme_borc)


def onda_oran(ad: str) -> int | None:
    """Addaki tevkifat oranı yüzde olarak ("5/10" → 50); yoksa None."""
    eslesme = _ORAN_ONDA.search(ad)
    return int(eslesme.group(1)) * 10 if eslesme else None


def tevkifatli_ad(ad: str) -> bool:
    """Adında tevkifat geçiyor mu ("tevkifatsız" sayılmaz: gerçek planda "Yurtiçi Tevkifatsız Alımlar" olağan KDV hesabıdır)."""
    k = kucult(ad)
    return "tevkif" in k and "tevkifatsız" not in k and "tevkifatsiz" not in k


_tevkifatli = tevkifatli_ad


def _sec(plan: Plan, adaylar: list[Hesap]) -> Kayit | None:
    secilen = plan.en_cok_kullanilan(adaylar)
    return Kayit(secilen, ikili=len(adaylar) > 1) if secilen is not None else None


def _oran_basina(plan: Plan, adaylar: list[tuple[int, Hesap]]) -> dict[int, Kayit]:
    gruplar: dict[int, list[Hesap]] = {}
    for oran, h in adaylar:
        gruplar.setdefault(oran, []).append(h)
    return {oran: k for oran, hs in sorted(gruplar.items()) if (k := _sec(plan, hs)) is not None}


def _ust_adi(plan: Plan, h: Hesap) -> str:
    ust = plan.hesaplar.get(h.ust) if h.ust else None
    return ust.ad if ust is not None else ""


def sorumlu_mu(plan: Plan, h: Hesap) -> bool:
    """191 hesabı "sorumlu sıfatıyla" mı (kendi adında ya da üst hesabının adında): olağan KDV seçiminde dışarıda tutulur."""
    return _sorumlu_mu(plan, h)


def _sorumlu_mu(plan: Plan, h: Hesap) -> bool:
    return "sorumlu" in kucult(h.ad) or "sorumlu" in kucult(_ust_adi(plan, h))


def tablo_cikar(plan: Plan | None) -> TevkifatTablosu:
    """Plandan tevkifat tablosu (yalnız yapraklar); plan yoksa boş tablo."""
    if plan is None:
        return TevkifatTablosu()
    yapraklar = [h for h in plan.hesaplar.values() if h.yaprak]
    kok = lambda h: h.kod.split(".")[0][:3]  # noqa: E731
    kesinti = [(o, h) for h in yapraklar if kok(h) == "360" and _tevkifatli(h.ad) and (o := onda_oran(h.ad)) is not None]
    satis = [(o, h) for h in yapraklar if kok(h) == "600" and _tevkifatli(h.ad) and (o := onda_oran(h.ad)) is not None]
    hesaplanan = [(o, h) for h in yapraklar if kok(h) == "391" and _tevkifatli(h.ad) and (o := onda_oran(h.ad)) is not None]
    sorumlu_hesaplar = [h for h in yapraklar if kok(h) == "191" and _sorumlu_mu(plan, h)]
    sorumlu = [(int(m.group(1)), h) for h in sorumlu_hesaplar if (m := _KDV_ORANI.search(h.ad))]
    matrah: dict[str, list[Hesap]] = {}
    for h in yapraklar:
        if h.kod[:1] in ("6", "7") and not kok(h).startswith(("600", "391")):
            for kod in _TEVKIFAT_KODU.findall(h.ad):
                matrah.setdefault(kod, []).append(h)
    izleme_alacak = [h for h in yapraklar if kok(h) == "136" and _tevkifatli(h.ad)]
    izleme_borc = [h for h in yapraklar if kok(h) == "392" and (_tevkifatli(h.ad) or _tevkifatli(_ust_adi(plan, h)))]
    return TevkifatTablosu(
        kesinti=_oran_basina(plan, kesinti), sorumlu=_oran_basina(plan, sorumlu),
        matrah={kod: k for kod, hs in sorted(matrah.items()) if (k := _sec(plan, hs)) is not None},
        satis=_oran_basina(plan, satis), hesaplanan=_oran_basina(plan, hesaplanan),
        izleme_alacak=_sec(plan, izleme_alacak), izleme_borc=_sec(plan, izleme_borc),
        sorumlu_kodlari=frozenset(h.kod for h in sorumlu_hesaplar))


def ogrenilenle(tablo: TevkifatTablosu, ogrenilen: Mapping[tuple[str, str], Ogrenilen], plan: Plan | None) -> TevkifatTablosu:
    """Ad tablosunun üstüne öğrenilen kayıtlar ((rol, anahtar) → Ogrenilen; öncelik çağıranda: onay defterin üstüne yazılmış gelir).
    Hesabın adı plandan; planda yoksa (bakiyeli mizanda olmayan hesap) kayıttaki adla — müşavir o hesabı kayda yazmıştır."""
    yeni = replace(tablo, kesinti=dict(tablo.kesinti), sorumlu=dict(tablo.sorumlu), matrah=dict(tablo.matrah), satis=dict(tablo.satis),
                   hesaplanan=dict(tablo.hesaplanan))
    for (rol, anahtar), o in ogrenilen.items():
        hesap = plan.hesaplar.get(o.hesap_kodu) if plan is not None else None
        kayit = Kayit(hesap or Hesap(o.hesap_kodu, o.hesap_adi or o.hesap_kodu, None, True, Decimal("0"), Decimal("0")), kaynak=o.kaynak)
        if rol in ORANLI_ROLLER and anahtar.isdigit():
            getattr(yeni, rol)[int(anahtar)] = kayit
        elif rol == "matrah" and anahtar:
            yeni.matrah[anahtar] = kayit
        elif rol in ("izleme_alacak", "izleme_borc"):
            setattr(yeni, rol, kayit)
    yeni.sorumlu_kodlari = tablo.sorumlu_kodlari | frozenset(k.hesap.kod for k in yeni.sorumlu.values())
    return yeni


def tablo_kur(plan: Plan | None, acik: bool, ogrenilen: Mapping[tuple[str, str], Ogrenilen] | None = None) -> TevkifatTablosu | None:
    """Motorun tablosu: kapalıyken None; açıkken adlardan, öğrenilen varsa onun üstüne (T-26 b)."""
    if not acik:
        return None
    tablo = tablo_cikar(plan)
    return ogrenilenle(tablo, ogrenilen, plan) if ogrenilen else tablo


def ayrilmis_plan(plan: Plan | None, tablo: TevkifatTablosu | None) -> Plan | None:
    """Öğrenilen "sorumlu sıfatıyla" hesaplar olağan KDV seçiminde dışarıda (adlardan gelenler zaten dışarıda: plan_secici)."""
    if plan is None or tablo is None:
        return plan
    kodlar = frozenset(k.hesap.kod for k in tablo.sorumlu.values() if k.kaynak != "ad")
    return plan.ayrilmis_ile(kodlar) if kodlar else plan
