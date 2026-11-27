-- 0022 · T-12 c otomatik yedek (K-25, K-31): yedeği alan ayrı parça ("yedekci", süper hesapla) ile uygulama (sınırlı hesap) arasındaki
-- iki yol. yedek_kayitlari: alınan her yedek (dosya, zaman, boyut, doğrulandı mı, şifreli mi, ikinci yere kopyalandı mı, saklama kuralıyla
-- silindiyse ne zaman) — yalnız yedekci yazar, uygulama okur (Yedekler sayfası). yedek_istekleri: "Şimdi yedek al" düğmesi yedeği kendisi
-- almaz, buraya istek bırakır; yedekci alır ve sonucunu yazar. yedek_calisma: yedekcinin son bakışı, son hatası ve ikinci yer gösterildi mi
-- (tek satır). Yedek bütün kurulumu kapsar, büroya ait veri değildir — satır yalıtımı DIŞINDA (K-13); uçlar yalnız yöneticinin.
-- Göç yalnız ekler.

CREATE TABLE yedek_kayitlari (
    id          bigserial   PRIMARY KEY,
    dosya       text        NOT NULL UNIQUE,
    alindi      timestamptz NOT NULL DEFAULT now(),
    bayt        bigint      NOT NULL DEFAULT 0,
    dogrulandi  boolean     NOT NULL DEFAULT false,
    sifreli     boolean     NOT NULL DEFAULT false,
    ikinci_yer  boolean     NOT NULL DEFAULT false,
    neden       text        NOT NULL DEFAULT 'otomatik' CHECK (neden IN ('otomatik', 'istek', 'elle')),
    silindi     timestamptz
);

CREATE TABLE yedek_istekleri (
    id          bigserial   PRIMARY KEY,
    istendi     timestamptz NOT NULL DEFAULT now(),
    isteyen     text        NOT NULL,
    durum       text        NOT NULL DEFAULT 'bekliyor' CHECK (durum IN ('bekliyor', 'alindi', 'hata')),
    sonuc       text        NOT NULL DEFAULT '',
    bitti       timestamptz
);

CREATE TABLE yedek_calisma (
    id          smallint    PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    son_bakis   timestamptz NOT NULL DEFAULT now(),
    son_hata    text        NOT NULL DEFAULT '',
    hata_zamani timestamptz,
    ikinci_yer  boolean     NOT NULL DEFAULT false
);
