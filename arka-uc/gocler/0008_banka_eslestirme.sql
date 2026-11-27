-- 0008 · T-9 banka eşleştirme: ekstre hareketi başına bir eşleşme önerisi — fatura (bir ya da birden çok belge: toplu ödeme),
-- POS tahsilatı, banka gideri, kendi hesapları arası transfer ya da "yok" (nedeniyle). Müşavir onaylar / reddeder / elle bağlar.
-- Bir belge aynı anda iki hareketle eşleşemez: motor çakışanı "paylaşılan" diye insana düşürür (Parity dersi).
-- oneri_seviye / oneri_karari: motorun önerisine müşavirin verdiği hüküm (onay · red). Satır sonradan elle değişse de kalır;
-- kalibrasyon bundan sayılır (K-8): reddedilip elle bağlanan öneri "ıska" olarak sayımda durur.
-- Büro bazlı satır yalıtımı (0002 deseni). Göç yalnız ekler.

CREATE TABLE banka_eslesmeleri (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    hareket_id      uuid NOT NULL UNIQUE REFERENCES ekstre_hareketleri(id) ON DELETE CASCADE,
    tur             text NOT NULL CHECK (tur IN ('fatura', 'pos', 'banka_gideri', 'transfer', 'yok')),
    belge_ids       jsonb NOT NULL DEFAULT '[]'::jsonb,
    guven           numeric(4, 3) NOT NULL,
    seviye          text NOT NULL CHECK (seviye IN ('yuksek', 'orta', 'dusuk')),
    nedenler        jsonb NOT NULL DEFAULT '[]'::jsonb,
    durum           text NOT NULL DEFAULT 'oneri' CHECK (durum IN ('oneri', 'onaylandi', 'reddedildi', 'elle')),
    motor_surumu    text NOT NULL,
    olusturuldu     timestamptz NOT NULL DEFAULT now(),
    karar_veren     text NOT NULL DEFAULT '',
    karar_zamani    timestamptz,
    oneri_seviye    text CHECK (oneri_seviye IN ('yuksek', 'orta', 'dusuk')),
    oneri_karari    text CHECK (oneri_karari IN ('onay', 'red'))
);
CREATE INDEX banka_eslesmeleri_mukellef_durum ON banka_eslesmeleri (mukellef_id, durum);

ALTER TABLE banka_eslesmeleri ENABLE ROW LEVEL SECURITY;
ALTER TABLE banka_eslesmeleri FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON banka_eslesmeleri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
