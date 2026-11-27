-- 0025 · T-9 c ikinci kısım (3) karşı hesabı öğrenme (K-43, K-59). defter_banka_izleri: geçmiş yevmiye defterinin TUTARLI banka
-- fişlerindeki (içinde 102 satırı olan fiş) 102 dışı satırlar — temizlenmiş açıklama → hesap; banka hareketinin karşı hesabını
-- öğrenme belleğine girer (eslestirme/ogrenme.py). Hesap + metin başına bir satır; ad en son görüldüğü fiştekidir. Büro bazlı satır
-- yalıtımı (0002 deseni). Eşleşmeye "hesap" türü: faturası ve carisi olmayan hareketin karşı hesabı (maaş, ortaklar, kasa, kredi kartı
-- …); hesabın kodu ve adı cari_kodu / cari_adi sütunlarında (0014'ün sütunları — ad tarihsel: "karşı hesap"). Göç yalnız ekler; veri
-- taşımaz. 🔴 Tür kısıtı genişler ('hesap'): 0014'teki gibi kısıt yalnız yeni değerle yeniden kurulur, eski değerler aynen kalır.

CREATE TABLE defter_banka_izleri (
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    hesap_kodu      text NOT NULL,
    hesap_adi       text NOT NULL DEFAULT '',
    metin           text NOT NULL,
    ilk_tarih       date NOT NULL,
    son_tarih       date NOT NULL,
    PRIMARY KEY (mukellef_id, hesap_kodu, metin)
);

ALTER TABLE defter_banka_izleri ENABLE ROW LEVEL SECURITY;
ALTER TABLE defter_banka_izleri FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON defter_banka_izleri
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);

ALTER TABLE banka_eslesmeleri DROP CONSTRAINT banka_eslesmeleri_tur_check;
ALTER TABLE banka_eslesmeleri ADD CONSTRAINT banka_eslesmeleri_tur_check CHECK (tur IN ('fatura', 'pos', 'banka_gideri', 'transfer', 'yok', 'cari', 'hesap'));
