"""
Ölçüm hesapları (T-11, K-8) — saf: depodan gelen sayılardan oranlar, kalibrasyon hatası, hedefler. Veritabanına dokunmaz.

K-8 pilot hedefi: belgelerin %70'i insan dokunmadan geçsin — Constat'ta her kaydı müşavir onaylar; "dokunmadan" = öneri olduğu gibi
onaylandı (düzeltilmedi). Otomatik kayıtların %5'inden azı düzeltilsin — "otomatik" = yüksek güvenli öneri; düzeltilme oranı < %5.
Kalibrasyon hatası: seviye başına |ortalama güven − değişmeden onay oranı|, karar sayısıyla ağırlıklı ortalama (beklenen kalibrasyon
hatası); güven doğru söylüyorsa sıfıra yakın. Karar yoksa oran ve hata None ("henüz yok"; sıfır gibi gösterilmez).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from decimal import ROUND_HALF_UP, Decimal

HEDEF_OTOMATIK = Decimal("0.70")
HEDEF_YUKSEK_DUZELTME = Decimal("0.05")
HANE = Decimal("0.001")
SEVIYELER = ("yuksek", "orta", "dusuk")


def oran(pay: int, payda: int) -> Decimal | None:
    return (Decimal(pay) / Decimal(payda)).quantize(HANE, rounding=ROUND_HALF_UP) if payda else None


def kalibrasyon_hatasi(satirlar: Iterable[Mapping[str, object]]) -> Decimal | None:
    """satirlar: seviye başına {karar, onay, ort_guven}; karar sayısıyla ağırlıklı |ortalama güven − değişmeden onay oranı|."""
    toplam, hata = 0, Decimal("0")
    for s in satirlar:
        karar = int(str(s["karar"]))
        if not karar:
            continue
        toplam += karar
        hata += Decimal(karar) * abs(Decimal(str(s["ort_guven"])) - Decimal(int(str(s["onay"]))) / Decimal(karar))
    return (hata / Decimal(toplam)).quantize(HANE, rounding=ROUND_HALF_UP) if toplam else None


def seviye_satirlari(satirlar: Iterable[Mapping[str, object]], anahtar: str = "seviye") -> list[dict[str, object]]:
    """Her seviye bir kez, sabit sırayla (gelmeyen seviye sıfır); oran ve ortalama güven metin değil Decimal."""
    gelen = {str(s[anahtar]): s for s in satirlar}
    sonuc = []
    for sv in SEVIYELER:
        s = gelen.get(sv, {})
        karar, onay = int(str(s.get("karar", 0))), int(str(s.get("onay", 0)))
        ort = s.get("ort_guven")
        sonuc.append({"seviye": sv, "karar": karar, "onay": onay, "oran": oran(onay, karar),
                      "ort_guven": Decimal(str(ort)).quantize(HANE, rounding=ROUND_HALF_UP) if ort is not None else None})
    return sonuc


def oneri_ozeti(seviyeler: list[dict[str, object]], kaynaklar: Iterable[Mapping[str, object]], durum: Mapping[str, object],
                sure_saniye: object) -> dict[str, object]:
    """Kayıt önerilerinin ölçümü: değişmeden onay (otomatik) oranı, düzeltme oranı, yüksek güvende düzeltme, kalibrasyon hatası, kaynaklar."""
    karar = sum(int(str(s["karar"])) for s in seviyeler)
    onay = sum(int(str(s["onay"])) for s in seviyeler)
    yuksek = next(s for s in seviyeler if s["seviye"] == "yuksek")
    yk, yo = int(str(yuksek["karar"])), int(str(yuksek["onay"]))
    return {
        "karar": karar, "onaylanan": onay, "duzeltilen": karar - onay, "otomatik_oran": oran(onay, karar), "duzeltme_oran": oran(karar - onay, karar),
        "yuksek_karar": yk, "yuksek_duzeltilen": yk - yo, "yuksek_duzeltme_oran": oran(yk - yo, yk),
        "kalibrasyon_hatasi": kalibrasyon_hatasi(seviyeler), "seviyeler": seviyeler,
        "kaynaklar": [{"kaynak": str(k["kaynak"]), "karar": int(str(k["karar"])), "onay": int(str(k["onay"])),
                       "oran": oran(int(str(k["onay"])), int(str(k["karar"])))} for k in kaynaklar],
        "bekleyen": int(str(durum.get("bekleyen") or 0)), "uygulanamaz": int(str(durum.get("uygulanamaz") or 0)),
        "sure_medyan_saniye": int(Decimal(str(sure_saniye))) if sure_saniye is not None else None,
    }
