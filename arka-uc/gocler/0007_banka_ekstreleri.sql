-- 0007 · T-5 banka ekstreleri: mükellefe yüklenen ekstre (hesap kimliği, dönem, açılış/kapanış, uyarılar) ve hareketleri
-- (işaretli tutar: + giriş, − çıkış; işlem sonrası bakiye varsa). Aynı döküm ikinci kez eklenmez (içerik parmak izi); aynı hareket
-- iki dökümde de varsa ikincisi eklenmez (hareket parmak izi). 102 hesabı IBAN'dan eşleşir, eşleşmezse boş kalır ve elle atanır.
-- eslesme_durumu T-9 (belge ↔ hareket eşleştirme) için. Büro bazlı satır yalıtımı (0002 deseni). Göç yalnız ekler.

CREATE TABLE ekstreler (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    hesap_kodu      text NOT NULL DEFAULT '',
    hesap_adi       text NOT NULL DEFAULT '',
    eslesme_yolu    text NOT NULL DEFAULT '' CHECK (eslesme_yolu IN ('', 'iban', 'iban_maskeli', 'banka', 'elle')),
    banka           text NOT NULL DEFAULT '',
    iban            text NOT NULL DEFAULT '',
    hesap_no        text NOT NULL DEFAULT '',
    para_birimi     text NOT NULL DEFAULT 'TRY',
    donem_basi      date NOT NULL,
    donem_sonu      date NOT NULL,
    acilis          numeric(18, 2),
    kapanis         numeric(18, 2),
    hareket_sayisi  integer NOT NULL DEFAULT 0,
    borc_toplami    numeric(18, 2) NOT NULL DEFAULT 0,
    alacak_toplami  numeric(18, 2) NOT NULL DEFAULT 0,
    tutarli         boolean NOT NULL,
    uyarilar        jsonb NOT NULL DEFAULT '[]'::jsonb,
    okuyucu         text NOT NULL,
    bicim           text NOT NULL,
    kaynak_dosya    text NOT NULL DEFAULT '',
    parmak_izi      text NOT NULL,
    yuklendi        timestamptz NOT NULL DEFAULT now(),
    UNIQUE (mukellef_id, parmak_izi)
);
CREATE INDEX ekstreler_mukellef_donem ON ekstreler (mukellef_id, donem_sonu DESC);

CREATE TABLE ekstre_hareketleri (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    ekstre_id       uuid NOT NULL REFERENCES ekstreler(id) ON DELETE CASCADE,
    sira            integer NOT NULL,
    islem_tarihi    date NOT NULL,
    valor           date,
    aciklama        text NOT NULL DEFAULT '',
    referans        text NOT NULL DEFAULT '',
    tutar           numeric(18, 2) NOT NULL,
    bakiye          numeric(18, 2),
    parmak_izi      text NOT NULL,
    eslesme_durumu  text NOT NULL DEFAULT 'bekliyor' CHECK (eslesme_durumu IN ('bekliyor', 'eslesti', 'elle', 'yok')),
    UNIQUE (mukellef_id, parmak_izi)
);
CREATE INDEX ekstre_hareketleri_ekstre ON ekstre_hareketleri (ekstre_id, sira);
CREATE INDEX ekstre_hareketleri_mukellef_tarih ON ekstre_hareketleri (mukellef_id, islem_tarihi);

ALTER TABLE ekstreler ENABLE ROW LEVEL SECURITY;
ALTER TABLE ekstreler FORCE  ROW LEVEL SECURITY;
ALTER TABLE ekstre_hareketleri ENABLE ROW LEVEL SECURITY;
ALTER TABLE ekstre_hareketleri FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON ekstreler
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
CREATE POLICY buro_yalitimi ON ekstre_hareketleri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
