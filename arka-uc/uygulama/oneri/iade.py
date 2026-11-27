"""
İade faturası (T-23; K-30 a) — iki kalıp (örnek paketin defterinde büro böyle yazıyor: satıştan iade 3, alıştan iade 8 fiş):
- Satıştan iade (bize gelen iade faturası: müşteri malı geri gönderdi; faturada müşteri SATICI görünür): borç 610 (KDV oranının
  kırılımı), borç 191'in "iade" kırılımı ("satış iadesi indirilecek KDV"; yoksa oranın indirilecek KDV hesabı), alacak müşterinin
  carisi (120).
- Alıştan iade (bizim kestiğimiz iade faturası: malı satıcıya geri gönderdik; faturada satıcı ALICI görünür): borç satıcının carisi
  (320; bulunamazsa alıcı olarak izlenen 120'deki eşleşme), alacak 153'ün "iade" kırılımı ("alıştan iade"; yoksa en çok kullanılan
  153 yaprağı), alacak 391'in "ilave edilecek" kırılımı (yoksa oranın hesaplanan KDV hesabı).
Hesaplar mükellefin planından ADLARIYLA (geçmiş defterle tamamlanmış plan: T-24) — kod ezberlenmez. Kırılım bulunamazsa neden yazılır,
güven düşer. Güven en çok orta (GUVEN_TAVANI): iade kaydı onaysız geçmez. İade edilen faturanın numarası ve tarihi (UBL BillingReference)
nedende gösterilir. Tevkifatlı iade (TEVKIFATIADE) v1'de öneri almaz (motor).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from decimal import Decimal

from . import cari_bulucu, plan_secici
from .metin import kucult
from .model import Neden, Satir, dagit
from .plan_secici import Plan, Secim

GUVEN_TAVANI = Decimal("0.80")
_SIFIR = Decimal("0.00")
Ekle = Callable[[list[Satir], Secim, Decimal, Decimal, str], None]


def _adli_yaprak(plan: Plan | None, kok: str, kelimeler: tuple[str, ...]) -> Secim | None:
    """Kök altında adında kelimelerden biri geçen en çok kullanılan yaprak; yoksa None."""
    if plan is None:
        return None
    secilen = plan.en_cok_kullanilan([h for h in plan.yapraklar_altinda(kok) if any(k in kucult(h.ad) for k in kelimeler)])
    return Secim(secilen.kod, secilen.ad, "eslesti") if secilen is not None else None


def _oranli_610(plan: Plan | None, oran: Decimal) -> Secim:
    """Satıştan iade: 610'un adında oranı yazan yaprağı ("%20"; "%1" "%10"a düşmez), yoksa en çok kullanılan 610 yaprağı."""
    if plan is not None and oran:
        desen = re.compile(rf"%\s*{re.escape(format(oran.normalize(), 'f'))}(?![\d,.])")
        secilen = plan.en_cok_kullanilan([h for h in plan.yapraklar_altinda("610") if desen.search(h.ad)])
        if secilen is not None:
            return Secim(secilen.kod, secilen.ad, "eslesti")
    return plan_secici.yaprak_sec(plan, "610")


def iade_oneri(f: dict, yon: str, plan: Plan | None, cari: cari_bulucu.CariBilgisi, satirlar: list[Satir], nedenler: list[Neden],
               etki: dict[str, Decimal], ekle: Ekle) -> str:
    """İade faturasının satırları ve nedenleri; öneri kaynağı 'iade'."""
    t = f["toplamlar"]
    kdvler = [v for v in f["vergiler"] if v["tur_kodu"] == "0015"]
    referanslar = [r for r in f.get("iade_referanslari") or [] if r.get("numara")]
    if referanslar:
        nedenler.append(Neden("iade_referans", etki["iade_referans"], {"numara": referanslar[0]["numara"], "tarih": referanslar[0].get("tarih") or ""}))
    diger_vergi = Decimal(t["vergi"]) - Decimal(t["kdv"])
    ana_tutar = Decimal(t["vergiler_haric"]) + diger_vergi + Decimal(t.get("yuvarlama") or "0")  # KDV dışı vergi ve yuvarlama ana satıra
    eksik: list[str] = []
    if yon == "gelen":  # satıştan iade
        nedenler.append(Neden("iade_satistan", etki["iade_satistan"], {}))
        cari_secimi, cari_kod, cari_ayrinti = cari_bulucu.bul(plan, "120", f["satici"], cari)
        iade_kdv = _adli_yaprak(plan, "191", ("iade",))
        paylar = dagit(ana_tutar, [Decimal(v["matrah"]) for v in kdvler]) if kdvler else [ana_tutar]
        for v, pay in zip(kdvler or [{"oran": None, "tutar": "0"}], paylar):
            oran = Decimal(str(v["oran"])) if v.get("oran") is not None else Decimal("0")
            ekle(satirlar, _oranli_610(plan, oran), pay, _SIFIR, f"Satıştan iade %{oran}")
            if Decimal(str(v["tutar"])) != 0:
                ekle(satirlar, iade_kdv or plan_secici.kdv_hesabi(plan, "191", oran), Decimal(str(v["tutar"])), _SIFIR, f"Satış iadesi KDV %{oran}")
        if iade_kdv is None and Decimal(t["kdv"]) != 0:
            eksik.append("191")
        ekle(satirlar, cari_secimi, _SIFIR, Decimal(t["odenecek"]), f["satici"]["unvan"])
    else:  # alıştan iade
        nedenler.append(Neden("iade_alistan", etki["iade_alistan"], {}))
        cari_secimi, cari_kod, cari_ayrinti = cari_bulucu.bul(plan, "320", f["alici"], cari)
        if cari_kod == "cari_yeni":  # büro karşı tarafı alıcı olarak izliyor olabilir (örnek defterde 8 fişin 1'i)
            alici_olarak = cari_bulucu.bul(plan, "120", f["alici"], cari)
            if alici_olarak[1] == "cari_eslesti":
                cari_secimi, cari_kod, cari_ayrinti = alici_olarak
        ekle(satirlar, cari_secimi, Decimal(t["odenecek"]), _SIFIR, f["alici"]["unvan"])
        mal = _adli_yaprak(plan, "153", ("iade",))
        if mal is None:
            eksik.append("153")
        ekle(satirlar, mal or plan_secici.yaprak_sec(plan, "153"), _SIFIR, ana_tutar, "Alıştan iade")
        ilave = _adli_yaprak(plan, "391", ("ilave", "iade"))
        for v in kdvler:
            if Decimal(str(v["tutar"])) != 0:
                oran = Decimal(str(v["oran"])) if v.get("oran") is not None else Decimal("0")
                ekle(satirlar, ilave or plan_secici.kdv_hesabi(plan, "391", oran), _SIFIR, Decimal(str(v["tutar"])), f"İlave edilecek KDV %{oran}")
        if ilave is None and Decimal(t["kdv"]) != 0:
            eksik.append("391")
    if eksik:
        nedenler.append(Neden("iade_hesap_yok", etki["iade_hesap_yok"], {"kokler": ", ".join(eksik)}))
    nedenler.append(Neden(cari_kod, etki[cari_kod], cari_ayrinti))
    return "iade"
