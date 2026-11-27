"""
Değişmez kontroller (K-7 1. katman) — önerinin satırları ve belge için: borç = alacak, belge doğrulaması, mükerrer şüphesi, mizan
dönemi, gelecek tarih. Motor.py'den ayrıldı (T-26, dosya 300 satırı geçmesin); davranış aynı. Her kontrolün sonucu kodlu (gecti /
uyari / hata), uyarı ve hata güvene neden olarak yansır (motor ETKI tablosu).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from .model import Kontrol, Neden, Satir
from .plan_secici import Plan


def kontroller(etki: dict[str, Decimal], f: dict, satirlar: list[Satir], plan: Plan | None, numara_tekrar: bool, bugun: date, nedenler: list[Neden]) -> list[Kontrol]:
    borc, alacak = sum((s.borc for s in satirlar), Decimal("0")), sum((s.alacak for s in satirlar), Decimal("0"))
    kontroller = [Kontrol("borc_alacak", "gecti" if borc == alacak else "hata", {"borc": str(borc), "alacak": str(alacak)})]
    seviyeler = {u["seviye"] for u in f.get("uyarilar", [])}
    if "hata" in seviyeler:
        kontroller.append(Kontrol("belge_dogrulamasi", "hata", {"uyarilar": [u["kod"] for u in f["uyarilar"]]}))
        nedenler.append(Neden("belge_hatasi", etki["belge_hatasi"]))
    elif "uyari" in seviyeler:
        kontroller.append(Kontrol("belge_dogrulamasi", "uyari", {"uyarilar": [u["kod"] for u in f["uyarilar"]]}))
        nedenler.append(Neden("belge_uyarisi", etki["belge_uyarisi"]))
    else:
        kontroller.append(Kontrol("belge_dogrulamasi", "gecti"))
    if numara_tekrar:
        kontroller.append(Kontrol("mukerrer", "uyari", {"numara": f["numara"]}))
        nedenler.append(Neden("mukerrer_suphesi", etki["mukerrer_suphesi"], {"numara": f["numara"]}))
    else:
        kontroller.append(Kontrol("mukerrer", "gecti"))
    tarih = date.fromisoformat(f["tarih"])
    baslangic, bitis = (plan.cozum.get("baslangic"), plan.cozum.get("bitis")) if plan is not None else (None, None)
    if baslangic and bitis and not (date.fromisoformat(str(baslangic)) <= tarih <= date.fromisoformat(str(bitis))):
        kontroller.append(Kontrol("donem", "uyari", {"tarih": f["tarih"], "baslangic": str(baslangic), "bitis": str(bitis)}))
        nedenler.append(Neden("donem_disi", etki["donem_disi"], {"tarih": f["tarih"]}))
    else:
        kontroller.append(Kontrol("donem", "gecti"))
    if tarih > bugun:
        kontroller.append(Kontrol("tarih", "uyari", {"tarih": f["tarih"]}))
        nedenler.append(Neden("tarih_gelecek", etki["tarih_gelecek"], {"tarih": f["tarih"]}))
    else:
        kontroller.append(Kontrol("tarih", "gecti"))
    return kontroller
