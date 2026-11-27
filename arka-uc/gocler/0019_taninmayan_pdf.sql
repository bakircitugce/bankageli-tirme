-- 0019 · T-5 c (K-29) tanınmayan PDF ekstrelerin sayımı: hiçbir PDF okuyucusunun tanımadığı (ya da metin katmanı olmayan) ekstreler
-- bankaya göre sayılır; hangi bankanın PDF okuyucusunun önce yazılacağını rakam söyler. Aynı dosya bir kez sayılır (içerik parmak izi);
-- yeniden yüklenince deneme sayısı artar. Banka PDF'teki IBAN'dan ya da adından tahmin edilir (ekstre/pdf/banka_tahmini.py); bilinmiyorsa
-- boş. Yükleme isteği hata döndürüp geri alındığı için satır AYRI bağlantıyla yazılır (ekstre/api.py). Büro bazlı satır yalıtımı
-- (0002 deseni). Göç yalnız ekler; veri taşımaz.

CREATE TABLE ekstre_pdf_taninmayan (
    id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    parmak_izi      text NOT NULL,
    neden           text NOT NULL CHECK (neden IN ('pdf_taninmadi', 'pdf_metinsiz')),
    banka           text NOT NULL DEFAULT '',
    dosya_adi       text NOT NULL DEFAULT '',
    deneme          integer NOT NULL DEFAULT 1 CHECK (deneme >= 1),
    ilk_zaman       timestamptz NOT NULL DEFAULT now(),
    son_zaman       timestamptz NOT NULL DEFAULT now(),
    UNIQUE (mukellef_id, parmak_izi)
);

ALTER TABLE ekstre_pdf_taninmayan ENABLE ROW LEVEL SECURITY;
ALTER TABLE ekstre_pdf_taninmayan FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON ekstre_pdf_taninmayan
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
