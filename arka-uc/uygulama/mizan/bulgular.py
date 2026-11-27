"""
Bulgular — mizanda görülen tutarsızlık ve dikkat noktaları; her biri kodlu, seviyeli, hesaba bağlı.

Seviye: hata (mizan tutmuyor) · uyari (kırık numaralandırma, ikili düzen, maskeli IBAN …) · bilgi (uyuyan hesap, POS bakiyesi …).
Ekran kodu sözlükten çevirir (TR/EN); `aciklama` sunucu tarafı Türkçe özet (günlük ve API tüketicileri için).
Bulgu sayıları kod bazında sayılır (kural 22): hangi tutarsızlığın kaç mükellefte çıktığı ölçülür.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field

from ..para import tutar_yaz
from .hesap_plani import HesapPlani

SEVIYE_SIRASI = {"hata": 0, "uyari": 1, "bilgi": 2}


@dataclass(frozen=True)
class Bulgu:
    kod: str
    seviye: str
    hesap: str | None
    aciklama: str
    ayrinti: dict[str, object] = field(default_factory=dict)

    def sozluk(self) -> dict[str, object]:
        return {"kod": self.kod, "seviye": self.seviye, "hesap": self.hesap, "aciklama": self.aciklama, "ayrinti": self.ayrinti}


def sirala(bulgular: list[Bulgu]) -> list[Bulgu]:
    return sorted(bulgular, key=lambda b: (SEVIYE_SIRASI.get(b.seviye, 9), b.hesap or ""))


def sayilar(bulgular: list[Bulgu]) -> dict[str, int]:
    return dict(sorted(Counter(b.kod for b in bulgular).items()))


def plan_bulgulari(plan: HesapPlani, toplamlar: dict[str, object], okuma_uyarilari: list[str]) -> list[Bulgu]:
    """Yapıdan gelen bulgular: toplam tutarlılığı, boş ara hesaplar, kısa adlar, okuyucunun uyarıları."""
    sonuc: list[Bulgu] = []
    if not toplamlar["tutuyor"]:
        sonuc.append(Bulgu("mizan_tutmuyor", "hata", None,
                           f"borç toplamı alacak toplamına eşit değil (fark {tutar_yaz(toplamlar['fark'])})",
                           {"fark": str(toplamlar["fark"])}))
    if toplamlar.get("yalniz_bakiyeli"):  # K-34: nedeni ve çaresi söylenir ("toplamlar tutarsız" yerine)
        sonuc.append(Bulgu("yalniz_bakiyeli_mizan", "uyari", None,
                           "mizanda yalnız bakiyesi olan hesaplar var (bakiyesi sıfırlanan hesaplar listede yok); mizanı açık mizan olarak "
                           "(bakiyesi sıfır olan hesaplar dahil) yeniden alın ya da geçmiş yevmiye defterini yükleyin",
                           {"eksik_ust": toplamlar["hareketi_tutmayan_ust"]}))
    elif toplamlar.get("hareketi_tutmayan_ust") or toplamlar.get("bakiyesi_tutmayan_ust"):  # T-24: eksik ya da fazla hesap sessiz geçmez
        sonuc.append(Bulgu("alt_hesaplar_tutmuyor", "uyari", None,
                           f"{max(toplamlar['hareketi_tutmayan_ust'], toplamlar['bakiyesi_tutmayan_ust'])} üst hesap alt hesaplarının toplamını "  # type: ignore[type-var]
                           "tutmuyor; mizanda eksik ya da fazla hesap olabilir",
                           {"hareket": toplamlar["hareketi_tutmayan_ust"], "bakiye": toplamlar["bakiyesi_tutmayan_ust"],
                            "ornekler": toplamlar["alt_tutmayan_ornek"]}))
    if not toplamlar.get("yalniz_bakiyeli") and not toplamlar["yollar_tutarli"]:
        sonuc.append(Bulgu("toplamlar_tutarsiz", "uyari", None,
                           "sınıf toplamları, 3 haneli hesap toplamları ve TOPLAM satırı birbirini tutmuyor",
                           {"sinif_borc": str(toplamlar["borc"]), "uc_haneli_borc": str(toplamlar["uc_haneli_borc"]),
                            "toplam_satiri_borc": str(toplamlar["toplam_satiri_borc"])}))
    for h in plan.hesaplar.values():
        if h.kademe in ("grup", "hesap") and h.yaprak and h.hareket == 0:
            sonuc.append(Bulgu("bos_hesap", "bilgi", h.kod, f"{h.kod} {h.ad}: altında hesap yok, hareketi yok"))
        elif h.yaprak and h.kademe == "alt" and len(h.ad.strip()) <= 2:
            sonuc.append(Bulgu("kisa_ad", "bilgi", h.kod, f"{h.kod}: hesap adı çok kısa ({h.ad!r})"))
    for uyari in okuma_uyarilari:
        sonuc.append(Bulgu("okuma_uyarisi", "uyari", None, uyari))
    return sonuc
