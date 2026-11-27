"""
Mükellefe mizan yükleme — POST /api/mukellefler/{id}/mizan (ham Excel baytı) ve GET …/duzen.

T-2'nin çözümlemesi çalışır, sonuç mükellef düzenine (jsonb) ve hesap planı tablosuna yazılır; son yükleme geçerlidir.
MIZAN_ICE_AKTARMA kapalıyken uç yok (404). Tutmayan mizan da kaydedilir ama gövde ve bulgu bunu açıkça söyler; sessiz
"yaklaşık" düzen yoktur. Yazma denetim kaydına gider.
T-24: yalnız bakiyesi olan hesapları taşıyan mizan gövdede `yalniz_bakiyeli` (bulgusu nedeni ve çaresiyle); plan değiştiği için onay
bekleyen öneriler yeniden üretilir (`yenilenen_oneri`). HESAP_PLANI_DEFTERDEN açıksa (ve geçmiş defter açıksa) plan geçmiş defterde
görülen hesaplarla tamamlanır (`defterden`: eklenen hesap sayısı).
T-33: yevmiye defteri mizan diye kaydedilmez — 400 mizan_yevmiye_defteri, hiçbir şey yazılmaz, ret sayılır (mizan/defter_reddi.py).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from .. import denetim
from ..dosya_adi import yuklenen_dosya_adi
from ..hatalar import UygulamaHatasi
from ..mizan.cozumle import cozumle, json_uyumlu
from ..mizan.defter_reddi import defterse_reddet
from ..mizan.excel_okuyucu import MizanOkumaHatasi, oku
from ..mizan.hesap_plani import kur
from ..oneri import yenile
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, plan_tamamlama
from .api import _mukellef

yonlendirici = APIRouter()


@yonlendirici.post("/api/mukellefler/{mukellef_id}/mizan")
async def mizan_yukle(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    ayar = istek.app.state.ayarlar
    if not ayar.mizan_ice_aktarma:
        raise UygulamaHatasi(404, "bulunamadi", "")
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    veri = await istek.body()
    if not veri:
        raise UygulamaHatasi(400, "dosya_bos", "Dosya gövdesi boş")
    if len(veri) > ayar.dosya_en_cok_mb * 1024 * 1024:
        raise UygulamaHatasi(413, "cok_buyuk", f"Dosya {ayar.dosya_en_cok_mb} MB'den büyük")
    try:
        belge = oku(veri)
    except MizanOkumaHatasi as hata:
        raise UygulamaHatasi(400, "mizan_okunamadi", str(hata)) from None
    defterse_reddet(istek, veri, str(mukellef_id))  # 🔴 T-33: mizan okuyucusu yevmiye defterini de kabul ediyor (defter_reddi.py)
    cozum = cozumle(belge)
    plan = kur(belge)
    hesaplar = [{"kod": h.kod, "ad": h.ad, "kademe": h.kademe, "derinlik": h.derinlik, "ust": h.ust, "yaprak": h.yaprak,
                 "para_birimi": h.para_birimi, "borc": h.borc, "alacak": h.alacak, "borc_bakiyesi": h.borc_bakiyesi,
                 "alacak_bakiyesi": h.alacak_bakiyesi} for h in plan.hesaplar.values()]
    dosya_adi = yuklenen_dosya_adi(istek)
    depo.duzen_kaydet(bag, istek.state.buro_id, mukellef_id, dosya_adi, cozum)
    hesap_sayisi = depo.hesaplari_kaydet(bag, istek.state.buro_id, mukellef_id, hesaplar)
    ek: dict[str, object] = {}
    if ayar.hesap_plani_defterden and ayar.defter_ice_aktarma:  # K-34 b; bayrak kapalıyken gövdede alan yok (kural 8)
        tamamlama = plan_tamamlama.tamamla(bag, istek.state.buro_id, mukellef_id)
        ek["defterden"] = tamamlama.eklenen if tamamlama is not None else 0
    yenilenen = yenile.bekleyenleri_yenile(bag, ayar, istek.state.buro_id, mukellef_id)  # T-24 (4): plan değişti, eski öneri eski kodu taşır
    yalniz_bakiyeli = bool(cozum["toplamlar"]["yalniz_bakiyeli"])  # type: ignore[index]
    denetim.yaz(bag, "mizan_yukle", str(mukellef_id),
                {"dosya": dosya_adi, "kayit_sayisi": cozum["kayit_sayisi"], "tutuyor": cozum["toplamlar"]["tutuyor"],  # type: ignore[index]
                 "bulgu_sayilari": cozum["bulgu_sayilari"], "yalniz_bakiyeli": yalniz_bakiyeli, "yenilenen_oneri": yenilenen, **ek},
                kim=istek.state.kullanici.kullanici_adi, buro_id=istek.state.buro_id)
    return {"mukellef_id": str(mukellef_id), "kayit_sayisi": cozum["kayit_sayisi"], "hesap_sayisi": hesap_sayisi,
            "tutuyor": cozum["toplamlar"]["tutuyor"], "maliyet_secenegi": cozum["maliyet_secenegi"],  # type: ignore[index]
            "bulgu_sayilari": cozum["bulgu_sayilari"], "banka_sayisi": len(cozum["bankalar"]),  # type: ignore[arg-type]
            "yalniz_bakiyeli": yalniz_bakiyeli, "yenilenen_oneri": yenilenen, **ek}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/duzen")
def duzen_getir(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    satir = depo.duzen(bag, istek.state.buro_id, mukellef_id)
    if satir is None:
        raise UygulamaHatasi(404, "duzen_yok", "Bu mükellef için henüz mizan yüklenmedi")
    return json_uyumlu(dict(satir))  # type: ignore[return-value]
