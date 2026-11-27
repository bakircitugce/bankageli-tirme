-- 0027 · T-51 GİB görünümü (K-84): faturanın aslı ve görünüm şablonu. belgeler.asil: faturanın asıl XML'i (gzip), içindeki gömülü görünüm
-- şablonunun (XSLT) base64 metni boşaltılmış; şablon belge_sablonlari'nda büro başına bir kez durur (örnek pakette 192 faturada 44 şablon,
-- en yaygını 119 faturada). belgeler.sablon_ozeti: şablonun sha256 özeti. İkisi de boş olabilir: şablonsuz fatura, bayrak kapalıyken ya da
-- bu göçten önce yüklenen fatura — GİB görünümü yok, standart görünüm var; aynı dosya yeniden yüklenince eksik aslı tamamlanır.
-- Şablonu faturayı gönderen yazar (güvenilmez): uygulanırken dosya ve ağ erişimi kapalı, çıktısı temizlenir (efatura/gorunum.py).
-- Büro bazlı satır yalıtımı (0002 deseni). Göç yalnız ekler; veri taşımaz.

ALTER TABLE belgeler ADD COLUMN asil bytea, ADD COLUMN sablon_ozeti text CHECK (sablon_ozeti ~ '^[0-9a-f]{64}$');

CREATE TABLE belge_sablonlari (
    buro_id  uuid NOT NULL REFERENCES burolar(id),
    ozet     text NOT NULL CHECK (ozet ~ '^[0-9a-f]{64}$'),
    xslt     bytea NOT NULL,
    eklendi  timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (buro_id, ozet)
);

ALTER TABLE belge_sablonlari ENABLE ROW LEVEL SECURITY;
ALTER TABLE belge_sablonlari FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON belge_sablonlari
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
