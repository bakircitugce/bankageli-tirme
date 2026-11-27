"""
Cari bulucu (T-7, T-20) — faturanın karşı tarafı için 120 (alıcı) ya da 320 (satıcı) alt hesabı ve nedeni. Sıra:
  1) müşavirin onayından öğrenilen eşleme (VKN → cari, T-7): bir kez seçilen cari bir daha sorulmaz;
  2) geçmiş defter (T-20, defter/ogrenme.py): unvan her carinin adıyla VE geçmiş açıklamalarıyla karşılaştırılır; en iyi puan
     BENZER_ESIGI (0,50) ve üstünde ve TEK cariye aitse o cari. Kazanan puan plandaki addan geliyorsa 3. adım aynı cariyi zaten
     bulur, ona bırakılır; eşit puanlı iki cari (aynı karşı tarafın iki hesabı olabilir) seçilmez, 3. adıma düşer;
  3) plandaki hesap adı (plan_secici.cari_sec: eşleşti ≥ 0,85 / benzer ≥ 0,50 / yoksa mükellefin düzeniyle yeni cari).
Fatura serisi (numaranın ilk üç harfi) de denendi, alınmadı: gerçek defterde yeni doğru getirmedi, bir yanlış ekledi (T-20 ölçümü).
Neden kodları motorun ETKI tablosundadır; burası yalnız seçer.

Yeni cari (T-25, K-35): kod, plan dışında bilinen kodların da üstünden verilir (CariBilgisi.dolu: onaylanmış eşlemeler, onay bekleyen
öneriler, geçmiş defter) — iki farklı karşı taraf aynı yeni kodu almaz. Aynı karşı tarafın onay bekleyen bir önerisi varsa oradaki
kod yeniden kullanılır: bir firmanın beş faturası beş ayrı cari açmaz. Kod o arada dolmuşsa (mizan yenilendi, başkasına onaylandı,
defterde görüldü) yeniden kullanılmaz.

Banka kararlarındaki cariler (T-9 c ikinci kısım, K-28 a; CariBilgisi.banka): banka hareketinin bağlandığı cariler ve onaylı banka
fişlerindeki cariler de doludur — banka hareketine açılan yeni cari ile faturaya açılan yeni cari aynı kodu almaz. Banka hareketinde ELLE
açılmış (planda ve defterde olmayan) bir carinin adı karşı tarafın unvanına güçlü benziyorsa (≥ 0,85, tek) yeni kod yerine o kullanılır
("cari_bankada"): firmanın ödemesi faturasından önce işlendiyse fatura ikinci bir cari açmaz.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from datetime import date
from decimal import Decimal

from . import plan_secici
from .metin import benzerlik
from .plan_secici import BENZER_ESIGI, ESLESME_ESIGI, Plan, Secim


class CariGecmisi:
    """Defterden öğrenilen izler (defter/depo.py satırları: kok, hesap_kodu, hesap_adi, metin, son_tarih)."""

    def __init__(self, satirlar: Iterable[Mapping[str, object]]) -> None:
        self._kokler: dict[str, dict[str, tuple[str, list[tuple[str, date]]]]] = {}
        for s in satirlar:
            hesaplar = self._kokler.setdefault(str(s["kok"]), {})
            ad, metinler = hesaplar.setdefault(str(s["hesap_kodu"]), (str(s["hesap_adi"]), []))
            metinler.append((str(s["metin"]), s["son_tarih"]))  # type: ignore[arg-type]

    def hesaplar(self, kok: str) -> dict[str, tuple[str, list[tuple[str, date]]]]:
        """hesap kodu → (defterdeki ad, [(metin, son görüldüğü tarih)])"""
        return self._kokler.get(kok, {})

    def __bool__(self) -> bool:
        return bool(self._kokler)


@dataclass(frozen=True)
class CariBilgisi:
    eslesmeler: Mapping[tuple[str, str], tuple[str, str]] = field(default_factory=dict)  # (VKN, kök) → (kod, ad); T-7
    gecmis: CariGecmisi | None = None  # T-20
    bekleyen: Mapping[tuple[str, str], tuple[str, str]] = field(default_factory=dict)  # (VKN, kök) → onay bekleyen önerideki yeni cari; T-25
    banka: Mapping[str, tuple[str, bool]] = field(default_factory=dict)  # kod → (ad, banka hareketinde elle mi); T-9 c

    def dolu(self, kok: str) -> dict[str, str]:
        """Plan dışında bilinen cari kodları (kod → ad): yeni kod bunların da üstünden verilir (K-35)."""
        kodlar: dict[str, str] = {}
        for kaynak in (self.eslesmeler, self.bekleyen):
            for (_, k), (kod, ad) in kaynak.items():
                if k == kok:
                    kodlar.setdefault(kod, ad)
        for kod, (ad, _) in (self.gecmis.hesaplar(kok) if self.gecmis else {}).items():
            kodlar.setdefault(kod, ad)
        for kod, (ad, _) in self.banka.items():
            if kod.startswith(kok + "."):
                kodlar.setdefault(kod, ad)
        return kodlar


def _yeni_mi(plan: Plan | None, kod: str) -> bool:
    return not (plan is not None and plan.var(kod))


def _gecmisten(plan: Plan | None, kok: str, unvan: str, gecmis: CariGecmisi) -> tuple[str, str, Decimal, str, date] | None:
    """2. adım: (kod, ad, puan, eşleşen metin, son tarih); aday yoksa, eşitlikte ya da kazanan plandaki adsa None."""
    adlar = {h.kod: h.ad for h in plan.yapraklar_altinda(kok)} if plan is not None else {}
    defterde = gecmis.hesaplar(kok)
    puanlar: dict[str, tuple[Decimal, str, date | None]] = {}
    for kod in adlar.keys() | defterde.keys():
        en: tuple[Decimal, str, date | None] = (benzerlik(unvan, adlar.get(kod) or defterde[kod][0]), "", None)
        for metin, son in defterde[kod][1] if kod in defterde else ():
            puan = benzerlik(unvan, metin)
            if puan > en[0]:
                en = (puan, metin, son)
        puanlar[kod] = en
    en_iyi = max((p for p, _, _ in puanlar.values()), default=Decimal("0"))
    kazananlar = [k for k, (p, _, _) in puanlar.items() if p == en_iyi]
    if en_iyi < BENZER_ESIGI or len(kazananlar) != 1:
        return None
    kod = kazananlar[0]
    puan, metin, son = puanlar[kod]
    if not metin:
        if kod in adlar:  # plandaki addan: 3. adım aynı cariyi bulur
            return None
        metin, son = defterde[kod][0], max(t for _, t in defterde[kod][1])  # yalnız defterde olan hesap, defterdeki adıyla
    assert son is not None
    return kod, adlar.get(kod) or defterde[kod][0], puan, metin, son


def _bankada_acilan(plan: Plan | None, kok: str, unvan: str, cari: CariBilgisi) -> tuple[str, str, Decimal] | None:
    """Banka hareketinde elle açılmış (planda ve defterde olmayan) cari, adı unvana ESLESME_ESIGI ve üstünde benziyorsa ve tekse:
    (kod, ad, puan); yoksa ya da eşit puanlı iki cari varsa None."""
    defterde = cari.gecmis.hesaplar(kok) if cari.gecmis else {}
    puanlar = {kod: (benzerlik(unvan, ad), ad) for kod, (ad, elle) in cari.banka.items()
               if elle and kod.startswith(kok + ".") and _yeni_mi(plan, kod) and kod not in defterde}
    en_iyi = max((p for p, _ in puanlar.values()), default=Decimal("0"))
    kazananlar = [k for k, (p, _) in puanlar.items() if p == en_iyi]
    if en_iyi < ESLESME_ESIGI or len(kazananlar) != 1:
        return None
    return kazananlar[0], puanlar[kazananlar[0]][1], en_iyi


def _ad_nedeni(secim: Secim, mizansiz: bool = False) -> tuple[str, dict[str, object]]:
    ayrinti: dict[str, object] = {"hesap": secim.kod, "ad": secim.ad}
    if secim.benzerlik is not None:
        ayrinti["benzerlik"] = str(secim.benzerlik)
    if secim.durum == "eslesti":
        return "cari_eslesti", ayrinti
    if secim.durum == "benzer":
        return "cari_benzer", ayrinti
    ayrinti["grup_yeni"] = secim.grup_yeni
    if mizansiz:  # T-45: kod mükellefin düzeninden değil, bilinen kodların sıradakisi — ekran "mükellefin düzeniyle" demesin
        ayrinti["mizansiz"] = True
    return "cari_yeni", ayrinti


def _hala_bos(plan: Plan | None, cari: CariBilgisi, kok: str, kod: str, kimlik: str) -> bool:
    """Onay bekleyen önerideki yeni kod hâlâ bu karşı tarafa verilebilir mi? Öneri üretildikten sonra kod dolmuş olabilir: mizan
    yenilendi ve kod artık planda (programda başkasına açılmış), geçmiş defterde görüldü ya da başka bir karşı tarafa onaylandı.
    Doluysa eski kod bırakılır, sıradaki boş kod verilir — yoksa yeniden üretim dolu kodu yineler."""
    if plan is not None and plan.var(kod):
        return False
    if cari.gecmis and kod in cari.gecmis.hesaplar(kok):
        return False
    return not any(k == kok and es[0] == kod and vkn != kimlik for (vkn, k), es in cari.eslesmeler.items())


def bul(plan: Plan | None, kok: str, taraf: Mapping[str, object], cari: CariBilgisi) -> tuple[Secim, str, dict[str, object]]:
    """Karşı tarafın carisi → (seçim, neden kodu, neden ayrıntısı)."""
    es = cari.eslesmeler.get((str(taraf["kimlik"]), kok))
    if es is not None:
        kod, ad = es
        return Secim(kod, ad, "eslesti", yeni=_yeni_mi(plan, kod)), "cari_onceki_kayit", {"hesap": kod, "ad": ad}
    if cari.gecmis:
        bulunan = _gecmisten(plan, kok, str(taraf["unvan"]), cari.gecmis)
        if bulunan is not None:
            kod, ad, puan, metin, son = bulunan
            guclu = puan >= ESLESME_ESIGI
            return (Secim(kod, ad, "eslesti" if guclu else "benzer", puan, yeni=_yeni_mi(plan, kod)), "cari_gecmis" if guclu else "cari_gecmis_benzer",
                    {"hesap": kod, "ad": ad, "metin": metin, "benzerlik": str(puan), "tarih": son.isoformat()})
    secim = plan_secici.cari_sec(plan, kok, str(taraf["unvan"]), cari.dolu(kok))
    kimlik = str(taraf["kimlik"])
    onceki = cari.bekleyen.get((kimlik, kok))  # aynı karşı tarafın onay bekleyen önerisindeki kod: her belgede aynı cari
    if secim.durum == "yeni" and onceki is not None and _hala_bos(plan, cari, kok, onceki[0], kimlik):
        secim = replace(secim, kod=onceki[0])
    elif secim.durum == "yeni" and (bankada := _bankada_acilan(plan, kok, str(taraf["unvan"]), cari)) is not None:
        kod, ad, puan = bankada
        return Secim(kod, ad, "eslesti", puan, yeni=True), "cari_bankada", {"hesap": kod, "ad": ad, "benzerlik": str(puan)}
    return (secim, *_ad_nedeni(secim, mizansiz=plan is None or not plan.var(kok)))
