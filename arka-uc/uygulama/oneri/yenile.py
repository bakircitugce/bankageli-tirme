"""
Hesap planı (ya da T-28: mükellefin faaliyet kodları) değişince bekleyen önerileri yeniden üretme (T-24 (4)) — yeni mizan ya da geçmiş defterle tamamlanan plan, onay bekleyen
önerilerin hesaplarını eskitir (T-25'te görüldü: eski öneri, sonradan programda başkasına açılmış yeni cari kodunu taşımaya devam
ediyordu). Yalnız karar bekleyen öneriler (durum 'bekliyor') yenilenir; ertelenmiş öneri yenilendikten sonra yine ertelenmiş kalır
(müşavirin "sonra" kararı korunur). Onaylı kaydı olan belgeye dokunulmaz (K-20). Öneri motoru kapalıysa (KAYIT_ONERISI) hiçbir şey
yapılmaz. Kaç öneri yenilendiği döner (kural 22): çağıran gövdeye ve denetim kaydına yazar. T-26 b: müşavirin tevkifatlı düzeltmesi tabloyu
değiştirince yalnız tevkifatlı bekleyen öneriler yenilenir (yalniz_tevkifatli; onay/api.py) — öğrenilen hesap "hemen" görünsün (K-61).
T-27 b: KDV dışı vergi düzeltmesinde yalnız KDV dışı vergili bekleyenler (yalniz_vergili); ikisi birlikte verilirse ikisinden biri olan.
"""

from __future__ import annotations

from uuid import UUID

import psycopg

from ..ayarlar import Ayarlar
from ..efatura import depo as belge_depo
from ..mukellef import depo as mukellef_depo
from ..onay import depo as onay_depo
from . import servis

_TEVKIFATLI = "COALESCE((icerik->'toplamlar'->>'tevkifat')::numeric, 0) > 0"
_VERGILI = "COALESCE((icerik->'toplamlar'->>'vergi')::numeric, 0) > COALESCE((icerik->'toplamlar'->>'kdv')::numeric, 0)"


def bekleyenleri_yenile(bag: psycopg.Connection, ayar: Ayarlar, buro_id: UUID, mukellef_id: UUID, yalniz_tevkifatli: bool = False,
                        yalniz_vergili: bool = False) -> int:
    """Mükellefin onay bekleyen önerilerini güncel planla yeniden üretir; yenilenen öneri sayısı."""
    if not ayar.kayit_onerisi:
        return 0
    kart = mukellef_depo.mukellef(bag, buro_id, mukellef_id)
    if kart is None:
        return 0
    kosullar = ([_TEVKIFATLI] if yalniz_tevkifatli else []) + ([_VERGILI] if yalniz_vergili else [])
    suzgec = f" AND belge_id IN (SELECT id FROM belgeler WHERE buro_id = %s AND ({' OR '.join(kosullar)}))" if kosullar else ""
    bekleyenler = bag.execute(f"SELECT belge_id, ertelendi FROM kayit_onerileri WHERE buro_id = %s AND mukellef_id = %s AND durum = 'bekliyor'{suzgec} "
                              "ORDER BY olusturuldu", (str(buro_id), str(mukellef_id), *([str(buro_id)] if kosullar else []))).fetchall()
    sayi = 0
    for belge_id, ertelendi in bekleyenler:
        belge = belge_depo.belge(bag, buro_id, mukellef_id, belge_id)
        if belge is None or onay_depo.gecerli_kayit_var(bag, buro_id, belge_id):
            continue
        servis.belge_icin_oneri(bag, buro_id, mukellef_id, belge, kart["nace_kodu"],  # type: ignore[arg-type]
                                defter_acik=ayar.defter_ice_aktarma, alis_gecmisi_acik=ayar.alis_hesap_gecmisi, doviz_acik=ayar.dovizli_oneri,
                                tevkifat_acik=ayar.tevkifat_tablosu, sektor_acik=ayar.sektor_siniflandirma,
                                sabit_kiymet_sinirlari=ayar.sabit_kiymet_tablosu, iade_acik=ayar.iade_onerisi,
                                tevkifat_ogrenme_acik=ayar.tevkifat_ogrenme, vergi_ogrenme_acik=ayar.vergi_ogrenme)
        if ertelendi is not None:  # oneri_kaydet ertelemeyi sıfırlar (yeni öneri, yeni karar); plan değişimi müşavirin kararı değil
            bag.execute("UPDATE kayit_onerileri SET ertelendi = %s WHERE buro_id = %s AND belge_id = %s AND durum = 'bekliyor'",
                        (ertelendi, str(buro_id), str(belge_id)))
        sayi += 1
    return sayi
