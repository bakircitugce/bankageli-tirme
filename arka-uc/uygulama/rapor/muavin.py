"""
Muavin görünümü (T-19, K-23) — bir hesabın (ve alt hesaplarının) dönemdeki hareketleri tarih sırasıyla, yürüyen bakiyeyle. Devir: dönem
başından önce Constat'ta bu hesaba yazılanların bakiyesi (borç − alacak). Her satırın yevmiye madde numarası aynı dönemin yevmiyesiyle
aynıdır (madde_numaralari). Saf: kaynak.py getirir; çağıran dönem toplamını mizanın aynı hesap satırıyla ve veritabanıyla karşılaştırır.
"""

from __future__ import annotations

from decimal import Decimal

from .kaynak import SIFIR, Fis


def _m(d: Decimal) -> str:
    return format(d, "f")


def hesaba_ait(kod: str, hesap: str) -> bool:
    return kod == hesap or kod.startswith(hesap + ".")


def muavin(fisler: list[Fis], hesap: str, devir_borc: Decimal, devir_alacak: Decimal, maddeler: dict[str, int]) -> dict[str, object]:
    bakiye = devir_borc - devir_alacak
    toplam_borc = toplam_alacak = SIFIR
    satirlar = []
    for f in fisler:
        for s in f.satirlar:
            if not hesaba_ait(s.hesap_kodu, hesap):
                continue
            bakiye += s.borc - s.alacak
            toplam_borc += s.borc
            toplam_alacak += s.alacak
            satirlar.append({
                "madde": maddeler.get(f.kayit_id), "kayit_id": f.kayit_id, "fis_tarihi": f.fis_tarihi.isoformat(), "tur": f.tur,
                "belge_turu": f.belge_turu, "yon": f.yon, "numara": f.numara, "karsi_taraf": f.karsi_taraf, "hesap_kodu": s.hesap_kodu,
                "aciklama": s.aciklama, "borc": _m(s.borc), "alacak": _m(s.alacak), "bakiye": _m(bakiye),
            })
    return {"hesap": hesap, "devir_borc": _m(devir_borc), "devir_alacak": _m(devir_alacak), "devir_bakiye": _m(devir_borc - devir_alacak),
            "satirlar": satirlar, "toplam_borc": _m(toplam_borc), "toplam_alacak": _m(toplam_alacak), "kapanis_bakiye": _m(bakiye)}
