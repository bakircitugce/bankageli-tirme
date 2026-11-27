-- 0021 · T-12 c yedek şifrelemesi (K-24): kurulumun tek yedek anahtarı — X25519 açık anahtarı (açıkta: günlük yedek parola sormadan
-- şifrelenir) ve gizli anahtarın iki sarılmış kopyası (parolayla, kurtarma koduyla; scrypt + AES-256-GCM; uygulama/yedek/sifreleme.py).
-- Parola ve kurtarma kodu hiçbir yerde açık durmaz. Tek satır (id = 1): yedek bütün kurulumu kapsar, büroya ait veri değildir — satır
-- yalıtımı DIŞINDA (kullanıcılar ve oturumlar gibi, K-13); yalnız yöneticinin uçları yazar (denetim kaydıyla). Göç yalnız ekler.

CREATE TABLE yedek_anahtari (
    id          smallint    PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    kayit       jsonb       NOT NULL,
    olusturuldu timestamptz NOT NULL DEFAULT now(),
    guncellendi timestamptz NOT NULL DEFAULT now()
);
