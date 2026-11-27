"""
Ters kayıt (T-17, K-20) — onaylanan kayıt silinmez ve yerinde değiştirilmez; düzeltme borç / alacağı ters çevrilmiş YENİ bir
kayıttır: aynı belgeye ve aslına bağlı (asil_kayit_id), kim / ne zaman / gerekçe saklı; asıl "ters_cevrildi" olur, satırları
değişmez. Ters kaydın fiş tarihi (varsayılan bugün; asıl ileri tarihliyse asılla aynı gün) aslından önce olamaz ve kapanmış
aya düşemez. KDV: aslın KDV dönemi açıksa ters kayıt aynı dönemi düzeltir; kapanmışsa (ya da T-17 öncesi kayıt, dönemi
bilinmiyorsa) ters kayıt yeni vergi olayı sayılmaz — dönemi boş, "KDV düzeltmesi" işaretli, insana düşer (düzeltme
beyannamesi müşavirin kararı). Ters satırlar kayıt doğrulamasından yeniden geçer (dengesiz kayıt yazılmaz, fail-closed).
Aktarım: ters kayıt da "bekliyor" başlar; aktarılmış kaydın tersi de aktarılır (T-8). İsteğe bağlı "yeniden onaya" uçta.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from uuid import UUID

import psycopg

from ..donem import depo as donem_depo
from ..donem import kurallar, servis
from ..hatalar import UygulamaHatasi
from . import depo
from .karar import satirlari_dogrula


def ters_satirlar(satirlar: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    """Borç ↔ alacak; tutarlar metin olduğu gibi taşınır (kuruş kaybı yok)."""
    return [{**s, "borc": s.get("alacak") or "0.00", "alacak": s.get("borc") or "0.00",
             "aciklama": f"Ters kayıt: {s.get('aciklama') or ''}".strip()} for s in satirlar]


def ters_cevir(bag: psycopg.Connection, buro_id: UUID, kayit_id: UUID, kim: str, fis_metni: str | None, gerekce: str) -> dict[str, object]:
    """Ters kaydı yazar, aslı işaretler; özet döner. Kayıt yoksa 404, geçerli olağan kayıt değilse 409 ters_cevrilemez."""
    asil = depo.kayit(bag, buro_id, kayit_id, kilitle=True)
    if asil is None:
        raise UygulamaHatasi(404, "bulunamadi", "Kayıt bulunamadı")
    if asil["tur"] != "olagan" or asil["durum"] != "gecerli":
        raise UygulamaHatasi(409, "ters_cevrilemez", "Kayıt zaten ters çevrilmiş ya da kendisi bir ters kayıt", tur=str(asil["tur"]), kayit_durumu=str(asil["durum"]))
    mukellef_id = asil["mukellef_id"]
    assert isinstance(mukellef_id, UUID)
    kapanmis = donem_depo.kapanmis_ay(bag, buro_id, mukellef_id, kilitle=True)
    asil_fis = asil["fis_tarihi"] or asil["belge_tarihi"]  # T-17 öncesi kayıtta fiş tarihi yok: belge tarihi sayılır
    fis = kurallar.gun_coz(fis_metni, "fis_tarihi") if fis_metni else max(servis.bugun(), asil_fis)  # type: ignore[type-var]
    kurallar.ters_tarihi_dogrula(asil_fis, fis, kapanmis)  # type: ignore[arg-type]
    kdv, duzeltme = kurallar.ters_kdv(asil["kdv_donemi"], kapanmis)  # type: ignore[arg-type]
    satirlar = [s.sozluk() for s in satirlari_dogrula(ters_satirlar(asil["satirlar"]))]  # type: ignore[arg-type]
    ters_id = depo.ters_kayit_yaz(bag, buro_id, asil, satirlar, fis, kdv, duzeltme, kim, gerekce)
    if not depo.ters_cevrildi(bag, buro_id, kayit_id, kim):
        raise UygulamaHatasi(409, "ters_cevrilemez", "Kayıt bu arada ters çevrildi")
    return {"ters_kayit_id": str(ters_id), "asil_kayit_id": str(kayit_id), "belge_id": str(asil["belge_id"]), "mukellef_id": str(mukellef_id),
            "fis_tarihi": fis.isoformat(), "kdv_donemi": kurallar.ay_metni(kdv), "kdv_duzeltmesi": duzeltme}
