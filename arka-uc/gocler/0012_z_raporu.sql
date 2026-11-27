-- 0012 · Z raporu (iş listesi 6): yazar kasanın gün sonu raporu fotoğraftan okunur. Her yükleme z_raporlari'nda bir satır: fotoğraf,
-- okunan alanlar (müşavir düzeltebilir), okuma bilgisi (açı, güven, iki okuma), kontroller. Alanlar tamam ve kontroller tutunca Z raporu
-- belge olur (belgeler.tur 'z_raporu'; ETTN yerine cihaz + Z no anahtarı: aynı Z raporu ikinci kez belge olmaz) ve kayıt önerisi /
-- onay / dönem / aktarım hattına girer. Aynı fotoğraf (parmak izi) aynı mükellefe ikinci kez yüklenmez.
-- 🔴 belgeler.tur kısıtına 'z_raporu' eklendi (kısıt yeniden kuruldu): eski türler aynen geçerli, koruduğu şey (bilinmeyen tür girmez)
-- aynı; veri taşınmaz, silinmez. Büro bazlı satır yalıtımı.

ALTER TABLE belgeler DROP CONSTRAINT belgeler_tur_check;
ALTER TABLE belgeler ADD CONSTRAINT belgeler_tur_check CHECK (tur IN ('efatura', 'earsiv', 'z_raporu'));

CREATE TABLE z_raporlari (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    durum           text NOT NULL CHECK (durum IN ('eksik', 'tutmuyor', 'tutarli')),
    alanlar         jsonb NOT NULL,
    okuma           jsonb NOT NULL,
    kontroller      jsonb NOT NULL,
    gorsel          bytea NOT NULL,
    gorsel_turu     text NOT NULL,
    dosya_adi       text NOT NULL DEFAULT '',
    parmak_izi      text NOT NULL,
    belge_id        uuid REFERENCES belgeler(id) ON DELETE SET NULL,
    yukleyen        text NOT NULL,
    yuklendi        timestamptz NOT NULL DEFAULT now(),
    guncellendi     timestamptz NOT NULL DEFAULT now(),
    UNIQUE (mukellef_id, parmak_izi)
);
CREATE INDEX z_raporlari_mukellef ON z_raporlari (mukellef_id, yuklendi DESC);
CREATE UNIQUE INDEX z_raporlari_belge ON z_raporlari (belge_id) WHERE belge_id IS NOT NULL;

ALTER TABLE z_raporlari ENABLE ROW LEVEL SECURITY;
ALTER TABLE z_raporlari FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON z_raporlari
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
