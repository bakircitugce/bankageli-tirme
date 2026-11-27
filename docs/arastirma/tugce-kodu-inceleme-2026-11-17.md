# Tuğçe'nin uygulaması (MaliAsistan) — baştan sona inceleme, 17.11.2026

İnceleyen: Claude Opus 5.5. İsteyen: Mehmet ("satır satır, arayüzü ve tasarımı dahil her şey").
Depo: `bakircitugce/MaliMusavir` (herkese açık), yerel klon `C:\Users\ASUS\Desktop\MaliMusavir`, son commit 17cc6dc
(15.11; 17.11 23:2x'te GitHub'la aynı, yeni commit yok). Gerçek mükellef adı, IBAN, tutar bu belgeye yazılmadı.

## 1 · Ne yapıldı, ne yapılmadı

- **Okunan:** depodaki 198 dosyanın hepsi — uygulama kodu 111 Python dosyası (12.242 satır), arayüz 3 dosya (HTML 718, JS 1.045,
  CSS 1.078), `tests/` altında 67 dosya (56 test dosyası + yardımcılar ve fikstürler, 8.757 satır), göçler, belgeler, ayarlar.
- **Çalıştırılan:** kendi testleri 15.11'de (937 geçti, 3 atlandı); 17.11'de test listesi sayıldı (`pytest --collect-only`).
  Uygulaması 17.11'de ayrı bir geçici klasörde (SQLite + belge deposu orada) 127.0.0.1:8295'te açıldı; **yalnız sahte veri**:
  sahte mizan, beş sahte e-fatura, bir sahte banka dökümü (IBAN sıfırlardan). Tarayıcıda bütün sekmeler gezildi, telefon
  genişliğine bakıldı, çıkış yapıldı (eski oturum 401). Sonra sunucu kapatıldı, geçici klasör silindi; klonda `git status` temiz,
  veritabanı / depo / yedek dosyası oluşmadı.
- **Yapılmayan:** gerçek veri uygulamasına yüklenmedi; PostgreSQL yolu, OCR (Tesseract yok), yerel görsel model (Ollama kurulu
  ama model denenmedi), gerçek entegratör ve programa aktarım denenmedi (kodda gerçeği yok).

## 2 · Kısa sonuç

Altyapısı ve güvenliği özenli; asıl muhasebe zekâsı sığ ve birçok parça **yazılmış ama bir yere bağlanmamış**.
Ekranın bir kısmı çalışıyor (giriş, onay kuyruğu, mizan, ters kayıt, ekstre yükleme, kullanıcılar), bir kısmı sabit örnek ya da
işlevsiz düğme. Değişiklik günlüğündeki bazı "eklendi" cümleleri kodda uçtan uca çalışmıyor.

## 3 · Güçlü yanlar (Constat'a fikir olarak alınabilecekler)

1. **Bütün uçları otomatik tarayan güvenlik testi:** yeni uç eklenince kaçamaz — oturumsuz her uç 401; başka büronun mükellefi
   ya da kayıt kimliği 404 ve veri sızmaz; rol matrisi (salt okuma rolü her yazan uçta 403). Constat'ta uç uç test var, bu
   genişlikte tarama yok.
2. **Eşzamanlılık ve işlem güvenliği:** aynı belge 100 kez aynı anda işlenince tek fiş; numara sayacı boşluksuz ve çiftsiz; SQLite
   ayarı yanlışsa işlem reddediliyor (fail-closed); taslak yeniden üretilirken eski / yeni satır parmak izi denetime yazılıyor.
3. **Göç güvenliği:** veritabanı durumunu sınıflandırıyor (boş, güncel, geride, eski, kısmi, bilinmeyen), SQLite'ta önce yedek
   alıyor, kısmi şemada hiçbir şey değiştirmeyip kurtarma planı yazıyor.
4. **Deneme + parmak izi onaylı toplu işlem** (geriye dönük fiş numarası): önce deneme raporu, uygulamak için o raporun parmak izi,
   sonra bütünlük doğrulaması.
5. **Fiş / Z raporu görsel okuma kontrolleri** (yerel görsel model, varsayılan kapalı): model çıktısına güvenmiyor; KDV aritmetiği,
   ödeme toplamı, VKN/TCKN sağlaması ve **ardışık Z raporlarında kümülatif toplam zinciri** (tek rakam okuma hatasını yakalar).
6. **Dönem ve tarih tasarımı** (belge, uygulanmadı): belge tarihi / muhasebeleştirme tarihi / vergiyi doğuran olay tarihi ayrımı,
   VUK 219 ve KDVK 29/3 uyarıları, ay kilidi, ters kayıtta KDV düzeltmesinin ayrı listesi.
7. **PDF ekstre:** tek genel kalıpla (tarihle başlayan satırdan "tutar bakiye" ile biten satıra) gerçek Yapı Kredi PDF'ini okudu
   (15.11: 70 hareket, zincir tam); testleri o dosyanın metin düzenini taklit ediyor. **Parity'den alınmış görünmüyor:** depoda
   Parity'nin okuyucularına ait hiçbir ad, yapı ya da kod izi yok (bankaya özel okuyucu da yok).

