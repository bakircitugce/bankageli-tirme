-- 0006 · T-7 onay kuyruğu: onaylanan kayıtlar (fişler; programa aktarım T-8 bunları okur), karşı taraf → cari eşlemeleri
-- (onay ve düzeltmeden öğrenilir, motor yeni cari açmadan önce buna bakar) ve öneride erteleme damgası ("sonra").
-- Büro bazlı satır yalıtımı (0002 deseni). Göç yalnız ekler; veri taşımaz.

CREATE TABLE kayitlar (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    belge_id        uuid NOT NULL UNIQUE REFERENCES belgeler(id) ON DELETE CASCADE,
    oneri_id        uuid REFERENCES kayit_onerileri(id) ON DELETE SET NULL,
    karar           text NOT NULL CHECK (karar IN ('onay', 'duzeltme')),
    satirlar        jsonb NOT NULL,
    onaylayan       text NOT NULL,
    olusturuldu     timestamptz NOT NULL DEFAULT now(),
    aktarim_durumu  text NOT NULL DEFAULT 'bekliyor' CHECK (aktarim_durumu IN ('bekliyor', 'aktarildi', 'hata'))
);
CREATE INDEX kayitlar_mukellef_aktarim ON kayitlar (mukellef_id, aktarim_durumu);

CREATE TABLE cari_eslesmeleri (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id             uuid NOT NULL REFERENCES burolar(id),
    mukellef_id         uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    karsi_taraf_kimlik  text NOT NULL,
    kok                 text NOT NULL CHECK (kok IN ('120', '320')),
    hesap_kodu          text NOT NULL,
    hesap_adi           text NOT NULL DEFAULT '',
    kaynak              text NOT NULL CHECK (kaynak IN ('onay', 'duzeltme')),
    guncellendi         timestamptz NOT NULL DEFAULT now(),
    UNIQUE (mukellef_id, karsi_taraf_kimlik, kok)
);

ALTER TABLE kayit_onerileri ADD COLUMN ertelendi timestamptz;

ALTER TABLE kayitlar ENABLE ROW LEVEL SECURITY;
ALTER TABLE kayitlar FORCE  ROW LEVEL SECURITY;
ALTER TABLE cari_eslesmeleri ENABLE ROW LEVEL SECURITY;
ALTER TABLE cari_eslesmeleri FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON kayitlar
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
CREATE POLICY buro_yalitimi ON cari_eslesmeleri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
