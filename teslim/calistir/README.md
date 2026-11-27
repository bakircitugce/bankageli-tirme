# Constat — korumalı paket (müşteri denemeleri)

Mali müşavir büroları için yapay zekâ destekli ön muhasebe asistanı. Bu depo Constat'ın **korumalı, hazır paketidir**: içinde
okunur kod yoktur. Program makine koduna çevrilmiştir; lisans anahtarı, gizli iz ve değişiklik kilidiyle korunur.

## Bu depo ne için?

Constat'ın iki özel deposu var (ikisi de GitHub'da `parity-finance-platform` altında):

| Depo | İçinde ne var | Kimin için |
|---|---|---|
| **constat-calistir** (bu depo) | Hazır paket (Releases bölümünde), kurulum betiği, bu rehber | **Müşteriler:** Tuğçe müşterilere deneme için bunu verir |
| **constat** | Bütün kaynak kodu | Yalnız Tuğçe: kendisi dener, kurcalar. **Müşteriye verilmez.** |

Paket kopyalanıp başka birine verilse de lisans anahtarı olmadan açılmaz. Anahtarı yalnız Geliştirici üretir; her anahtar tek bir
bilgisayardaki kuruluma bağlıdır ve süresi vardır.

## Müşteriye nasıl verilir (Tuğçe için)

1. Bu deponun **Releases** bölümünden son sürümün dosyasını indir: `constat-<sürüm>.zip` (birkaç yüz MB). İçinde program, kurulum
   betiği, bu rehber ve lisans metinleri var.
2. Dosyayı müşteriye ver (USB bellek ya da paylaşım bağlantısı). Müşterinin GitHub hesabı gerekmez.
3. Aşağıdaki **Kurulum** adımlarını müşteriyle birlikte yap (ilk kurulum 10–15 dakika; Docker Desktop kurulu değilse biraz daha).
4. Kurulum bitince Constat açılır ve **Lisans** ekranında bir **kurulum numarası** gösterir. Müşteri bu numarayı sana gönderir
   (ekrandaki **Kopyala** düğmesiyle).
5. Numarayı ve müşterinin büro adını Geliştirici'ye (Mehmet) ilet. Geliştirici **7 günlük** deneme için bir **lisans anahtarı**
   üretir: anahtar üretildiği günden 7 gün sonraki günün sonuna kadar geçerlidir. Bitişe 3 gün kala programın üstünde uyarı çıkar.
6. Anahtarı müşteriye gönder. Müşterinin yöneticisi Lisans ekranındaki kutuya yapıştırıp **Anahtarı kaydet** der; program hemen açılır.
7. Süre bitmeden yenilemek için aynı yol: yeni anahtar gelir, aynı kutuya yapıştırılır. Süre biterse program kapanır ama **veriler
   silinmez**; yeni anahtar girilince kaldığı yerden açılır.

Kurulum numarası bilgisayara ve pakete bağlıdır: başka bilgisayara kurulan paket başka numara gösterir ve yeni anahtar ister.
Bütün müşterilere aynı paket verilir; her müşterinin numarası da anahtarı da kendinedir.

## Kurulum (müşterinin bilgisayarında, sıfırdan)

### Gerekenler

- Windows 10 (22H2) ya da Windows 11, 64 bit; en az 8 GB bellek (16 GB önerilir), 15 GB boş disk.
- **Docker Desktop:** docker.com → Docker Desktop → Windows için indir, kur, bilgisayarı yeniden başlat; ilk açılışta kullanım
  koşullarını kabul et. Kurulum sanallaştırmayı (WSL 2) kendisi açar; açamazsa BIOS'ta sanallaştırmanın açık olması gerekir.
  Docker Desktop küçük işletmelere ücretsizdir (250 çalışanın ve yıllık 10 milyon doların altı); büyük kurumlar için ücretli abonelik ister.
- Docker Desktop kurulumda **açık** olmalı (saatin yanında balina simgesi). Kapalıysa kurulum betiği açmayı dener.

Başka hiçbir program kurulmaz: veritabanı, sunucu, ekran ve fotoğraftan okuma motoru paketin içindedir. İnternet yalnız Docker
Desktop'ı indirmek için gerekir; Constat çalışırken hiçbir yere veri göndermez.

