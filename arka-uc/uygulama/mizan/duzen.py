"""
Düzen — mükellefin mizandan okunan alışkanlıkları: numaralandırma, cari gruplama, KDV alt kodları, satış düzeni,
maliyet seçeneği, gider hesapları.

Bunlar Constat'ın "mükellefi tanıması"dır: yeni cari açarken aynı genişlik ve harf grubu, KDV kaydı yazarken aynı alt kod,
gider önerirken bu listeden seçim. Rakipte bunlar elle "varsayılan tanım" olarak yazdırılıyor; burada okunuyor.
"""

from __future__ import annotations

import re
from collections import defaultdict

from .bulgular import Bulgu
from .hesap_plani import Hesap, HesapPlani

HARF = re.compile(r"^[A-ZÇĞİÖŞÜ]$")
ORAN = re.compile(r"%\s*(\d{1,2})")
KDV_ORANLARI = {1, 8, 10, 18, 20}
KDV_KOKLERI = {"190": "devreden", "191": "indirilecek", "391": "hesaplanan", "392": "diger"}
SATIS_KOKLERI = ("600", "601", "602")
YEDI_A = {"710", "720", "730", "740", "750", "760", "770", "780"}
YEDI_B = {"790", "791", "792", "793", "794", "795", "796", "797", "798", "799"}


