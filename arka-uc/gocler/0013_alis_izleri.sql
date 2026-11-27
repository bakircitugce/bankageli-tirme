-- 0013 · T-22 alışta mal / gider ayrımı: geçmiş yevmiye defterinin alış fişlerinden satıcı carisi → alışın yazıldığı hesap
-- (alis_izleri: alış fişi başına bir satır; defter/alis_ogrenme.py). Öneri motoru carisi bulunan satıcının yeni faturasında baskın
-- hesabı önerir (oneri/hesap_gecmisi.py). Aynı fiş iki kez sayılmaz: anahtar içerikten (cari, hesap, fiş tarihi, tutar) — madde
-- numarası programın yeniden numaralandırmasıyla değişebilir. Büro bazlı satır yalıtımı (0002 deseni). Göç yalnız ekler; veri taşımaz.

CREATE TABLE alis_izleri (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    cari_kodu       text NOT NULL,
    hesap_kodu      text NOT NULL,
    hesap_adi       text NOT NULL DEFAULT '',
    fis_tarihi      date NOT NULL,
    tutar           numeric(18, 2) NOT NULL CHECK (tutar > 0),
    UNIQUE (mukellef_id, cari_kodu, hesap_kodu, fis_tarihi, tutar)
);

ALTER TABLE alis_izleri ENABLE ROW LEVEL SECURITY;
ALTER TABLE alis_izleri FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON alis_izleri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
