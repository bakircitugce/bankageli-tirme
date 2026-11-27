"""
Z raporu uçları (iş listesi 6) — bayrak Z_RAPORU_OKUMA kapalıyken yok (404).

POST /api/mukellefler/{id}/zraporlari — ham bayt (JPEG, PNG ya da PDF; ad X-Dosya-Adi): görüntüden okunur, kontroller çalışır, görüntüsüyle
  saklanır. Tutarlıysa belge olur ve (KAYIT_ONERISI açıksa) kayıt önerisi onay kuyruğuna düşer. Okunamayan alan boş kalır; motor yoksa ya
  da çalışmazsa görüntü yine saklanır, alanları müşavir doldurur (okuma.hata). Görüntü olmayan dosya 400.
  🔴 PDF'in HER sayfası ayrı Z raporudur (T-21 c, K-40; sayfalar.py): her sayfa ayrı okunur, ayrı doğrulanır, kendi görüntüsüyle ayrı satır
  olur. Gövde ilk eklenen sayfanın ayrıntısıdır; dosya birden çok sayfaysa ayrıca `sayfalar`: [{sayfa, sonuc: eklendi | mukerrer, id,
  durum}]. Daha önce yüklenmiş sayfa atlanır ("mukerrer"); eklenecek sayfa kalmadıysa 409 z_mukerrer.
GET …/zraporlari · GET …/zraporlari/{id} · GET …/zraporlari/{id}/gorsel (fotoğraf; içerik türüyle).
POST …/zraporlari/{id}/duzelt {alanlar} — kontroller yeniden; tutarlıysa belge / öneri güncellenir, tutarsızlaşırsa bekleyen öneri
  kuyruktan çekilir. 🔴 Onaylanmış kaydı olan Z raporu yerinde düzeltilmez (K-20): 409 kayit_var — önce ters kayıt.
POST …/zraporlari/{id}/sil — yalnız belge olmamış Z raporu (yanlış fotoğraf); belgesi olan 409 z_belgede.
Her yazma denetim kaydına. Görüntüden okuma saniyeler sürer: iş parçacığında koşar, sunucunun öteki isteklerini bekletmez.
"""

from __future__ import annotations

import logging
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request, Response
from starlette.concurrency import run_in_threadpool

from .. import denetim
from ..donem.servis import bugun
from ..dosya_adi import yuklenen_dosya_adi
from ..goruntu.motor import GoruntuHatasi
from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef, json_uyumlu
from ..oneri import servis as oneri_servisi
from ..yalitim import YALITIMLI_BAGLANTI
from . import depo, dogrulama, sayfalar
from .model import ZAlanHatasi, ZRaporu

gunluk = logging.getLogger("constat.zraporu")
yonlendirici = APIRouter()
_MB = 1024 * 1024
_YOL = "/api/mukellefler/{mukellef_id}/zraporlari"


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.z_raporu_okuma:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _z_sirasi(s: sayfalar.Sayfa) -> tuple[int, int, int]:
    """Sayfaların yerleştirilme sırası: Z no'su okunanlar küçükten büyüğe (kümülatif zincir ters taranmış PDF'te de denetlenir; aynı Z
    iki sayfadaysa önce gelen sayfa belge olur), okunamayanlar sonda; eşitlikte sayfa sırası."""
    return (0, int(s.rapor.z_no), s.no) if s.rapor.z_no.isdigit() else (1, 0, s.no)


