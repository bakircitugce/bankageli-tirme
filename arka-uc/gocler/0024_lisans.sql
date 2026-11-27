-- 0024 · T-31 2. parça lisans (K-52): kurulumun tek lisans satırı — kurulum kimliği (ilk açılışta rastgele; kurulum numarası bundan
-- çıkar, anahtar ona bağlanır), kaydedilen lisans anahtarı, programın gördüğü en ileri zaman (saat geri alınırsa lisans geçersiz sayılır)
-- ve son değerlendirmenin sonucu (değişince denetim kaydı yazılır: lisans ne zaman bitti, ne zaman yenilendi). Lisans bütün kurulumu
-- kapsar, büroya ait veri değildir — satır yalıtımı DIŞINDA (K-13). 🔴 Yedeğe girmez (yedek/icerik.py): yedek başka bilgisayara
-- yüklenince lisans taşınmaz; aynı kurulumda geri yüklemede canlı satır aktarılır (yedek/degistir.py). Göç yalnız ekler; satırı
-- uygulama ilk açılışta yazar.

CREATE TABLE lisans_durumu (
    id              smallint    PRIMARY KEY DEFAULT 1 CHECK (id = 1),
    kurulum_kimligi uuid        NOT NULL DEFAULT gen_random_uuid(),
    lisans          text        NOT NULL DEFAULT '',
    son_gorulen     timestamptz NOT NULL DEFAULT now(),
    son_neden       text,
    guncellendi     timestamptz NOT NULL DEFAULT now()
);
