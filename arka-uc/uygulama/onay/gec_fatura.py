"""
Geç gelen fatura (T-17 b; K-39, K-47) — saf, veritabanı yok. Alış faturasının fişi belgenin yılından sonraki yıla düşüyorsa gider ve
mal satırları 689'a gider, KDV indirilecek hesapta kalır (en geç belge yılını izleyen yılın aralık dönemine kadar indirilir); KDV
dönemi belge yılını izleyen yılın sonunu aşıyorsa (KDVK 29/3) KDV de 689'a gider: indirilemez. Demirbaş (sabit kıymet) satırına
dokunulmaz — her durumda kayda alınır, yalnız geçmiş yıl için amortisman ayrılmaz (not, K-47 b). Mal satırı gider gibi 689'a gider,
"kontrol edin" notuyla (K-47 a; Tuğçe'ye teyit). Program önerir, müşavir onaylar: satırlar onay ekranında tarih seçilince yeniden
kurulur, kendiliğinden kaydedilmez (K-39 a; gec_api.py).

689'un alt hesabı mükellefin planından (K-39 c): müşavirin daha önce seçtiği → adında amacı geçen ("geçmiş yıl", KDV için "KDV") →
genel olan ("diğer olağandışı ...") → özel amaçlı olmayan tek yaprak → 689 "yeni hesap". Özel amaçlı yaprak (özel iletişim vergisi,
finansman gider kısıtlaması, KKEG …) kendiliğinden seçilmez.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from ..oneri.metin import kucult
from ..oneri.plan_secici import STANDART, Plan, Secim

_TR = str.maketrans("çğıöşüâîû", "cgiosuaiu")
_AMAC = {"gider": ("gecmis yil", "onceki yil", "gecmis donem", "onceki donem"), "kdv": ("kdv", "katma deger")}
_GENEL = "diger olagandisi"
_OZEL = ("ozel iletisim", "oiv", "finansman", "kisitlama", "bagis", "ceza", "kanunen", "kkeg")
IADE_NEDENLERI = ("iade_satistan", "iade_alistan")


def _duz(metin: str) -> str:
    return kucult(metin).translate(_TR)


@dataclass(frozen=True)
class Durum:
    gider: bool  # gider ve mal satırları 689'a
    kdv: bool  # KDV de 689'a (indirim süresi geçti)

    @property
    def var(self) -> bool:
        return self.gider or self.kdv


def durum(belge_tarihi: date, fis_tarihi: date, kdv_donemi: date) -> Durum:
    """Fiş yılı belge yılından sonraysa gider 689'a; KDV dönemi belge yılını izleyen yılın aralığından sonraysa KDV de (gider de) 689'a."""
    kdv = kdv_donemi.year > belge_tarihi.year + 1
    return Durum(gider=kdv or fis_tarihi.year > belge_tarihi.year, kdv=kdv)


def rol(hesap_kodu: str) -> str:
    """Satırın kuraldaki yeri: kdv (191) · sabit (25x, 26x) · mal (15x) · gider (7xx; 62x, 63x, 65x, 66x) · diger (cari, tevkifat …)."""
    kok = hesap_kodu.strip().split(".")[0][:3]
    if kok == "191":
        return "kdv"
    if kok[:2] in ("25", "26"):
        return "sabit"
    if kok[:2] == "15":
        return "mal"
    if kok[:1] == "7" or kok[:2] in ("62", "63", "65", "66"):
        return "gider"
    return "diger"


def alis_mi(oneri: Mapping[str, object]) -> bool:
    """Kural yalnız alış faturasına: gelen e-fatura / e-arşiv, iade değil."""
    nedenler = oneri.get("nedenler") or []
    iade = any(isinstance(n, Mapping) and n.get("kod") in IADE_NEDENLERI for n in nedenler)  # type: ignore[union-attr]
    return oneri.get("yon") == "gelen" and oneri.get("tur") in ("efatura", "earsiv") and not iade


def hesap_sec(plan: Plan | None, hatirlanan: str | None, tur: str) -> Secim:
    """689 altında kullanılacak hesap (sıra modülün başında). tur: 'gider' ya da 'kdv'."""
    if plan is None:
        return Secim("689", STANDART["689"], "standart", yeni=True)
    yapraklar = plan.yapraklar_altinda("689")
    for h in yapraklar:
        if hatirlanan and h.kod == hatirlanan:
            return Secim(h.kod, h.ad, "hatirlanan")
    ozelsiz = [h for h in yapraklar if not any(o in _duz(h.ad) for o in _OZEL)]
    for adaylar, kaynak in (([h for h in yapraklar if any(a in _duz(h.ad) for a in _AMAC[tur])], "eslesti"),
                            ([h for h in ozelsiz if _GENEL in _duz(h.ad)], "genel")):
        secilen = plan.en_cok_kullanilan(adaylar)
        if secilen is not None:
            return Secim(secilen.kod, secilen.ad, kaynak)
    if len(ozelsiz) == 1:
        return Secim(ozelsiz[0].kod, ozelsiz[0].ad, "tek")
    if plan.var("689"):
        return Secim("689", plan.hesaplar["689"].ad, "ust", yeni=True)
    return Secim("689", STANDART["689"], "standart", yeni=True)


@dataclass(frozen=True)
class Sonuc:
    satirlar: list[dict[str, object]]
    nedenler: list[dict[str, object]]


def kur(satirlar: Sequence[Mapping[str, object]], d: Durum, gider: Secim, kdv: Secim, belge_yili: int) -> Sonuc:
    """Satırları kurala göre yeniden kurar: tutar, açıklama ve sıra aynı kalır; yalnız hesap değişir. Nedenler ekranda söylenir."""
    yeni: list[dict[str, object]] = []
    sayi = {"gider": 0, "mal": 0, "kdv": 0, "sabit": 0}
    for s in satirlar:
        r = rol(str(s.get("hesap_kodu") or ""))
        hedef = gider if d.gider and r in ("gider", "mal") else kdv if d.kdv and r == "kdv" else None
        if r in sayi and (hedef is not None or r == "sabit"):
            sayi[r] += 1
        yeni.append(dict(s) if hedef is None else {**s, "hesap_kodu": hedef.kod, "hesap_adi": hedef.ad, "yeni_hesap": hedef.yeni})
    nedenler: list[dict[str, object]] = []
    if sayi["gider"]:
        nedenler.append({"kod": "gec_fatura_gider", "yil": belge_yili, "hesap": gider.kod})
    if sayi["mal"]:
        nedenler.append({"kod": "gec_fatura_mal", "hesap": gider.kod})
    if sayi["kdv"]:
        nedenler.append({"kod": "gec_fatura_kdv", "son_donem": f"{belge_yili + 1}-12", "hesap": kdv.kod})
    elif d.gider and any(rol(str(s.get("hesap_kodu") or "")) == "kdv" for s in satirlar):
        nedenler.append({"kod": "gec_fatura_kdv_kalir", "son_donem": f"{belge_yili + 1}-12"})
    if sayi["sabit"]:
        nedenler.append({"kod": "gec_fatura_sabit", "yil": belge_yili})
    kullanilan = [h for h, n in ((gider, sayi["gider"] + sayi["mal"]), (kdv, sayi["kdv"])) if n]
    for h in {h.kod: h for h in kullanilan if h.yeni}.values():
        nedenler.append({"kod": "gec_fatura_hesap_yok", "hesap": h.kod})
    return Sonuc(yeni, nedenler)


def hatirlanacak(oneri_satirlari: Sequence[Mapping[str, object]], son_satirlar: Sequence[Mapping[str, object]], d: Durum) -> dict[str, str]:
    """Müşavirin kaydettiği satırlarda 689 hesabı: önerinin gider / mal satırlarının yerindeki → 'gider', KDV satırının yerindeki →
    'kdv' (K-39 c: seçim hatırlanır). Satır sayısı değişmişse yer eşlenemez, hiçbir şey hatırlanmaz (tahmin yok)."""
    if len(oneri_satirlari) != len(son_satirlar):
        return {}
    sonuc: dict[str, str] = {}
    for o, s in zip(oneri_satirlari, son_satirlar, strict=True):
        kod = str(s.get("hesap_kodu") or "").strip()
        if not kod.startswith("689"):
            continue
        r = rol(str(o.get("hesap_kodu") or ""))
        if r in ("gider", "mal") and d.gider:
            sonuc.setdefault("gider", kod)
        elif r == "kdv" and d.kdv:
            sonuc.setdefault("kdv", kod)
    return sonuc


def sure_gecmis_kdv(satirlar: Sequence[Mapping[str, object]], d: Durum) -> bool:
    """K-39 d: KDV'nin indirim süresi geçmiş ama kayıtta indirilecek KDV (191 borç) duruyor — açık uyarı."""
    return d.kdv and any(rol(str(s.get("hesap_kodu") or "")) == "kdv" and Decimal(str(s.get("borc") or "0")) > 0 for s in satirlar)
