"""
Mizan içe aktarma (T-2) — bir mizan Excel'inden mükellefin düzenini öğrenmek.

Akış: excel_okuyucu.oku (biçim → satırlar) → hesap_plani.kur (kademeler, ana gruplar, toplamlar) → duzen (numaralandırma,
cari gruplama, KDV alt kodları, satış düzeni, maliyet seçeneği, giderler) + bankalar (102 hesapları, IBAN, POS) → bulgular
(tutarsızlıklar) → cozumle (hepsini tek JSON'da toplar) → api (POST /api/mizan/cozumle; MIZAN_ICE_AKTARMA kapalıyken 404).
Program başına okuyucu deseni: ilk okuyucu elimizdeki gerçek mizanın biçimi; yeni biçim yeni okuyucu, çözümleme ortak.
"""
