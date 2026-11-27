-- 0009 · T-20 geçmiş yevmiye defteri: muhasebe programının defter dökümü yüklenir; okunan fişlerden mükellefin carileri öğrenilir
-- (cari_gecmisi: 120 / 320 alt hesabı başına temizlenmiş açıklama, ilk ve son görüldüğü tarih). Öneri motoru yeni faturada karşı
-- tarafı bunlarla da arar (oneri/cari_bulucu.py). Defterin kendisi saklanmaz; yüklemenin özeti saklanır, aynı defter (içerik parmak
-- izi) bir kez. Büro bazlı satır yalıtımı (0002 deseni). Göç yalnız ekler; veri taşımaz.

CREATE TABLE defter_yuklemeleri (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id             uuid NOT NULL REFERENCES burolar(id),
    mukellef_id         uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    icerik_parmak_izi   text NOT NULL,
    kaynak_dosya        text NOT NULL DEFAULT '',
    okuyucu             text NOT NULL,
    donem_basi          date NOT NULL,
    donem_sonu          date NOT NULL,
    fis_sayisi          integer NOT NULL,
    tutmayan_fis        integer NOT NULL,
    cari_hesap          integer NOT NULL,
    metin               integer NOT NULL,
    yuklendi            timestamptz NOT NULL DEFAULT now(),
    UNIQUE (mukellef_id, icerik_parmak_izi)
);

CREATE TABLE cari_gecmisi (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    kok             text NOT NULL CHECK (kok IN ('120', '320')),
    hesap_kodu      text NOT NULL,
    hesap_adi       text NOT NULL DEFAULT '',
    metin           text NOT NULL,
    ilk_tarih       date NOT NULL,
    son_tarih       date NOT NULL,
    UNIQUE (mukellef_id, hesap_kodu, metin)
);

ALTER TABLE defter_yuklemeleri ENABLE ROW LEVEL SECURITY;
ALTER TABLE defter_yuklemeleri FORCE  ROW LEVEL SECURITY;
ALTER TABLE cari_gecmisi ENABLE ROW LEVEL SECURITY;
ALTER TABLE cari_gecmisi FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON defter_yuklemeleri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
CREATE POLICY buro_yalitimi ON cari_gecmisi
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