## 4 · Kodla doğrulanmış hatalar ve eksikler

| # | Konu | Ne oluyor | Kanıt |
|---|---|---|---|
| 1 | Aynı fatura iki kez | Mükerrer yalnız dosya özetiyle; ETTN okunmuyor. Aynı fatura bir boşluk farkla yeniden yüklenince ikisi de "Onaya hazır"; ikisi onaylanınca mizanda satış iki kat, ekran "Fişler dengede" diyor. (Kendi tasarım belgesindeki "açık kritik hata: belge başına çift fiş" başka bir yol — aynı belgenin iki kez işlenmesi; o kilitle kısmen kapatılmış, tekillik kısıtı yazılmamış.) | Canlı deneme (17.11) |
| 2 | Kayıt önerisi | Alışta her zaman 153 (NACE hiç kullanılmıyor), satışta 600; KDV tek 191 / 391 satırı; mükellefin alt hesapları kullanılmıyor; tevkifatlı, iade, dövizli → elle. Kalemdeki KDV oranı yanlış yerden okunuyor (gerçek faturada 0/595); iki oranlı faturada "birden fazla oran" uyarısı hiç çıkmıyor. | Kod + canlı (iki oranlı sahte fatura tek 191 satırı) |
| 3 | Güven | Sabit sayılar (0,70 / 0,90 / 0,92); kanıta ya da geçmiş başarıya bağlı değil, ölçülmüyor. | `ledger/posting.py` |
| 4 | Yeni cari | Ad yalnız birebir (şirket ekleri atılmış) eşleşirse mevcut hesaba bağlanıyor; yoksa "en kalabalık gruba" yeni kod. Baş harf grubu bilinmiyor: Y ile başlayan sahte satıcı Z harfi grubuna açıldı. | Canlı (320.26.002) |
| 5 | Bağlı olmayan parçalar | Z raporu → taslak hiç oluşmuyor (metin okuyucu KDV dağılımı üretmiyor, görsel sonuç başka adla saklanıyor); ÖKC fişi, binek araç yakıtı, POS mahsubu, kredi kartı mahsubu, banka anahtar kelime kuralları, karşı taraf eşleştirme, dönem kilidi, fiş numarası, muavin, toplu onay: yazılmış ve testli ama hiçbir uç / akış çağırmıyor. | grep |
| 6 | Mükellef ekleme | Uç da ekran da yok; yalnız komutla "Demo Mukellef". Hesap dönemi ve vergi parametresi de uygulamadan girilemiyor. | grep |
| 7 | Banka eşleştirme | Aday = onaylı fiş, tarih ±3 gün, tutar kuruşu kuruşuna; ad / VKN kullanılmıyor; grup adayı listeleniyor ama bağlanamıyor; bağlama banka fişi üretmiyor. Ekranda aday ve bağla düğmesi yok (arka uçta 2 aday vardı, ekranda görünmedi). | Canlı |
| 8 | Ekstre | Hesap kodu mizandan değil, yükleme sırasıyla 102.01, 102.02…; para birimi okunmuyor ("Vadesiz TL"); açılış + hareketler = kapanış denetimi yok; .xls yok. MT940'ta yön ters görünüyor (çıkış "borç"a yazılıyor; ekstre okuyucusunda borç = giriş). | Kod + test |
| 9 | Aktarım (Logo / CSV) | XML / CSV yalnız bellekte üretiliyor, indirme yok; kayda sahte referans yazılıp "aktarıldı" deniyor; ilk aktarımı başlatan uç yok. Ekrandaki "Seçili Fişleri Dışa Aktar" düğmesine basınca hiç istek gitmiyor; liste kodu hatalı olduğu için tablo hiç dolmuyor. | Canlı |
| 10 | e-Fatura entegratörü | Yalnız sahte sağlayıcı. Çekme servisinde okuma çağrısı yanlış parametrelerle yapılıyor, hata sessizce yutuluyor (test bunu ölçmüyor). "Faturaları Çek" düğmesine olay bağlı değil. | Kod + canlı |
| 11 | Sessiz hata yerleri | Arka plan kuyruğu kalıcı değil, görev referansı tutulmuyor; birkaç yerde günlüksüz `pass`; süresi dolan oturumda ekran "bekleyen belge yok" diyor (giriş istemiyor); okuma başarısız olsa da "Belge okundu" bildirimi. | Kod |
| 12 | Gösterim | Dolar faturası "₺" ile gösteriliyor; "Onayla" pasifken de yeşil ve tıklanır görünüyor; Google yazı tipi kendi güvenlik başlığına takılıyor (konsol). | Canlı |
| 13 | Arayüzün yarısı | Bugün sayfasında yalnız bekleyen sayısı canlı (öteki üç sayı sabit). Mükellefler sayfası tamamen sabit HTML (seçilen mükellefle ilgisi yok). Banka, Yevmiye, ERP, e-Fatura, Vergi sekmelerinde kullanılan 22 sınıfın stili hiç yok (düğmeler tarayıcının ham düğmesi). Hiç telefon düzeni yok: 375 px'te ray ekranın çoğunu kaplıyor, içerik kesiliyor. İngilizce yok. | Canlı + CSS |
| 14 | Testler | 940 test toplanıyor; **400'ü aynı beş metin şablonunun** tarih / numarası değişmiş kopyaları, 189'u uç başına tekrarlanan güvenlik taraması. Farklı davranış ölçen test ~350. PostgreSQL testleri atlanıyor. | `pytest --collect-only` |
| 15 | Kurulum | Bağımlılıklar aralıklı (sabit değil), kilit dosyası yok; `minio:latest`; başlatma dosyası 8000 kapısında (bu makinede başka projenin). | Ayar dosyaları |

