"""
Pano ucu (T-54; K-86; bayrak PANO — kapalıyken 404):
  GET /api/pano?gun=7|30|90 → gun, bas, bit (Türkiye günü), simdi (sunucu saati: ekran "2 dk önce"yi buna göre yazar, tarayıcının
  saati yanlışsa da tutar), kartlar {islenen_fatura {sayi, onceki, degisim}, onaylanan_fis {…}, onay_bekleyen, kontrol_gerekli},
  sonraki (onay kuyruğunun ilk öğesi ya da null), son_islemler (son_islemler.py).
Kartlar ve sıradaki belge kendi özelliği açıkken: işlenen fatura EFATURA_OKUMA, ötekiler ONAY_KUYRUGU; kapalının alanı gövdede yok
(kural 8). "Kontrol gerekli" = onay bekleyenlerin orta ve düşük güvenlisi (K-81; onay ekranının kartıyla aynı tanım). Değişim yalnız
akış sayılarında (K-86 d). Sıradaki belge onaylanmaz, onay ekranında açılır: onaydan önce fiş tarihi, KDV dönemi ve kontroller orada,
belge yanında (K-86 f). Yalnız okur; yalıtımlı bağlantı + her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..donem.servis import bugun
from ..hatalar import UygulamaHatasi
from ..mukellef.api import json_uyumlu
from ..onay import depo as onay_depo
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, hesap, son_islemler

yonlendirici = APIRouter()


@yonlendirici.get("/api/pano")
def pano(istek: Request, gun: int = hesap.VARSAYILAN_GUN, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not ayar.pano:
        raise UygulamaHatasi(404, "bulunamadi", "")
    if gun not in hesap.GUNLER:
        raise UygulamaHatasi(400, "gecersiz_istek", "Dönem 7, 30 ya da 90 gün olmalı", alan="gun")
    buro_id: UUID = istek.state.buro_id
    donem = hesap.donem(gun, bugun())
    adlar = tuple(ad for ad, ac in (("islenen_fatura", ayar.efatura_okuma), ("onaylanan_fis", ayar.onay_kuyrugu)) if ac)
    kartlar: dict[str, object] = {ad: hesap.akis(*s) for ad, s in depo.akis_sayilari(bag, buro_id, donem, adlar).items()}
    govde: dict[str, object] = {"gun": gun, "bas": donem.bas.isoformat(), "bit": donem.bit.isoformat(),
                                "simdi": datetime.now(timezone.utc).isoformat(), "kartlar": kartlar}
    if ayar.onay_kuyrugu:
        sayilar = onay_depo.sayilar(bag, buro_id)
        kartlar["onay_bekleyen"] = int(sayilar["bekleyen"])  # type: ignore[call-overload]
        kartlar["kontrol_gerekli"] = int(sayilar["bekleyen_orta"]) + int(sayilar["bekleyen_dusuk"])  # type: ignore[call-overload]
        ilk = depo.sonraki(bag, buro_id)
        govde["sonraki"] = json_uyumlu(ilk) if ilk else None
    govde["son_islemler"] = son_islemler.liste(bag, buro_id, son_islemler.Acik(
        kayit=ayar.onay_kuyrugu, fatura=ayar.efatura_okuma, ekstre=ayar.ekstre_okuma, z_raporu=ayar.z_raporu_okuma,
        banka_fisi=ayar.banka_fisi, aktarim=ayar.luca_aktarim, mizan=ayar.mizan_ice_aktarma, defter=ayar.defter_ice_aktarma))
    return govde
