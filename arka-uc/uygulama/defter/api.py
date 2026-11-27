"""
Geçmiş defter uçları (T-20; bayrak DEFTER_ICE_AKTARMA, kapalıyken 404):
  POST /api/mukellefler/{id}/defter        ham bayt (yevmiye defteri .xlsx), ad X-Dosya-Adi → okunan fiş, tutmayan fiş (ilk 20'si
       satırıyla), dönem, bu defterden öğrenilen cari hesabı ve metin, yeni metin, mükerrer (aynı defter ikinci kez: hiçbir şey değişmez)
       ve güncel özet
  GET  /api/mukellefler/{id}/defter/ozet   → yükleme sayısı, son yükleme, öğrenilen cari hesabı ve metin sayısı, kapsanan dönem
Okunamayan dosya 400 defter_okunamadi (neden kodu ve satır gövdede); Excel olmayan 400 bicim_desteklenmiyor. Tutmayan fiş reddedilmez,
öğrenmeye alınmaz ve sayılır. Her yazma denetim kaydına. Öğrenilenleri öneri motoru okur (oneri/servis.py, aynı bayrakla).
T-22: alış fişlerinden satıcı başına alış hesabı da öğrenilir (alis_ogrenme.py); gövdede ve özette "alis" (fiş, satıcı, hesabı belli
satıcı) yalnız bayrak ALIS_HESAP_GECMISI açıkken.
T-24: defterde görülen bütün hesaplar yazılır (hesaplar.py; her yüklemede, mükerrerde de); HESAP_PLANI_DEFTERDEN açıksa mükellefin
planı bunlarla tamamlanır ve gövdede "plan" {mizan_var, defterden, kokler}. Öğrenilen bir şey değiştiyse (yeni açıklama, yeni alış izi,
plan) onay bekleyen öneriler yeniden üretilir: `yenilenen_oneri` (kural 22: sayılır, denetime yazılır).
T-9 c (3) (K-43 b): banka fişlerinin izleri yazılır (banka_ogrenme.py; her yüklemede, mükerrerde de, bayraktan bağımsız); gövdede
"banka_izi" {iz, yeni} yalnız bayrak BANKA_KARSI_HESAP açıkken.
T-26 b (K-36 a): tevkifatlı fişlerin izleri yazılır (tevkifat_ogrenme.py; her yüklemede, mükerrerde de, bayraktan bağımsız); gövdede
"tevkifat_izi" {fis, iz, yeni} ve yeni izle onay bekleyen önerilerin yenilenmesi yalnız TEVKIFAT_TABLOSU + TEVKIFAT_OGRENME açıkken.
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from fastapi import APIRouter, Request

from .. import denetim
from ..dosya_adi import yuklenen_dosya_adi
from ..ekstre.model import OkumaHatasi
from ..hatalar import UygulamaHatasi
from ..mukellef import plan_tamamlama
from ..mukellef.api import _mukellef, json_uyumlu
from ..oneri import yenile
from ..oneri.hesap_gecmisi import HesapGecmisi
from ..yalitim import YALITIMLI_BAGLANTI
from . import alis_ogrenme, banka_ogrenme, depo, hesaplar, ogrenme, okuyucu, tevkifat_ogrenme

yonlendirici = APIRouter()
_MB = 1024 * 1024
_TUTMAYAN_EN_COK = 20


def _ozet(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, alis: bool) -> dict[str, object]:
    ozet = depo.ozet(bag, buro_id, mukellef_id)
    govde = json_uyumlu(ozet)
    if isinstance(ozet["son_yukleme"], dict):
        govde["son_yukleme"] = json_uyumlu(ozet["son_yukleme"])
    if alis:  # T-22; bayrak kapalıyken gövdede alan yok (kural 8)
        gecmis = depo.alis_gecmisi(bag, buro_id, mukellef_id)
        govde["alis"] = {"fis": sum(int(str(s["fis"])) for s in gecmis), "satici": len({s["cari_kodu"] for s in gecmis}),
                         "hesabi_belli": HesapGecmisi(gecmis).baskin_sayisi()}
    return govde


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.defter_ice_aktarma:
        raise UygulamaHatasi(404, "bulunamadi", "")


@yonlendirici.post("/api/mukellefler/{mukellef_id}/defter")
async def defter_yukle(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    ayar = istek.app.state.ayarlar
    icerik = await istek.body()
    if not icerik:
        raise UygulamaHatasi(400, "dosya_bos", "Dosya gövdesi boş")
    if len(icerik) > ayar.dosya_en_cok_mb * _MB:
        raise UygulamaHatasi(413, "cok_buyuk", f"Dosya {ayar.dosya_en_cok_mb} MB'den büyük")
    dosya_adi = yuklenen_dosya_adi(istek)
    try:
        defter = okuyucu.oku(icerik)
    except OkumaHatasi as hata:
        kod = "bicim_desteklenmiyor" if hata.kod == "bicim" else "defter_okunamadi"
        raise UygulamaHatasi(400, kod, hata.mesaj, neden=hata.kod, satir=hata.satir, dosya=dosya_adi) from None
    izler = ogrenme.ogren(defter)
    alislar = alis_ogrenme.ogren(defter)  # T-22: bayraktan bağımsız yazılır (bayrak sonra açılınca defteri yeniden yüklemek gerekmesin)
    yukleme_id = depo.yukleme_ekle(bag, buro_id, mukellef_id, defter, izler, dosya_adi, depo.icerik_parmak_izi(defter))
    yeni_metin = depo.izleri_yaz(bag, buro_id, mukellef_id, izler) if yukleme_id is not None else 0
    # 🔴 Alış izleri mükerrer yüklemede de yazılır (tekrarlanabilir): T-22'den önce yüklenmiş defterin izleri ancak böyle tamamlanır —
    # yükleme parmak izi aynı olduğundan başka hiçbir şey yazılmaz.
    yeni_alis = depo.alis_izlerini_yaz(bag, buro_id, mukellef_id, alislar)
    yeni_hesap = depo.hesaplari_yaz(bag, buro_id, mukellef_id, hesaplar.hesap_listesi(defter))  # T-24: bayraktan bağımsız, tekrarlanabilir
    banka_izleri = banka_ogrenme.banka_izleri(defter)  # T-9 c (3): bayraktan bağımsız, tekrarlanabilir (mükerrerde eksikler tamamlanır)
    yeni_banka_izi = depo.banka_izlerini_yaz(bag, buro_id, mukellef_id, banka_izleri)
    tevkifat_izleri = tevkifat_ogrenme.izler(defter)  # T-26 b: bayraktan bağımsız, tekrarlanabilir (mükerrerde eksikler tamamlanır)
    yeni_tevkifat_izi = depo.tevkifat_izlerini_yaz(bag, buro_id, mukellef_id, tevkifat_izleri)
    tevkifat_acik = ayar.tevkifat_tablosu and ayar.tevkifat_ogrenme
    plan: dict[str, object] | None = None
    plan_degisti = False
    if ayar.hesap_plani_defterden:  # K-34 b; kapalıyken plan yalnız mizandır, gövdede "plan" yok (kural 8)
        tamamlama = plan_tamamlama.tamamla(bag, buro_id, mukellef_id)
        plan_degisti = tamamlama is not None and tamamlama.degisti
        plan = {"mizan_var": tamamlama is not None, "defterden": tamamlama.eklenen if tamamlama else 0, "kokler": tamamlama.kokler if tamamlama else {}}
    yenilenen = (yenile.bekleyenleri_yenile(bag, ayar, buro_id, mukellef_id)
                 if (yeni_metin or yeni_alis or plan_degisti or (yeni_tevkifat_izi and tevkifat_acik)) else 0)
    tutmayanlar = [f for f in defter.fisler if not f.tutarli]
    alis = {"fis": len(alislar), "satici": len({iz.cari_kodu for iz in alislar}), "yeni_fis": yeni_alis}
    kim = istek.state.kullanici.kullanici_adi
    ek = {"yeni_hesap": yeni_hesap, "yeni_banka_izi": yeni_banka_izi, "yeni_tevkifat_izi": yeni_tevkifat_izi, "yenilenen_oneri": yenilenen,
          **({"plan": plan} if plan is not None else {})}
    if yukleme_id is not None:
        denetim.yaz(bag, "defter_yukle", str(yukleme_id), {"dosya": dosya_adi, "fis": len(defter.fisler), "tutmayan_fis": len(tutmayanlar),
                                                           "cari_hesap": len({iz.hesap_kodu for iz in izler}), "metin": len(izler), "yeni_metin": yeni_metin,
                                                           "alis": alis, **ek}, kim=kim, buro_id=buro_id)
    elif yeni_alis or yeni_hesap or yeni_banka_izi or yeni_tevkifat_izi or plan_degisti:
        denetim.yaz(bag, "defter_alis_izleri", str(mukellef_id), {"dosya": dosya_adi, "alis": alis, **ek}, kim=kim, buro_id=buro_id)
    acik = ayar.alis_hesap_gecmisi
    return {"mukerrer": yukleme_id is None, "fis": len(defter.fisler), "tutmayan_fis": len(tutmayanlar),
            "tutmayanlar": [{"madde": f.madde, "fis_no": f.fis_no, "tarih": f.tarih.isoformat(), "satir": f.satir, "sorunlar": f.sorunlar}
                            for f in tutmayanlar[:_TUTMAYAN_EN_COK]],
            "donem_basi": defter.donem_basi.isoformat(), "donem_sonu": defter.donem_sonu.isoformat(),
            "cari_hesap": len({iz.hesap_kodu for iz in izler}), "metin": len(izler), "yeni_metin": yeni_metin,
            **({"alis": alis} if acik else {}), "yenilenen_oneri": yenilenen, **({"plan": plan} if plan is not None else {}),
            **({"banka_izi": {"iz": len(banka_izleri), "yeni": yeni_banka_izi}} if ayar.banka_karsi_hesap else {}),
            **({"tevkifat_izi": {"fis": sum(1 for i in tevkifat_izleri if i.rol in ("kesinti", "izleme_alacak")), "iz": len(tevkifat_izleri),
                                 "yeni": yeni_tevkifat_izi}} if tevkifat_acik else {}),
            "ozet": _ozet(bag, buro_id, mukellef_id, acik)}


@yonlendirici.get("/api/mukellefler/{mukellef_id}/defter/ozet")
def defter_ozeti(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return _ozet(bag, istek.state.buro_id, mukellef_id, istek.app.state.ayarlar.alis_hesap_gecmisi)
