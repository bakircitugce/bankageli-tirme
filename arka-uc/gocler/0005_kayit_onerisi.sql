-- 0005 · T-6 kayıt önerisi: öğrenen kurallar ve belge başına öneri. Büro bazlı satır yalıtımı (0002 deseni). Göç yalnız ekler.
-- kayit_kurallari: "bu mükellefte, bu karşı taraftan, bu yönde, [bu kelime] → bu hesap"; gölge → etkin → kapalı (sayımlarla).
-- kayit_onerileri: belge başına bir öneri; satırlar/nedenler/kontroller jsonb (tutarlar metin); karar sütunları T-7 ile dolar.

CREATE TABLE kayit_kurallari (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id             uuid NOT NULL REFERENCES burolar(id),
    mukellef_id         uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    karsi_taraf_kimlik  text NOT NULL,
    yon                 text NOT NULL CHECK (yon IN ('gelen', 'giden')),
    kelime              text NOT NULL DEFAULT '',
    hesap_kodu          text NOT NULL,
    hesap_adi           text NOT NULL DEFAULT '',
    durum               text NOT NULL CHECK (durum IN ('golge', 'etkin', 'kapali')),
    kaynak              text NOT NULL CHECK (kaynak IN ('elle', 'onay', 'duzeltme')),
    dogru               integer NOT NULL DEFAULT 0,
    yanlis              integer NOT NULL DEFAULT 0,
    olusturan           text NOT NULL DEFAULT '',
    olusturuldu         timestamptz NOT NULL DEFAULT now(),
    guncellendi         timestamptz NOT NULL DEFAULT now(),
    UNIQUE (mukellef_id, karsi_taraf_kimlik, yon, kelime)
);

CREATE TABLE kayit_onerileri (
    id                  uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id             uuid NOT NULL REFERENCES burolar(id),
    mukellef_id         uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    belge_id            uuid NOT NULL UNIQUE REFERENCES belgeler(id) ON DELETE CASCADE,
    durum               text NOT NULL DEFAULT 'bekliyor' CHECK (durum IN ('bekliyor', 'onaylandi', 'duzeltildi', 'reddedildi', 'uygulanamaz')),
    uygulanabilir       boolean NOT NULL,
    guven               numeric(4, 3) NOT NULL,
    seviye              text NOT NULL CHECK (seviye IN ('yuksek', 'orta', 'dusuk')),
    kaynak              text NOT NULL,
    satirlar            jsonb NOT NULL,
    nedenler            jsonb NOT NULL,
    kontroller          jsonb NOT NULL,
    kural_id            uuid REFERENCES kayit_kurallari(id) ON DELETE SET NULL,
    golge_kural_id      uuid REFERENCES kayit_kurallari(id) ON DELETE SET NULL,
    golge_hesap         text NOT NULL DEFAULT '',
    motor_surumu        text NOT NULL,
    olusturuldu         timestamptz NOT NULL DEFAULT now(),
    karar_veren         text NOT NULL DEFAULT '',
    karar_zamani        timestamptz,
    karar_satirlari     jsonb
);
CREATE INDEX kayit_onerileri_mukellef_durum ON kayit_onerileri (mukellef_id, durum);

ALTER TABLE kayit_kurallari ENABLE ROW LEVEL SECURITY;
ALTER TABLE kayit_kurallari FORCE  ROW LEVEL SECURITY;
ALTER TABLE kayit_onerileri ENABLE ROW LEVEL SECURITY;
ALTER TABLE kayit_onerileri FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON kayit_kurallari
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
CREATE POLICY buro_yalitimi ON kayit_onerileri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