### Adımlar

1. İndirdiğin `constat-<sürüm>.zip` dosyasına sağ tıkla → **Özellikler** → altta **Engellemeyi kaldır** kutusunu işaretle → Tamam.
   (İnternetten gelen dosyada Windows betiği çalıştırmadan önce uyarır; bu adım uyarıyı kaldırır.)
2. Zip'e sağ tıkla → **Tümünü ayıkla**. Açılan klasörde `kur.cmd`, `kur.ps1`, `compose.yaml`, `constat-<sürüm>.tar`, bu rehber ve
   lisans dosyaları olur.
3. **`kur.cmd`'ye çift tıkla.** Betik sırayla: Docker'a bakar, paketi Docker'a yükler (birkaç dakika), dosyaları kurulum klasörüne
   koyar (`C:\Users\<kullanıcı>\Constat`), Constat'ı başlatır, hazır olunca **ilk giriş bilgisini** (kullanıcı adı ve şifre) yeşil
   yazar ve tarayıcıda **http://localhost:5290** adresini açar. Pencereyi kapatmadan önce ilk şifreyi not et.
4. Kullanıcı adı ve ilk şifreyle gir. Önce **Lisans** ekranı açılır: kurulum numarasını **Kopyala** düğmesiyle alıp Tuğçe'ye
   gönder; gelen anahtarı aynı ekrandaki kutuya yapıştırıp **Anahtarı kaydet** de (yalnız yönetici).
5. Ardından **Kullanım sözleşmesi** ekranı açılır: metni oku, **Okudum, anladım, kabul ediyorum** kutusunu işaretle, **Kabul et ve
   devam et** de. Sözleşme her girişte yeniden sorulur; kabul edilmeden program açılmaz.
6. **Hesabım**'dan şifreni değiştir.
7. **Yönetim → Yedekler** sayfasında yedek parolasını belirle ve ekrana çıkan **kurtarma kodunu kâğıda yaz** (bir kez gösterilir).

Kurulumdan sonra zip'ten çıkan klasör silinebilir; Constat kurulum klasöründen çalışır.

## Günlük kullanım

- Constat, Docker Desktop açıkken kendiliğinden çalışır; bilgisayar yeniden başlayınca Docker Desktop açıldığında o da açılır
  (Docker Desktop ayarı: "Start Docker Desktop when you sign in" açık kalsın).
- Adres: **http://localhost:5290** (yalnız bu bilgisayardan açılır).
- Durdurmak / başlatmak: Docker Desktop → **Containers** → `constat-paket` satırındaki ■ / ▶ düğmeleri. Verilere dokunmaz.
- İlk şifreyi kaçırdıysan: kurulum klasöründeki `kur.cmd`'ye yeniden çift tıkla; ilk şifre değiştirilmediyse yeniden yazılır.

## Yedekler

- Her gün kendiliğinden yedek alınır (bilgisayar o gün kapalıysa açılınca); durum **Yönetim → Yedekler** sayfasında.
- Yedekler kurulum klasöründe durur: `C:\Users\<kullanıcı>\Constat\yedekler`. Yedek parolası belirlendiyse şifrelidir.
- **İkinci yer** (harici disk, ağ ya da bulut klasörü) için kurulum klasöründe `.env` adlı bir metin dosyası aç, içine
  `CONSTAT_IKINCI_YER=D:\ConstatYedek` satırını yaz (kendi klasörünle) ve `kur.cmd`'yi yeniden çalıştır.
  Şifreli yedekler oraya da kopyalanır.

## Güncelleme

