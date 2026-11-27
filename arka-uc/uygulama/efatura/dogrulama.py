"""
Fatura doğrulaması — değişmez kontroller (K-7, 1. katman): toplamlar birbirini tutuyor mu, satır KDV'si matrah × oran mı,
kimlikler sağlamadan geçiyor mu. Tutmayan belge reddedilmez, "hata" seviyesinde uyarıyla işaretlenir (tutarli=False)
ve onay kuyruğunda insana düşer. Belge düzeyi toplamlar (vergiler hariç → vergiler dahil → ödenecek) tam eşitlik ister ve
"hata"dır; kalemlerle belge toplamı arasındaki fark ve satır KDV'si "uyarı"dır, kuruş yuvarlaması tolerans (K-19: kural
gerçek faturalarla ayarlandı, 15.11.2026).

Uyarı kodları ekranda sözlükten çevrilir (arayuz/src/i18n/tr.ts → belgeUyari.*); yeni kod eklenince sözlüğe de eklenir.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

from .model import Fatura, Uyari

KURUS = Decimal("0.01")
_NUMARA = re.compile(r"^[A-Z0-9]{3}\d{4}\d{9}$")


def dogrula(fatura: Fatura) -> list[Uyari]:
    """Uyarı listesi; boşsa belge temiz. Çağıran listeyi fatura.uyarilar'a koyar."""
    t = fatura.toplamlar
    uyarilar: list[Uyari] = []

    if not fatura.kalemler:
        uyarilar.append(Uyari("kalem_yok", "hata"))
    # Kalem toplamı: kalem başına 1 kuruşa kadar fark yuvarlamadır (uyarı yok). Daha büyük fark "uyarı"dır, "hata" değil: gerçek
    # faturalarda belge matrahına kalemlerde görünmeyen tutar girebiliyor (kalemleştirilmemiş tüketim vergisi, hizmet bedeli).
    # Kayıt belge toplamlarından yapılır (motor vergiler hariç tutarı kalemlere oranla dağıtır); belge toplamlarının kendi
    # zinciri aşağıda tam eşitlikle denetlenir. 15.11.2026 örnek paketi: 7 fatura bu yüzden gereksiz yere onaylanamıyordu.
    kalem_toplami = sum((k.tutar for k in fatura.kalemler), Decimal("0.00"))
    if fatura.kalemler and abs(kalem_toplami - t.mal_hizmet) > KURUS * len(fatura.kalemler):
        uyarilar.append(Uyari("kalem_toplami_tutmuyor", "uyari", {"kalemler": str(kalem_toplami), "belge": str(t.mal_hizmet), "fark": str(t.mal_hizmet - kalem_toplami)}))
    if t.mal_hizmet - t.iskonto + t.ek_ucret != t.vergiler_haric:
        uyarilar.append(Uyari("vergi_haric_tutmuyor", "hata", {"beklenen": str(t.mal_hizmet - t.iskonto + t.ek_ucret), "belge": str(t.vergiler_haric)}))
    if t.vergiler_haric + t.vergi != t.vergiler_dahil:
        uyarilar.append(Uyari("vergi_dahil_tutmuyor", "hata", {"beklenen": str(t.vergiler_haric + t.vergi), "belge": str(t.vergiler_dahil)}))
    if t.vergiler_dahil - t.tevkifat + t.yuvarlama != t.odenecek:
        uyarilar.append(Uyari("odenecek_tutmuyor", "hata", {"beklenen": str(t.vergiler_dahil - t.tevkifat + t.yuvarlama), "belge": str(t.odenecek)}))

    kdv_satir_toplami = Decimal("0.00")
    for k in fatura.kalemler:
        kdv_satir_toplami += k.kdv_tutari
        if k.kdv_orani is not None:
            beklenen = (k.tutar * k.kdv_orani / 100).quantize(KURUS, rounding=ROUND_HALF_UP)
            if abs(beklenen - k.kdv_tutari) > KURUS:
                uyarilar.append(Uyari("kdv_tutmuyor", "uyari", {"sira": k.sira, "beklenen": str(beklenen), "belge": str(k.kdv_tutari)}))
    tolerans = KURUS * max(1, len(fatura.kalemler))
    # Satır KDV toplamı yalnız her kalemde KDV bilgisi varsa karşılaştırılır: kalemlere vergi yazmayan faturada (UBL'de
    # seçmeli) satır toplamı sıfırdır; bu "tutmuyor" değil "bilinmiyor"dur (gerçek pakette 5 fatura).
    kalemlerde_kdv_var = bool(fatura.kalemler) and all(k.kdv_orani is not None for k in fatura.kalemler)
    if kalemlerde_kdv_var and abs(kdv_satir_toplami - t.kdv) > tolerans:
        uyarilar.append(Uyari("kdv_toplami_tutmuyor", "uyari", {"satirlar": str(kdv_satir_toplami), "belge": str(t.kdv)}))

    for ad, taraf in (("satici", fatura.satici), ("alici", fatura.alici)):
        if not taraf.kimlik:
            uyarilar.append(Uyari(f"{ad}_kimlik_yok", "hata"))
        elif taraf.kimlik_turu is None:
            uyarilar.append(Uyari(f"{ad}_kimlik_gecersiz", "uyari", {"kimlik": taraf.kimlik}))

    if not _NUMARA.match(fatura.numara):
        uyarilar.append(Uyari("numara_bicimi", "uyari", {"numara": fatura.numara}))
    if fatura.para_birimi != "TRY":
        uyarilar.append(Uyari("para_birimi_try_degil", "bilgi", {"para_birimi": fatura.para_birimi}))
        k = fatura.kur  # T-16: kur olmadan TL kaydı önerilmez (oneri/doviz.py aynı koşullara bakar)
        if k is None:
            uyarilar.append(Uyari("kur_yok", "uyari", {"para_birimi": fatura.para_birimi}))
        elif k.kaynak_para != fatura.para_birimi or k.hedef_para != "TRY" or k.oran <= 0:
            uyarilar.append(Uyari("kur_gecersiz", "uyari", {"kaynak": k.kaynak_para, "hedef": k.hedef_para, "oran": str(k.oran)}))
    if fatura.tur == "TEVKIFAT" and t.tevkifat == 0:
        uyarilar.append(Uyari("tevkifat_yok", "uyari"))
    if fatura.tur != "TEVKIFAT" and t.tevkifat > 0:
        uyarilar.append(Uyari("tevkifat_turu_degil", "bilgi", {"tur": fatura.tur}))
    return uyarilar
