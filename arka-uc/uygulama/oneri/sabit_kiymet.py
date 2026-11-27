"""
Sabit kıymet değerlendirmesi (T-29; K-49) — program aday bulur, bildiğini hesaplar, bilemediğini müşavire sorar.

(a) Yıllık sınır tablosu (yıl → doğrudan gider yazma haddi, VUK 313) ayardır (`SABIT_KIYMET_SINIRLARI`, ayarlar.py); faturanın yılına
    göre okunur. O yılın sınırı ayarda yoksa tutar kontrolü yapılmaz, sınır uydurulmaz: sabit kıymet önerilir ve nedeni söylenir.
(b) Aday: kalem demirbaş / taşıt / makine kelimesine düşmüş ve mükellefin faaliyet konusu o malı satmak değil (o kontrol T-28'de,
    motor _sektor_mali; ticaretteki "kendi malı" buraya hiç gelmez).
(c) Tutar yalnız demirbaşta (alet, edevat, mefruşat, demirbaş): kalemin KDV hariç tutarı (belge iskontosu dağıtılmış) sınırın altındaysa
    gider ("doğrudan gider yazılabilir": 770'in — 7/B'de 794'ün — adında "küçük demirbaş" / "gider yazılabilen" geçen yaprağı; yoksa üst
    hesap, "hesabı açın"); birim tutar altında ama kalem toplamı üstündeyse sabit kıymet, "takım değilse gider yazılabilir" notuyla (VUK
    313: bütünlük arz edenlerde had topluca); makine ve taşıtta alt sınır yok.
(d) Programın bilemeyeceği üç şart (bir yıldan uzun kullanım; ayrı varlık mı, yedek parça / bakım mı, değer artırıcı mı; kullanıma hazır
    mı) sabit kıymet nedeninin ayrıntısında `sorular` ve cevaba göre hesap `alternatifler` olarak gider; onay ekranı sorar, satırı değiştirir.
(e) Sabit kıymet önerisi hiçbir zaman yüksek güvenle gelmez (GUVEN_TAVANI); tutar tek başına sabit kıymet nedeni sayılmaz.
(f) Faydalı ömür ve oran: Gelir İdaresi "Amortisman Oranları ve Faydalı Ömür Listesi"nden yaygın kalemler (sıra no ile); listede
    olmayan ya da birden çok sıraya girebilen kalemde (kamyon: hafif / ağır) yazılmaz, müşavir seçer. Amortisman kaydı programda kalır.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal

from . import plan_secici
from .metin import kucult
from .plan_secici import Plan, Secim

# (kelimeler, resmî listedeki sıra no, faydalı ömür yıl, normal amortisman oranı %) — liste 39 sayfa; burada yalnız yaygın kalemler
OMURLER: tuple[tuple[tuple[str, ...], str, int, str], ...] = (
    (("bilgisayar", "laptop", "notebook", "dizüstü", "sunucu"), "4.1", 4, "25,00"),
    (("yazıcı", "monitör"), "4.2", 4, "25,00"),
    (("buzdolabı", "derin dondurucu"), "3.10.4", 10, "10,00"),
    (("mobilya", "masa", "sandalye", "dolap", "koltuk", "banko", "kontuar"), "3.1", 5, "20,00"),
    (("televizyon",), "3.2", 5, "20,00"),
    (("klima",), "3.9.5", 15, "6,66"),
    (("fotokopi", "faks", "para sayma"), "5", 5, "20,00"),
    (("otomobil", "jip"), "6.1", 5, "20,00"),
    (("kamyonet",), "6.3", 4, "25,00"),
    (("motosiklet",), "6.5", 4, "25,00"),
    (("forklift",), "6.7", 4, "25,00"),
    (("jeneratör",), "3.14.1", 10, "10,00"),
    (("kompresör",), "3.41", 6, "16,66"),
    (("traktör",), "7.4", 5, "20,00"),
)
KUCUK_DEMIRBAS_ADLARI = ("küçük demirbaş", "gider yazılabilen", "doğrudan gider")
SORULAR = ("kullanim_suresi", "varlik_turu", "kullanima_hazir")
SABIT_NEDENLERI = frozenset({"sabit_kiymet", "sabit_kiymet_takim", "sabit_kiymet_sinir_yok"})
GUVEN_TAVANI = Decimal("0.80")  # yüksek güven 0,90'dan başlar (model.seviye); sabit kıymet en çok "orta"
_KURUS = Decimal("0.01")


@dataclass(frozen=True)
class Degerlendirme:
    secim: Secim
    neden: str
    ayrinti: dict[str, object]


def omur(kalem_adi: str) -> tuple[str, int, str] | None:
    """Resmî listeden (sıra no, ömür, oran): kalemde kelimenin başıyla geçen ilk satır."""
    metin = kucult(kalem_adi)
    for kelimeler, sira, yil, oran in OMURLER:
        if any(re.search(r"(?<![a-zçğıöşü])" + re.escape(k), metin) for k in kelimeler):
            return sira, yil, oran
    return None


def _secim_sozlugu(s: Secim) -> dict[str, object]:
    return {"kod": s.kod, "ad": s.ad, "yeni": s.yeni}


def kucuk_demirbas_hesabi(plan: Plan | None, maliyet: str | None) -> Secim:
    """Sınırın altındaki demirbaşın gider hesabı: 770 (7/B'de 794) altında adında "küçük demirbaş" / "gider yazılabilen" geçen yaprak."""
    kok = "794" if maliyet == "7B" else "770"
    if plan is not None:
        secilen = plan.en_cok_kullanilan([h for h in plan.yapraklar_altinda(kok) if any(a in kucult(h.ad) for a in KUCUK_DEMIRBAS_ADLARI)])
        if secilen is not None:
            return Secim(secilen.kod, secilen.ad, "eslesti")
    return plan_secici.gider_hesabi(plan, None, maliyet)


def _yatirim_hesabi(plan: Plan | None) -> Secim:
    """Kullanıma hazır olmayan varlık: 258 Yapılmakta Olan Yatırımlar (yaprak; yoksa üst ya da standart)."""
    secim = plan_secici.yaprak_sec(plan, "258")
    return secim if secim.durum != "standart" else Secim("258", "Yapılmakta Olan Yatırımlar", "standart", yeni=True)


def degerlendir(plan: Plan | None, kalem_adi: str, tutar: Decimal, miktar: Decimal, kat: str, yil: int,
                sinirlar: Mapping[int, Decimal], maliyet: str | None) -> Degerlendirme:
    """Demirbaş / taşıt / makine kelimesine düşmüş kalemin hesabı ve nedeni. tutar: kalemin KDV hariç payı (belge iskontosu dağıtılmış)."""
    sabit = plan_secici.yaprak_sec(plan, plan_secici.DEMIRBAS_KOKLERI[kat])
    sinir = sinirlar.get(yil)
    birim = (tutar / miktar).quantize(_KURUS) if miktar > 0 else tutar
    om = omur(kalem_adi)
    ayrinti: dict[str, object] = {"kalem": kalem_adi, "tutar": str(tutar), "birim": str(birim), "yil": yil,
                                  **({"sinir": str(sinir)} if sinir is not None else {}),
                                  **({"liste_no": om[0], "omur": om[1], "oran": om[2]} if om else {})}
    if kat == "demirbas" and sinir is not None and tutar < sinir:
        gider = kucuk_demirbas_hesabi(plan, maliyet)
        kod = "demirbas_gider" if gider.durum == "eslesti" else "demirbas_gider_hesap_yok"
        return Degerlendirme(gider, kod, {**ayrinti, "hesap": gider.kod, "ad": gider.ad, "alternatifler": {"sabit": _secim_sozlugu(sabit)}})
    if kat == "demirbas" and sinir is None:
        kod = "sabit_kiymet_sinir_yok"
    elif kat == "demirbas" and birim < sinir:  # type: ignore[operator]
        kod = "sabit_kiymet_takim"
    else:
        kod = "sabit_kiymet"
    alternatifler = {"sabit": _secim_sozlugu(sabit), "gider": _secim_sozlugu(kucuk_demirbas_hesabi(plan, maliyet) if kat == "demirbas"
                                                                              else plan_secici.gider_hesabi(plan, None, maliyet)),
                     "bakim": _secim_sozlugu(plan_secici.gider_hesabi(plan, "bakim", maliyet)), "yatirim": _secim_sozlugu(_yatirim_hesabi(plan))}
    return Degerlendirme(sabit, kod, {**ayrinti, "hesap": sabit.kod, "ad": sabit.ad, "tur": kat, "sorular": list(SORULAR),
                                      "alternatifler": alternatifler})
