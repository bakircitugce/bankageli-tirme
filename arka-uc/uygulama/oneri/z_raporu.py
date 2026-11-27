"""
Z raporu kayıt önerisi (iş listesi 6) — tutarlı Z raporundan (zraporu/dogrulama.py) perakende satış kaydı. Tuğçe'nin kuralı
(MaliMusavir ledger/posting.py): borç 100 Kasa (nakit) ve 108 (kredi kartı / POS), alacak 600 Yurtiçi Satışlar ve 391 Hesaplanan KDV.
Constat'ta satış ve KDV oran oran mükellefin mizan düzeninden (plan_secici: satis_hesabi, kdv_hesabi), kasa ve POS hesabı 100 / 108
altındaki en çok kullanılan yapraktan; yaprak yoksa üst hesap (yeni hesap açılmalı: güven düşer).

Yemek kartı ve öteki ödemeler de 108'e yazılır ama ayrı nedenle (z_odeme_108): hangi hesaba gittiği Tuğçe'ye soruldu (DURUM.md), cevap
gelene kadar güven düşük kalır ki müşavir bakmadan geçmesin. Tutarlar Z raporunun kendi alanlarından; satırlar kuruşu kuruşuna (borç =
alacak, yalnız tutarlı Z raporu buraya gelir; yine de denetlenir).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from . import plan_secici
from .model import Kontrol
from .motor import TABAN_GUVEN, Neden, Oneri, Satir, _ekle, seviye
from .plan_secici import Plan

MOTOR_SURUMU = "z1"
ETKI_Z = {
    "z_raporu": Decimal("0"), "plan_yok": Decimal("-0.20"), "hesap_ust": Decimal("-0.10"), "kdv_ust": Decimal("-0.05"),
    "ikili_duzen": Decimal("-0.05"), "z_odeme_108": Decimal("-0.20"), "donem_disi": Decimal("-0.05"),
    # T-36 (K-67): faturadaki gibi — satış orana uyan alt hesaba yazılamadı (üst hesap / oran yazmayan tek ya da birden çok yaprak)
    "satis_ust": Decimal("-0.10"), "satis_oransiz": Decimal("-0.05"), "satis_oransiz_coklu": Decimal("-0.10"),
}


def z_oneri_uret(z: dict[str, object], plan: Plan | None, bugun: date) -> Oneri:
    """Z raporu alanları (ZRaporu.sozluk) → öneri. Hiç fırlatmaz."""
    nedenler: list[Neden] = [Neden("z_raporu", ETKI_Z["z_raporu"], {"z_no": z.get("z_no"), "cihaz_no": z.get("cihaz_no")})]
    satirlar: list[Satir] = []
    if plan is None:
        nedenler.append(Neden("plan_yok", ETKI_Z["plan_yok"]))
    odemeler = {k: Decimal(str(v)) for k, v in dict(z.get("odemeler") or {}).items()}  # type: ignore[arg-type]
    kasa, pos = plan_secici.yaprak_sec(plan, "100"), plan_secici.yaprak_sec(plan, "108")
    _ekle(satirlar, kasa, odemeler.get("nakit", Decimal("0")), Decimal("0.00"), "Z raporu nakit")
    _ekle(satirlar, pos, odemeler.get("kredi_karti", Decimal("0")), Decimal("0.00"), "Z raporu kredi kartı")
    diger = sum((v for k, v in odemeler.items() if k not in ("nakit", "kredi_karti")), Decimal("0"))
    if diger:
        _ekle(satirlar, pos, diger, Decimal("0.00"), "Z raporu yemek kartı / diğer")
        nedenler.append(Neden("z_odeme_108", ETKI_Z["z_odeme_108"], {"tutar": str(diger), "hesap": pos.kod}))
    for secim in (kasa, pos):
        if secim.durum in ("ust", "standart") and any(s.hesap_kodu == secim.kod for s in satirlar):
            nedenler.append(Neden("hesap_ust", ETKI_Z["hesap_ust"], {"hesap": secim.kod}))
    for d in list(z.get("kdv_dagilimi") or []):  # type: ignore[arg-type]
        oran, brut, kdv = Decimal(str(d["oran"])), Decimal(str(d["brut"])), Decimal(str(d["kdv"]))
        satis = plan_secici.satis_hesabi(plan, oran)
        _ekle(satirlar, satis, Decimal("0.00"), brut - kdv, f"Z raporu satış %{oran}")
        if satis_kodu := plan_secici.satis_nedeni(satis):  # T-36: üst hesap / oransız yaprak / ikili düzen (fatura önerisiyle ortak)
            nedenler.append(Neden(satis_kodu, ETKI_Z[satis_kodu], {"hesap": satis.kod, "oran": str(oran)}))
        if kdv:
            kdv_hesabi = plan_secici.kdv_hesabi(plan, "391", oran)
            _ekle(satirlar, kdv_hesabi, Decimal("0.00"), kdv, f"Hesaplanan KDV %{oran}")
            if kdv_hesabi.durum in ("ust", "standart"):
                nedenler.append(Neden("kdv_ust", ETKI_Z["kdv_ust"], {"hesap": kdv_hesabi.kod, "oran": str(oran)}))
    borc, alacak = sum((s.borc for s in satirlar), Decimal("0")), sum((s.alacak for s in satirlar), Decimal("0"))
    kontroller = [Kontrol("borc_alacak", "gecti" if borc == alacak and borc > 0 else "hata", {"borc": str(borc), "alacak": str(alacak)}),
                  Kontrol("belge_dogrulamasi", "gecti")]
    tarih = date.fromisoformat(str(z["tarih"]))
    baslangic, bitis = (plan.cozum.get("baslangic"), plan.cozum.get("bitis")) if plan is not None else (None, None)
    if baslangic and bitis and not (date.fromisoformat(str(baslangic)) <= tarih <= date.fromisoformat(str(bitis))):
        kontroller.append(Kontrol("donem", "uyari", {"tarih": tarih.isoformat()}))
        nedenler.append(Neden("donem_disi", ETKI_Z["donem_disi"], {"tarih": tarih.isoformat()}))
    else:
        kontroller.append(Kontrol("donem", "gecti"))
    kontroller.append(Kontrol("tarih", "gecti" if tarih <= bugun else "uyari", {"tarih": tarih.isoformat()}))
    guven = max(Decimal("0.05"), min(Decimal("0.98"), TABAN_GUVEN + sum((n.etki for n in nedenler), Decimal("0")))).quantize(Decimal("0.001"))
    if any(k.sonuc == "hata" for k in kontroller):
        guven = min(guven, Decimal("0.50"))
    return Oneri(True, satirlar, guven, seviye(guven), "z_raporu", nedenler, kontroller, motor_surumu=MOTOR_SURUMU)
