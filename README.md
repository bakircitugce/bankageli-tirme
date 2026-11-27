# Constat

Mali müşavir büroları için yapay zekâ destekli ön muhasebe asistanı.
Tuğçe ile ikinci ortak proje; ilki Parity (PMI hazine mutabakatı).
Ad Latince "ratio constat": hesap tutuyor, mutabık. Okunuşu kons-tat.

**Birinci kural (Mehmet, 3 Kasım 2026):** Parity'den daha ileri, çok daha
zeki, kullanıcı dostu, pratik, ilk açışta anlaşılan. Program önerir, mali
müşavir onaylar; yasal sorumluluk her zaman müşavirde.

## Bu depo ne için? (açık sürüm)

Constat'ın iki ayrı özel deposu var (ikisi de GitHub'da `parity-finance-platform` altında):

| Depo | İçinde ne var | Kimin için |
|---|---|---|
| **constat** (bu depo) | Bütün kaynak kodu, belgeler, kararlar, geçmiş — her şey açık | Tuğçe: kendi bilgisayarında kurar, dener, kurcalar |
| **constat-calistir** | Korumalı hazır paket: okunur kod yok (makine koduna çevrilmiş), lisans anahtarı ve gizli izle | Müşteriler: Tuğçe müşterilere deneme için bunu verir |

🔴 Bu depo (kaynak kodu) müşteriye verilmez, kopyalanıp başkasına iletilmez. Müşteriye her zaman **constat-calistir**'deki
korumalı paket gider; o deponun rehberi kurulumu ve lisansı adım adım anlatır.

Buradaki tek komut paketi **geliştirme paketidir**: lisans anahtarı istemez, gizli iz taşımaz. Lisanslı teslim paketi yalnız
Geliştirici'nin gizli anahtarıyla yapılır; gizli anahtar bu depoda yoktur.

## Tek komutla çalıştır

Gerekenler: **Git** ve **Docker Desktop** (açık olmalı). Başka hiçbir şey kurulmaz;
veritabanı, sunucu ve ekran Docker'ın içinde hazırlanır.

1. Depoyu indir ve klasörüne gir:

   ```bash
   git clone https://github.com/parity-finance-platform/constat.git
   cd constat
   ```

   Depo özel: GitHub'da Parity'nin depolarına giren hesabınla girmiş olman gerekir. İlk klonlamada Git, tarayıcıda GitHub
   girişini ister; sonra hatırlar.

2. Çalıştır:

   ```bash
   docker compose up --build
   ```

3. Pencerede **"Constat hazır"** kutusu çıkınca tarayıcıda aç: **http://localhost:5290**
   Kullanıcı adı ve ilk şifre o kutuda yazılı. Girdikten sonra *Hesabım*'dan şifreni değiştir;
   değiştirince kutu bir daha şifre göstermez.

- İlk açılış uzun sürer (bilgisayara göre 10–20 dakika: paketler indirilir, program makine koduna çevrilir); sonraki
  açılışlar saniyeler.
- Durdurmak: pencerede `Ctrl+C`. Yeniden açmak: aynı komut; veriler kalır.
- Güncellemek: `git pull`, sonra aynı komut. Güncelleme veritabanını değiştirecekse önce kendiliğinden yedek alınır ve
  değişiklik verinin kopyasında denenir; tutmazsa veriye dokunulmaz, Constat açılmaz (pencerede nedeni yazar).
- Her şeyi silip baştan başlamak: `docker compose down -v` (**bütün veriler silinir**, yeni şifre üretilir; `yedekler`
  klasöründeki yedekler kalır).
- Veriler yalnız bu bilgisayarda, Docker'ın içinde durur; hiçbir yere gönderilmez.
- 5290 kapısı bu bilgisayarda doluysa `compose.yaml`'da `127.0.0.1:5290:80` satırındaki 5290'ı değiştir.

### Yedek ve geri yükleme

Constat açıkken **her gün kendiliğinden yedek alınır** (bilgisayar o gün kapalıysa açılınca) ve geri yüklenerek doğrulanır.
Durum **Yönetim → Yedekler** sayfasında (yalnız yönetici): son yedek, uyarılar, "Şimdi yedek al".