## 5 · Gizlilik ve ad konusu (Mehmet'in kararı)

- Depo herkese açık. **Mükellefler sayfası** gerçek mükellefimizin (tavuk eti toptancısı) mizan özetini sabit olarak taşıyor:
  kademe sayıları (toplam = gerçek mizanın satır sayısı), cari sayıları, 8 banka hesabı, iki IBAN, üç banka bakiyesi. Ayrıca
  kod açıklamasında, değişiklik günlüğünde ve seed belgesinde gerçek görünen kişi / firma adları, testlerde sağlaması tutan IBAN'lar.
  Dosyayı silmek yetmez; git geçmişinden de temizlenmeli ya da depo gizliye alınmalı.
- Arayüz Constat'ın ekran görüntülerinden kurulmuş: HTML yorumları "GÖRSEL 1/2/3 İLE BİREBİR", Bugün sayfasında "gerçek belgeler
  T-6 ve T-7 ile gelecek" (Constat'ın görev numaraları), sabit metinler Constat sözlüğüyle birebir ("Sıradaki adım", "Mizan yüklü",
  "Maliyet seçeneği", "harfle gruplu", "maskeli"). Başlık ve marka "Constat · Hesap tutuyor".

## 6 · Constat ile yan yana

| Konu | Constat | Tuğçe |
|---|---|---|
| E-fatura okuma (192 gerçek fatura) | 192/192, belge toplamları zinciri denetlenir | 192/192, yalnız "matrah + KDV = ödenecek" eşitliği |
| Kayıt önerisi | Mükellefin kendi alt hesapları, orana göre KDV, tevkifatlı öneri, kodlu "neden"; müşavirin defteriyle birebir %54 (soğuk), "yüksek güven" denenlerin %97'si doğru | Genel hesap (153/600), tek KDV satırı, tevkifatlı / iade / döviz elle; kök düzeyde %89, alt hesap seçmediği için birebir ölçülemez |
| Aynı fatura iki kez | ETTN ile yakalanır | Yakalanmaz → çift kayıt |
| Banka ekstresi | Excel / CSV / MT940; PDF yok | Excel / CSV / PDF; MT940 yönü şüpheli |
| Banka eşleştirme | Öneri + neden + onayla / reddet / elle bağla ekranı | Aday arka planda, ekranda yok |
| Fiş / Z raporu fotoğrafı | Yok | Okuma + iyi kontroller var, kayda dönüşmüyor |
| Yevmiye, mizan raporu, ters kayıt | Yok (aktarım T-8'de) | Var (mizan, ters kayıt); fiş no ve dönem kilidi bağlı değil |
| Programa aktarım | Yok | Görünüşte var, gerçekte dosya kimseye ulaşmıyor |
| Mükellef ekleme / kartı | Var (NACE, mizan düzeni, bulgular) | Yok |
| Yalıtım | Veritabanı satır yalıtımı + açık büro süzgeci | Yalnız uygulama süzgeci |
| Oturum | HttpOnly çerez | Tarayıcı belleğinde token |
| Arayüz | İki dil, sözlük, bütün ekranlar gerçek veriyle | Tek dil, yarısı sabit / işlevsiz |

## 7 · Öneri (Mehmet karar verir; koddan kod taşınmaz)

- Constat'a **fikir** olarak: (1) bütün uçları tarayan güvenlik testi, (2) Z raporu kümülatif zincir ve KDV aritmetiği (fiş / Z
  halkasında), (3) dönem ve üç tarih tasarımı (T-8 ve dönem kilidi gelince), (4) göçte durum sınıflaması + otomatik yedek,
  (5) deneme + parmak izi onaylı toplu işlem.
- Tuğçe'ye iletilebilecek (Mehmet uygun görürse): depoyu gizliye almak ve gerçek veriyi geçmişten silmek; aynı fatura çift kaydı;
  ERP / e-fatura düğmeleri; MT940 yönü; Z raporunun kayda dönmemesi.