def _yerlestir(bag: psycopg.Connection, istek: Request, mukellef_id: UUID, z_id: UUID, rapor: ZRaporu, belge_id: UUID | None,
               dosya_adi: str, nace_kodu: str | None, mukellef_vkn: str, okuma: object = None) -> tuple[str, list[dict[str, object]], UUID | None]:
    """Kontroller → durum; tutarlıysa belge (+ öneri), değilse bekleyen öneri çekilir. Satırı günceller."""
    buro_id: UUID = istek.state.buro_id
    kontroller = dogrulama.kontroller(rapor, mukellef_vkn, depo.onceki(bag, buro_id, mukellef_id, rapor, z_id), bugun())
    if isinstance(okuma, dict) and okuma.get("birden_cok_rapor"):  # T-21 c (3): uyarı; durumu değiştirmez (hata değil)
        kontroller.append({"kod": "tek_rapor", "sonuc": "uyari", "ayrinti": {}})
    durum = dogrulama.durum(rapor, kontroller)
    if durum == "tutarli":
        yeni = depo.belge_yaz(bag, buro_id, mukellef_id, rapor, z_id, belge_id, dosya_adi)
        if yeni is None:  # aynı cihazın aynı Z no'su başka yüklemede zaten belge
            kontroller.append({"kod": "mukerrer_z", "sonuc": "hata", "ayrinti": {"z_no": rapor.z_no, "cihaz_no": rapor.cihaz_no}})
            durum = "tutmuyor"
        else:
            belge_id = yeni
            if istek.app.state.ayarlar.kayit_onerisi:
                oneri_servisi.belge_icin_oneri(bag, buro_id, mukellef_id, {"id": belge_id, "tur": "z_raporu", "icerik": rapor.sozluk()}, nace_kodu)
    if durum != "tutarli" and belge_id is not None:
        depo.oneri_sil(bag, buro_id, belge_id)
    depo.guncelle(bag, buro_id, z_id, durum, rapor.sozluk(), kontroller, belge_id)
    return durum, kontroller, belge_id


def _ayrinti(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, z_id: UUID) -> dict[str, object]:
    satir = depo.getir(bag, buro_id, mukellef_id, z_id)
    if satir is None:
        raise UygulamaHatasi(404, "bulunamadi", "Z raporu bulunamadı")
    return json_uyumlu(satir)


