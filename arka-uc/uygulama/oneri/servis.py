"""
Öneri servisi — bir belge için motoru çalıştırıp sonucu yazar; belge yükleme (T-4) ve öneri uçları (T-6) bunu çağırır.
Motor hatası yüklemeyi düşürmez: çağıran yakalar, günlüğe yazar, sayar (kural 10: sessiz değil, ölçülü). Geçmiş defterden öğrenilen
cariler (T-20) yalnız bayrak DEFTER_ICE_AKTARMA açıkken okunur; kapalıyken motor onlara hiç bakmaz. Geçmiş defterden öğrenilen alış
hesapları (T-22) ayrıca ALIS_HESAP_GECMISI açıkken. Dövizli belge faturadaki kurla TL'ye yalnız DOVIZLI_ONERI açıkken çevrilir (T-16).
Tevkifatlı belge planın tevkifat tablosuyla yalnız TEVKIFAT_TABLOSU açıkken önerilir (T-26). Alış kalemi mükellefin faaliyet konusuna
(NACE kodları ve tanımları) göre yalnız SEKTOR_SINIFLANDIRMA açıkken sınıflanır (T-28). Demirbaş / taşıt / makine kalemi yalnız
SABIT_KIYMET açıkken yıl sınırıyla değerlendirilir (T-29; sabit_kiymet_sinirlari None ise bakılmaz). Öğrenilen tevkifat tablosu (geçmiş
defter + müşavirin onayları, T-26 b) yalnız TEVKIFAT_OGRENME de açıkken okunur (tevkifat_ogrenme_acik). KDV dışı vergide tür başına
öğrenilen hesap (T-27 b) yalnız VERGI_OGRENME açıkken ve belgede KDV dışı vergi varsa okunur (vergi_ogrenme_acik).
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from decimal import Decimal
from uuid import UUID

import psycopg

from ..defter import depo as defter_depo
from ..nace.etiket import etiket as nace_etiketi
from ..mukellef import depo as mukellef_depo
from . import depo, kurallar, plan_secici, tevkifat_ogrenme, vergi_ogrenme
from .cari_bulucu import CariBilgisi, CariGecmisi
from .cari_kodu import mizansiz_cari_kodu, yeni_cari_kodu
from .doviz import elle_kurla  # T-26 b: doviz.py'ye taşındı (tevkifat_ogrenme de kullanır); testler buradan da alır
from .etki import ETKI
from .model import Neden, seviye
from .hesap_gecmisi import HesapGecmisi
from .motor import Oneri, oneri_uret
from .sektor import Sektor, sektor_kur
from .banka import banka_oneri_uret
from .z_raporu import z_oneri_uret


def belge_icin_oneri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge: dict[str, object], nace_kodu: str | None,
                     bugun: date | None = None, defter_acik: bool = False, alis_gecmisi_acik: bool = False,
                     doviz_acik: bool = False, tevkifat_acik: bool = False, sektor_acik: bool = False,
                     sabit_kiymet_sinirlari: Mapping[int, Decimal] | None = None, iade_acik: bool = False,
                     tevkifat_ogrenme_acik: bool = False, vergi_ogrenme_acik: bool = False) -> Oneri:
    """belge: depo.belge() satırı (icerik dahil). Planı, kuralları (ve defter_acik ise geçmiş defterden öğrenilen carileri) yükler,
    motoru çalıştırır, öneriyi kaydeder."""
    icerik = belge["icerik"]
    assert isinstance(icerik, dict)
    icerik = elle_kurla(icerik, belge.get("elle_kur"))  # type: ignore[arg-type]
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    if belge.get("tur") in ("z_raporu", "banka"):  # Z raporu (iş listesi 6) ve banka günü (T-9 c) faturadan farklı kaydedilir; kural yok
        oneri = (z_oneri_uret if belge.get("tur") == "z_raporu" else banka_oneri_uret)(icerik, plan, bugun or date.today())
        _ayni_gun_z_fatura(bag, buro_id, mukellef_id, belge, oneri)
        depo.oneri_kaydet(bag, buro_id, mukellef_id, belge["id"], oneri)  # type: ignore[arg-type]
        return oneri
    liste = kurallar.kurallar(bag, buro_id, mukellef_id)
    maliyet = str(plan.cozum.get("maliyet_secenegi")) if plan is not None and plan.cozum.get("maliyet_secenegi") else None
    numara_tekrar = any(u.get("kod") == "numara_tekrar" for u in icerik.get("uyarilar", []))
    eslesmeler = depo.cari_eslesmeleri(bag, buro_id, mukellef_id)  # T-7: onaylanmış kayıtlardan öğrenilen cariler
    bekleyen = depo.bekleyen_yeni_cariler(bag, buro_id, mukellef_id)  # T-25: onay bekleyen önerilerde yeni cariye verilmiş kodlar
    banka = depo.banka_carileri(bag, buro_id, mukellef_id)  # T-9 c: banka kararlarındaki cariler (dolu; elle açılan ada göre yeniden kullanılır)
    gecmis = CariGecmisi(defter_depo.cari_gecmisi(bag, buro_id, mukellef_id)) if defter_acik else None  # T-20
    alislar = HesapGecmisi(defter_depo.alis_gecmisi(bag, buro_id, mukellef_id)) if defter_acik and alis_gecmisi_acik else None  # T-22
    # T-26 b: tevkifatsız belgede de okunur — öğrenilen "sorumlu sıfatıyla" hesap olağan KDV seçiminde dışarıda tutulur
    ogrenilen = tevkifat_ogrenme.yukle(bag, buro_id, mukellef_id, plan).tablo if tevkifat_acik and tevkifat_ogrenme_acik else None
    vergili = Decimal(str(icerik.get("toplamlar", {}).get("vergi") or "0")) > Decimal(str(icerik.get("toplamlar", {}).get("kdv") or "0"))
    vergi_tablosu = vergi_ogrenme.yukle(bag, buro_id, mukellef_id).tablo if vergi_ogrenme_acik and vergili else None  # T-27 b
    oneri = oneri_uret(icerik, str(belge["yon"]), plan, liste, nace_kodu, maliyet, numara_tekrar, bugun or date.today(), cari_eslesmeleri=eslesmeler,
                       cari_gecmisi=gecmis, hesap_gecmisi=alislar, doviz_acik=doviz_acik, cari_bekleyen=bekleyen, tevkifat_acik=tevkifat_acik,
                       sektor=_sektor(bag, buro_id, mukellef_id, nace_kodu) if sektor_acik else None, sabit_kiymet_sinirlari=sabit_kiymet_sinirlari,
                       iade_acik=iade_acik, cari_banka=banka, tevkifat_ogrenilen=ogrenilen, vergi_ogrenilen=vergi_tablosu)
    _ayni_gun_z_fatura(bag, buro_id, mukellef_id, belge, oneri)
    depo.oneri_kaydet(bag, buro_id, mukellef_id, belge["id"], oneri)  # type: ignore[arg-type]
    return oneri


def siradaki_cari_kodu(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kok: str, ad: str, kimlik: str = "") -> str:
    """T-45: yeni cari için sıradaki boş kod, öneriyle aynı kurallarla (plan varsa mükellefin düzeni, yoksa sıralı) ve bilinen bütün
    kodların üstünden (onaylanmış eşlemeler, onay bekleyen öneriler, banka kararları, geçmiş defter). Onaydaki 409 cari_kodu_baskasinda
    bunu müşavire söyler (Tuğçe 23.11: "kullanılabilecek bir sonraki boş kodu göstermeli"). `kimlik`: bu karşı tarafın kendi bekleyen
    önerisindeki kod dolu sayılmaz (o kod zaten onun). Yalnız okur."""
    plan = plan_secici.plan_yukle(bag, buro_id, mukellef_id)
    bekleyen = {k: v for k, v in depo.bekleyen_yeni_cariler(bag, buro_id, mukellef_id).items() if not kimlik or k[0] != kimlik}
    cari = CariBilgisi(depo.cari_eslesmeleri(bag, buro_id, mukellef_id), CariGecmisi(defter_depo.cari_gecmisi(bag, buro_id, mukellef_id)),
                       bekleyen, depo.banka_carileri(bag, buro_id, mukellef_id))
    if plan is not None and plan.var(kok):
        return yeni_cari_kodu(plan, kok, ad, cari.dolu(kok))[0]
    return mizansiz_cari_kodu(kok, cari.dolu(kok))


def _sektor(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, nace_kodu: str | None) -> Sektor | None:
    """T-28: ana NACE kodu ve yan faaliyet kodları (mükellef kartı), tanımları ve meslek adlarıyla."""
    kart = mukellef_depo.mukellef(bag, buro_id, mukellef_id) or {}
    kodlar = [k for k in [nace_kodu, *(kart.get("yan_nace_kodlari") or [])] if k]  # type: ignore[misc]
    tanimlar: list[str] = []
    for kod in kodlar:
        e = nace_etiketi(bag, str(kod))
        tanimlar += [str(e[a]) for a in ("nace_tanim", "meslek_tanim") if e.get(a)]
    return sektor_kur([str(k) for k in kodlar], tanimlar)


def _ayni_gun_z_fatura(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge: dict[str, object], oneri: Oneri) -> None:
    """T-21 c (2) (K-40): aynı gün hem Z raporu hem satış faturası varsa İKİ önerinin de nedenine uyarı (tutar düşülmez: müşavirin cevabı,
    mükerrer risk mükellefte). Yeni gelen belgenin önerisine eklenir; karşıtların onay bekleyen önerisine de (depo.neden_ekle)."""
    tur, icerik = belge.get("tur"), belge.get("icerik") if isinstance(belge.get("icerik"), dict) else {}
    tarih = belge.get("tarih") or icerik.get("tarih")  # type: ignore[union-attr]
    if not tarih or not oneri.uygulanabilir:
        return
    if tur == "z_raporu":
        karsit = "tur IN ('efatura', 'earsiv') AND yon = 'giden'"
    elif tur in ("efatura", "earsiv") and belge.get("yon") == "giden":
        karsit = "tur = 'z_raporu'"
    else:
        return
    satirlar = bag.execute(f"SELECT id FROM belgeler WHERE buro_id = %s AND mukellef_id = %s AND tarih = %s AND id <> %s AND {karsit}",
                           (str(buro_id), str(mukellef_id), str(tarih), str(belge.get("id")))).fetchall()
    if not satirlar:
        return
    ayrinti = {"tarih": str(tarih), "adet": len(satirlar)}
    oneri.nedenler.append(Neden("ayni_gun_z_fatura", ETKI["ayni_gun_z_fatura"], ayrinti))
    oneri.guven = max(Decimal("0.05"), oneri.guven + ETKI["ayni_gun_z_fatura"]).quantize(Decimal("0.001"))
    oneri.seviye = seviye(oneri.guven)
    for (karsit_id,) in satirlar:
        depo.neden_ekle(bag, buro_id, karsit_id, {"kod": "ayni_gun_z_fatura", "ayrinti": {"tarih": str(tarih), "adet": 1}}, ETKI["ayni_gun_z_fatura"])
