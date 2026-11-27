-- 0023 · T-31 açılış sözleşmesi (K-52): program her açılışta (her girişte, oturum başına) kullanım sözleşmesini gösterir; "okudum, anladım,
-- kabul ediyorum" denmeden veri uçları açılmaz. Kabul oturuma yazılır (hangi sürüm, ne zaman); hukuki iz denetim kaydında (kim, sürüm,
-- metnin özeti). Oturumlar tablosu yalıtım DIŞINDA (0003, K-13). Göç yalnız ekler.

ALTER TABLE oturumlar ADD COLUMN sozlesme_surumu text;
ALTER TABLE oturumlar ADD COLUMN sozlesme_zamani timestamptz;
