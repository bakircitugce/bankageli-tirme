"""
Ekstre → 102 hesabı eşlemesi (T-5) — mükellefin mizanındaki 102 yaprakları (adında IBAN taşır, T-2 bankalar.py) ile ekstrenin
kimliği karşılaştırılır. Sıra: IBAN birebir · maskeli IBAN deseni (yıldız olmayan haneler aynı) · bankanın tek 102 hesabı
(uyarı: tek hesap varsayıldı). Hiçbiri tutmazsa eşleşme yok: ekstre saklanır, hesap elle seçilir (API …/hesap). Saf fonksiyon.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..iban import metinden_ibanlar
from ..mizan.bankalar import bankayi_tahmin
from .model import Ekstre


def _maskeli_uyar_mi(maskeli: str, iban: str) -> bool:
    return len(maskeli) == len(iban) == 26 and all(m == "*" or m == g for m, g in zip(maskeli, iban))


def hesap_eslestir(hesaplar: Sequence[Mapping[str, object]], e: Ekstre) -> tuple[str, str, str] | None:
    """(hesap kodu, hesap adı, yol: iban · iban_maskeli · banka) ya da None. `hesaplar`: 102 yaprakları (kod, ad)."""
    adaylar = [(str(h["kod"]), str(h["ad"])) for h in hesaplar if str(h["kod"]).startswith("102")]
    if e.iban:
        for kod, ad in adaylar:
            for b in metinden_ibanlar(ad):
                if not b.maskeli and b.iban == e.iban:
                    return kod, ad, "iban"
        for kod, ad in adaylar:
            for b in metinden_ibanlar(ad):
                if b.maskeli and _maskeli_uyar_mi(b.iban, e.iban):
                    return kod, ad, "iban_maskeli"
    if e.hesap_no and "*" in e.hesap_no:  # ekstrenin IBAN'ı maskeli: plandaki açık IBAN'la deseni karşılaştır
        for kod, ad in adaylar:
            for b in metinden_ibanlar(ad):
                if not b.maskeli and _maskeli_uyar_mi(e.hesap_no, b.iban):
                    return kod, ad, "iban_maskeli"
    if e.banka:
        ayni_banka = [(kod, ad) for kod, ad in adaylar if (next((b.banka for b in metinden_ibanlar(ad) if b.banka), None) or bankayi_tahmin(ad)) == e.banka]
        if len(ayni_banka) == 1:
            return ayni_banka[0][0], ayni_banka[0][1], "banka"
    return None
