-- 0004 · T-4 belgeler: mükellefe bağlı e-fatura / e-arşiv kayıtları. Özet sütunlar listeleme için, tamamı icerik (jsonb;
-- tutarlar metin). Aynı mükellefte aynı ETTN bir kez (mükerrer yükleme eklenmez). Büro bazlı satır yalıtımı (0002 deseni).
-- Göç yalnız ekler; veri taşımaz.

CREATE TABLE belgeler (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id             uuid NOT NULL REFERENCES burolar(id),
    mukellef_id         uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    tur                 text NOT NULL CHECK (tur IN ('efatura', 'earsiv')),
    yon                 text NOT NULL CHECK (yon IN ('gelen', 'giden')),
    ettn                text NOT NULL,
    numara              text NOT NULL,
    fatura_turu         text NOT NULL DEFAULT '',
    tarih               date NOT NULL,
    karsi_taraf_kimlik  text NOT NULL DEFAULT '',
    karsi_taraf_unvan   text NOT NULL DEFAULT '',
    para_birimi         text NOT NULL DEFAULT 'TRY',
    odenecek            numeric(18, 2) NOT NULL,
    kdv                 numeric(18, 2) NOT NULL,
    tutarli             boolean NOT NULL,
    uyari_sayisi        integer NOT NULL DEFAULT 0,
    icerik              jsonb NOT NULL,
    kaynak_dosya        text NOT NULL DEFAULT '',
    yuklendi            timestamptz NOT NULL DEFAULT now(),
    UNIQUE (mukellef_id, ettn)
);
CREATE INDEX belgeler_mukellef_tarih ON belgeler (mukellef_id, tarih DESC);

ALTER TABLE belgeler ENABLE ROW LEVEL SECURITY;
ALTER TABLE belgeler FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON belgeler
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
