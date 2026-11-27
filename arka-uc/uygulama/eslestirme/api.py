"""
Eşleştirme uçları (bayrak BANKA_ESLESTIRME; kapalıyken 404):
  POST /api/mukellefler/{id}/eslestir                         → bekleyen hareketleri belgelerle eşler (eski öneriler yenilenir; kararlar durur)
  GET  /api/mukellefler/{id}/eslesmeler?durum=&tur=           → eşleşmeler (hareket, ekstre ve belge özetleriyle) + sayılar
  POST /api/mukellefler/{id}/eslesmeler/{eslesme_id}/onayla   → öneri onaylanır; hareket "eşleşti", belge kilitlenir
  POST /api/mukellefler/{id}/eslesmeler/{eslesme_id}/reddet   → öneri reddedilir; hareket "yok" (yeniden önerilmez, elle bağlanabilir)
  POST /api/mukellefler/{id}/hareketler/{hareket_id}/esle {tur, belge_ids, cari_kodu, cari_adi, yeni, hesap_kodu} → elle bağlama (fatura:
       belge seçimi; cari: listeden ya da yeni cari — yalnız BANKA_ELLE_CARI açıkken, cariler.py dogrula; hesap: planın yaprağı — yalnız
       BANKA_KARSI_HESAP açıkken, karsi_hesap.py dogrula; banka_gideri: T-49, BANKA_KESINTI_HESABI açıkken isteğe bağlı hesap_kodu — planın
       gider hesabı yaprağı, kesinti.gider_hesabi_mi; pos / transfer / yok)
Her karar denetim kaydına. Tutarlar metin. Elle cari bağlamanın cari listesi ve yeni kod önerisi: cariler.py. Öğrenme belleği (müşavirin
kararları + geçmiş defterin banka izleri) yalnız BANKA_KARSI_HESAP açıkken motora verilir; cevapta ve denetimde "ogrenilen". Kesintinin
türü ve hesabı (T-49, K-82) yalnız BANKA_KESINTI_HESABI açıkken: bağlam _kesinti_baglami'nda; cevapta ve denetimde "kesinti" (kaynağa göre).
"""

from __future__ import annotations

import logging
from decimal import Decimal
from uuid import UUID

import psycopg
from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from .. import denetim
from ..defter import depo as defter_depo
from ..efatura import depo as belge_depo
from ..hatalar import UygulamaHatasi
from ..mukellef.api import _mukellef, json_uyumlu
from ..oneri import plan_secici
from ..oneri import servis as oneri_servisi
from ..yalitim import YALITIMLI_BAGLANTI
from . import cariler, depo, fis, karsi_hesap, kesinti
from .cari import Cari
from .motor import Eslesme, Neden, eslestir

gunluk = logging.getLogger("constat.eslestirme")
yonlendirici = APIRouter()
TURLER = ("fatura", "pos", "banka_gideri", "transfer", "cari", "hesap", "yok")
ELLE_TURLERI = ("fatura", "pos", "banka_gideri", "transfer", "yok")  # + "cari" BANKA_ELLE_CARI (K-28 a), "hesap" BANKA_KARSI_HESAP (K-43)
DURUMLAR = ("oneri", "onaylandi", "reddedildi", "elle")


class ElleBaglama(BaseModel):
    tur: str
    belge_ids: list[UUID] = Field(default_factory=list, max_length=10)
    cari_kodu: str = Field(default="", max_length=40)  # tür "cari"
    cari_adi: str = Field(default="", max_length=120)  # yalnız yeni caride (listeden seçilende ad sunucudan)
    yeni: bool = False
    hesap_kodu: str = Field(default="", max_length=40)  # tür "hesap" (K-43 d): planın yaprağı; ad sunucudan


def _bayrak(istek: Request) -> None:
    if not istek.app.state.ayarlar.banka_eslestirme:
        raise UygulamaHatasi(404, "bulunamadi", "")