Yeni sürüm çıkınca Tuğçe yeni zip'i verir. Zip'i yine **Engellemeyi kaldır** + **Tümünü ayıkla**, sonra yeni klasördeki `kur.cmd`'ye
çift tıkla. Betik yeni paketi yükler, kurulum klasöründeki program dosyalarını yeniler (`.env`'e ve yedeklere dokunmaz) ve
Constat'ı yeniden başlatır. Eski sürümlerin imajları silinir, bir önceki sürüm kalır.

Veritabanını değiştiren güncellemede önce kendiliğinden yedek alınır ve değişiklik verinin kopyasında denenir; tutmazsa veriye
dokunulmaz, Constat açılmaz ve nedeni pencerede yazar (o satırları Tuğçe'ye ilet). Lisans anahtarı güncellemede geçerli kalır.

## Koruma (bilgi için)

- **Kod gizli:** paketin içinde okunur kod yoktur; program makine koduna çevrilmiştir.
- **Lisans:** program yalnız Geliştirici'nin imzaladığı, bu kuruluma bağlı ve süresi dolmamış anahtarla açılır; bilgisayarın saati
  geri alınırsa kapanır.
- **Gizli iz:** paket nereden çıktığını gösteren gizli bir iz taşır; her lisans anahtarı da müşterinin adıyla üretilir.
- **Değişiklik kilidi:** paketin dosyaları değiştirilirse program açılmaz; program çalışırken dosyaları değiştirilemez.
- **Kullanım sözleşmesi:** program her girişte kullanım sözleşmesini gösterir; kabul edilmeden açılmaz.
- **Telif:** tüm hakları saklıdır ([LICENSE](LICENSE)); kopyalanamaz, dağıtılamaz, kodu çözülemez. İçindeki açık kaynak bileşenler
  bunun dışındadır (aşağıda).

## Sorun olursa

| Görülen | Ne yapılır |
|---|---|
| "Docker Desktop kurulu değil" / "Docker çalışmıyor" | Docker Desktop'ı kur ya da aç; balina simgesi sabitlenince `kur.cmd`'yi yeniden çalıştır |
| "5290 kapısını başka bir program kullanıyor" | Constat'ın açık sürümü (kaynak kodlu) aynı bilgisayarda çalışıyorsa önce onu durdur; sonra `kur.cmd` |
| "Constat başlatılamadı" | Pencerede yazan son satırları Tuğçe'ye ilet. Veriler silinmez; güncellemeyse önceki sürümün zip'iyle `kur.cmd` eski hâline döndürür |
| Lisans ekranı "süresi doldu" | Tuğçe'den yeni anahtar iste (veriler yerinde) |
| Her girişte "Kullanım sözleşmesi" ekranı çıkıyor | Beklenen: sözleşme her girişte kabul edilir; kabul etmeden program açılmaz |
| Lisans ekranı "saat geri alınmış" | Bilgisayarın tarih ve saatini düzelt |
| Program açılmıyor, "paketin dosyaları değiştirilmiş" (mühür) | Paketi değiştirilmemiş zip'ten yeniden kur (`kur.cmd`); veriler silinmez |
| http://localhost:5290 açılmıyor | Docker Desktop açık mı; kurulum klasöründeki `kur.cmd` Constat'ı yeniden başlatır ve sorunu yazar |

Destek: Tuğçe → Geliştirici.

## Kaldırma

Docker Desktop → **Containers** → `constat-paket` → çöp kutusu kutuları kaldırır; **veriler kalır** (Docker'ın birimlerinde) ve
`kur.cmd` yeniden kurar. Verileri de silmek geri alınamaz: önce bir yedeği güvenli bir yere kopyala, sonra Docker Desktop →
**Volumes** → adı `constat-paket_` ile başlayan birimleri sil. Kurulum klasörü (`C:\Users\<kullanıcı>\Constat`) elle silinir.

## Telif ve açık kaynak

Telif hakkı © 2026 Geliştirici. Tüm hakları saklıdır. Ayrıntı: [LICENSE](LICENSE).
Paketteki açık kaynak bileşenler ve lisansları: `UCUNCU-TARAF-LISANSLARI.txt` (her sürümün zip'inde). Bu bileşenler kendi
lisanslarına tabidir; Constat'ın telif notundaki kısıtlamalar onlara uygulanmaz. Kaynak kodları isteyen herkese en az üç yıl
ücretsiz verilir (aynı dosyanın 5. bölümü): istek Tuğçe aracılığıyla Geliştirici'ye yapılır, paketin sürümü (`surum.txt`) yazılır.
