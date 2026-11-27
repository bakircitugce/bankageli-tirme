-- 0020 · T-17 b geç gelen fatura (K-39 c): müşavirin geç gelen alış faturasında seçtiği 689 hesapları hatırlanır — {"gider": kod,
-- "kdv": kod}. Onay ekranı satırları yeniden kurarken önce bunlara bakar (planda duruyorlarsa). Satır yalıtımı mukellefler tablosunun
-- 0002'deki politikasıyla zaten var. Göç yalnız ekler; veri taşımaz (var olan mükelleflerde seçim yok: boş nesne doğrudur).

ALTER TABLE mukellefler ADD COLUMN gec_fatura_hesaplari jsonb NOT NULL DEFAULT '{}'::jsonb;