- **İlk iş — yedek parolası:** Yedekler sayfasında parolayı iki kez yaz. Ekrana çıkan **kurtarma kodunu elle bir kâğıda yaz** ve
  bilgisayardan ayrı sakla (bir kez gösterilir). Yedekler bu paroladan sonra şifreli alınır; parola unutulursa kodla yeni parola
  belirlenir. **Parola da kod da kaybolursa yedekler açılamaz.**
- **İkinci yer (harici disk, ağ klasörü ya da bulut klasörü):** bu klasördeki `.env` dosyasına bir satır, sonra `docker compose up -d`:

  ```
  CONSTAT_IKINCI_YER=D:\ConstatYedek
  ```

  Her şifreli yedek oraya da kopyalanır. Son 14 günün yedekleri, daha eskiden her ayın bir yedeği (12 ay) saklanır.

Yedekler bu klasördeki **`yedekler`** klasörüne yazılır (Docker'ın dışında). Aşağıdaki komutlar Constat çalışırken, ikinci bir
pencerede, bu klasörde yazılır.

- **Yedek al:**

  ```bash
  docker compose run --rm yedek al
  ```

  Yedek alınır ve hemen ayrı bir yere geri yüklenip satır satır karşılaştırılır; "alındı ve geri yüklenerek doğrulandı"
  yazıyorsa dosya gerçekten işe yarar. Yedek parolası belirlendiyse dosya şifrelidir (`.sifreli`); belirlenmediyse dosya bütün
  mükellef verisini açık içerir.

- **Yedekleri gör:** `docker compose run --rm yedek liste`

- **Yedekten geri dön** (yedekten sonra girilen her şey görünmez olur):

  ```bash
  docker compose stop arka-uc
  docker compose run --rm yedek geri-yukle DOSYA-ADI --onayla
  docker compose up -d
  ```

  `DOSYA-ADI` listedeki addır (ör. `constat-yedek-20261119-015411.sifreli`). Yedek şifreliyse parola (ya da kurtarma kodu)
  sorulur. Eski veri silinmez, ayrı bir adla saklanır; komut bittiğinde adını yazar. Herkes yeniden giriş yapar.

### Nasıl denenir

1. **Mükellefler → Yeni mükellef:** unvan, VKN / TCKN, NACE kodu. Mükellef sayfası sekmelidir: Özet (kart ve bekleyen işler),
   Belgeler, Banka, Kayıtlar, Defterler, Öğrenilenler, Ayarlar.
2. **Dosya yükle (sekmelerin üstündeki kutu):** dosyayı bırak ya da seç — mizan, yevmiye defteri, e-fatura, banka ekstresi,
   Z raporu fotoğrafı. Program dosyanın içine bakıp ne olduğunu söyler ("Bunu banka ekstresi olarak okudum …"), emin değilse
   sorar; "Yükle" deyince türün sekmesine geçer. Her türün kendi düğmesi de sekmesinde durur.
3. **Ayarlar → Mizan yükle:** muhasebe programından alınan Excel mizan. Hesap planı, cari ve banka hesapları,
   numaralandırma düzeni mizandan öğrenilir.
4. **Belgeler → Belge yükle:** e-fatura / e-arşiv XML'i ya da ZIP paketi. Her belgenin altında önerilen kayıt,
   nedeni ve güveni görünür.
5. **Onay kuyruğu:** önerileri onayla ya da düzelt; program düzeltmelerden öğrenir.
6. **Banka → Ekstre yükle:** internet şubesinden alınan Excel, CSV, MT940 ya da Yapı Kredi
   "Hesap Hareketleri" PDF'i. Hesap IBAN'dan mizandaki 102 hesabıyla eşleşir.
7. **Banka → Eşleştir:** banka hareketleri faturalarla eşleşir; onayla, reddet ya da elle bağla.
8. **Bugün:** hangi mükellefte ne işin beklediği tek listede (onay, banka, Luca, mizan); etikete basınca işin yerine gidilir.
9. **Öğrenilenler (mükellef sayfasında):** programın bu mükellefte öğrendikleri — kurallar, cari eşlemeleri, tevkifat ve vergi
   hesapları, banka açıklamaları; her satırın yanında nereden öğrendiği yazar. Yanlışı onay kuyruğunda düzeltmek yeter.
10. **KDV durumu:** ay seçilir, her mükellef bir satır — hesaplanan, indirilecek, devreden, ödenecek ya da devreden; onay bekleyen
    belge varsa "rakam eksik olabilir". Rakamlar yalnız Constat'ta onaylanan kayıtlardan; büronun kendi kontrolü içindir.

Tanınmayan belge ya da tutmayan rakam sessizce geçmez: ekranda nedeniyle söylenir.

## Kurcalamak: geliştirme ortamı (isteğe bağlı)

Denemek için tek komut paketi yeter. Kodu değiştirip sonucunu hemen görmek istersen geliştirme ortamı gerekir: **Python 3.12**,
**Node 22** ve Docker Desktop. Komutlar Windows PowerShell içindir, depo klasöründen; ayrıntı ve kurallar `AGENTS.md`'de, güncel
durum `DURUM.md`'de.

1. Geliştirme veritabanı (tek komut paketinden ayrıdır, ona dokunmaz):

   ```powershell
   docker compose -f kutu/compose.yaml up -d
   ```

2. Ayarlar: `.env.example` dosyasını aynı klasöre `.env` adıyla kopyala. İçindeki örnek şifreler yalnız bu bilgisayardaki
   geliştirme veritabanı içindir; `ILK_YONETICI_SIFRE`'yi değiştir. Özellikler bayraklarla açılır: hepsi `false` başlar
   (tek komut paketinde hepsi açık; açık listesi `compose.yaml`'da) — denemek istediğini `true` yap.

3. Sunucu (`arka-uc` klasöründe):

   ```powershell
   python -m venv .venv
   .venv\Scripts\pip install -r requirements-gelistirme.txt
   .venv\Scripts\python -m uygulama.kurulum
   .venv\Scripts\python -m uygulama.nace.yukleyici "..\veri\referans\Sektör Meslek Nace Kodları_2026.03 (1).xlsx" --surum 2026.03
   .venv\Scripts\python -m uvicorn uygulama.ana:uygulama_olustur --factory --port 8190
   ```

4. Ekran (`arayuz` klasöründe, ikinci pencerede): `npm install`, sonra `npm run dev` → **http://localhost:5190**

5. Testler: `arka-uc` içinde `.venv\Scripts\python -m pytest` (Docker açık olmalı: testler geçici bir veritabanı açar);
   `arayuz` içinde `npm test`.

Bu depoya yazma iznin yok: değişikliklerin yalnız senin bilgisayarında kalır. Yenilikleri `git pull` ile al (kendi
değişikliğin varsa önce `git stash`, sonra `git stash pop`). Bir öneri ya da hata görürsen Mehmet'e ilet.

## Klasörler

| Klasör | İçerik |
|---|---|
| `arka-uc/` | Sunucu (Python, FastAPI) ve testleri |
| `arayuz/` | Ekran (React) ve testleri |
| `kutu/` | Docker parçaları: geliştirme veritabanı, tek komut paketinin kutuları, açılış betikleri |
| `araclar/lisans/` | Geliştirici'nin lisans aracı (anahtar ve gizli iz). Gizli anahtar bu depoda yok; araç onsuz anahtar üretmez |
| `docs/gorevler.md`, `docs/kararlar.md`, `docs/gunluk/` | Her işin kaydı ve kanıtı, alınan kararlar, gün gün yapılanlar |
| `docs/vizyon/` | Mehmet'in ürün notları ve ilk analiz |
| `docs/arastirma/` | Sektör taraması, veri notları |
| `docs/rakipler/` | Rakip dosyaları (Mihsap) |
| `veri/referans/` | Herkese açık referans verisi (NACE listesi) |
| `veri/gercek/` | Gerçek müşteri verisi. `.gitignore` ile depo dışı; asla commit edilmez |

## Telif

Tüm hakları saklıdır. Constat izinsiz kopyalanamaz, değiştirilemez, dağıtılamaz; yalnız lisans anahtarı ve kullanım
sözleşmesiyle kullanılır. Sahibi ve ayrıntı: [LICENSE](LICENSE).