@yonlendirici.post(_YOL)
async def z_yukle(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    ayar, buro_id = istek.app.state.ayarlar, istek.state.buro_id
    kart = _mukellef(bag, buro_id, mukellef_id)
    veri = await istek.body()
    if not veri:
        raise UygulamaHatasi(400, "dosya_bos", "Dosya gövdesi boş")
    if len(veri) > ayar.dosya_en_cok_mb * _MB:
        raise UygulamaHatasi(413, "cok_buyuk", f"Dosya {ayar.dosya_en_cok_mb} MB'den büyük")
    dosya_adi, kim = yuklenen_dosya_adi(istek), istek.state.kullanici.kullanici_adi
    try:
        okunanlar = await run_in_threadpool(sayfalar.oku, veri)
    except GoruntuHatasi as hata:
        raise UygulamaHatasi(400, "z_okunamadi", hata.mesaj, neden=hata.kod) from None
    dosya_izi = depo.parmak_izi(veri)
    sonuclar: dict[int, dict[str, object]] = {}
    for s in sorted(okunanlar, key=_z_sirasi):
        z_id = depo.ekle(bag, buro_id, mukellef_id, "eksik", s.rapor.sozluk(), s.okuma, [], s.gorsel, s.gorsel_turu, dosya_adi, kim,
                         depo.sayfa_izi(dosya_izi, s.no))
        if z_id is None:
            sonuclar[s.no] = {"sayfa": s.no, "sonuc": "mukerrer"}
            continue
        durum, _, _ = _yerlestir(bag, istek, mukellef_id, z_id, s.rapor, None, dosya_adi, kart["nace_kodu"], str(kart["vkn"]), s.okuma)  # type: ignore[arg-type]
        sonuclar[s.no] = {"sayfa": s.no, "sonuc": "eklendi", "id": str(z_id), "durum": durum}
    sirali = [sonuclar[no] for no in sorted(sonuclar)]
    eklenen = [s for s in sirali if s["sonuc"] == "eklendi"]
    if not eklenen:
        raise UygulamaHatasi(409, "z_mukerrer", "Bu dosya bu mükellefe daha önce yüklenmiş")
    durumlar = {d: sum(1 for s in eklenen if s["durum"] == d) for d in ("tutarli", "eksik", "tutmuyor")}
    okunamayan = sum(1 for s in okunanlar if s.okuma["hata"] and sonuclar[s.no]["sonuc"] == "eklendi")
    denetim.yaz(bag, "z_raporu_yukle", str(mukellef_id), {"dosya": dosya_adi, "sayfa_sayisi": len(okunanlar), "eklenen": len(eklenen),
                                                          "mukerrer": len(sirali) - len(eklenen), "durumlar": durumlar, "okunamayan": okunamayan,
                                                          "z_raporlari": [s["id"] for s in eklenen]}, kim=kim, buro_id=buro_id)
    gunluk.info("Z raporu yüklendi: mükellef %s, %d sayfa, eklenen %d, zaten yüklü %d, durumlar %s, okunamayan %d", mukellef_id, len(okunanlar),
                len(eklenen), len(sirali) - len(eklenen), durumlar, okunamayan)
    govde = _ayrinti(bag, buro_id, mukellef_id, UUID(str(eklenen[0]["id"])))  # ilk eklenen sayfanın ayrıntısı (tek sayfada eskisiyle aynı gövde)
    if len(okunanlar) > 1:
        govde["sayfalar"] = sirali
    return govde


@yonlendirici.get(_YOL)
def z_listesi(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return {"z_raporlari": [json_uyumlu(s) for s in depo.liste(bag, istek.state.buro_id, mukellef_id)]}


@yonlendirici.get(_YOL + "/{z_id}")
def z_getir(mukellef_id: UUID, z_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    return _ayrinti(bag, istek.state.buro_id, mukellef_id, z_id)


@yonlendirici.get(_YOL + "/{z_id}/gorsel")
def z_gorsel(mukellef_id: UUID, z_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> Response:
    _bayrak(istek)
    _mukellef(bag, istek.state.buro_id, mukellef_id)
    gorsel = depo.gorsel(bag, istek.state.buro_id, mukellef_id, z_id)
    if gorsel is None:
        raise UygulamaHatasi(404, "bulunamadi", "Z raporu bulunamadı")
    return Response(content=gorsel[0], media_type=gorsel[1], headers={"Cache-Control": "private, no-store"})


@yonlendirici.post(_YOL + "/{z_id}/duzelt")
def z_duzelt(mukellef_id: UUID, z_id: UUID, govde: dict[str, object], istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id = istek.state.buro_id
    kart = _mukellef(bag, buro_id, mukellef_id)
    satir = depo.getir(bag, buro_id, mukellef_id, z_id, kilitle=True)
    if satir is None:
        raise UygulamaHatasi(404, "bulunamadi", "Z raporu bulunamadı")
    if satir["kayit_id"] is not None:
        raise UygulamaHatasi(409, "kayit_var", "Bu Z raporunun onaylanmış kaydı var; önce ters kayıt")
    alanlar = govde.get("alanlar")
    if not isinstance(alanlar, dict):
        raise UygulamaHatasi(400, "gecersiz_istek", "alanlar sözlük olmalı", alan="alanlar")
    try:
        rapor = ZRaporu.sozlukten(alanlar)
    except ZAlanHatasi as hata:
        raise UygulamaHatasi(400, "z_alan_gecersiz", hata.mesaj, alan=hata.alan) from None
    belge_id = UUID(str(satir["belge_id"])) if satir["belge_id"] else None
    durum, _, belge_id = _yerlestir(bag, istek, mukellef_id, z_id, rapor, belge_id, str(satir["dosya_adi"]), kart["nace_kodu"], str(kart["vkn"]),  # type: ignore[arg-type]
                                    satir.get("okuma"))
    denetim.yaz(bag, "z_raporu_duzelt", str(mukellef_id), {"z_raporu": str(z_id), "durum": durum, "belge": str(belge_id) if belge_id else None},
                kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return _ayrinti(bag, buro_id, mukellef_id, z_id)


@yonlendirici.post(_YOL + "/{z_id}/sil")
def z_sil(mukellef_id: UUID, z_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    satir = depo.getir(bag, buro_id, mukellef_id, z_id, kilitle=True)
    if satir is None:
        raise UygulamaHatasi(404, "bulunamadi", "Z raporu bulunamadı")
    if satir["belge_id"] is not None or not depo.sil(bag, buro_id, mukellef_id, z_id):
        raise UygulamaHatasi(409, "z_belgede", "Belge olmuş Z raporu silinmez")
    denetim.yaz(bag, "z_raporu_sil", str(mukellef_id), {"z_raporu": str(z_id), "dosya": satir["dosya_adi"]}, kim=istek.state.kullanici.kullanici_adi,
                buro_id=buro_id)
    return {"silindi": str(z_id)}
