-- 0014 · İş listesi 10 (T-9 b) banka hareketinin carisi. Eşleşmeye "cari" türü: faturası bulunmayan hareketin karşı tarafı açıklamadaki
-- addan bulunur (eslestirme/cari.py); cari_kodu / cari_adi önerilen cari hesabı (banka_eslesmeleri listesindeki hesap_kodu bankanın 102
-- hesabıdır, karışmasın diye ayrı ad). Ekstre hareketine "detay": bankanın ikinci açıklama sütunu (ör. İŞLEM ile birlikte AÇIKLAMA) —
-- mükerrer parmak izi değişmesin diye açıklamaya katılmaz. Göç yalnız ekler; veri taşımaz. 🔴 Tür kısıtı genişler ('cari'): 0012'deki
-- gibi kısıt kaldırılmaz, yalnız yeni değer eklenir (Mehmet'in notu bekliyor).

ALTER TABLE ekstre_hareketleri ADD COLUMN detay text NOT NULL DEFAULT '';
ALTER TABLE banka_eslesmeleri ADD COLUMN cari_kodu text NOT NULL DEFAULT '';
ALTER TABLE banka_eslesmeleri ADD COLUMN cari_adi text NOT NULL DEFAULT '';
ALTER TABLE banka_eslesmeleri DROP CONSTRAINT banka_eslesmeleri_tur_check;
ALTER TABLE banka_eslesmeleri ADD CONSTRAINT banka_eslesmeleri_tur_check CHECK (tur IN ('fatura', 'pos', 'banka_gideri', 'transfer', 'yok', 'cari'));
