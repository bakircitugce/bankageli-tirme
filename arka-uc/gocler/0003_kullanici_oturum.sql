-- 0003 · Kullanıcılar, oturumlar, giriş denemeleri (T-13 giriş ve oturum).
-- Kimlik tabloları yalıtım DIŞINDADIR (kararlar K-13): giriş, büro bağlamından ÖNCE çalışır — kullanıcı adından büro bulunur,
-- sonra bağlam kurulur. Bu tablolara yalnız oturum ve yönetim kodu dokunur; listeler kodda büroya göre süzülür.
-- Şifre asla düz yazılmaz: bcrypt özeti (uygulama/sifre.py). Oturum belirteci de özetiyle saklanır: tablo sızsa bile
-- belirteç çıkmaz. Giriş denemeleri kilit için tutulur (ardışık başarısız deneme → geçici kilit).

CREATE TABLE kullanicilar (
    id            uuid        PRIMARY KEY DEFAULT gen_random_uuid(),
    buro_id       uuid        NOT NULL REFERENCES burolar(id),
    kullanici_adi text        NOT NULL UNIQUE,                      -- küçük harf, 3–40, [a-z0-9._-]
    ad_soyad      text        NOT NULL,
    sifre_ozeti   text        NOT NULL,                             -- bcrypt
    rol           text        NOT NULL CHECK (rol IN ('yonetici', 'personel')),
    etkin         boolean     NOT NULL DEFAULT true,
    olusturuldu   timestamptz NOT NULL DEFAULT now(),
    son_giris     timestamptz
);

CREATE TABLE oturumlar (
    belirtec_ozeti text        PRIMARY KEY,                         -- sha256(belirteç)
    kullanici_id   uuid        NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE,
    olusturuldu    timestamptz NOT NULL DEFAULT now(),
    son_erisim     timestamptz NOT NULL DEFAULT now(),
    biter          timestamptz NOT NULL,                            -- kayan süre: erişildikçe ileri alınır
    cikis          timestamptz,                                     -- çıkış yapıldıysa
    istemci        text        NOT NULL DEFAULT ''                  -- tarayıcı kimliği (kısaltılmış)
);
CREATE INDEX oturumlar_kullanici ON oturumlar (kullanici_id, biter);

CREATE TABLE giris_denemeleri (
    id            bigserial   PRIMARY KEY,
    kullanici_adi text        NOT NULL,
    zaman         timestamptz NOT NULL DEFAULT now(),
    basarili      boolean     NOT NULL,
    kaynak        text        NOT NULL DEFAULT ''
);
CREATE INDEX giris_denemeleri_ad_zaman ON giris_denemeleri (kullanici_adi, zaman DESC);
