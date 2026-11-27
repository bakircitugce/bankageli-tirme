-- 0010 · T-17 dönem, tarih ve ters kayıt (K-20). Kayıt üç tarih taşır: belge tarihi (belgeden), fiş (muhasebeleştirme) tarihi
-- (yeni), sisteme giriş zamanı (olusturuldu); ayrıca KDV dönemi (yeni; ayın ilk günü). T-17 öncesi kayıtlarda yeni alanlar boştur:
-- göç veri taşımaz, eski kayıt "bilinmiyor" gösterilir. Mükellefin kapanmış ayı: KDV'si beyan edilmiş son ay (o ay ve öncesi
-- kapalı); kapanmış aya kayıt yazılmaz, program tarihi kendiliğinden kaydırmaz, insana sorar. Dönem açma / kapama olayları ayrı
-- tabloda (kim, ne zaman, gerekçe).
-- Onaylanan kayıt silinmez ve yerinde değiştirilmez: düzeltme ters kayıtla (borç / alacak ters), aslına bağlı (asil_kayit_id),
-- asıl "ters_cevrildi" olur; istenirse belge yeniden onaya gider ve doğru yeni kayıt aynı belgeye bağlanır.
-- 🔴 Bu yüzden 0006'daki "belge başına tek kayıt" kısıtı DARALTILIR: "belge başına tek GEÇERLİ olağan kayıt" (kısmi tekil
-- dizin). Veri taşınmaz, silinmez; eski kısıtın yaptığı ama yanlış olan tek şey — onaylı kaydı yerinde değiştirmeye zorlamak —
-- kalkar. Bir kayıt yalnız bir kez ters çevrilir. Büro bazlı satır yalıtımı (0002 deseni).

ALTER TABLE kayitlar ADD COLUMN fis_tarihi     date;
ALTER TABLE kayitlar ADD COLUMN kdv_donemi     date CHECK (kdv_donemi IS NULL OR EXTRACT(DAY FROM kdv_donemi) = 1);
ALTER TABLE kayitlar ADD COLUMN tur            text NOT NULL DEFAULT 'olagan' CHECK (tur IN ('olagan', 'ters'));
ALTER TABLE kayitlar ADD COLUMN asil_kayit_id  uuid REFERENCES kayitlar(id);
ALTER TABLE kayitlar ADD COLUMN durum          text NOT NULL DEFAULT 'gecerli' CHECK (durum IN ('gecerli', 'ters_cevrildi'));
ALTER TABLE kayitlar ADD COLUMN ters_ceviren   text NOT NULL DEFAULT '';
ALTER TABLE kayitlar ADD COLUMN ters_cevrilme  timestamptz;
ALTER TABLE kayitlar ADD COLUMN gerekce        text NOT NULL DEFAULT '';
ALTER TABLE kayitlar ADD COLUMN kdv_duzeltmesi boolean NOT NULL DEFAULT false;
ALTER TABLE kayitlar ADD CONSTRAINT kayitlar_ters_asli CHECK ((tur = 'ters') = (asil_kayit_id IS NOT NULL));
ALTER TABLE kayitlar DROP CONSTRAINT kayitlar_belge_id_key;
CREATE UNIQUE INDEX kayitlar_belge_gecerli ON kayitlar (belge_id) WHERE tur = 'olagan' AND durum = 'gecerli';
CREATE UNIQUE INDEX kayitlar_tek_ters ON kayitlar (asil_kayit_id) WHERE tur = 'ters';
CREATE INDEX kayitlar_belge ON kayitlar (belge_id);

ALTER TABLE mukellefler ADD COLUMN kapanmis_ay date CHECK (kapanmis_ay IS NULL OR EXTRACT(DAY FROM kapanmis_ay) = 1);

CREATE TABLE donem_olaylari (
    id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id      uuid NOT NULL REFERENCES burolar(id),
    mukellef_id  uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    islem        text NOT NULL CHECK (islem IN ('kapat', 'ac')),
    onceki_ay    date,
    yeni_ay      date,
    kim          text NOT NULL,
    gerekce      text NOT NULL DEFAULT '',
    zaman        timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX donem_olaylari_mukellef ON donem_olaylari (mukellef_id, zaman DESC);

ALTER TABLE donem_olaylari ENABLE ROW LEVEL SECURITY;
ALTER TABLE donem_olaylari FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON donem_olaylari
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
