"""
Bildirim zili ucu (T-55; K-86; bayrak PANO — kapalıyken 404):
  GET /api/bildirimler → {"bildirimler": [{tur, …}]} — yalnız şu an geçerli durumlar, sıra sabit:
    onay_bekleyen {sayi} (ONAY_KUYRUGU; onay ekranının "bekleyen"iyle aynı tanım, ertelenen dahil),
    mizan_eski {sayi} · mizan_yok {sayi} (MIZAN_ICE_AKTARMA; Bugün'ün yapılacaklarıyla aynı eşik: bugun/yapilacaklar.mizan_durumu),
    lisans_bitiyor {kalan_gun} (lisans zorunluyken ve bitiş uyarısı eşiğindeyken — K-54; kabuktaki uyarıyla aynı kaynak),
    yedek {uyarilar} (YEDEKLER; yalnız yöneticiye — Yedekler sayfasıyla aynı uyarı kodları: yedek/api.durum_govdesi).
Bildirim saklanmaz, "okundu" yok: durum düzelince kendiliğinden düşer (sayı ya da uyarı kalmaz). Sayısı sıfır olan yazılmaz. Özelliği
kapalı türün sorgusu çalışmaz (kural 8). Yalnız okur; yalıtımlı bağlantı + her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from ..bugun.yapilacaklar import mizan_durumu
from ..donem.servis import bugun
from ..hatalar import UygulamaHatasi
from ..lisans import kapi as lisans_kapisi
from ..mukellef import depo as mukellef_depo
from ..onay import depo as onay_depo
from ..yalitim import YALITIMLI_BAGLANTI
from ..yedek.api import durum_govdesi

yonlendirici = APIRouter()


@yonlendirici.get("/api/bildirimler")
def bildirimler(istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not ayar.pano:
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    liste: list[dict[str, object]] = []
    if ayar.onay_kuyrugu:
        bekleyen = int(onay_depo.sayilar(bag, buro_id)["bekleyen"])  # type: ignore[call-overload]
        if bekleyen:
            liste.append({"tur": "onay_bekleyen", "sayi": bekleyen})
    if ayar.mizan_ice_aktarma:
        gun = bugun()
        durumlar = [mizan_durumu(m["duzen_yuklendi"], gun) for m in mukellef_depo.mukellefler(bag, buro_id)]  # type: ignore[arg-type]
        liste += [{"tur": f"mizan_{d}", "sayi": durumlar.count(d)} for d in ("eski", "yok") if durumlar.count(d)]
    lisans = lisans_kapisi.ozet(istek)
    if lisans and lisans["gecerli"] and lisans["uyari"]:
        liste.append({"tur": "lisans_bitiyor", "kalan_gun": lisans["kalan_gun"]})
    if ayar.yedekler and istek.state.kullanici.rol == "yonetici":
        uyarilar = durum_govdesi(bag, datetime.now(timezone.utc))["uyarilar"]
        if uyarilar:
            liste.append({"tur": "yedek", "uyarilar": uyarilar})
    return {"bildirimler": liste}
