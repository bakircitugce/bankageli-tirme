-- 0017 · T-16 c (K-41): dövizli faturada kullanılabilir kur yoksa müşavirin girdiği kur (fatura tarihinden bir gün önceki Merkez Bankası
-- döviz alış kuru; internetten çekilmez). {oran, tarih, kim, zaman}; belge içeriği (okunan fatura) değişmez, kur ayrı saklanır. Satır
-- yalıtımı belgeler tablosunun 0004'teki politikasıyla zaten var. Göç yalnız ekler; veri taşımaz (eski belgelerde elle kur yok: boş doğru).

ALTER TABLE belgeler ADD COLUMN elle_kur jsonb;
