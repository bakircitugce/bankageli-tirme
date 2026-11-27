-- 0002 · Büro, mükellef, mükellef düzeni (mizandan), hesap planı, araç kartı, NACE referansı, denetim kaydı (T-3).
-- Kuruma ait veri tutan her tablo satır bazlı yalıtım taşır (AGENTS kural 19): istek `constat.buro_id` ayarını kurar
-- (uygulama/yalitim.py); ayar yokken hiçbir satır görünmez (fail-closed). FORCE ile tablo sahibi de politikaya tabidir
-- (süper kullanıcı değil; pilotta sınırlı uygulama hesabı gelir, T-12).
-- Denetim kaydı yalnız eklenir: tetikleyici güncellemeyi ve silmeyi engeller.

CREATE TABLE burolar (
    id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    ad          text        NOT NULL,
    olusturuldu timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE mukellefler (
    id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id     uuid        NOT NULL REFERENCES burolar(id),
    unvan       text        NOT NULL,
    vkn         text        NOT NULL,                       -- 10 haneli VKN ya da 11 haneli TCKN (uygulama/kimlik.py doğrular)
    nace_kodu   text,                                       -- xx.xx.xx; meslek ve sektör buradan türetilir (nace_meslek)
    defter_tipi text        CHECK (defter_tipi IN ('bilanco', 'isletme', 'serbest_meslek')),
    program     text        NOT NULL DEFAULT '',            -- büronun muhasebe programı (Luca, Logo, Mikro, Zirve …)
    notlar      text        NOT NULL DEFAULT '',
    olusturuldu timestamptz NOT NULL DEFAULT now(),
    guncellendi timestamptz NOT NULL DEFAULT now(),
    UNIQUE (buro_id, vkn)
);

CREATE TABLE mukellef_duzenleri (
    mukellef_id      uuid        PRIMARY KEY REFERENCES mukellefler(id) ON DELETE CASCADE,
    buro_id          uuid        NOT NULL REFERENCES burolar(id),
    kaynak_dosya     text        NOT NULL DEFAULT '',
    isletme          text        NOT NULL DEFAULT '',
    donem            text        NOT NULL DEFAULT '',
    baslangic        date,
    bitis            date,
    maliyet_secenegi text        NOT NULL DEFAULT 'yok',
    kayit_sayisi     integer     NOT NULL DEFAULT 0,
    tutuyor          boolean     NOT NULL DEFAULT false,
    cozum            jsonb       NOT NULL,                  -- mizan/cozumle.py gövdesi olduğu gibi
    yuklendi         timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE mukellef_hesaplari (
    mukellef_id     uuid          NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    buro_id         uuid          NOT NULL REFERENCES burolar(id),
    kod             text          NOT NULL,
    ad              text          NOT NULL DEFAULT '',
    kademe          text          NOT NULL,                 -- sinif · grup · hesap · alt
    derinlik        integer       NOT NULL DEFAULT 0,
    ust             text,
    yaprak          boolean       NOT NULL,
    para_birimi     text,
    borc            numeric(18,2) NOT NULL DEFAULT 0,
    alacak          numeric(18,2) NOT NULL DEFAULT 0,
    borc_bakiyesi   numeric(18,2) NOT NULL DEFAULT 0,
    alacak_bakiyesi numeric(18,2) NOT NULL DEFAULT 0,
    PRIMARY KEY (mukellef_id, kod)
);

CREATE TABLE arac_kartlari (
    id          uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    mukellef_id uuid        NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    buro_id     uuid        NOT NULL REFERENCES burolar(id),
    plaka       text        NOT NULL,                       -- boşluksuz büyük harf (34ABC123)
    tur         text        NOT NULL CHECK (tur IN ('binek', 'ticari')),
    aciklama    text        NOT NULL DEFAULT '',
    olusturuldu timestamptz NOT NULL DEFAULT now(),
    UNIQUE (mukellef_id, plaka)
);

-- NACE referansı (veri/referans; python -m uygulama.nace.yukle). Kuruma ait değil, yalıtım yok.
CREATE TABLE nace_kodlari (
    kod   text PRIMARY KEY,
    tanim text NOT NULL,
    surum text NOT NULL DEFAULT ''
);

CREATE TABLE meslekler (
    meslek_kodu  text PRIMARY KEY,
    meslek_tanim text NOT NULL,
    sektor_kodu  text NOT NULL,
    sektor_tanim text NOT NULL
);

CREATE TABLE nace_meslek (
    nace_kodu   text PRIMARY KEY,
    meslek_kodu text NOT NULL REFERENCES meslekler(meslek_kodu),
    nace_tanim  text NOT NULL DEFAULT ''
);

CREATE TABLE denetim_kaydi (
    id      bigserial   PRIMARY KEY,
    zaman   timestamptz NOT NULL DEFAULT now(),
    buro_id uuid,
    kim     text        NOT NULL,
    islem   text        NOT NULL,
    hedef   text        NOT NULL,
    ayrinti jsonb       NOT NULL DEFAULT '{}'::jsonb
);

CREATE FUNCTION denetim_degismez() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'denetim kaydı değiştirilemez ve silinemez';
END
$$;

CREATE TRIGGER denetim_degismez BEFORE UPDATE OR DELETE ON denetim_kaydi
    FOR EACH ROW EXECUTE FUNCTION denetim_degismez();

-- Satır bazlı yalıtım: istek bağlamındaki büro dışındaki satırlar görünmez, yazılamaz.
ALTER TABLE mukellefler         ENABLE ROW LEVEL SECURITY;
ALTER TABLE mukellefler         FORCE  ROW LEVEL SECURITY;
ALTER TABLE mukellef_duzenleri  ENABLE ROW LEVEL SECURITY;
ALTER TABLE mukellef_duzenleri  FORCE  ROW LEVEL SECURITY;
ALTER TABLE mukellef_hesaplari  ENABLE ROW LEVEL SECURITY;
ALTER TABLE mukellef_hesaplari  FORCE  ROW LEVEL SECURITY;
ALTER TABLE arac_kartlari       ENABLE ROW LEVEL SECURITY;
ALTER TABLE arac_kartlari       FORCE  ROW LEVEL SECURITY;

CREATE POLICY buro_yalitimi ON mukellefler
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
CREATE POLICY buro_yalitimi ON mukellef_duzenleri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
CREATE POLICY buro_yalitimi ON mukellef_hesaplari
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
CREATE POLICY buro_yalitimi ON arac_kartlari
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);

CREATE INDEX mukellefler_buro ON mukellefler (buro_id, unvan);
CREATE INDEX mukellef_hesaplari_kok ON mukellef_hesaplari (mukellef_id, yaprak, kod);
CREATE INDEX nace_kodlari_tanim ON nace_kodlari (lower(tanim));
