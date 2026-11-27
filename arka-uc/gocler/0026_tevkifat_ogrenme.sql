-- 0026 · T-26 b tevkifat tablosunun öğrenilmesi (K-36 a, d; K-46; K-61). defter_tevkifat_izleri: geçmiş yevmiye defterinin TUTARLI
-- tevkifatlı fişlerinden (defter/tevkifat_ogrenme.py) rol + anahtar → hesap: 360 kırılımı orana göre, "sorumlu sıfatıyla" 191 KDV oranına
-- göre, satışta tevkifatlı satış / hesaplanan KDV orana göre ve izleme çifti. Fiş başına bir satır; aynı fiş iki kez sayılmaz: anahtar
-- içerikten (rol, anahtar, hesap, fiş tarihi, fişin tevkifat tutarı) — madde numarası programın yeniden numaralandırmasıyla değişebilir.
-- Öneri motoru çoğunluğu kullanır, eşitlikte hiçbirini (oneri/tevkifat_ogrenme.py). Müşavirin onayından öğrenme için tablo yok: onaylanan
-- kayıtlardan (kayitlar) okunur; ters çevrilen kayıt geçerli olmadığı için kendiliğinden düşer. Büro bazlı satır yalıtımı (0002 deseni).
-- Göç yalnız ekler; veri taşımaz.

CREATE TABLE defter_tevkifat_izleri (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    rol             text NOT NULL CHECK (rol IN ('kesinti', 'sorumlu', 'satis', 'hesaplanan', 'izleme_alacak', 'izleme_borc')),
    anahtar         text NOT NULL,
    hesap_kodu      text NOT NULL,
    hesap_adi       text NOT NULL DEFAULT '',
    fis_tarihi      date NOT NULL,
    tutar           numeric(18, 2) NOT NULL CHECK (tutar > 0),
    UNIQUE (mukellef_id, rol, anahtar, hesap_kodu, fis_tarihi, tutar)
);

ALTER TABLE defter_tevkifat_izleri ENABLE ROW LEVEL SECURITY;
ALTER TABLE defter_tevkifat_izleri FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON defter_tevkifat_izleri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
