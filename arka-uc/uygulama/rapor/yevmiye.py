"""
Yevmiye defteri görünümü (T-19, K-23; Tuğçe'nin "Onaylı Yevmiye Fişleri" fikri) — dönemin fişleri madde numarasıyla (fiş tarihi, sonra
oluşturma sırası; numara dönemin içinde 1'den), satırları ve madde toplamlarıyla; genel borç ve alacak toplamı. Saf: veritabanına
dokunmaz (kaynak.py getirir). Açıklama ekranda sözlükten kurulur (belge türü, yön, numara, karşı taraf, ters kayıt): sunucu Türkçe cümle
göndermez (kural 16).
"""

from __future__ import annotations

from decimal import Decimal

from .kaynak import SIFIR, Fis


def _m(d: Decimal) -> str:
    return format(d, "f")


def madde_numaralari(fisler: list[Fis]) -> dict[str, int]:
    """kayıt id → madde no (fişler zaten fiş tarihi ve oluşturma sırasıyla gelir)."""
    return {f.kayit_id: no for no, f in enumerate(fisler, start=1)}


def yevmiye(fisler: list[Fis]) -> dict[str, object]:
    maddeler = []
    toplam_borc = toplam_alacak = SIFIR
    for no, f in enumerate(fisler, start=1):
        maddeler.append({
            "madde": no, "kayit_id": f.kayit_id, "fis_tarihi": f.fis_tarihi.isoformat(), "tur": f.tur, "durum": f.durum, "belge_turu": f.belge_turu,
            "yon": f.yon, "numara": f.numara, "karsi_taraf": f.karsi_taraf, "borc": _m(f.borc), "alacak": _m(f.alacak),
            "satirlar": [{"hesap_kodu": s.hesap_kodu, "hesap_adi": s.hesap_adi, "aciklama": s.aciklama, "borc": _m(s.borc), "alacak": _m(s.alacak)}
                         for s in f.satirlar],
        })
        toplam_borc += f.borc
        toplam_alacak += f.alacak
    return {"maddeler": maddeler, "toplam_borc": _m(toplam_borc), "toplam_alacak": _m(toplam_alacak),
            "dengeli": toplam_borc == toplam_alacak and all(f.borc == f.alacak for f in fisler)}
