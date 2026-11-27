-- 0011 · T-8 aktarım sürücüsü #1 — Luca Excel fiş aktarım dosyası. Onaylanan kayıtlar (olağan ve ters; fiş tarihi olanlar, T-17)
-- mükellef başına bir aktarım dosyasına girer; dosya veritabanında saklanır (yeniden indirilebilir), parmak iziyle. Durum: hazır →
-- (müşavir Luca'ya aldığını onaylar) aktarıldı · ya da iptal (hazırken; kayıtlar serbest kalır, sonraki dosyaya girer). Bir kayıt
-- aynı anda yalnız bir etkin aktarımda olur (kısmi tekil dizin). Aktarıldı denince kayıtların aktarim_durumu "aktarildi" olur;
-- aktarılmış kayıt düzeltilecekse ters kayıt yazılır ve sonraki dosyayla gider (K-20). Büro bazlı satır yalıtımı. Göç yalnız ekler.

CREATE TABLE aktarimlar (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    program         text NOT NULL DEFAULT 'luca' CHECK (program IN ('luca')),
    durum           text NOT NULL DEFAULT 'hazir' CHECK (durum IN ('hazir', 'aktarildi', 'iptal')),
    kayit_sayisi    integer NOT NULL,
    satir_sayisi    integer NOT NULL,
    borc_toplami    numeric(18, 2) NOT NULL,
    alacak_toplami  numeric(18, 2) NOT NULL,
    ilk_fis_tarihi  date NOT NULL,
    son_fis_tarihi  date NOT NULL,
    dosya           bytea NOT NULL,
    dosya_adi       text NOT NULL,
    parmak_izi      text NOT NULL,
    hazirlayan      text NOT NULL,
    hazirlandi      timestamptz NOT NULL DEFAULT now(),
    karar_veren     text NOT NULL DEFAULT '',
    karar_zamani    timestamptz,
    gerekce         text NOT NULL DEFAULT ''
);
CREATE INDEX aktarimlar_mukellef ON aktarimlar (mukellef_id, hazirlandi DESC);

CREATE TABLE aktarim_kayitlari (
    aktarim_id  uuid NOT NULL REFERENCES aktarimlar(id) ON DELETE CASCADE,
    kayit_id    uuid NOT NULL REFERENCES kayitlar(id),
    buro_id     uuid NOT NULL REFERENCES burolar(id),
    etkin       boolean NOT NULL DEFAULT true,
    PRIMARY KEY (aktarim_id, kayit_id)
);
CREATE UNIQUE INDEX aktarim_kayitlari_tek_etkin ON aktarim_kayitlari (kayit_id) WHERE etkin;

ALTER TABLE aktarimlar ENABLE ROW LEVEL SECURITY;
ALTER TABLE aktarimlar FORCE  ROW LEVEL SECURITY;
ALTER TABLE aktarim_kayitlari ENABLE ROW LEVEL SECURITY;
ALTER TABLE aktarim_kayitlari FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON aktarimlar
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
CREATE POLICY buro_yalitimi ON aktarim_kayitlari
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