def harf_grubu_mu(cocuklar: list[Hesap]) -> bool:
    harfli = sum(1 for c in cocuklar if HARF.match(c.ad.strip().upper()))
    return bool(cocuklar) and harfli >= max(1, (len(cocuklar) + 1) // 2)


def numaralandirma(plan: HesapPlani) -> tuple[list[dict[str, object]], list[Bulgu]]:
    """Her üst hesap için alt kodların genişliği, boşluğu, harf grubu olup olmadığı; genişlik değişiyorsa uyarı."""
    sonuc: list[dict[str, object]] = []
    bulgular: list[Bulgu] = []
    for ust_kod, kodlar in plan.cocuklar.items():
        cocuklar = [plan.hesaplar[k] for k in kodlar]
        parcalar = [c.son_parca for c in cocuklar if "." in c.kod]
        if len(parcalar) < 2 or len(parcalar) != len(cocuklar) or not all(p.isdigit() for p in parcalar):
            continue
        genislikler = sorted({len(p) for p in parcalar})
        sayilar = sorted(int(p) for p in parcalar)
        bosluk = (sayilar[-1] - sayilar[0] + 1) - len(set(sayilar))
        harf = harf_grubu_mu(cocuklar)
        kayit = {"ust": ust_kod, "adet": len(parcalar), "genislikler": genislikler, "ilk": parcalar[0], "son": parcalar[-1],
                 "bosluk": bosluk, "harf_grubu": harf, "kirik": len(genislikler) > 1}
        sonuc.append(kayit)
        if kayit["kirik"]:
            ornekler = sorted(set(parcalar), key=lambda p: (len(p), p))  # en dar ve en geniş örnek, kararlı sırayla
            bulgular.append(Bulgu("numaralandirma_kirik", "uyari", ust_kod,
                                  f"{ust_kod} altında sıra numarası genişliği değişiyor ({'/'.join(str(g) for g in genislikler)} hane; "
                                  f"örn. {ornekler[0]} ve {ornekler[-1]})",
                                  {"genislikler": genislikler, "ornekler": [ornekler[0], ornekler[-1]]}))
        elif bosluk > 0 and not harf and plan.hesaplar[ust_kod].kademe == "alt":
            bulgular.append(Bulgu("numaralandirma_bosluk", "bilgi", ust_kod, f"{ust_kod} altında sırada {bosluk} boşluk var", {"bosluk": bosluk}))
    return sonuc, bulgular


def cari_gruplama(plan: HesapPlani) -> dict[str, dict[str, object]]:
    """120 ve 320 altında ikinci kademe harf grubu mu (A, B, C …) düz sıra mı; yaprak (cari) sayısı."""
    sonuc: dict[str, dict[str, object]] = {}
    for kok in ("120", "320"):
        if kok not in plan.hesaplar:
            continue
        cocuklar = plan.altindakiler(kok)
        sonuc[kok] = {"gruplama": "harf" if harf_grubu_mu(cocuklar) else "duz", "grup_sayisi": len(cocuklar),
                      "cari_sayisi": len(plan.yapraklar_altinda(kok))}
    return sonuc


def _oran_addan(ad: str) -> int | None:
    eslesme = ORAN.search(ad)
    return int(eslesme.group(1)) if eslesme else None


def _oran_koddan(parca: str, kardesler: list[str]) -> int | None:
    """Alt kod oran kodlamasıysa (001 → %1, 020 → %20) oran; kardeş kodların hepsi oran kümesinde ve en az iki kardeş
    olmalı — tek başına "001" sıra numarasıdır (191.18.001 İADE KDV), oran değil."""
    if not (parca.isdigit() and int(parca) in KDV_ORANLARI):
        return None
    if len(kardesler) < 2 or not all(k.isdigit() and int(k) in KDV_ORANLARI for k in kardesler):
        return None
    return int(parca)


def _kardes_parcalar(plan: HesapPlani, h: Hesap) -> list[str]:
    return [k.son_parca for k in plan.altindakiler(h.ust)] if h.ust else [h.son_parca]


def kdv_duzeni(plan: HesapPlani) -> tuple[list[dict[str, object]], list[Bulgu]]:
    """190/191/391/392 yaprakları: oran addan (%20) ve alt koddan (…020) okunur; ikisi çelişirse uyarı, ikisi de yoksa bilgi."""
    sonuc: list[dict[str, object]] = []
    bulgular: list[Bulgu] = []
    for kok, tur in KDV_KOKLERI.items():
        for h in plan.yapraklar_altinda(kok):
            oran_ad, oran_kod = _oran_addan(h.ad), _oran_koddan(h.son_parca, _kardes_parcalar(plan, h))
            sonuc.append({"kod": h.kod, "ad": h.ad, "tur": tur, "oran_ad": oran_ad, "oran_kod": oran_kod, "oran": oran_ad if oran_ad is not None else oran_kod})
            if kok not in ("191", "391"):
                continue
            if oran_ad is not None and oran_kod is not None and oran_ad != oran_kod:
                bulgular.append(Bulgu("kdv_orani_uyumsuz", "uyari", h.kod, f"{h.kod}: ad %{oran_ad} diyor, alt kod %{oran_kod}", {"oran_ad": oran_ad, "oran_kod": oran_kod}))
            elif oran_ad is None and oran_kod is None:
                bulgular.append(Bulgu("kdv_orani_okunamadi", "bilgi", h.kod, f"{h.kod} {h.ad}: KDV oranı ne addan ne alt koddan okunuyor"))
    return sonuc, bulgular


def satis_duzeni(plan: HesapPlani) -> tuple[list[dict[str, object]], list[Bulgu]]:
    """600 (ve 601/602) yaprakları KDV oranına göre; aynı oran iki ayrı ikinci kademede yaşıyorsa ikili düzen uyarısı."""
    sonuc: list[dict[str, object]] = []
    bulgular: list[Bulgu] = []
    for kok in SATIS_KOKLERI:
        gruplar: dict[int, set[str]] = defaultdict(set)
        for h in plan.yapraklar_altinda(kok):
            oran = _oran_addan(h.ad)
            if oran is None:
                oran = _oran_koddan(h.son_parca, _kardes_parcalar(plan, h))
            grup = plan.ikinci_kademe(h.kod, kok)
            sonuc.append({"kod": h.kod, "ad": h.ad, "kok": kok, "oran": oran, "grup": grup})
            if oran is not None and grup is not None:
                gruplar[oran].add(grup)
        for oran, kumeler in sorted(gruplar.items()):
            if len(kumeler) > 1:
                bulgular.append(Bulgu("ikili_duzen", "uyari", kok,
                                      f"{kok} altında %{oran} satışlar iki ayrı düzende: {', '.join(sorted(kumeler))}",
                                      {"oran": oran, "gruplar": sorted(kumeler)}))
    return sonuc, bulgular


def maliyet_secenegi(plan: HesapPlani) -> str:
    """7/A (fonksiyon esası: 710…780 + yansıtma) ya da 7/B (790…799); ikisi de varsa karışık."""
    kokler = {h.kod for h in plan.hesaplar.values() if h.kademe == "hesap" and h.kod.startswith("7")}
    a, b = bool(kokler & YEDI_A), bool(kokler & YEDI_B)
    return "karisik" if a and b else "7A" if a else "7B" if b else "yok"


def gider_hesaplari(plan: HesapPlani) -> list[dict[str, object]]:
    """7xx altındaki yaprak gider hesapları (yansıtma hesapları hariç): öneri motorunun seçim listesi."""
    sonuc: list[dict[str, object]] = []
    for h in plan.hesaplar.values():
        if not (h.yaprak and h.kod.startswith("7") and h.kademe == "alt"):
            continue
        kok = plan.hesaplar.get(h.kok)
        if kok is not None and "YANSITMA" in kok.ad.upper():
            continue
        sonuc.append({"kod": h.kod, "ad": h.ad, "kok": h.kok, "kok_adi": kok.ad if kok else "", "borc": h.borc, "alacak": h.alacak})
    return sonuc
