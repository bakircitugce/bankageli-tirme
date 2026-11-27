-- 0015 · T-24 hesap planı (K-34 b): mizan yalnız bakiyesi olan hesapları taşıyabilir (bakiyesi sıfırlanan hesaplar listede yok).
-- defter_hesaplari: geçmiş yevmiye defterinin tutarlı fişlerinde görülen bütün hesaplar (ana, ara, yaprak; kod başına bir satır, ad en
-- son görüldüğü fiştekidir). mukellef_hesaplari.kaynak: planın satırı mizandan mı ('mizan') yoksa geçmiş defterden mi ('defter')
-- geldi — defterden eklenen hesabın tutarı yoktur (0). Büro bazlı satır yalıtımı (0002 deseni). Göç yalnız ekler; veri taşımaz
-- (var olan plan satırları mizandan gelmişti: varsayılan 'mizan' doğrudur).

ALTER TABLE mukellef_hesaplari ADD COLUMN kaynak text NOT NULL DEFAULT 'mizan' CHECK (kaynak IN ('mizan', 'defter'));

CREATE TABLE defter_hesaplari (
    buro_id         uuid NOT NULL REFERENCES burolar(id),
    mukellef_id     uuid NOT NULL REFERENCES mukellefler(id) ON DELETE CASCADE,
    kod             text NOT NULL,
    ad              text NOT NULL DEFAULT '',
    ilk_tarih       date NOT NULL,
    son_tarih       date NOT NULL,
    PRIMARY KEY (mukellef_id, kod)
);

ALTER TABLE defter_hesaplari ENABLE ROW LEVEL SECURITY;
ALTER TABLE defter_hesaplari FORCE  ROW LEVEL SECURITY;
CREATE POLICY buro_yalitimi ON defter_hesaplari
    USING (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid)
    WITH CHECK (buro_id = NULLIF(current_setting('constat.buro_id', true), '')::uuid);
