-- 0016 · T-28 sektöre göre sınıflandırma (K-48 a): mükellefin ana NACE kodunun yanında yan faaliyet kodları (en çok 10; her biri NACE
-- listesinde olmalı — denetim uçta). Öneri motoru alış kalemini bu kodların tanımlarıyla karşılaştırır. Satır yalıtımı mukellefler
-- tablosunun 0002'deki politikasıyla zaten var. Göç yalnız ekler; veri taşımaz (var olan mükelleflerin yan kodu yok: boş dizi doğrudur).

ALTER TABLE mukellefler ADD COLUMN yan_nace_kodlari text[] NOT NULL DEFAULT '{}'
    CHECK (cardinality(yan_nace_kodlari) <= 10);
