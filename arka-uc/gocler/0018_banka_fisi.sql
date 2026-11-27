-- 0018 · T-9 c banka günü fişi (K-27): onaylanmış banka eşleşmeleri 102 hesabı ve gün başına bir belge olur (belgeler.tur 'banka';
-- ETTN yerine "BANKA:<hesap>:<gün>" anahtarı: aynı gün ikinci belge olmaz) ve kayıt önerisi / onay kuyruğu / Luca aktarımı o belge
-- üzerinden yürür (Z raporundaki gibi, 0012). 🔴 belgeler.tur kısıtına 'banka' eklendi (kısıt yeniden kuruldu): eski türler aynen geçerli.
-- Göç yalnız ekler; veri taşımaz.

ALTER TABLE belgeler DROP CONSTRAINT belgeler_tur_check;
ALTER TABLE belgeler ADD CONSTRAINT belgeler_tur_check CHECK (tur IN ('efatura', 'earsiv', 'z_raporu', 'banka'));