def _belgeli(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, satirlar: list[dict[str, object]]) -> list[dict[str, object]]:
    """Eşleşme satırlarına belge özetlerini ekler (belge_ids → belgeler)."""
    ids = {str(b) for s in satirlar for b in (s.get("belge_ids") or [])}
    ozetler = depo.belge_ozetleri(bag, buro_id, mukellef_id, ids)
    sonuc = []
    for s in satirlar:
        govde = json_uyumlu(s)
        govde["belgeler"] = [json_uyumlu(ozetler[str(b)]) for b in (s.get("belge_ids") or []) if str(b) in ozetler]
        sonuc.append(govde)
    return sonuc


@yonlendirici.post("/api/mukellefler/{mukellef_id}/eslestir")
def eslestir_calistir(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    silinen = depo.onerileri_sil(bag, buro_id, mukellef_id)
    hareketler = depo.acik_hareketler(bag, buro_id, mukellef_id)
    belgeler = depo.acik_belgeler(bag, buro_id, mukellef_id)
    ayar = istek.app.state.ayarlar
    adaylar = _cariler(bag, buro_id, mukellef_id, ayar.defter_ice_aktarma, ayar.banka_elle_cari) if ayar.banka_cari_eslestirme else []
    bellek = depo.ogrenme_bellegi(bag, buro_id, mukellef_id, ayar.defter_ice_aktarma) if ayar.banka_karsi_hesap else []
    baglam = _kesinti_baglami(bag, buro_id, mukellef_id, ayar.defter_ice_aktarma) if ayar.banka_kesinti_hesabi else None
    sonuclar = eslestir(hareketler, belgeler, adaylar, fatura_numarasi=ayar.banka_fatura_numarasi, bellek=bellek, kesinti=baglam)
    for e in sonuclar:
        depo.eslesme_yaz(bag, buro_id, mukellef_id, e)
    ozet = {"hareket": len(sonuclar), "belge": len(belgeler), "yenilenen": silinen, **{t: sum(1 for e in sonuclar if e.tur == t) for t in TURLER},
            **{s: sum(1 for e in sonuclar if e.tur != "yok" and e.seviye == s) for s in ("yuksek", "orta", "dusuk")}}
    if ayar.banka_fatura_numarasi:  # K-28 b ölçülebilir (kural 22): numarayla bağlanan fatura sayısı denetim kaydında ve cevapta
        ozet["numarayla"] = sum(1 for e in sonuclar if e.tur == "fatura" and any(n.kod == "fatura_no_eslesti" for n in e.nedenler))
    if ayar.banka_karsi_hesap:  # K-28 a, K-43 ölçülebilir: bellekten öğrenilen cari ve karşı hesap önerisi sayısı
        ozet["ogrenilen"] = sum(1 for e in sonuclar if any(n.kod in ("cari_ogrenildi", "hesap_ogrenildi") for n in e.nedenler))
    if baglam is not None:  # T-49 ölçülebilir (kural 22): kesinti hesabının kaynağı başına öneri sayısı
        ozet["kesinti"] = kesinti.sayim(sonuclar)
    denetim.yaz(bag, "eslestir", str(mukellef_id), ozet, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return {**ozet, "sayilar": json_uyumlu(depo.sayilar(bag, buro_id, mukellef_id))}


def _kesinti_baglami(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, defter_acik: bool) -> kesinti.Baglam:
    """T-49: kesintinin hesabı için mükellefin planı ve maliyet seçeneği (7A / 7B), tür belleği (müşavirin kararları + geçmiş defter açıksa
    defterin banka izleri) ve açıklama belleği (karşı hesap öğrenmesiyle aynı bellek)."""
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    maliyet = str(plan.cozum.get("maliyet_secenegi") or "") if plan is not None else None
    izler = depo.defter_izleri(bag, buro_id, mukellef_id) if defter_acik else []
    return kesinti.Baglam(plan, maliyet, kesinti.tur_bellegi(depo.kesinti_kararlari(bag, buro_id, mukellef_id), izler),
                          tuple(depo.ogrenme_bellegi(bag, buro_id, mukellef_id, defter_acik)))


def _cariler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, defter_acik: bool, elle_acik: bool = False) -> list[Cari]:
    """İş listesi 10: aday cariler — mizandaki 120 / 320 yaprak hesapları ve (geçmiş defter açıksa) defterde görülen cari adları. Elle cari
    açıkken (K-28 a) programda henüz olmayan ama müşavirin kararıyla bilinen cariler de: onaylanmış faturadan öğrenilen ve banka
    kararlarında kullanılan (onay bekleyen faturadaki yeni cari aday olmaz: kodu onayda değişebilir)."""
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    adaylar = {(h.kod, h.ad) for kok in ("120", "320") for h in (plan.yapraklar_altinda(kok) if plan is not None else [])}
    if defter_acik:
        adaylar |= {(str(s["hesap_kodu"]), str(s["hesap_adi"])) for s in defter_depo.cari_gecmisi(bag, buro_id, mukellef_id) if s["hesap_adi"]}
    if elle_acik:
        adaylar |= {(c.kod, c.ad) for c in cariler.bilinen_cariler(bag, buro_id, mukellef_id, plan, defter_acik) if c.kaynak in ("onayli", "banka") and c.ad}
    return [Cari(kod, ad) for kod, ad in sorted(adaylar)]


@yonlendirici.get("/api/mukellefler/{mukellef_id}/eslesmeler")
def eslesme_listesi(mukellef_id: UUID, istek: Request, durum: str | None = None, tur: str | None = None, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    if durum is not None and durum not in DURUMLAR:
        raise UygulamaHatasi(400, "gecersiz_istek", "durum geçersiz", alan="durum")
    if tur is not None and tur not in TURLER:
        raise UygulamaHatasi(400, "gecersiz_istek", "tur geçersiz", alan="tur")
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    return {"eslesmeler": _belgeli(bag, buro_id, mukellef_id, depo.eslesmeler(bag, buro_id, mukellef_id, durum, tur)), "sayilar": json_uyumlu(depo.sayilar(bag, buro_id, mukellef_id))}


def _oneri_hukmu(onceki: dict[str, object] | None, tur: str, belge_ids: set[str], cari_kodu: str = "") -> tuple[str | None, str | None]:
    """Elle bağlama motorun önerisi için ne söylüyor (kalibrasyon, K-8): öneriyle aynı bağ (tür, belgeler, cari) → onay, farklı → red;
    öneri yoksa hüküm yok. Satır daha önce elle değişmiş ve hüküm "red" ise öneri artık satırda değildir; hüküm olduğu gibi kalır."""
    if onceki is None or onceki["oneri_seviye"] is None:
        return None, None
    seviye = str(onceki["oneri_seviye"])
    if onceki["durum"] == "elle" and onceki["oneri_karari"] != "onay":
        return seviye, None if onceki["oneri_karari"] is None else str(onceki["oneri_karari"])
    ayni = onceki["tur"] == tur and {str(b) for b in onceki["belge_ids"]} == belge_ids and str(onceki.get("cari_kodu") or "") == cari_kodu  # type: ignore[union-attr]
    return seviye, "onay" if ayni else "red"


def _karar(istek: Request, bag: psycopg.Connection, mukellef_id: UUID, eslesme_id: UUID, durum: str) -> dict[str, object]:
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    mevcut = depo.eslesme(bag, buro_id, mukellef_id, eslesme_id)
    if mevcut is None:
        raise UygulamaHatasi(404, "bulunamadi", "Eşleşme bulunamadı")
    if mevcut["durum"] != "oneri":
        raise UygulamaHatasi(409, "karar_verilmis", "Bu eşleşme için karar verilmiş", eslesme_durumu=str(mevcut["durum"]))
    if durum == "onaylandi" and mevcut["tur"] == "yok":
        raise UygulamaHatasi(400, "gecersiz_istek", "Eşleşme yok önerisi onaylanamaz; belge seçin ya da reddedin", alan="tur")
    kim = istek.state.kullanici.kullanici_adi
    satir = depo.karar_yaz(bag, buro_id, mukellef_id, eslesme_id, durum, kim)
    if satir is None:
        raise UygulamaHatasi(409, "karar_verilmis", "Bu eşleşme için karar verilmiş")
    denetim.yaz(bag, "eslesme_karar", str(eslesme_id), {"durum": durum, "tur": mevcut["tur"], "seviye": mevcut["seviye"], "hareket_id": str(mevcut["hareket_id"])},
                kim=kim, buro_id=buro_id)
    return _belgeli(bag, buro_id, mukellef_id, [satir])[0]


@yonlendirici.post("/api/mukellefler/{mukellef_id}/eslesmeler/{eslesme_id}/onayla")
def onayla(mukellef_id: UUID, eslesme_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    return _karar(istek, bag, mukellef_id, eslesme_id, "onaylandi")


@yonlendirici.post("/api/mukellefler/{mukellef_id}/eslesmeler/{eslesme_id}/reddet")
def reddet(mukellef_id: UUID, eslesme_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    return _karar(istek, bag, mukellef_id, eslesme_id, "reddedildi")


@yonlendirici.post("/api/mukellefler/{mukellef_id}/hareketler/{hareket_id}/esle")
def elle_esle(mukellef_id: UUID, hareket_id: UUID, govde: ElleBaglama, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    _bayrak(istek)
    buro_id: UUID = istek.state.buro_id
    _mukellef(bag, buro_id, mukellef_id)
    ayar = istek.app.state.ayarlar
    if govde.tur not in ELLE_TURLERI + (("cari",) if ayar.banka_elle_cari else ()) + (("hesap",) if ayar.banka_karsi_hesap else ()):
        raise UygulamaHatasi(400, "gecersiz_istek", "tur geçersiz", alan="tur")
    if (govde.tur == "fatura") != bool(govde.belge_ids):
        raise UygulamaHatasi(400, "gecersiz_istek", "fatura için belge seçilmeli; öteki türlerde belge olmaz", alan="belge_ids")
    if govde.tur != "cari" and (govde.cari_kodu or govde.cari_adi or govde.yeni):
        raise UygulamaHatasi(400, "gecersiz_istek", "cari yalnız cari türünde seçilir", alan="cari_kodu")
    gider_hesabi = govde.tur == "banka_gideri" and ayar.banka_kesinti_hesabi  # T-49: banka giderinin hesabı da seçilebilir
    if govde.tur != "hesap" and govde.hesap_kodu and not gider_hesabi:
        raise UygulamaHatasi(400, "gecersiz_istek", "karşı hesap yalnız hesap türünde seçilir", alan="hesap_kodu")
    h = depo.hareket(bag, buro_id, mukellef_id, hareket_id)
    if h is None:
        raise UygulamaHatasi(404, "bulunamadi", "Hareket bulunamadı")
    ids = {str(b) for b in govde.belge_ids}
    ozetler = depo.belge_ozetleri(bag, buro_id, mukellef_id, ids)
    if len(ozetler) != len(ids):
        raise UygulamaHatasi(404, "bulunamadi", "Belge bulunamadı", alan="belge_ids")
    kilitli = ids & depo.kilitli_belgeler(bag, buro_id, mukellef_id, haric_hareket=h.id)
    if kilitli:
        raise UygulamaHatasi(409, "cakisma", "Belge başka bir hareketle eşleşmiş", alan="belge_ids", belgeler=sorted(kilitli))
    cari_kodu, cari_adi = ("", "")
    if govde.tur == "cari":  # K-28 a: listeden seçilen bilinen bir cari ya da çakışmayan yeni cari (fail-closed)
        cari_kodu, cari_adi = cariler.dogrula(bag, buro_id, mukellef_id, govde.cari_kodu, govde.cari_adi, govde.yeni, ayar.defter_ice_aktarma)
    elif govde.tur == "hesap" or govde.hesap_kodu:  # K-43 d: planın yaprağı (banka ve cari dışında); cari_kodu sütununa yazılır (göç 0025)
        cari_kodu, cari_adi = karsi_hesap.dogrula(plan_secici.plan_yukle(bag, buro_id, mukellef_id), govde.hesap_kodu)
        if govde.tur == "banka_gideri" and not kesinti.gider_hesabi_mi(cari_kodu):  # T-49: gider olmayan hesap "Hesap" türüyle seçilir
            raise UygulamaHatasi(400, "gecersiz_istek", "Banka gideri bir gider hesabına yazılır (satış, maliyet ve yansıtma hesapları değil)", alan="hesap_kodu")
    toplam = sum((Decimal(str(o["odenecek"])) for o in ozetler.values()), Decimal("0"))
    nedenler = ([Neden("elle", {"hesap": cari_kodu, "ad": cari_adi, "yeni": govde.yeni})] if govde.tur == "cari" else
                [Neden("elle", {"hesap": cari_kodu, "ad": cari_adi})] if cari_kodu else
                [Neden("elle", {"tutar_tutuyor": toplam == abs(h.tutar), "belge_toplami": str(toplam), "hareket": str(abs(h.tutar))})])
    kim = istek.state.kullanici.kullanici_adi
    oneri_seviye, oneri_karari = _oneri_hukmu(depo.hareket_eslesmesi(bag, buro_id, mukellef_id, hareket_id), govde.tur, ids, cari_kodu)
    e = Eslesme(h.id, govde.tur, [str(b) for b in govde.belge_ids], Decimal("1.000"), "yuksek", nedenler, cari_kodu, cari_adi)
    eslesme_id = depo.elle_bagla(bag, buro_id, mukellef_id, e, kim, oneri_seviye, oneri_karari)
    ek = {"cari_kodu": cari_kodu, "yeni_cari": govde.yeni} if govde.tur == "cari" else {"hesap_kodu": cari_kodu} if cari_kodu else {}
    denetim.yaz(bag, "eslesme_elle", str(eslesme_id), {"hareket_id": h.id, "tur": govde.tur, "belgeler": sorted(ids), "tutar_tutuyor": toplam == abs(h.tutar),
                                                       "oneri_karari": oneri_karari, **ek}, kim=kim, buro_id=buro_id)
    satir = depo.eslesme(bag, buro_id, mukellef_id, eslesme_id)
    assert satir is not None
    return _belgeli(bag, buro_id, mukellef_id, [satir])[0]


@yonlendirici.post("/api/mukellefler/{mukellef_id}/banka-fisleri")
def banka_fisleri(mukellef_id: UUID, istek: Request, bag: psycopg.Connection = YALITIMLI_BAGLANTI) -> dict[str, object]:
    """T-9 c (K-27): onaylanmış / elle bağlanmış eşleşmelerden 102 hesabı ve gün başına banka fişi önerisi (onay kuyruğuna düşer).
    Onaylanmış fişi olan güne dokunulmaz (sayılır); 102 hesabı seçilmemiş ekstrenin hareketleri sayılır."""
    _bayrak(istek)
    ayar = istek.app.state.ayarlar
    if not (ayar.banka_fisi and ayar.kayit_onerisi):
        raise UygulamaHatasi(404, "bulunamadi", "")
    buro_id: UUID = istek.state.buro_id
    kart = _mukellef(bag, buro_id, mukellef_id)
    gunler, hesapsiz = fis.gunler(bag, buro_id, mukellef_id)
    sayac = {"gun": 0, "hareket": 0, "oneri": 0, "kilitli_gun": 0, "hesapsiz_hareket": hesapsiz}
    for gun in gunler.values():
        belge_id, kilitli = fis.gun_belgesi_yaz(bag, buro_id, mukellef_id, gun)
        sayac["gun"] += 1
        sayac["hareket"] += len(gun["hareketler"])  # type: ignore[arg-type]
        if kilitli:
            sayac["kilitli_gun"] += 1
            continue
        belge = belge_depo.belge(bag, buro_id, mukellef_id, belge_id) or {}
        oneri_servisi.belge_icin_oneri(bag, buro_id, mukellef_id, belge, kart["nace_kodu"])  # type: ignore[arg-type]
        sayac["oneri"] += 1
    denetim.yaz(bag, "banka_fisleri", str(mukellef_id), sayac, kim=istek.state.kullanici.kullanici_adi, buro_id=buro_id)
    return sayac
