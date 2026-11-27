"""
KDV dışı vergiler (T-27; K-38) — alış faturasındaki özel iletişim vergisi (e-fatura vergi kodu 4080; 4081 "5035 sayılı Kanuna göre özel
iletişim vergisi") gider DEĞİLDİR: 6802 sayılı Gider Vergileri Kanunu md. 39 — "gelir ve kurumlar vergisi uygulamasında gider kaydedilmez"
(resmî metinden okundu, 19.11). Büro onu ana gider satırına eklemiyor, ayrı satırda kanunen kabul edilmeyen gider hesabına (689'un
"özel iletişim vergisi" kırılımı) yazıyor (gerçek defter ve bütün hesaplı mizan, 19.11). Öteki KDV dışı vergiler (elektrik tüketim
vergisi 4071, kullanım ücreti 8006 …) bugünkü gibi ana satıra eklenir.
T-27 b (K-38 c, K-62; bayrak VERGI_OGRENME): müşavirin onayından TÜR BAŞINA öğrenilen hesap önce gelir (oneri/vergi_ogrenme.py) — o tür ayrı
satırda öğrenilen hesaba; "ana" öğrenildiyse ana satıra. Öğrenilmemiş özel iletişim vergisi bugünkü gibi adlardan; ÖİV için "ana"
öğrenilmez (kanun gider yazılmasını yasaklar).
"""

from __future__ import annotations

from collections.abc import Mapping
from decimal import Decimal

from ..efatura import kodlar
from .metin import kucult
from .plan_secici import STANDART, Plan, Secim
from .tevkifat import Ogrenilen

OIV_KODLARI = frozenset({"4080", "4081"})
_OIV_ADLARI = ("özel iletişim", "ozel iletisim", "öiv")


def oiv_tutari(f: dict) -> Decimal:
    """Belgedeki özel iletişim vergisi toplamı (vergi alt toplamlarından)."""
    return sum((Decimal(v["tutar"]) for v in f["vergiler"] if str(v.get("tur_kodu")) in OIV_KODLARI), Decimal("0.00"))


def oiv_hesabi(plan: Plan | None) -> Secim:
    """689 altında adında "özel iletişim" (ya da "ÖİV") geçen yaprak, en çok kullanılan; yoksa 689 üst hesabı ya da standart kod (yeni
    hesap, müşavir açar)."""
    if plan is None:
        return Secim("689", STANDART["689"], "standart", yeni=True)
    adaylar = [h for h in plan.yapraklar_altinda("689") if any(a in kucult(h.ad) for a in _OIV_ADLARI)]
    secilen = plan.en_cok_kullanilan(adaylar)
    if secilen is not None:
        return Secim(secilen.kod, secilen.ad, "eslesti")
    if plan.var("689"):
        return Secim("689", plan.hesaplar["689"].ad, "ust", yeni=True)
    return Secim("689", STANDART["689"], "standart", yeni=True)


def vergi_turleri(f: dict) -> dict[str, tuple[str, Decimal]]:
    """KDV dışı vergiler tür başına: tür kodu → (ad, toplam tutar); sıfır tutarlı tür yok. Ad faturadakinden, yoksa resmî listeden."""
    turler: dict[str, tuple[str, Decimal]] = {}
    for v in f.get("vergiler") or []:
        kod, tutar = str(v.get("tur_kodu") or ""), Decimal(str(v.get("tutar") or "0"))
        if not kod or kod == "0015" or tutar == 0:
            continue
        ad, toplam = turler.get(kod, (str(v.get("ad") or kodlar.ad(kodlar.VERGI_TURLERI, kod)), Decimal("0.00")))
        turler[kod] = (ad, toplam + tutar)
    return turler


def ayri_satirlar(f: dict, plan: Plan | None, ogrenilen: Mapping[str, Ogrenilen] | None = None) -> list[tuple[Secim, Decimal, str, str, dict[str, object]]]:
    """KDV dışı vergilerin ayrı satırları: (seçim, tutar, açıklama, neden kodu, neden ayrıntısı). Tür başına öğrenilen hesap önce (T-27 b);
    öğrenilmemiş özel iletişim vergisi adlardan 689 kırılımına (T-27); öteki vergiler (ya da "ana" öğrenilen) ayrı satır almaz — çağıran
    onları ana satıra ekler."""
    sonuc: list[tuple[Secim, Decimal, str, str, dict[str, object]]] = []
    oiv = Decimal("0.00")
    for kod, (ad, tutar) in vergi_turleri(f).items():
        o = (ogrenilen or {}).get(kod)
        if o is not None and o.hesap_kodu:
            h = plan.hesaplar.get(o.hesap_kodu) if plan is not None else None
            secim = Secim(o.hesap_kodu, h.ad if h is not None else (o.hesap_adi or o.hesap_kodu), "eslesti")
            sonuc.append((secim, tutar, ad, "vergi_onaydan", {"vergi": kod, "ad": ad, "tutar": str(tutar), "hesap": secim.kod, "hesap_adi": secim.ad}))
        elif kod in OIV_KODLARI:  # öğrenilmemiş ÖİV (ÖİV için "ana" öğrenilmez)
            oiv += tutar
    if oiv > 0:
        secim = oiv_hesabi(plan)
        neden = "oiv_ayri" if secim.durum == "eslesti" else "oiv_hesap_yok"
        sonuc.insert(0, (secim, oiv, "Özel iletişim vergisi", neden, {"tutar": str(oiv), "hesap": secim.kod, "ad": secim.ad}))
    return sonuc
