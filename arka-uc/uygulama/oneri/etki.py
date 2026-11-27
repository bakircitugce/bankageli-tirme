"""
Nedenlerin güvene etkisi (K-7, K-8) — motorun her kodlu nedeni güveni bu kadar değiştirir; ekran etkiyi nedenin yanında gösterir.
Motor.py'den ayrıldı (T-28, motor 300 satırı geçmesin); değerler aynı. Motor ETKI'yi yeniden dışa verir (testler oradan alır).
"""

from __future__ import annotations

from decimal import Decimal

ETKI = {
    "cari_eslesti": Decimal("0"), "cari_benzer": Decimal("-0.10"), "cari_yeni": Decimal("-0.25"), "plan_yok": Decimal("-0.20"),
    "hesap_kural": Decimal("0"), "hesap_kelime": Decimal("-0.10"), "hesap_varsayilan": Decimal("-0.25"), "hesap_ust": Decimal("-0.10"),
    "kdv_ust": Decimal("-0.05"), "ikili_duzen": Decimal("-0.05"), "diger_vergi_maliyete": Decimal("-0.10"), "satis_iskontosu": Decimal("0"),
    "tevkifat": Decimal("0"), "belge_uyarisi": Decimal("-0.10"), "belge_hatasi": Decimal("-0.40"), "mukerrer_suphesi": Decimal("-0.30"),
    "cari_onceki_kayit": Decimal("0"),  # T-7: müşavirin onayladığı kayıttan bilinen cari; yeni cari cezası yok
    "cari_bankada": Decimal("0"),  # T-9 c: banka hareketinde müşavirin elle açtığı cari, adı unvana güçlü benziyor (cari_bulucu.py)
    "cari_kodu_belirsiz": Decimal("-0.05"),  # T-25: mizan eksik ya da eski — önerilen yeni cari kodu programda dolu olabilir
    # T-20: cari geçmiş defterdeki açıklamalardan (cari_bulucu.py); güçlü (≥ 0,85) ad eşleşmesi gibi, zayıfı benzerden az ceza alır
    "cari_gecmis": Decimal("0"), "cari_gecmis_benzer": Decimal("-0.05"),
    # T-22: satıcının geçmiş defterdeki alış hesabı (hesap_gecmisi.py): ≥ 3 fiş ve ≥ %80'i aynı hesapta → güçlü (ölçüm: 34'te 33 doğru);
    # 2 fiş ya da %60–79 → zayıf, güven ortaya iner (ölçüm: 5'te 3 doğru)
    "hesap_gecmis": Decimal("0"), "hesap_gecmis_zayif": Decimal("-0.15"),
    "donem_disi": Decimal("-0.05"), "tarih_gelecek": Decimal("-0.10"), "kural_golge": Decimal("0"), "iade_v1_yok": Decimal("-1"),
    # Gerçek faturalardan (15.11.2026): ödenecek tutardaki yuvarlama farkı ana satıra yazılır; küçük belirsizlik (kdv_ust, ikili_duzen sınıfı).
    # Dövizli fatura kur olmadan TL kaydına çevrilemez: öneri yok (iade gibi).
    "yuvarlama_farki": Decimal("-0.05"), "doviz_v1_yok": Decimal("-1"),
    # T-16 (bayrak DOVIZLI_ONERI): faturadaki kurla TL'ye çevrilen kayıt orta güvende başlar (kur yöntemi müşavirin onayını ister);
    # matrah farktan bulunduğu için doğrudan çevrilenle aradaki fark ayrıca söylenir. Kur yoksa öneri yok.
    "doviz_kur": Decimal("-0.10"), "doviz_yuvarlama": Decimal("-0.05"), "doviz_kur_yok": Decimal("-1"),
    # T-16 b (K-37): TL tutarlar ödenecekten geriye kuruldu (bilgi) / kalan kuruş matraha / K-37 yolu kullanılamadı, eski yol (nedeniyle)
    # T-16 c (K-41): kur faturada yoktu, müşavir girdi
    # T-23 (K-30 a; bayrak IADE_ONERISI): iade kalıbı (satıştan / alıştan; güven orta başlar, ayrıca tavan) / iade kırılımı planda yok / iade edilen fatura
    # T-21 c (2) (K-40): aynı gün hem Z raporu hem satış faturası — mükerrer satış olabilir, tutar düşülmez (müşavirin cevabı), uyarı sayılır
    "ayni_gun_z_fatura": Decimal("-0.05"),
    "iade_satistan": Decimal("-0.10"), "iade_alistan": Decimal("-0.10"), "iade_hesap_yok": Decimal("-0.15"), "iade_referans": Decimal("0"),
    "doviz_geriye": Decimal("0"), "doviz_kalan": Decimal("-0.02"), "doviz_tutar_tutar": Decimal("-0.05"), "doviz_kur_elle": Decimal("-0.05"),
    # T-26 (bayrak TEVKIFAT_TABLOSU): tevkifat tablosu kullanıldı (bilgi) / tabloda karşılığı olmayan parça var (K-36 c: güven düşer, eskiden 0)
    "tevkifat_tablo": Decimal("0"), "tevkifat_matrah": Decimal("0"), "tevkifat_tablo_yok": Decimal("-0.30"), "tevkifat_ikili": Decimal("-0.05"),
    # T-26 b (K-61; bayrak TEVKIFAT_OGRENME): tablonun bu hesapları müşavirin onayından / geçmiş defterden öğrenildi (bilgi; adlardan gelenle aynı)
    "tevkifat_onaydan": Decimal("0"), "tevkifat_defterden": Decimal("0"),
    # T-27 b (K-62; bayrak VERGI_OGRENME): KDV dışı vergi tür başına onaydan öğrenilen hesaba ayrı satırda (bilgi)
    "vergi_onaydan": Decimal("0"),
    "oiv_ayri": Decimal("0"), "oiv_hesap_yok": Decimal("-0.10"),
    # T-28 (K-48; bayrak SEKTOR_SINIFLANDIRMA): kalem mükellefin faaliyet konusunda → mal (kelime gibi) / tanınmayan kalem sektörün varsayılanı
    "hesap_sektor": Decimal("-0.10"), "hesap_sektor_varsayilan": Decimal("-0.25"),
    # T-29 (K-49; bayrak SABIT_KIYMET): sabit kıymet önerisi (üç şart bilinmiyor; ayrıca güven tavanı) / birim sınırın altında, toplam üstünde
    # (takım mı?) / yılın sınırı ayarda yok; sınırın altındaki demirbaş gidere (küçük demirbaş hesabı var / yok)
    "sabit_kiymet": Decimal("-0.15"), "sabit_kiymet_takim": Decimal("-0.20"), "sabit_kiymet_sinir_yok": Decimal("-0.20"),
    "demirbas_gider": Decimal("-0.05"), "demirbas_gider_hesap_yok": Decimal("-0.15"),  # T-27 (K-38): özel iletişim vergisi ayrı satır, 689'un kırılımı (yoksa yeni hesap)
    # T-36 (K-67): satış orana uyan alt hesaba yazılamadı — üst hesap (alt hesap seçilmeli: hesap_ust gibi) / planda tek oran yazmayan 600
    # yaprağı (büyük olasılıkla doğru hesap; kdv_ust sınıfı) / birden çok oran yazmayan yaprak, en çok kullanılan seçildi
    "satis_ust": Decimal("-0.10"), "satis_oransiz": Decimal("-0.05"), "satis_oransiz_coklu": Decimal("-0.10"),
}
