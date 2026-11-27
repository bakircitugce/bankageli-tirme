# Görevler

Durumlar: `bekliyor` · `sürüyor` · `bitti` · `iptal`. Bir görev bitince
kanıtı (komut + sonuç) buraya tek satır yazılır, ayrıntı günlüğe.
Sıra, bağımlılığa göre; Tuğçe'nin verisi gelmeden yapılabilenler önde.

| # | Görev | Neye bağlı | Durum |
|---|---|---|---|
| T-1 | **Proje iskeleti:** klasör yapısı (`arka-uc/`, `arayuz/`, `docs/`, `veri/`), AGENTS.md, Docker içinde PostgreSQL, boş ama çalışan arka uç ve ekran, test altyapısı (pytest, vitest), ayar anahtarı deseni (kapalı başlar). | — | **bitti** 04.11 — kanıt: pytest 34/34 (gerçek PostgreSQL), vitest 14/14, tip 0, build 0; bozma 4/4 kırmızıya döndü; tarayıcıda "Çalışıyor · Şema sürümü 1"; DB kapalıyken 503 `veritabani_yok`. Günlük `docs/gunluk/2026-11-04.md` |
| T-2 | **Mizan içe aktarıcı:** bir mizan Excel'inden hesap planını, kademeleri, numaralandırma düzenini (harf grubu, genişlik), KDV alt kod düzenini, maliyet seçeneğini (7/A, 7/B), banka hesaplarını ve IBAN'ları, POS hesabını, cari listelerini çıkarır. Program başına okuyucu; ilk okuyucu elimizdeki gerçek mizanın biçimi. Tutarsızlıkları raporlar (aynı anlamda iki hesap kümesi, kırık numaralandırma, aynı bankaya iki ad, uyuyan hesaplar). | T-1 | **bitti** 04.11 — dal `t2-mizan-ice-aktarici`; `POST /api/mizan/cozumle` (bayrak `MIZAN_ICE_AKTARMA`, kapalı başlar). Kanıt: pytest 84/84 (50 yeni), gerçek mizan 703 kayıt / 12 banka / 10 bulgu türü; 3 bozma kırmızı. Ekranı tasarım göreviyle gelir. Günlük `docs/gunluk/2026-11-04.md` |
| T-3 | **Mükellef kartı:** NACE listesi (`veri/referans/`) yüklenir; mükellefe NACE → meslek → sektör etiketi; mizandan gelen düzen mükellef kartına yazılır; araç kartı (binek/ticari) alanı. | T-2 | **bitti** 04.11 — dal `t3-mukellef-karti`; göç 0002 (büro, mükellef, düzen, hesap planı, araç kartı, NACE, denetim; satır bazlı yalıtım), `/api/mukellefler…`, `/api/nace`. Kanıt: pytest 105/105 (21 yeni), yalıtım sınırlı rolle sınandı, 3 bozma kırmızı; gerçek NACE 2.140 kod yüklendi. Ekranı tasarım göreviyle gelir |
| T-4 | **e-Fatura / e-Arşiv XML okuyucu (UBL-TR):** gelen ve giden; kalemler, KDV oranları, tevkifat, satıcı/alıcı VKN, ödeme şekli; ZIP toplu yükleme. Entegratör API'leri sonra. | T-1, Tuğçe'nin XML örnekleri | **bitti** 04.11 (gerçek örnekle doğrulama Tuğçe'nin XML'i gelince) — dal `t4-efatura-okuyucu`; göç 0004 `belgeler`; `uygulama/efatura/` (okuyucu, doğrulama, ZIP paketi, depo, API); `POST/GET /api/mukellefler/{id}/belgeler`, `…/belgeler/{id}`, `…/belgeler/ozet`; bayrak `EFATURA_OKUMA` kapalı başlar; oturum gövdesinde `ozellikler`. Ekran: mükellef kartında Belgeler (yükleme, yön süzgeci, ayrıntı). Kanıt: pytest 148/148 (22 yeni), vitest 62/62 (5 yeni), tip 0, build 0; 6 bozma kırmızı; canlıda XML + ZIP yüklendi, tarayıcıda liste ve ayrıntı (`docs/ekran/2026-11-04-t4-*.jpg`). Main'de (2641b15). **T-4 b (15.11): gerçek örnek paketiyle doğrulandı ve kural düzeltildi** — 192/192 okundu; "tutmuyor" 17 → 2, olduğu gibi onaylanabilen kayıt 165 → 187 (kapanış notu aşağıda); dal `t4b-gercek-fatura-uyumu`; main'de (a7ffe04) |
| T-5 | **Banka ekstresi okuyucular:** Parity'deki okuyucular taşınır (Vakıf, YKB, Akbank, HSBC, Denizbank), mizandaki bankalar eklenir (Ziraat, Halkbank, İş, Fibabanka, TEB); banka ve biçim otomatik tanınır; IBAN → 102 alt hesabı eşlemesi. | T-1, Tuğçe'nin ekstre örnekleri | **bitti (a: temel)** 04.11 — dal `t5-banka-ekstresi`; göç 0007 `ekstreler`, `ekstre_hareketleri` (RLS); `uygulama/ekstre/` (tablo katmanı ve MT940 Parity'den; Excel/CSV "hesap hareketleri" tablosu için genel okuyucu: başlıklar banka banka eşlenir, yön Borç/Alacak · tür sütunu · işaret · bakiye farkı; ters sıra çevrilir; zincir ve açılış+hareketler=kapanış denetimi; IBAN → 102 eşlemesi: birebir, maskeli desen, bankanın tek hesabı, yoksa elle); uçlar `POST/GET …/ekstreler`, `…/ekstreler/{id}`, `…/ozet`, `POST …/{id}/hesap`; bayrak `EKSTRE_OKUMA` kapalı başlar; aynı döküm ve aynı hareket ikinci kez eklenmez. Ekran: mükellef kartında Banka ekstreleri (yükleme, liste, hesap seçimi, hareketler ve uyarılar). Kanıt: pytest 204/204 (22 yeni), vitest 82/82 (5 yeni), tip 0, build 0; 8 bozma kırmızı; canlıda dört sahte döküm (Excel, CSV, MT940) yüklendi, tarayıcıda görüldü (`docs/ekran/2026-11-04-t5-*.jpg`). **(b: bankaya özel PDF okuyucular ve gerçek biçim doğrulaması Tuğçe'nin ekstreleri gelince; Parity'nin PDF/OCR okuyucuları kurumsal günlük biçimler içindir, taşınmadı.)** Main'de (2b87147). **T-5 b1 (18.11): PDF katmanı (Parity'den) ve Yapı Kredi "Hesap Hareketleri" okuyucusu** — Tuğçe'nin gerçek PDF'i 70/70 hareket, zincir 69/69, Tuğçe'nin programıyla aynı sayı; Parity'nin 11 metinli PDF okuyucusu bu belgeyi tanımadı (kanıt ve kapanış notu aşağıda); bayrak `EKSTRE_PDF` kapalı başlar; dal `t5b-pdf-ekstre`; main'de (8519df8). **Mehmet 18.11:** Parity'nin 11 okuyucusu taşınmaz, okuyucular gerçek belge geldikçe Constat'a özel yazılır (K-21); taranmış PDF okunacak, motor kurulum paketinde (K-22, T-18). |
| T-6 | **Kayıt önerisi motoru v1:** değişmez kontroller (borç=alacak, KDV matrah×oran, belge toplamı, mükerrer belge, cari tutarlılığı) + mükellef geçmişinden öğrenen kurallar (gölgede başlar, tutunca otomatik) + NACE ön bilgisi + güven skoru + "neden" metni. Çıktı: onay kuyruğu kaydı. | T-3, T-4 | **bitti** 04.11 (1. ve 2. katman; 3. katman sınıflandırıcı T-10 ile) — dal `t6-kayit-onerisi`; göç 0005 `kayit_kurallari`, `kayit_onerileri` (RLS); `uygulama/oneri/` (metin, plan seçici, kurallar, motor, depo, servis, API); `POST/GET …/belgeler/{id}/oneri`, `GET …/oneriler`, `…/oneriler/ozet`, `GET/POST …/kurallar`, `…/kurallar/{id}/geri-bildirim`, `…/kapat`; bayrak `KAYIT_ONERISI` kapalı başlar; belge yüklenince öneri otomatik. Ekran: belge ayrıntısında Önerilen kayıt (güven, kaynak, satırlar, nedenler ve etkileri, kontroller), mükellef kartında Kurallar. Kanıt: pytest 166/166 (18 yeni), vitest 67/67 (5 yeni), tip 0, build 0; 8 bozma kırmızı; canlıda dört belgeye öneri üretildi, elle kural eklenince kaynak "kural" ve güven %65 → %70; tarayıcıda görüldü (`docs/ekran/2026-11-04-t6-*.jpg`). Main'de (94a7a4a) |
| T-7 | **Onay kuyruğu ekranı:** tek ekran; belge solda, önerilen kayıt ve nedeni sağda, güven skoru, tek dokunuşla onay ya da düzeltme; düzeltme kural adayı üretir. | T-6 | **bitti** 04.11 — dal `t7-onay-kuyrugu`; göç 0006 `kayitlar`, `cari_eslesmeleri`, `kayit_onerileri.ertelendi`; `uygulama/onay/` (depo, karar, API: `GET /api/onay/kuyruk`, `/sayilar`, `/kayitlar`; `POST /api/onay/{id}/onayla`, `/duzelt`, `/ertele`); bayrak `ONAY_KUYRUGU` kapalı başlar. Onay/düzeltme kayıt yazar, kurala geri bildirim verir, kural adayı (gölgede) ve cari eşlemesi öğrenir; motor bir sonraki belgede cariyi önceki kayıttan alır. Ekran: gerçek kuyruk (ölçüm şeridi, güven süzgeci, liste, karar paneli, düzeltme tablosu), Bugün gerçek sayılar, rayda düğme yalnız açıkken; prototip ve örnek veri silindi. Kanıt: pytest 182/182 (16 yeni), vitest 77/77 (10 yeni), tip 0, build 0; 8 bozma kırmızı; canlıda onay, düzeltme, erteleme, tutmayan belge, Bugün sayıları (`docs/ekran/2026-11-04-t7-*.jpg`). Main'de (4ff65f5) |
| T-8 | **Aktarım sürücüsü #1:** Tuğçe'nin bürosunun programına fiş aktarımı (Excel/XML şablonu ya da API); aktarım günlüğü ve geri alma. Sonra #2 Logo. **Tuğçe 15.11: bağlanılacak programlar Luca, Netsis, SAP. 16.11: büro Luca kullanıyor; Luca Excel fiş aktarım şablonu geldi (`veri/gercek/luca-sablon/`, 15 sütun; `docs/arastirma/luca-sablonu-ve-tugce-ilkeleri-2026-11-18.md`) → ilk sürücü Luca.** | T-6, **T-17** (fiş tarihi, KDV dönemi, ters kayıt önce); Tuğçe 18.11 cevapladı (fiş türü mahsup, belge türü Luca kısa kodları, fiş no Luca'da, tek fişte olabilir; SAP yok) — kalan: deneme mükellefinde aktarım denemesi, Luca'nın kendi e-fatura aktarımıyla çift kayıt kuralı | **bitti (v1: Luca Excel fiş aktarım dosyası)** 18.11 — dal `t8-luca-aktarim`; göç 0011; bayrak `LUCA_AKTARIM` (kapalı başlar, pakette açık); kalan: deneme mükellefinde Luca'ya gerçek içe alma, çift kayıt süreç kararı, #2 Logo |
| T-9 | **Banka eşleştirme:** ekstre satırı ↔ e-fatura / POS / çek-senet; çok güne bir eşleşme (POS), tolerans, "paylaşılan" durumu (Parity dersi); eşleşmeyenin nedeni. | T-5, T-6 | **bitti (v1: fatura, toplu ödeme, sınıflar, elle bağlama)** 15.11 — dal `t9-banka-eslestirme`; göç 0008 `banka_eslesmeleri` (RLS; önerinin hükmü ayrı sütunda); `uygulama/eslestirme/` (motor saf ve kurallı: tutar kuruşuna ya da 1 TL içinde, karşı taraf adı / VKN açıklamada, 2–4 faturanın toplamı, POS · banka gideri · transfer sınıfları, birden çok aday ve paylaşılan belge insana, tarihi pencere dışındaki fatura söylenir; depo; API: `POST …/eslestir`, `GET …/eslesmeler`, `POST …/eslesmeler/{id}/onayla|reddet`, `POST …/hareketler/{id}/esle`); bayrak `BANKA_ESLESTIRME` kapalı başlar. Ekran: mükellef kartında Banka eşleştirme (Eşleştir, özet ve kalibrasyon, Öneriler / Eşleşmeyenler / Kararlar, nedenler sözlükten, elle bağlama paneli). Kanıt: pytest 218/218 (14 yeni), vitest 95/95 (13 yeni), tip 0, build 0; 15 arka uç + 12 ekran bozması kırmızı; canlıda 14 hareket tarandı, onay, red, elle bağlama görüldü (`docs/ekran/2026-11-15-t9-*.jpg`). **Sonraya:** POS ↔ Z raporu (çok güne bir), çek-senet, eşleşmeden banka fişi önerisi, yükleme sonrası kendiliğinden eşleştirme. Main'de (ab458bb) |
| T-9 b | **Banka hareketinin carisi (iş listesi 10):** faturası bulunamayan banka hareketinin karşı tarafı açıklamadaki addan bulunur ("cari" türü); bankanın ikinci açıklama sütunu okunur. Büro banka hareketini faturaya değil cariye yazıyor (gerçek defterde ölçüldü). | T-9, T-20 | **bitti** 19.11 — gerçek dökümde (638 hareket, zaman ayrımlı, defterdeki gerçek kayıtla) cari önerisi 163 harekete: yüksek güvende cevabı bilinen 125'in 121'i doğru, ortada 4'te 4; eskiden faturayla eşleşen yalnız 19 hareketti; pytest 380 + 8 atlandı, vitest 137/137, tip 0, build 0, bozma 17/17; gerçek dökümde ölçüldü; tarayıcıda sahte mükellefle görüldü. Dal `t9b-eslestirme-gelistirme`; kapanış notu aşağıda. Banka fişi önerisi, elle cari bağlama ve yeni (mizanda olmayan) cari sonra. |
| T-10 | **Maskeleme + dil modeli:** SofGuard'dan maskeleme/geri açma katmanı; Claude ile "neden" açıklaması ve belirsiz belge yorumu; ayar `DIL_MODELI` kapalı başlar; yerel model seçeneği sonra. | T-6 | bekliyor |
| T-11 | **Ölçüm panosu:** otomatik kayıt oranı, düzeltme oranı, kalibrasyon hatası, belge başına süre; mükellef ve büro bazında. | T-7 | **bitti** 19.11 — rayda "Ölçüm" sayfası (bayrak `OLCUM_PANOSU` kapalı başlar, paket açık): değişmeden onaylanan (hedef en az %70), yüksek güvende düzeltilen (hedef %5 altı), kalibrasyon hatası, belge başına süre, onay bekleyen, sonradan ters çevrilen; güven seviyesine ve önerinin kaynağına göre isabet, banka eşleştirme, mükellefler; dönem ve kapsam (büro / mükellef) seçilir; pytest 384 + 8 atlandı, vitest 143/143, tip 0, build 0, bozma 17/17; tarayıcıda görüldü. Dal `t11-olcum-panosu`; kapanış notu aşağıda. Karar geçmişi (yeniden onaya gönderilen belgenin eski kararı) ve ekranda geçen süre sonra. |
| T-12 | **Pilot kurulum:** Docker ile büro bilgisayarına kurulum, kabul testleri, bozma testleri, geri yükleme provası. **K-22 (18.11):** müşteriye hiçbir şey elle kurdurulmaz; OCR motoru ve dil verisi dahil her bağımlılık kurulum paketinde gelir. | T-7, T-8 | **a bitti** 18.11 — tek komut paketi: depo kökünde `docker compose up --build`, http://localhost:5290 (Tuğçe GitHub'dan indirip dener); dal `t12a-tek-komut-kurulum`, commit edildi (main'e alınmadı); kapanış notu aşağıda. Kalan (18.11): sınırlı veritabanı hesabı, kabul testleri, geri yükleme provası, OCR motoru — sınırlı hesap ve geri yükleme T-12 b'de, motor T-18 a'da bitti; kabul testleri Tuğçe'nin bilgisayarında |
| T-12 b | **Güvenlik, yedek ve geri yükleme (iş listesi 12):** uygulama veritabanına sınırlı hesapla bağlanır (satır bazlı yalıtım gerçekten çalışır; süper şifre uygulamanın kutusunda yok); bütün uçları tarayan güvenlik testi; kapıda tarayıcı güvenlik başlıkları; her seferinde geri yüklenerek doğrulanan yedek; canlı veriyi silmeyen geri yükleme; güncellemeden önce kendiliğinden yedek ve göçün verinin kopyasında denenmesi. | T-12 a | **bitti** 19.11 — pytest 410 + 8 atlandı (kutuda görüntü testleri 7/7), vitest 143/143, tip 0, build 0, bozma 58/58 (24 güvenlik + 34 yedek); paket gerçekten kurulup denendi (yükseltme yolu, temiz kurulum, yedek, geri yükleme, tutmayan ve tutan güncelleme); tarayıcıda görüldü. Dal `t12b-guvenlik-yedek`; kapanış notu aşağıda. Yedek şifreleme, zamanlanmış yedek ve ekrandan yedek sonra (Mehmet'in kararı). |
| T-7a | **Tasarım dili ve onay kuyruğu prototipi:** premium kabuk (lacivert ray, üst çubuk, sunucu durumu), tasarım değişkenleri (renk, gölge, köşe, Figtree), Bugün sayfası (özet kutuları, örnek veri rozeti), onay kuyruğu prototipi (sahte belgeler: liste, ayrıntı, önerilen kayıt, güven rozeti, "neden" metni; onayla/düzelt/sonra), T-2/T-3'ün gerçek ekranları: mükellef listesi, yeni mükellef formu (NACE arama), mükellef kartı (etiket, mizan yükleme, düzen özeti, bulgular sözlükten, banka tablosu, araç kartı). | T-3 | **bitti** 04.11 — dal `tasarim-dili-onay-kuyrugu`; vitest 29/29, tip 0, build 0; 3 bozma kırmızı; tarayıcıda dört ekran görüldü (`docs/ekran/2026-11-04-*.jpg`). Gerçek kuyruk T-6/T-7 ile |
| T-13 | **Giriş, oturum, roller:** kullanıcı adı ve şifre (bcrypt), oturum çerezi, roller (büro yöneticisi, personel), büro bağlamı oturumdan, denetim kaydında `kim` gerçek kişi; giriş denemesi kilidi. T-1'de unutulmuş, T-3'te fark edildi. | T-1 | **bitti** 04.11 — dal `t13-giris-oturum`; göç 0003 (kullanıcılar, oturumlar, giriş denemeleri), `/api/oturum/{giris,cikis}`, `GET /api/oturum`, `/api/kullanicilar` (yalnız yönetici); büro oturumdan, depo sorgularında açık büro süzgeci (K-13). Kanıt: pytest 121/121 (16 yeni), vitest 44/44 (15 yeni), tip 0, build 0; 6 bozma kırmızı (biri önce yeşil kaldı → eksik test yazıldı); tarayıcıda giriş, çip, Kullanıcılar (`docs/ekran/2026-11-04-{giris,kabuk-oturum,kullanicilar}.jpg`). Main'de (f57051e) |
| T-14 | **Şifre değiştirme ve sıfırlama:** kullanıcı kendi şifresini değiştirir (mevcut şifre doğrulanır, yanlışı giriş kilidine sayılır, öteki oturumlar kapanır), yönetici bir çalışanın şifresini yeniler (kişinin oturumları düşer); Hesabım sayfası. T-13'ten çıktı. | T-13 | **bitti** 04.11 — dal `t14-sifre-degistirme`; `POST /api/hesap/sifre`, `POST /api/kullanicilar/{id}/sifre`, `/hesap`. Yolda bulunup düzeltildi: bağlantı bağımlılığı işlemi cevaptan SONRA kaydediyordu (yarış) → `scope="function"` + ölçen test. Kanıt: pytest 126/126 (5 yeni), vitest 51/51 (7 yeni), tip 0, build 0; 5 bozma kırmızı, yarış testi düzeltmesiz kırmızı; tarayıcıda Hesabım (`docs/ekran/2026-11-04-hesabim.jpg`). Main'de (4d00067) |
| T-15 | **Arayüz premium geçişi:** tasarım yönü (referanslar), tipografi, boşluk, renk derinliği, hareket, boş ve yükleniyor hâlleri; bütün ekranlar tek seferde yeniden giydirilir. Mehmet beğenmeden kapanmaz. | T-7a | **bitti** 04.11 (Mehmet: "Beğendim") — dal `t15-arayuz-premium`; yön `docs/tasarim/yon-2026-11-04.md` ("sakin lüks": Inter + Instrument Serif aksanı, lacivert ray, tek vurgu, ince çizgi + hafif gölge, iskelet ve boş durumlar, sayfa geçişi). Yeni davranış: mükellef araması, bulgular seviyeye göre gruplu ve katlanır, saate göre selam, gerçek mükellef özeti Bugün'de. Kanıt: vitest 57/57 (4 yeni), tip 0, build 0; 4 bozma kırmızı; altı ekran tarayıcıda (`docs/ekran/2026-11-04-t15-*.jpg`). Main'de (4d00067) |
| T-16 | **Dövizli fatura:** TL dışındaki para birimleri (USD, EUR ve ötekiler) için kayıt önerisi. Faturadaki kur (UBL `PricingExchangeRate`) okunur; yoksa belge tarihinin kuru müşavire sorulur ya da resmi kaynaktan alınır; tutarlar TL'ye çevrilir, nedenlerde kur ve kaynağı yazar; dövizli cari ve kur farkı ayrı ele alınır. Bugün dövizli fatura öneri almıyor (K-19: kur olmadan TL kaydı önerilmez). Mehmet 15.11: "mutlaka olsun". | T-4 b; Tuğçe: dövizli faturayı hangi kurla ve hangi cariye kaydediyor | **bitti (v1)** 18.11 — faturadaki kurla TL'ye: cari = ödenecek × kur, KDV ve tevkifat ayrı ayrı × kur, matrah farktan (kayıt dengeli, fark nedende); örnek paketin tek dövizli faturasında (dolar, tevkifatlı alış) cari satırı büronun fişiyle kuruşu kuruşuna aynı; KDV 4, tevkifat 22, matrah 26 kuruş farklı (büro KDV ve tevkifatı TL matrahtan oranla hesaplamış; soru Tuğçe'de); pytest 365 + 8 atlandı, vitest 136/136, tip 0, build 0, bozma 16/16; gerçek örnekte ölçüldü; tarayıcıda sahte mükellefle görüldü. Dal `t16-dovizli-fatura`; kapanış notu aşağıda. Kur yoksa elle kur, resmi kaynaktan kur, Luca döviz sütunları ve ödemede kur farkı sonra. |
| T-17 | **Dönem, tarih ve ters kayıt (Tuğçe'nin dört ilkesi, K-20):** kayıt üç tarih taşır — belge tarihi (belgeden), **fiş (muhasebeleştirme) tarihi** (kaydın hangi aya işleneceği; yeni), sisteme giriş zamanı (kayıttan ve denetim kaydından) — ve ayrıca **KDV dönemi** (yıl-ay; yeni). Fiş tarihi ve KDV dönemi varsayılan olarak belge tarihinden gelir; müşavir onay ekranında görür ve değiştirir. Mükellef başına **kapanmış ay** bilgisi (KDV'si beyan edilmiş son ay): kapanmış aya düşen belgede program tarihi kendiliğinden kaydırmaz, insana sorar. **Ters kayıt:** onaylanan kayıt silinmez, yerinde değiştirilmez; düzeltme = borç / alacağı ters çevrilmiş kayıt (+ istenirse doğru yeni kayıt), aslına bağlı, kim / ne zaman saklı; aktarılmış kaydın tersi de aktarılır. Yeni göç (yalnız ekler). Yasal süreler (VUK 219, KDVK 29/3) resmi metinden ya da Tuğçe'den doğrulanmadan koda sabitlenmez. Kaynak: `docs/arastirma/luca-sablonu-ve-tugce-ilkeleri-2026-11-18.md`. Mehmet 18.11: aktarımdan (T-8) önce. | T-7; Tuğçe 18.11 cevapladı: geç gelen fatura aynı yıldaysa olağan kayıt; yıl atlarsa maliyet 689, KDV indirim süresi içindeyse (fatura yılını izleyen yıl sonu; resmi metinden doğrulanacak) indirilir, sonrası 689 — 681 / 689 sorusu açık. **K-23:** Tuğçe'nin ters kayıt ekranı ve dönem kilidi fikri buraya girer | **bitti** 18.11 — dal `t17-donem-ters-kayit`; göç 0010; bayrak `KAYIT_DONEMI` (kapalı başlar, tek komut paketinde açık) |
| T-18 | **Görüntüden okuma (OCR, K-22):** önce taranmış PDF banka ekstresi (metin katmanı yoksa sayfa görüntüye çevrilir, OCR satırları okuyucuya gider; iki yoldan doğrulama ve bakiye zinciri aynı katılıkta), sonra Z raporu ve fiş fotoğrafı. Parity'nin görüntü kolu okunur ve mantığı alınır (sayfayı görüntüye çevirme, yön düzeltme, satır kurma); okuyucular gerçek belgeden yazılır (K-21). **Motor kurulum paketinde gelir, müşteriye elle kurdurulmaz** (Tesseract + Türkçe dil verisi + pypdfium2; geliştirmede de aynı kutu). **K-23:** Z raporu ekranı Tuğçe'nin fikrinden. | T-5 b1; T-12 ile paket; gerçek taranmış örnek (Tuğçe) | **a bitti** 18.11 — görüntüden okuma katmanı ve motoru: kurulum paketi Tesseract 5.3.0 + Türkçe, İngilizce, yön modellerini taşır (sürümler sabit); `uygulama/goruntu/` (PDF ya da fotoğraf → gri görüntü → satırlar; yön düzeltme; hücre yeniden okuma); motor isteyen testler kutuda (`--target deneme`). Kanıt: pytest 306 + 6 atlandı (bu bilgisayarda motor Türkçe modelsiz: gerçek motor isteyen 5 test gerekçesiyle atlanır), kutuda gerçek motorla 5/5 (Linux'ta bütün görüntü testleri 27/27), bozma 22/22, tek komut paketi açıldı (sağlık ok, motor ve üç model içinde). Dal `t18-goruntu-okuma`; main'de (29afeb4); kapanış notu aşağıda. **b (taranmış banka ekstresi okuyucusu) gerçek taranmış örnek gelince** (K-21); Z raporu ve fiş fotoğrafı okuyucusu iş listesinin 6. maddesi (örnek paketteki 6 fotoğraf maskeli incelendi). |
| T-19 | **Yevmiye, mizan ve muavin görünümleri (K-23):** onaylanan kayıtlardan mükellef başına yevmiye defteri, dönem mizanı ve hesap muavini (hesap ekstresi) ekranları; Tuğçe'nin uygulamasındaki fikirden, Constat'ın verisiyle, iki dilli; tutarlar iki bağımsız yoldan toplanır. | T-7, T-17 | **bitti** 18.11 — mükellef kartında "Defterler": Yevmiye · Mizan · Muavin, ortak dönem; pytest 338 + 8 atlandı, vitest 128/128, tip 0, build 0, bozma 12/12; tarayıcıda sahte mükellefle görüldü. Dal `t19-defter-gorunumleri`; main'de (eb3bde7); kapanış notu aşağıda. Excel'e indirme ve açılış bakiyesiyle birleşik mizan sonra. |
| T-20 | **Cari hesap bulma — geçmiş defterden öğrenme:** mükellefin geçmiş yevmiye defteri (muhasebe programının Excel dökümü) yüklenir; carilerin geçmiş kayıt açıklamaları öğrenilir; öneri motoru cariyi sırasıyla onay eşlemesi → geçmiş defter → plandaki ad → yeni cari ile bulur. | T-6, T-7 | **bitti** 18.11 — dal `t6b-cari-bulma`; göç 0009; bayrak `DEFTER_ICE_AKTARMA` (kapalı başlar, tek komut paketinde açık) |
| T-21 | **Z raporu ve fiş fotoğrafı (iş listesi 6, K-23):** yazar kasanın gün sonu (Z) raporunun fotoğrafı görüntüden okunur (T-18 a katmanı), Tuğçe'nin kontrolleri ve iki yoldan toplamlarla denetlenir, okunamayanı müşavir fotoğrafa bakıp tamamlar; tutarlı Z belge olur, kayıt önerisi (100 nakit · 108 kart · 600 satış · 391 KDV, oran oran) onaydan Luca'ya (ZR) gider. Sonra alış fişi (gider fişi) fotoğrafı. | T-18 a, T-7, T-8 | **a bitti** 18.11 — Z raporu: pytest 331 + 8 atlandı, kutuda gerçek motorla Z okuma 2/2 (düz ve yan çekilmiş fotoğraf), vitest 124/124, tip 0, build 0; bozma 18/18; tarayıcıda sahte mükellefle görüldü. Dal `t21-z-raporu`; main'de (9b29310); kapanış notu aşağıda. **b (alış fişi fotoğrafı) bekliyor:** gider hesabı ve kartla ödenen fişin karşı hesabı Tuğçe'ye soruldu; bir fotoğrafta birkaç fiş ayrılmalı (örnek pakette 2 fotoğraf). |
| T-22 | **Alışta mal / gider ayrımı (iş listesi 8):** alış faturasının hangi hesaba (ticari mal 153, gider 770 / 760 / 740, demirbaş …) yazılacağı satıcının geçmiş defterdeki alışlarından öğrenilir; carisi bulunan satıcının alışları çoğunlukla aynı hesaptaysa yeni faturası o hesaba önerilir. Sıra: müşavirden öğrenilen kural → geçmiş defter → kalem kelimesi → varsayılan. | T-20 | **bitti** 18.11 — Tuğçe'nin örneğinde (zaman ayrımlı: her fatura yalnız kendinden önceki fişlerden öğrenir) alışta doğru hesap 40 → 52 / 66 (%61 → %79), kaydın tamamı aynı 32 → 43 (%48 → %65); sektör bilinmezse 9 → 37 (%14 → %56); doğru öneri bozulmadı, satış önerileri değişmedi; pytest 354 + 8 atlandı, vitest 132/132, tip 0, build 0, bozma 20/20; gerçek örnekte ölçüldü; tarayıcıda sahte mükellefle görüldü. Dal `t22-mal-gider-ayrimi`; kapanış notu aşağıda. Bir faturada hem mal hem gider (karışık) olan alış ve geçmişi olmayan satıcı sonra. |
| T-9 c | **Banka hareketinden kayıt (K-27, K-28):** elle cari bağlama ("cari seç", "yeni cari aç", seçimin öğrenilmesi), açıklamadaki fatura numarasından eşleştirme, onaylanan eşleşmeden kayıt önerisi (tahsilat, ödeme, banka masrafı, POS yatışı, kendi hesapları arası transfer; gün başına tek fiş; onay kuyruğu → Luca). **K-43 (19.11):** kalan hareketlerin (maaş, kredi kartı borcu, kredi, çek, kasa, avans …) karşı hesabı geçmiş defterdeki banka fişlerinden öğrenilir (orta güven); öneri yoksa müşavir hesabı seçer, program hatırlar; ortaklar hesabı ve kasa kendiliğinden yazılmaz; isabet işe başlarken gerçek veriyle ölçülür. | T-9 b, T-7, T-8, T-20 | **ilk kısım bitti** 21.11 (onaylanan eşleşmeden gün başına banka fişi önerisi → onay kuyruğu → Luca) — dal `t9c-banka`. Kanıt: pytest 494 + 8 atlandı, vitest 164/164, tip 0, build 0, bozma 16/16; sahte veriyle (K-27: önce sahte veri). **İkinci kısım başladı 22.11:** başlangıç ölçümü gerçek pakette, eşik 0,80 (K-59); **(1) açıklamadaki fatura numarası bitti** — dal `t9c2-fatura-numarasi`. Kanıt: pytest 551 + 8 atlandı (6 yeni), vitest 192/192, tip 0, build 0, bozma 11/11; gerçek pakette 1 hareket numarayla doğru faturaya (defterle doğrulandı); tarayıcıda görüldü. **Kalan:** elle cari bağlama (cari seç / yeni cari aç, seçimin öğrenilmesi), K-43 (kalan hareketlerin karşı hesabı geçmiş defterden), transferde öteki 102 hesabı, gerçek veriyle son ölçüm, bayrakların pakete eklenmesi. Kapanış notları aşağıda. |
| T-23 | **İade faturası için öneri (K-30 a):** gelen iade (satıştan iade) ve kesilen iade (alıştan iade) kalıplarıyla kayıt önerisi; büronun düzeni geçmiş defterden; güven orta; hangi faturanın iadesi olduğu gösterilir. | T-6, T-20 | **bitti** 21.11 (tevkifatlı iade hariç) — dal `t23-iade`. Kanıt: pytest 490 + 8 atlandı, vitest 162/162, tip 0, build 0, bozma 13/13; gerçek pakette 3 iade faturasının 3'ünde öneri büronun fişiyle bütün satırlarıyla aynı (eskiden 3'ü de uygulanamaz). Kapanış notu aşağıda. |
| T-5 c | **Tanınmayan PDF'lerin bankaya göre sayılması (K-29):** hangi bankanın PDF okuyucusunun önce yazılacağını rakam söyler. | T-5 b | **bitti** 21.11 — dal `t5c-pdf-sayimi`. Kanıt: pytest 500 + 8 atlandı, vitest 167/167, tip 0, build 0, bozma 13/13; tarayıcıda görüldü. Kapanış notu aşağıda (T-5 c). |
| T-12 c | **Yedek: şifreli, otomatik, ekranda (K-24, K-25, K-31):** parola + kurtarma kodu; günde bir otomatik yedek, saklama kuralı, ikinci yer; yöneticiye Yedekler sayfası ("şimdi yedek al" istek bırakır; program ana şifreyi görmez). | T-12 b | **bitti** 21.11 — dal `t12c-yedek`. Kanıt: pytest 523 + 8 atlandı, vitest 177/177, tip 0, build 0, bozma 28/28; paket ayrı adla kurulup denendi, tarayıcıda görüldü. Kapanış notu aşağıda (T-12 c). |
| T-24 | **Hesap planı: bütün hesaplı mizan + geçmiş defter + açık uyarı (K-34):** (1) yalnız bakiyesi olan hesapları taşıyan mizanda açık uyarı ve çaresi ("mizanı bütün hesaplarla yeniden alın ya da geçmiş defteri yükleyin"; bugünkü "toplamlar tutarsız" bulgusu bu cümleye döner); (2) geçmiş defterde görülüp planda olmayan hesapların plana kendiliğinden eklenmesi ("defterden" işaretli) ve düzenin yeniden çıkarılması; (3) bakiyeli mizan düzeninde okuyucunun üç eksiği (işletme adı, tarih aralığı, genel toplam satırı); (4) hesap planı değişince (yeni mizan ya da defter yüklemesi) onay bekleyen öneriler yeniden üretilir — T-25'te görüldü (19.11): eski öneri, sonradan programda başkasına açılmış yeni cari kodunu taşımaya devam ediyor. Ayrı hesap planı okuyucusu yok (gelen dosya bütün hesaplı mizandı). **Müşavirin cevabı (19.11 14:01):** mizanda yalnız bakiyeli hesaplar, açık mizanda bakiyesi olmasa da hareket görmüş hesaplar görünür — yani hiç hareket görmemiş hesap açık mizanda da yok; (1)'deki uyarı ve çare metni buna göre yazılır, hareketsiz hesapları da içeren hesap planı listesi alınabiliyor mu Tuğçe'ye sorulacak (S6). | T-2, T-3, T-20 | **bitti** 21.11 — dal `t24-hesap-plani`. Kanıt: pytest 441 + 8 atlandı (8 yeni), vitest 151/151 (3 yeni), tip 0, build 0, bozma 34/34 (25 sunucu, 9 ekran); gerçek veride bakiyeli mizan + yevmiye defteri → plana 307 hesap (307'si açık mizanda var), KDV düzeni 2 → 8, gider hesabı 0 → 17, maliyet seçeneği yok → 7/A; tarayıcıda sahte bakiyeli mizan ve defterle görüldü (`docs/ekran/2026-11-21-t24-{bakiyeli-mizan,defter-plana-eklendi,defterden-hesap}.jpg`). Kapanış notu aşağıda. |
| T-25 | **Yeni cari kodu (K-35):** (1) hata: cariler tek ara grubun altındayken kod yanlış basamakta öneriliyor (120.01.004 yerine 120.004); (2) hata: iki farklı yeni cariye aynı kod — numara bilinen her kaynaktan hesaplanır (mizan, geçmiş defter, programın kendi önerdikleri, onaylananlar); (3) onayda aynı kod başka bir cariye verilmişse kayıt yazılmaz, açık hata verilir; (4) mizan eksik ya da eskiyse öneride "bu numara dolu olabilir, kontrol edin" yazar (yeni hesap onay ekranında bugün de "Yeni hesap" diye işaretli, kodu değiştirilebiliyor); (5) Luca dosyası hazırlanırken "bu dosyada şu yeni cariler var" listesi çıkar. | T-6, T-7, T-8, T-20 (T-24 beklenmedi: mizanın eksikliği toplam yollarından anlaşılıyor) | **bitti** 19.11 — dal `t25-yeni-cari-kodu`. Kanıt: pytest 426 + 8 atlandı (16 yeni), vitest 146/146 (3 yeni), tip 0, build 0, bozma 30/30 (bozunca kırmızı, geri alınca yeşil); tarayıcıda sahte mükellefte üç yeni satıcı 320.01.004 / 005 / 006 (eskiden üçü de 320.004), başkasının yeni koduna yazma denemesi 409 ve açık cümle, Luca bölümünde yeni hesap listesi (`docs/ekran/2026-11-19-t25-yeni-cari-luca.jpg`). Kapanış notu aşağıda |
| T-26 | **Tevkifatlı alış (K-36):** (1) mükellef başına tevkifat tablosu — tevkifat türü (kod ve oran) → matrah hesabı, 360 kırılımı, "sorumlu sıfatıyla" indirilecek KDV hesabı; mizandaki hesap adlarından ve geçmiş defterden öğrenilir; (2) öneride indirilecek KDV iki satır, 360'ta oranın kırılımı, matrah tevkifat türünün hesabına; karışık faturada kalem kalem ayırma; (3) tabloda karşılığı yoksa bugünkü davranış + açık neden + düşük güven; (4) müşavirin düzeltmesi tabloyu günceller; (5) **tevkifatlı satış (K-46, 19.11):** alıcı borç (matrah + tahsil edilen KDV), oranın satış kırılımı ve hesaplanan KDV kırılımı alacak, tevkif edilen KDV için 136 / 392 izleme çifti — tablo satış tarafını da tutar; tablonun ekranı arayüz işinde. **Müşavirin cevabı (19.11 14:04):** KDV'nin ikiye ayrılması doğrulandı (kırılım beyannamede farklı yerde gösteriliyor; tevkif edilen kısım 2 No'lu beyannameyle ödenince indirildiği için ayrı izleniyor); örnek fişte kalıp aynı, ama 360 kırılımı ve matrah hesabı örnek firmadakinden farklı — kırılımlar mükellefe göre değişiyor, tablo mükellef başına öğrenilir (kod ezberlenmez). | T-6, T-20, T-22, T-24 | **(1), (2), (3), (5) bitti** 21.11 — dal `t26-tevkifat`. Kanıt: pytest 454 + 8 atlandı, vitest 153/153, tip 0, build 0, bozma 23/23 (20 sunucu, 3 ekran); gerçek veride 7 tevkifatlı alış faturası: 360 kırılımı 5/7 → 7/7, KDV iki satır 0/7 → 7/7, ana hesap 4/7 → 6/7, fiş bütünüyle büronunkiyle aynı 0/7 → 5/7. **(4) bitti** 22.11 (T-26 b, K-61) — dal `t26b-tevkifat-ogrenme`; geçmiş defterden de öğrenir. Kanıt: pytest 588 + 8 atlandı (yeni 17), vitest 206/206 (yeni 5), tip 0, build 0, bozma 34/34 (31 + 3'ü testler güçlendirilince; 20 saf kural, 10 uç, 4 ekran); gerçek veride (uygulamanın koduyla, zaman ayrımlı) adlar varken öneri değişmedi (360 7/7, KDV satırları 7/7, fiş 6/7); adına tevkifat işareti yazmayan büro benzetiminde 360 2/7 → 7/7, KDV satırları 0/7 → 7/7, fiş 0/7 → 5/7, tevkifatsız alışların KDV'si 2/59 → 59/59 (defter + onay); defterin içinde sırayla öğrenme 17 doğru / 2 bilgi yok / 0 yanlış; tarayıcıda denendi (ekrandan düzeltme → sıradaki tevkifatlı öneri hemen büronun kalıbıyla, "onayınızdan öğrenildi"; defterli mükellefte "geçmiş defterden öğrenildi"); paket ayrı adla kurulup denendi (şema 26; düzeltmeden sonra ikinci fatura büronun kalıbıyla, yüksek güvende), sonra silindi. Kapanış notları aşağıda (T-26 ve T-26 b). |
| T-16 b | **Dövizli fatura: TL tutarlar ödenecekten geriye (K-37):** tek KDV oranlı dövizli faturada cari = ödenecek × kur; matrah = cari ÷ (1 + KDV oranı × (1 − tevkifat oranı)); KDV = matrah × oran; tevkifat = KDV × tevkifat oranı; kalan kuruş matraha, nedeniyle. Çok oranlı, KDV dışı vergili, iskontolu ya da yuvarlamalı faturada bugünkü yol kalır ve nedeni yazılır. Güven orta kalır; Tuğçe'den iki üç dövizli fatura ve fişi istenir, tutarsa güven yükseltilir. | T-16 | **bitti** 21.11 (ek dövizli örnekle güven yükseltme hariç: D4) — dal `t16b-doviz-yontemi`. Kanıt: pytest 484 + 8 atlandı, vitest 160/160, tip 0, build 0, bozma 19/19; gerçek veride paketin dövizli faturası (tevkifat tablosu açıkken) büronun fişiyle bütün satırlarıyla aynı. Kapanış notu aşağıda. |
| T-27 | **KDV dışı vergiler: özel iletişim vergisi ayrı satır (K-38):** alış faturasındaki özel iletişim vergisi (vergi kodu 4080 / 4081) ayrı satırda 689'un ilgili kırılımına (plan adından ya da geçmiş defterden; yoksa 689'a "yeni hesap" + neden); öteki KDV dışı vergiler bugünkü gibi ana satıra; müşavirin düzeltmesinden vergi türü başına öğrenme; vergi adı listesinin resmî kod listesinden doğrulanması (4081). | T-6, T-20, T-26 | **bitti** 21.11 (+ **T-27 b bitti** 22.11, K-62: müşavirin düzeltmesinden vergi türü başına öğrenme — dal `t27b-vergi-ogrenme`; kanıtı T-27 b notunda) — dal `t27-oiv`. Kanıt: pytest 457 + 8 atlandı, vitest 153/153, tip 0, build 0, bozma 7/7; gerçek veride ÖİV'li ve fişi pakette olan 1 faturada 689 satırı büronunkiyle kod ve tutarıyla aynı; 4081'in adı resmî vergi türü listesinden düzeltildi. Kapanış notu aşağıda. |
| T-17 b | **Geç gelen fatura kuralı (K-39):** alış faturasında fiş yılı = belge yılı + 1 ise gider satırları 689'a, KDV indirilecek hesapta; KDV dönemi belge yılını izleyen yılın sonunu aşıyorsa gider de KDV de 689'a. Onay ekranında fiş tarihi ve KDV dönemi seçilince program satırları kurala göre yeniden kurar ve nedenini yazar (kendiliğinden kaydetmez). **K-47 (19.11):** mal alışı da gider gibi önerilir ("kontrol edin" notuyla; Tuğçe'ye teyit); demirbaş satırına dokunulmaz, "geçmiş yıl için amortisman ayrılmaz" notu. 689 alt hesabı plandan, yoksa "yeni hesap"; müşavirin seçimi hatırlanır. Süresi geçmiş KDV indirilecek hesapta bırakılırsa açık uyarı. Seyrek durum (müşavir: "neredeyse hiç"): sıranın sonunda, küçük işlerle. | T-17, T-7 | **bitti** 21.11 — dal `t17b-gec-fatura`. Kanıt: pytest 508 + 8 atlandı, vitest 172/172, tip 0, build 0, bozma 22/22; tarayıcıda görüldü. Kapanış notu aşağıda (T-17 b). |
| T-21 c | **Z raporu: çok sayfalı PDF ve çift satış uyarısı (K-40):** (1) PDF'in her sayfası ayrı Z raporu olarak okunur ve doğrulanır, yükleme sonunda sayfa sayfa sonuç (bugün yalnız ilk sayfa okunuyor, ötekiler sessizce atlanıyor); (2) aynı gün hem Z raporu hem satış faturası varsa ikisinin önerisinde de açık uyarı — tutar kendiliğinden düşülmez, uyarı sayılır; (3) tek fotoğrafta birden çok rapor sezilirse "tek tek çekin" uyarısı. ~~Tuğçe'ye soru: böyle günlerde nasıl kaydediyorlar.~~ **Müşavirin cevabı (19.11 14:00):** Z'den fatura düşülmüyor; mükellefler "fatura kesiyorsan fiş kesme" diye bilgilendiriliyor, büro önüne ne gelirse kaydediyor, mükerrer riski mükellefte — (2)'deki uyarı yeter, düşülmüş kayıt önerilmez. | T-21, T-18, T-4 | **(1) bitti** 19.11 — dal `t21c-z-cok-sayfali-pdf`. Kanıt: pytest 432 + 9 atlandı (6 yeni), kutuda gerçek motorla 8/8 (1 yeni: üç sayfalı PDF, ortadaki yan taranmış), vitest 148/148 (2 yeni), tip 0, build 0, bozma 27/27; tarayıcıda sahte üç sayfalık PDF ekrandan yüklendi → üç ayrı Z raporu, üçü de tutarlı (`docs/ekran/2026-11-19-t21c-z-cok-sayfali-pdf-{liste,sayfa}.jpg`). Kapanış notu aşağıda. **(2) ve (3) bitti** 21.11 — dal `t21c-z-uyarilari`. Kanıt: pytest 497 + 8 atlandı, vitest 166/166, tip 0, build 0, bozma 9/9; tarayıcıda görüldü. Kapanış notu aşağıda (T-21 c (2)(3)). |
| T-16 c | **Faturada kur yoksa kur girişi (K-41):** dövizli faturada kullanılabilir kur yoksa onay ekranında "kur" kutusu ve hangi kurun yazılacağı (fatura tarihinden bir gün önceki Merkez Bankası döviz alış kuru); kur girilince TL kayıt K-37'deki yolla kurulur; kur kayıtla saklanır, denetim kaydına yazılır; eksik kur sayılır. İnternetten kur çekme yok. | T-16 b, T-7 | **bitti** 21.11 (T-16 b ile birlikte; kapanış notu T-16 b'de). Kur onay kuyruğunda değil belgenin önerisinin altında: kursuz öneri "uygulanamaz" olduğundan kuyruğa hiç girmiyor. |
| T-22 b | **Hizmet sektöründe varsayılan gider hesabı 740 (K-42):** NACE hizmet sektörüyse tanınmayan alış kaleminin varsayılanı 740 (planda en çok kullanılan alt hesap); tanınan genel giderler 770'te kalır. Ayar bayrağıyla kapalı başlar; hizmet firması örneğiyle (mizan + defter) ölçülünce açılır. **19.11: T-28'in parçası oldu (K-48).** | T-22, T-3 | **bitti** 21.11 (T-28'in parçası: hizmet sektöründe tanınmayan kalem 740; aynı bayrak). |
| T-28 | **Sektöre göre sınıflandırma (K-48; e-postadaki kuralın 1. ve 9. bölümü):** (1) mükellef kartında birden çok NACE kodu; (2) kalem kelimeleri sektöre bakar — kalem mükellefin kendi faaliyet konusuna giriyorsa (NACE tanımıyla örtüşüyorsa) mal alışı; (3) sektör tipine göre varsayılan: ticaret 153, hizmet 740 (T-22 b), imalat 150; genel gider kelimeleri 770; (4) her kural kapalı başlar, gerçek veriyle ölçülür (bugün: geçmişsiz 47 / 67). Dil modeli ayrı karar (K-30 b): ölçüm yinelendikten sonra. | T-22, T-3, T-24 | **bitti** 21.11 (dil modeli ayrı karar: K-30 b) — dal `t28-sektor`. Kanıt: pytest 467 + 8 atlandı, vitest 154/154, tip 0, build 0, bozma 19/19; gerçek veride (ticaret firması, vekil NACE kodlarıyla) değişen öneri 0, bozulan 0; tarayıcıda görüldü. Kapanış notu aşağıda. |
| T-29 | **Sabit kıymet değerlendirmesi (K-49; e-postadaki kuralın 2–8. bölümü):** (1) yıllık sınır tablosu (yıl → doğrudan gider yazma haddi; ayar, her yıl güncellenir); (2) aday bulma: kalem demirbaş / taşıt / makine türünde ve mükellefin işi o malı satmak değil; (3) alet, edevat, mefruşat ve demirbaşta tutar kontrolü — sınırın altı gider ("doğrudan gider yazılabilir"), üstü sabit kıymet hesabı; takımda toplam tutar; (4) onay ekranında üç soru (bir yıldan fazla kullanım; ayrı varlık / yedek parça-bakım / değer artırıcı; kullanıma hazır) ve cevaba göre satır; (5) sabit kıymet önerisi hiçbir zaman yüksek güvenle gelmez; (6) yaygın kalemler için faydalı ömür ve oran tablosu (resmî listeden). Amortisman kaydı muhasebe programında. Gerçek örnek gelince ölçülür. **Müşavirin cevabı (19.11 14:00):** sınırın altındaki demirbaş gidere yazılıyor; hesap ne için alındığına göre değişir ama genelde 770'in altında "gider yazılabilen küçük demirbaşlar" hesabı — sınırın altı için varsayılan hesap planda bu adla aranır, yoksa üst hesap + "hesap açın" notu. | T-6, T-7, T-28 | **bitti** 21.11 (gerçek sabit kıymet örneğiyle ölçüm hariç: D1) — dal `t29-sabit-kiymet`. Kanıt: pytest 475 + 8 atlandı, vitest 157/157, tip 0, build 0, bozma 18/18; gerçek veride değişen öneri 0 (örnekte sabit kıymet alışı yok); tarayıcıda görüldü. Kapanış notu aşağıda. |
| T-30 | **Ay sonu KDV durumu (K-50; e-postadaki kuralın 10. bölümü):** (1) hesap: ay ve mükellef başına hesaplanan KDV, indirilecek KDV, sorumlu sıfatıyla (tevkifat), önceki aydan devreden, fark; yalnız onaylanan kayıtlardan, KDV dönemine göre; toplam iki yoldan; onay bekleyen belge varsa "rakam eksik"; (2) büro geneli "KDV durumu" sayfası (arayüz elden geçirilirken); (3) mükellef başına Excel / PDF ve "e-posta metni hazırla" — program e-posta göndermez. **Müşavirin cevabı (19.11 14:00–14:05):** "KDV raporu diye bir şey yok, kimseye bir şey gitmiyor"; mükellefe yalnız tahakkuk fişi gönderiliyor — (3)'ün karşılığı yok, **kapsam Mehmet'in kararını bekliyor** (öneri: (3) çıkar, (2) büronun kendi kontrolü için isteğe bağlı kalır). Hesapta (1) sorumlu sıfatıyla indirilecek KDV (191.109) öteki indirilecek KDV ile toplanmaz: büro, 2 No'lu beyannamenin vergisi ödenmediyse ay sonu tahakkuk fişinde bu tutarı 192'ye alıyor (örnek fiş; resmî metinden doğrulanacak). | T-17, T-19, T-26 | **(1) hesap bitti** 21.11 — dal `t30-kdv-durumu`. Kanıt: pytest 513 + 8 atlandı, bozma 13/13; uç gerçek isteklerle denendi (sayfa arayüz işinde, K-50 d). Kapanış notu aşağıda (T-30 ilk kısım). (2) sayfa T-38'de bitti (22.11); (3) çıkarıldı — Mehmet 22.11 "Evet, çıkar" (K-69). |
| T-31 | **Kod koruması (K-52):** (1) açılış sözleşmesi — her girişte "okudum, anladım, kabul ediyorum" denmeden program açılmaz; metin Mehmet'le konuşulup kesinleşir; (2) süreli, kuruluma bağlı lisans anahtarı (saat geri alınırsa da açılmaz; veri ve yedek kilitlenmez); (3) "tüm hakları saklıdır" notu; (4) Tuğçe'ye kod değil hazır paket (kod gizlenmiş), pakete özel gizli iz, değişiklik kilidi. | T-12 c | **(1) bitti** 21.11 — dal `t31-sozlesme`; metin TASLAK (bayrak pakette kapalı); yetkili mahkeme Adana (K-56, metin sürümü taslak-3). Kanıt: pytest 525 + 8 atlandı, vitest 180/180, tip 0, build 0, bozma 12/12; tarayıcıda görüldü. **(2) bitti** 21.11 — dal `t31-lisans`. Kanıt: pytest 541 + 8 atlandı (16 yeni), vitest 189/189 (9 yeni), tip 0, build 0, bozma 35/35; tarayıcıda ayrı, boş bir deneme veritabanıyla görüldü. **(2) ek: kısa süreli anahtar (K-54) bitti** 21.11 — dal `t31-kisa-sureli`: bitiş uyarısı anahtarın süresine göre, araçta `yenile`. Kanıt: pytest 543 + 8 atlandı (2 yeni), vitest 189/189, tip 0, build 0, bozma 16/16; tarayıcıda ayrı deneme veritabanıyla görüldü. **(3) bitti** 21.11 — dal `t31-yazili-koruma`: LICENSE (TR + EN), giriş sayfasında ve kabukta telif satırı, derlenmiş betiğin başında not. Kanıt: vitest 192/192 (3 yeni), tip 0, build 0, bozma 7/7; tarayıcıda görüldü (masaüstü, telefon, İngilizce). **(2) ek 2: saat sayacı (K-57) bitti** 22.11 — dal `t31-saat-sayaci`: program açıkken geçen gerçek süre ayarlanamayan saatle sayılır. Kanıt: aşağıda kapanış notunda. (4) sırada. |
| T-32 | **Arayüz (K-58'in 4. işi; önce konuşulur):** (1) mükellef sayfası sekmelere (Özet, Belgeler, Banka, Kayıtlar, Defterler, Ayarlar) ve Özet'te bekleyen işler; (2) tek yükleme kutusu — dosyanın türünü program içinden bulur, kaydetmeden söyler, emin değilse sorar; sonra konuşulacaklar: Bugün sayfası (yapılacaklar), büro geneli KDV durumu, öğrenilenler ekranı, görünüş. | T-7a, T-15 | **bitti** 22.11 — dal `t32-arayuz-deneme`, Mehmet 11:35'te "Ana koda al"; paket ayrı adla kurulup denendi. Kanıt: pytest 616 + 8 atlandı, vitest 226/226, tip 0, build 0, bozma 41/41; tarayıcıda görüldü. |
| T-33 | **Mizan uçları yevmiye defterini reddeder (T-32 bulgusu):** mizan okuyucusu defterin sütun başlığını da kabul ettiği için yevmiye defteri mizan diye kaydediliyordu; artık 400 ve açık uyarı, hiçbir şey yazılmaz, ret sayılır. | T-32 | **bitti** 22.11 — dal `t33-mizan-defter-reddi`, Mehmet 11:42'de "Evet, düzelt". Kanıt: pytest 619 + 8 atlandı, vitest 227/227, tip 0, build 0, bozma 6/6; tarayıcıda görüldü. |
| T-34 | **Bugün sayfası: yapılacaklar (K-58'in 4. işinin 3. konusu):** mükellef başına bekleyen işler tek listede (onay, banka, Luca, mizan), etiket işin yerine götürür; onay kuyruğunda mükellef süzgeci. | T-32 | **bitti** 22.11 — dal `t34-bugun-yapilacaklar`, Mehmet 12:31'te "Ana koda al"; paket ayrı adla kurulup denendi. Kanıt: pytest 626 + 8 atlandı, vitest 231/231, tip 0, build 0, bozma 16/16; tarayıcıda görüldü. |
| T-35 | **Öğrenilenler ekranı (K-58'in 4. işinin 4. konusu; K-36 f):** mükellef sayfasında programın öğrendikleri tek sekmede — kayıt kuralları, cari eşlemeleri, tevkifat hesapları, KDV dışı vergi hesapları, banka açıklama kalıpları; her biri kaynağıyla. | T-32 | **bitti** 22.11 — dal `t35-ogrenilenler`, Mehmet 13:54'te "Ana koda al"; paket ayrı adla kurulup denendi. Kanıt: pytest 635 + 8 atlandı, vitest 236/236, tip 0, build 0, bozma 33/33; tarayıcıda görüldü. |
| T-36 | **Satış hesabı: oran yazmayan yaprak (T-35 yan bulgusu; K-67):** orana uyan 600 yaprağı yoksa oran yazmayan yaprak, o da yoksa üst hesap; her düşüş nedeniyle ve güveni düşürür (fatura ve Z raporu). | T-6 | **bitti** 22.11 — dal `t36-satis-hesabi`, bayraksız düzeltme. Kanıt: pytest 638 + 8 atlandı, vitest 236/236, tip 0, build 0, bozma 11/11; tarayıcıda görüldü. |
| T-37 | **Vergi türü adları resmî listeyle (T-35 yan bulgusu; K-68):** `VERGI_TURLERI` GİB'in resmî listesiyle eşitlendi (7 yanlış ad düzeltildi, 11 eksik kod eklendi); ad yalnız faturada yazmıyorsa kullanılır. | T-4 | **bitti** 22.11 — dal `t37-vergi-kodlari`, bayraksız düzeltme. Kanıt: pytest 639 + 8 atlandı, vitest 236/236, tip 0, build 0, bozma 4/4; tarayıcıda görüldü. |
| T-38 | **KDV durumu sayfası (K-58'in 4. işinin 5. konusu; T-30'un ikinci kısmı; K-50, K-69):** büro geneli "KDV durumu" sayfası — ay seçilir, her mükellef bir satır; Excel / e-posta yok (büronun kendi kontrolü). | T-30 | **bitti** 22.11 — dal `t38-kdv-durumu-sayfasi`, Mehmet 17:18'te "Ana koda al". Kanıt: pytest 639 + 8 atlandı, vitest 241/241, tip 0, build 0, bozma 13/13; tarayıcıda görüldü. |
| T-39 | **Görünüş: beyaz menü, mavi ana renk (K-58'in 4. işinin son konusu; K-70):** siyaha yakın lacivert kalktı — düğmeler ve seçili etiketler mavi, giriş paneli mavi, sol menü beyaz. | T-15 | **bitti** 22.11 — dal `t39-gorunus`, Mehmet 18:28'te "Ana koda al". Kanıt: vitest 241/241, tip 0, build 0 (sunucu tarafına dokunulmadı; davranış değişmedi — doğrulama tarayıcıda gözle); tarayıcıda görüldü. |
| T-40 | **Hazır paket: kod gizleme — makine kodu (K-58'in 5. işinin ilk parçası; T-31 (4); K-71):** pakette arka ucun okunur kodu yok; uygulama tek makine kodu modülüne derlenir, yapım derleme denetiminden geçer, testler derlenmiş hâliyle koşar. | T-31, T-12 b, T-18 | **bitti** 22.11 — dal `t40-makine-kodu`, Mehmet 19:54'te "Ana koda al". Kanıt: pytest 643 + 8 atlandı (kaynak kod); derlenmiş kodla kutuda 646 + 2 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok), görüntü testleri kutuda 8/8; vitest 241/241, tip 0, build 0; bozma 12/12 (+ derleme denetimi gerçek derlenmiş dosyada 3/3). |
| T-41 | **Hazır paket: gizli iz (K-58'in 5. işinin ikinci parçası; T-31 (4); K-72):** her teslim paketine büroya özel gizli iz; kurulum numarası izi örtülü taşır, lisans aracı numaradan paketin kime verildiğini okur ve tutmayan numaraya anahtar üretmez; anahtar yalnız o pakette geçer. | T-31, T-40 | **bitti** 22.11 — dal `t41-gizli-iz`, Mehmet 22:30'da "Ana koda al". Kanıt: pytest 653 + 8 atlandı (kaynak kod); derlenmiş kodla kutuda 653 + 3 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok); vitest 241/241, tip 0, build 0; bozma 17/17. |
| T-42 | **İki özel depo (K-58'in 5. ve 6. işi arasında; K-73):** `parity-finance-platform/constat` (açık: bütün kaynak kodu, Tuğçe kurcalar) ve `parity-finance-platform/constat-calistir` (korumalı hazır paket, Tuğçe müşterilere deneme için verir); her birinin rehberi amacını ve kurulumunu anlatır. | T-40, T-41 | **bitti** 23.11 — açık depo gönderildi (22.11 22:47; 23.11 03:20 güncel main), korumalı depo açıldı ve ilk sürüm yüklendi (23.11 03:24: v0.1.0-20261123.0245, zip 239 MB); Tuğçe ikisini de okuma izniyle görüyor. Kanıt ve kapanış notu aşağıda. |
| T-43 | **Değişiklik kilidi: mühür (K-58'in 5. işinin üçüncü parçası; T-31 (4); K-74):** teslim paketinde paketin dosyalarının özetleri derlenmiş koda gömülür; değişen, eklenen ya da silinen dosya varsa program açılmaz, kurulum durur; kutular salt okunur. | T-40, T-41 | **bitti** 22.11 — dal `t43-muhur`, Mehmet 23:30'da "Ana koda al". Kanıt: pytest 660 + 9 atlandı (kaynak kod); derlenmiş kodla kutuda 661 + 3 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok); vitest 241/241, tip 0, build 0; bozma 14/14. |
| T-44 | **Deneme dağıtımı izi (K-75):** lisans aracında bir iz "deneme dağıtımı" diye işaretlenir (`paket-izi --dagitim`); bu paketten gelen numaraya anahtar her müşterinin adıyla üretilir. | T-41 | **bitti** 22.11 — dal `t44-deneme-dagitimi`, yalnız Geliştirici'nin aracı (programa dokunmaz), testten sonra ana koda alındı. Kanıt: araç testleri 8/8 (test_lisans_araci.py + test_lisans_araci_iz.py, 1 yeni test), bozma 5/5; program kodu değişmedi (araç hiçbir pakete girmez): son tam koşular T-43'teki gibi geçerli. |
| T-45 | **Mizan yokken yeni cari kodu (K-79'un 1. işi; K-80):** her karşı tarafa bilinen kodların üstünden sıralı kendi kodu (eskiden kökün kendisi: ikinci firma onayda 409); öneride "mizan yok" uyarısı; 409 cevabında kodun kimde olduğu ve sıradaki boş kod. | — | **bitti** 25.11 — dal `t45-mizansiz-cari-kodu`, Mehmet 03:03'te "Ana koda al". Kanıt ve kapanış notu aşağıda. Tuğçe'nin paketine yeni sürümle girecek. |
| T-46 | **Mizan yükleme sorunu (K-79'un 2. işi):** Tuğçe'nin kabul denemesinde mizan yüklenemedi. Neden (25.11'de bulundu): adında ı, İ, ş, ğ olan dosya hiç gönderilmiyordu (Tuğçe'nin mizanlarının adında "İ" var). | — | **bitti** 25.11 — dal `t46-dosya-adi`, Mehmet 09:27'de "Ana koda al". Kanıt ve kapanış notu aşağıda. Tuğçe'nin paketine yeni sürümle girecek; Tuğçe mizanı yeniden yükleyince kesinleşir. |
| T-47 | **Güven yüzdeleri ekrandan kalkar (K-79'un 3. işi; K-81):** yerine "Hazır / Kontrol gerekli" ve nedenler; yüzde yalnız Ölçüm sayfasında. | — | **bitti** 25.11 — dal `t47-guven-yuzdesi`, Mehmet 03:18'de "Ana koda al". Kanıt ve kapanış notu aşağıda. Tuğçe'nin paketine yeni sürümle girecek. |
| T-48 | **Onaylanan banka kayıtlarının yeri (K-79'un 4. işi):** onaydan sonra "Kararlar'a taşındı" notu, sekme sayıları, banka fişinin onay kuyruğuna gittiği. | — | **bitti** 25.11 — dal `t48-banka-karar-yeri`, Mehmet 03:44'te "Ana koda al". Kanıt ve kapanış notu aşağıda. Tuğçe'nin paketine yeni sürümle girecek. |
| T-49 | **Banka kesintilerinde hesap ayrımı (K-79'un 5. işi):** kesinti türüne göre hesap (Tuğçe'nin tablosu, 7/B dahil), hesap ekranda; müşavirin seçimi kesinti kelimesinden önce gelir (bugün öğrenilen hesaba hiç bakılmıyor). | — | **bitti** 25.11 — dal `t49-banka-kesinti-hesabi`, K-82, Mehmet 08:31'de "Ana koda al". Kanıt ve kapanış notu aşağıda. Tuğçe'nin paketine yeni sürümle girecek. |
| T-50 | **Toplu fatura yükleme (K-79'un 6. işi; K-83):** çoklu dosya seçimi, sürükle-bırak; sonunda özet (yüklendi / mükerrer / ilgisiz). | T-46 | **bitti** 25.11 — dal `t50-toplu-yukleme`, Mehmet 09:53'de "Ana koda al". Kanıt ve kapanış notu aşağıda. Tuğçe'nin paketine yeni sürümle girecek. |
| T-51 | **İşleme merkezi ekranı (K-79'un 7. işi; K-84):** belge görüntüsü + önerilen fiş + kontrol + karar tek ekranda; sayı kartları; dil modelsiz "Bu hesap neden?". Önce taslak. Mehmet: iki sütun; faturada "Standart görünüm" / "GİB görünümü" düğmeleri. | T-47 | **bitti** 25.11 — dal `t51-isleme-merkezi`, Mehmet 10:09 "B: iki sütun", 10:25 iki düğme, 14:55'te "Ana koda al". Kanıt ve kapanış notu aşağıda. Pakette denendi (14:21–14:52, deneme paketi ayrı adla). Tuğçe'nin paketine yeni sürümle girecek. 🔴 O paketten önce karar: lxml'in resmî ikili paketi GNU libiconv'u (LGPL-2.1) gömülü taşıyor, mühür onu dışarıda tutmuyor (aşağıda). |
| T-52 | **lxml'in gömülü LGPL parçası (K-85; T-51'in paket denemesinde bulundu):** lxml 6.1.3'ün ikili paketi GNU libiconv 1.18'i (LGPL-2.1) gömülü taşıyor. psycopg yolu: lxml mühür dışı, lisans dosyasının 1. bölümünde iconv'un notu ve kaynak teklifi, ekrandaki açık kaynak satırında telif notu; paket betiğine denetim — lisans metninde kopyleft izi olan her kitaplık ad + sürümle incelenmiş olmalı. | T-51 | **bitti** 25.11 — dal `t52-lxml-lgpl`, Mehmet 14:58 "psycopg yolu", 15:45'te "Ana koda al". Kanıt ve kapanış notu aşağıda. Deneme teslim paketiyle kurulup denendi. Tuğçe'nin paketine yeni sürümle girecek. |
| T-53 | **Pano, birinci parça (K-86; Tuğçe'nin 23.11 taslağı):** menüde onay kuyruğunun bekleyen sayısı (karar verilince yenilenir); onay ekranının özetinde KDV ve vade; belgeyi büyütme / küçültme / tam ekran / yazdırma. Bayrak PANO. | T-51 | **bitti** 25.11 — dal `t53-pano-onay`, Mehmet 16:30 "bunları diyorum", 16:31 "çelişenleri yapma", 19:19'da "Ana koda al". Kanıt ve kapanış notu aşağıda. |
| T-54 | **Pano, ikinci parça (K-86):** Bugün sayfası pano gibi — dört kart (işlenen fatura, onaylanan fiş, onay bekleyen, kontrol gerekli), akış sayılarında önceki döneme göre eğilim ve dönem seçimi ("Son 30 gün"), sıradaki belge, "Son işlemler" listesi. | T-53 | **bitti** 25.11 — dal `t54-bugun-panosu` (T-53'ün üstünde), Mehmet 19:19'da "Ana koda al". Kanıt ve kapanış notu aşağıda. |
| T-55 | **Pano, üçüncü parça (K-86):** üst çubukta genel arama (fatura no, firma adı, hesap kodu; büro içinde) ve bildirim zili (yedek uyarısı, lisansın bitmesi, onay bekleyen, mizanı eski mükellef). | T-53 | **bitti** 25.11 — dal `t55-arama-bildirim` (T-54'ün üstünde), Mehmet 19:19'da "Ana koda al". Kanıt ve kapanış notu aşağıda. |
| T-56 | **Pano, dördüncü parça (K-86 g):** onay ekranında sohbetsiz üç düğme — "Bu hesap neden?" (nedenlere götürür), "KDV kontrolü" (kontrollere götürür), "Benzer faturalar" (aynı karşı tarafın önceki faturaları ve onaylanan hesabı). | T-53 | **bitti** 25.11 — dal `t56-hizli-sorular` (T-55'in üstünde), Mehmet 19:19'da "Ana koda al". Kanıt ve kapanış notu aşağıda. |

Sonraki halkalar (henüz görev değil): fiş fotoğrafı OCR, WhatsApp asistanı,
beyanname taslağı (BDP), oran analizi, mevzuat haberi, entegratör API'leri,
Logo dışı sürücüler.

## Kapanış notları

### T-1 · Proje iskeleti (04.11.2026)
- **Neydi:** Kod yoktu; Parity'nin kanıtlı düzenini Constat'a taşıyıp boş ama çalışan bir uygulama kurmak.
- **Ne yaptık:** Tarayıcıdan açılan bir ekran, arkasında bir sunucu, Docker'da bir veritabanı. Sunucu açılırken şemayı
  denetliyor, bozuksa açılmıyor. Her hata aynı biçimde geliyor, ekran onu sözlükten Türkçe ya da İngilizce söylüyor. Yeni
  özellikler kapalı başlayacak şekilde ayar düzeni hazır. Testler gerçek veritabanıyla çalışıyor.
- **Sonuç:** 48 test yeşil, dördü kasten bozulup kırmızıya döndü. Ekranda "Çalışıyor, şema 1" görüldü.
- **Nasıl bakılır:** `docker compose -f kutu/compose.yaml up -d`, sonra `arka-uc` içinde `python -m uygulama.kurulum` ve
  uvicorn (8190), `arayuz` içinde `npm run dev` (5190); tarayıcıda http://localhost:5190.

### T-2 · Mizan içe aktarıcı (04.11.2026)
- **Neydi:** Mükellefi tanımanın ilk adımı: tek bir mizan dosyasından hesap planını ve büronun alışkanlıklarını okumak.
- **Ne yaptık:** Mizan Excel'i okunuyor (başlık ve sütunlar adından bulunuyor, tutarlar kuruş hassasiyetinde), hesap planı
  kademeleriyle kuruluyor, toplamlar üç ayrı yoldan karşılaştırılıyor. Mükellefin düzeni çıkarılıyor: cari hesapların harfle
  gruplanması ve sıra numarası genişliği, KDV oranlarının alt koda yazılışı, satış hesaplarının düzeni, 7/A maliyet seçeneği,
  gider hesapları, banka hesapları IBAN'larıyla (banka hem addan hem IBAN'dan bulunuyor), POS hesabı. Tutarsızlıklar kodlu
  bulgu olarak listeleniyor: tutmayan mizan, kırık numaralandırma, aynı satışın iki ayrı düzende tutulması, maskeli ya da
  bankayla uyuşmayan IBAN, uyuyan hesap, bankaya geçmemiş POS tahsilatı. Sunucuya yükleme adresi eklendi; durum
  değiştiren istekler artık arayüz başlığı istiyor.
- **Sonuç:** 50 yeni test, 84/84 yeşil. Gerçek mizanda 703 hesap, 12 banka hesabı, iki kırık numaralandırma, iki ikili
  düzen, maskeli IBAN ve 26 milyon TL'lik POS bakiyesi kendiliğinden bulundu. Yolda yakalanan ders: "191.18.001 İADE KDV"
  alt kodundaki 001 oran değil sıra numarası; kural kardeş kodlara bakıyor.
- **Nasıl bakılır:** `.env`'de `MIZAN_ICE_AKTARMA=true`; `curl -X POST --data-binary @mizan.xlsx -H "X-Istek-Kaynagi: constat-arayuz"
  -H "Content-Type: application/octet-stream" http://127.0.0.1:8190/api/mizan/cozumle`. Ekranı tasarım göreviyle gelir.

### T-3 · Mükellef kartı (04.11.2026)
- **Neydi:** Mükellefi sisteme kaydetmek, ne iş yaptığını NACE kodundan anlamak ve mizandan öğrenilen düzeni ona bağlamak.
- **Ne yaptık:** Veritabanına büro, mükellef, mükellef düzeni, hesap planı, araç kartı, NACE referansı ve denetim kaydı
  tabloları geldi; mükellefe ait her tablo büro bazında yalıtımlı (başka büronun satırı görünmez, yazılamaz; ayar yokken
  hiçbir şey görünmez). Kimlik numarası sağlaması yapılıyor (VKN ve TCKN). NACE listesi tek komutla yükleniyor; arama
  meslek adıyla da çalışıyor ("tavuk" → Tavukçuluk'un kodları). Mükellef kartına mizan yükleyince T-2'nin çözümlemesi ve
  hesap planı kartta saklanıyor, son yükleme geçerli. Araç kartı plakayı düzeltip binek/ticari tutuyor. Her yazma denetim
  kaydına düşüyor; kayıt değiştirilemez, silinemez.
- **Sonuç:** 21 yeni test, 105/105 yeşil. Yalıtım süper olmayan bir rolle gerçekten denendi. Gerçek liste yüklendi: 2.140 NACE
  kodu, 184 meslek, 1.534 eşleşme. Eksik fark edildi: giriş ve oturum görevi yoktu, T-13 olarak eklendi; o gelene kadar büro
  tek.
- **Nasıl bakılır:** `python -m uygulama.kurulum`, `python -m uygulama.nace.yukleyici <liste.xlsx> --surum 2026.03`, sonra
  `GET /api/nace?ara=tavuk`, `POST /api/mukellefler`, `POST /api/mukellefler/{id}/mizan`, `GET /api/mukellefler/{id}/duzen`.

### T-7a · Tasarım dili ve onay kuyruğu prototipi (04.11.2026)
- **Neydi:** Yer tutucu ekran yerine ürünün gerçek yüzü: premium görünüm, müşavirin tek ekranı olacak onay kuyruğunun ilk hâli,
  mükellef ve mizan işlerinin ekranı.
- **Ne yaptık:** Sol lacivert ray ve üst çubukla kabuk; kartlar, düğmeler, rozetler ve form alanları tek bir tasarım dilinden.
  Bugün sayfası özet kutularıyla (sayılar örnek, rozetle söyleniyor). Onay kuyruğu: solda bekleyen belgeler güven rozetiyle,
  sağda belgenin özeti, önerilen borç/alacak satırları, toplam ve "neden bu kayıt" açıklaması; Onayla sıradakini açar, Sonra
  sona atar, Düzelt T-7'yi bekler. Mükellefler: gerçek liste, yeni mükellef formu NACE aramasıyla, sunucunun alan hatası
  alanın altında. Mükellef kartı: etiket, mizan yükleme, düzen özeti (tutuyor mu, hesap sayısı, maliyet seçeneği, cariler,
  banka tablosu), bulgular iki dilde sözlükten, araç kartı. Yumuşak geçişler (framer-motion), her yazı sözlükten.
- **Sonuç:** 29 test yeşil (15 yeni), tip ve derleme sıfır hata, üç kasıtlı bozma kırmızıya döndü. Dört ekran tarayıcıda
  gerçek sunucuyla görüldü; ekran görüntüleri `docs/ekran/`.
- **Nasıl bakılır:** `arayuz` içinde `npm run dev`, tarayıcıda http://localhost:5190 → Bugün, Onay kuyruğu, Mükellefler,
  bir mükellefe tıkla.

### T-13 · Giriş, oturum, roller (04.11.2026)
- **Neydi:** Kimse giriş yapmıyordu, herkes aynı bürodaydı, denetim kaydında kişi yerine "arayüz" yazıyordu.
- **Ne yaptık:** Kullanıcı adı ve şifreyle giriş (şifre yalnız bcrypt özetiyle saklanır), tarayıcı çerezinde oturum (süre
  kullandıkça uzar, sunucuda yalnız özeti durur), çıkış. İki rol: yönetici kullanıcı açar ve kapatır, personel bunu göremez.
  Büro artık oturumdan geliyor; mükellef sorgularının hepsi büroya göre süzülüyor (yalıtım politikasının üstüne ikinci
  emniyet; test bağlantısı süper kullanıcı olduğu için politikanın işlemediği görüldü). Beş ardışık yanlış şifre hesabı 15
  dakika kilitler; yanlış şifre ile olmayan kullanıcı aynı cevabı ve aynı süreyi alır. Denetim kaydında artık gerçek kişi.
  Kurulum adımı ilk yöneticiyi `.env`'den açar. Ekranda giriş sayfası (üç ilke, yanlış şifre, kilit kalan dakika), üst
  çubukta büro adı, kişi ve çıkış, yöneticiye Kullanıcılar ekranı (yeni kullanıcı, zayıf şifrenin nedeni, iki adımlı hesap
  kapatma). Süresi dolan oturum giriş sayfasına düşer ve nedenini söyler; sunucuda başarısız çıkış oturumu düşürmez.
- **Sonuç:** 16 yeni arka uç testi (121 yeşil), 15 yeni ekran testi (44 yeşil); altı kasıtlı bozma kırmızıya döndü. Biri
  önce yeşil kaldı: pasif kullanıcı kontrolü testle ölçülmüyordu, test yazıldı. Tarayıcıda giriş, çip, Kullanıcılar ve zayıf
  şifre uyarısı görüldü.
- **Nasıl bakılır:** `.env`'e `ILK_YONETICI_KULLANICI` ve `ILK_YONETICI_SIFRE` yaz, `arka-uc` içinde `python -m uygulama.kurulum`;
  tarayıcıda http://localhost:5190 → giriş sayfası; sağ üstte ad ve çıkış düğmesi; soldaki Kullanıcılar'dan yeni kullanıcı.

### T-14 · Şifre değiştirme ve sıfırlama (04.11.2026)
- **Neydi:** Şifre yalnız kurulumda `.env`'den geliyordu; sonradan değiştirmenin yolu yoktu, şifresini unutan çalışan için de.
- **Ne yaptık:** Hesabım sayfası: kişi mevcut şifresini yazıp yenisini koyar; tekrar tutmazsa sunucuya gitmez; mevcut şifre
  yanlışsa bu bir giriş denemesi gibi sayılır ve aynı kilide girer (çalınan bir oturumla şifre denenemesin); değişince öteki
  cihazlardaki oturumlar kapanır, bu oturum kalır. Kullanıcılar sayfasında yönetici bir çalışanın şifresini satır içinde yeniler;
  kişinin açık oturumları düşer; yönetici kendi şifresini buradan değil Hesabım'dan değiştirir. İkisi de denetim kaydına.
  Yolda bir yarış bulundu: sunucu cevabı gönderdikten SONRA veritabanına yazıyordu; şifre değiştikten hemen sonra eski şifre
  geçiyor, girişten hemen sonra "oturum yok" gelebiliyordu. Düzeltildi ve bunu ölçen test yazıldı.
- **Sonuç:** 5 yeni arka uç testi (126 yeşil), 7 yeni ekran testi (51 yeşil); beş kasıtlı bozma kırmızıya döndü; yarış testi
  düzeltmesiz kırmızı, düzeltmeyle yeşil. Tarayıcıda Hesabım görüldü.
- **Nasıl bakılır:** sağ üstte adına tıkla → Hesabım → Şifre değiştir. Kullanıcılar sayfasında bir çalışanın satırında "Şifre sıfırla".

### T-15 · Arayüz premium geçişi (04.11.2026)
- **Neydi:** Mehmet: "arayüz premium hissettirmiyor, bu son hâli değil." T-7a'nın iskelet görünümü vardı; yön kararı yoktu.
- **Ne yaptık:** Önce yön belgesi: "sakin lüks" (referans Linear, Mercury, Stripe, Vercel; süs değil boşluk, kontrast, tutarlılık).
  Sonra tek seferde bütün ekranlar: Inter yazı tipi ve yalnız büyük aksanlarda serif; lacivert ray gradyanı, tek vurgu rengi,
  kısık durum renkleri, ince çizgi ve hafif gölge, odak halkaları, 200 ms sayfa geçişi. Menü iki grupta, büro ve sürüm altta,
  üst çubukta bugünün tarihi. Giriş sayfasında slogan ve üç ilke. Bugün'de saate göre selam, özet kutuları, gerçek mükellef
  özeti ve sıradaki adım. Mükelleflerde arama, iskelet satırlar, boş durum çağrısı. Mükellef kartında bulgular seviyeye göre
  gruplu, uzun grup katlanır. Onay kuyruğunda güven renk çizgisi; Kullanıcılar başlıklı liste. Yolda iki hata düzeldi: giriş
  sayfasında boş kare çıkan logo (gradyan kimliği çakışması) ve bulgu listesinde çift anahtar.
- **Sonuç:** 57 test yeşil (4 yeni), tip ve derleme sıfır hata, dört kasıtlı bozma kırmızıya döndü. Altı ekran tarayıcıda
  görüldü; görüntüler `docs/ekran/2026-11-04-t15-*.jpg`. Mehmet "Beğendim" dedi.
- **Nasıl bakılır:** http://localhost:5190, girişten sonra sol menüde dolaş; mükellef kartında "N tane daha göster".

### T-4 · e-Fatura / e-Arşiv XML okuyucu (04.11.2026)
- **Neydi:** İlk döngünün (K-4) giriş kapısı: mükellefin faturaları programa girmeli ki kayıt önerisi (T-6) üzerinde çalışsın.
  Tuğçe'nin gerçek XML'i yoktu; GİB'in açık standardı UBL-TR ile yazıldı, gerçek örnek gelince doğrulanır.
- **Ne yaptık:** XML okuyucu: fatura numarası, ETTN, tarih, profil (e-fatura / e-arşiv), tür (satış, iade, tevkifat…), satıcı ve
  alıcı (VKN/TCKN sağlamasıyla, vergi dairesi, il/ilçe), kalemler (miktar ve birim adı, birim fiyat, iskonto, KDV oranı ve tutarı),
  belge vergileri, tevkifat (kod ve ad, oran, tutar), toplamlar, ödeme şekli ve vade, notlar. Zarf içindeki birden çok fatura
  okunur. Doğrulama: toplamlar birbirini tutmalı, satır KDV'si matrah × oran olmalı, kimlikler sağlamadan geçmeli; tutmayan
  belge reddedilmez, "tutmuyor" diye işaretlenir ve uyarılarıyla saklanır (kural 9). ZIP paketi: XML'ler okunur, pdf gibi
  dosyalar atlanır, zip bombası ve şifreli giriş sınırlarla reddedilir. Yön mükellefin kimliğinden: satıcı mükellefse giden,
  alıcı mükellefse gelen, ikisi de değilse belge mükellefe eklenmez. Aynı ETTN ikinci kez gelirse "zaten vardı"; aynı numara
  aynı karşı taraftan yeni ETTN ile gelirse uyarı. Bayrak kapalıyken uç ve ekran bölümü yok; oturum gövdesi açık özellikleri
  söyler, ekran ona göre çizer. Mükellef kartında Belgeler: yükleme sonucu sayılarla, liste (yön süzgeci, tür, tutar, durum),
  satırda ayrıntı (taraflar, kalemler, vergiler, tevkifat, toplamlar, ödeme, uyarılar).
- **Sonuç:** 22 yeni arka uç testi (148 yeşil), 5 yeni ekran testi (62 yeşil); altı kasıtlı bozma kırmızıya döndü. Canlıda tek
  XML ve dört dosyalı ZIP (biri ilgisiz, biri bozuk, biri pdf) yüklendi; sayılar beklendiği gibi; tarayıcıda liste ve ayrıntı görüldü.
- **Nasıl bakılır:** `.env`'de `EFATURA_OKUMA=true`, `python -m uygulama.kurulum` (göç 0004); mükellef kartının altında "Belge yükle"
  ile XML ya da ZIP seç; satırda "Ayrıntı". Sahte fatura üretmek için `arka-uc/testler/efatura_fikstur.py`.

### T-6 · Kayıt önerisi motoru v1 (04.11.2026)
- **Neydi:** Ürünün özü (K-4 döngüsünün beyni): belgeden muhasebe kaydı önerisi, güven skoru ve "neden" ile; müşavir onaylar.
  Üç katman planlandı; bu görevde ilk ikisi: değişmez kontroller ve mükellefin kendi geçmişinden öğrenen kurallar. Üçüncü
  katman (sınıflandırıcı / dil modeli) T-10 ile.
- **Ne yaptık:** Motor belgeyi (T-4) ve mükellefin kendi hesap planını (T-2/T-3) alır. Cari hesabı plandan ada göre bulur
  (eşleşti / benzer / yeni; yeni kod mükellefin düzeniyle: harf grubu ve genişlik, eksik harf grubu alfabe konumuyla), KDV ve
  satış alt hesabını orana göre, gider yaprağını kalem adındaki kelimeye göre seçer; plan yoksa Tekdüzen standart kodları.
  Her seçim kodlu bir "neden" ve güvene sayısal etki taşır (taban 0,95; yeni cari −0,25, kelimeyle seçim −0,10, varsayılan
  −0,25, tutmayan belge −0,40 …); seviye yüksek ≥ 0,90 / orta ≥ 0,70 / düşük. Değişmez kontroller: borç = alacak, belge
  doğrulaması, mükerrer belge, mizan dönemi, belge tarihi. Kurallar: karşı taraf + yön (+ kelime) → hesap; elle eklenen etkin
  başlar, öğrenilen gölgede başlar ve doğru − yanlış ≥ eşik olunca etkinleşir, yanlışta gölgeye döner, yanlış > doğru ≥ 2
  olunca kapanır; gölgedeki kuralın ne diyeceği öneride görünür ama uygulanmaz. İade faturaları v1'de "uygulanamaz" (insana
  düşer). Belge yüklenince öneri otomatik üretilir (öneri hatası yüklemeyi bozmaz, günlüğe düşer). Bayrak `KAYIT_ONERISI`
  kapalı başlar. Ekran: belge ayrıntısının altında Önerilen kayıt (güven rozeti, kaynak, satırlar, yeni hesap işareti, nedenler
  ve etkileri, kontroller, gölge notu, üret / yeniden üret); mükellef kartında Kurallar (liste, elle ekleme, kapatma).
  Onaylama ve düzeltme (kural öğrenme) T-7 ile.
- **Sonuç:** 18 yeni arka uç testi (166 yeşil), 5 yeni ekran testi (67 yeşil); sekiz kasıtlı bozma kırmızıya döndü. Canlıda
  dört belgeye öneri üretildi: tevkifatlı satışta 120 / 600 / 391 doğru, tutmayan e-arşiv %25 ile insana düştü, elle kural
  eklenince kaynak "kural" ve güven %65 → %70; tarayıcıda görüldü. Yolda bulunan iki pürüz: neden metninde tutar ham
  ("1286.00") çıkıyordu → ekran dilinde biçimleniyor; gerçek planda 120.99 DİĞER grubu varken yeni harf grubu 120.100
  çıkıyordu → alfabe konumuyla numaralanıyor (P = 19).
- **Nasıl bakılır:** `.env`'de `KAYIT_ONERISI=true`, `python -m uygulama.kurulum` (göç 0005), arka ucu yeniden başlat;
  mükellef kartında bir belgenin "Ayrıntı"sını aç → altta Önerilen kayıt ("Öneri üret" / "Yeniden üret"); kartın altında
  Kurallar → "Yeni kural".

### T-7 · Onay kuyruğu (04.11.2026)
- **Neydi:** Döngünün (K-4) insan halkası: program önerir, müşavir tek ekranda onaylar ya da düzeltir; karar kayıt olur
  (T-8 aktarım bunu okuyacak) ve program karardan öğrenir. Prototip (T-7a) örnek veriyle çalışıyordu.
- **Ne yaptık:** Sunucu: bekleyen öneriler büro genelinde tek kuyrukta (ertelenmemişler önce, güven yüksekten düşüğe); onay
  ya da düzeltme öneriyi kapatır, kaydı `kayitlar`a yazar (belge başına bir kayıt), uygulanan kurala ve gölgedeki kurala
  doğru/yanlış geri bildirimi verir, ana hesap için kural adayı açar (gölgede; onaydan da, düzeltmeden de), karşı taraf →
  cari eşlemesini öğrenir (son karar kazanır); motor bir sonraki belgede cariyi buradan alır ve "yeni cari" cezası kalkar.
  Köklü kural (doğru − yanlış ≥ eşik) tek istisnayla yeniden yazılmaz, yalnız gölgeye düşer; zayıf kural son karara göre
  yeniden kurulur. Tutmayan kayıt yazılmaz (borç ≠ alacak → 400); ikinci karar 409. Ölçüm (K-8): bekleyen, bugünkü ve toplam
  kararlar, güven seviyesi başına kalibrasyon (kaç karar, kaçı değişmeden onaylandı). Ekran: ölçüm şeridi, güven süzgeci,
  liste (mükellef, karşı taraf, yön, tutar, güven çizgisi, ertelendi/tutmuyor işaretleri), karar paneli (belge özeti,
  istenince tam belge, satırlar, nedenler, kontroller), Onayla (kontrol hatasında kapalı), Düzelt (hesap kodu/adı,
  borç/alacak; canlı toplam ve fark; TR tutar biçimi kabul), Sonra. Karar bildirimi ne öğrenildiğini söyler. Bugün sayfası
  gerçek sayıları gösterir; rayda düğme yalnız özellik açıkken. Bayrak `ONAY_KUYRUGU` kapalı başlar.
- **Sonuç:** 16 yeni arka uç testi (182 yeşil), 10 yeni ekran testi (77 yeşil); sekiz kasıtlı bozma kırmızıya döndü. Canlıda
  dört belgelik kuyrukta: kurallı satış onaylandı (kural doğru sayıldı, cari öğrenildi), alış düzeltildi (kural adayı
  gölgede, cari öğrenildi), biri ertelendi, tutmayan e-arşiv olduğu gibi onaylanamadı; Bugün 2 bekleyen / 1 onay / %50
  düzeltme / 1 ertelenen gösterdi.
- **Nasıl bakılır:** `.env`'de `ONAY_KUYRUGU=true`, `python -m uygulama.kurulum` (göç 0006), arka ucu yeniden başlat; rayda
  "Onay kuyruğu" → soldan belge seç → Onayla / Düzelt / Sonra. Öğrenilen kural mükellef kartındaki Kurallar'da görünür.

### T-5 · Banka ekstresi okuyucular, a: temel (04.11.2026)
- **Neydi:** İlk döngünün ikinci girdisi (K-4): banka hareketleri programa girmeli ki T-9 eşleştirme ve banka fişleri çalışsın.
  Görev Parity'nin beş okuyucusunu taşımayı söylüyordu; Parity'ninkiler kurumsal hazinenin GÜNLÜK ekstreleri için (Akbank kodlu
  yazı tipli PDF, VakıfBank/YKB/Denizbank metinli PDF, HSBC MT940). Mali müşavir ise internet şubesinden aylık Excel/CSV
  "hesap hareketleri" indirir. Tuğçe'nin gerçek örneği de yoktu. Bu yüzden a-parçası: ortak katman + genel Excel/CSV okuyucu + MT940;
  b-parçası (bankaya özel PDF, gerçek biçim doğrulaması) Tuğçe'nin ekstreleri gelince.
- **Ne yaptık:** Parity'den tablo katmanı (Excel sayı hücresi dosyadaki ham yazımdan, float yok; formülün değeri yoksa açık hata;
  sade SpreadsheetML; CSV ayracı ve Windows-1254) ve MT940 okuyucusu (çok ekstre, D/C/RC/RD, :86: açıklama, hesap no / IBAN
  sağlaması) taşındı. Yeni: hareket tablosu okuyucusu — sütunlar başlık adından (Tarih / İşlem Tarihi, Açıklama, Tutar ya da
  Borç + Alacak, Bakiye, Dekont No, Valör, B/A…), başlığın üstünden IBAN, hesap no, para birimi, dönem; "Devir" satırından açılış;
  hareketin yönü sırayla Borç/Alacak sütunu · tür sütunu · işaretli tutar · bakiye farkı, hiçbiri yoksa OKUNAMADI; yeniden eskiye
  döküm ters çevrilir; bakiye zinciri ve açılış + hareketler = kapanış denetlenir, tutmazsa belge "tutmuyor" diye saklanır.
  Biçim içerikten (xlsx / csv / MT940; .xls ve PDF açık hata). IBAN → 102 eşlemesi: birebir, maskeli desen (mizandaki yıldızlı
  IBAN), bankanın tek 102 hesabı (uyarıyla), yoksa ekstre saklanır ve hesap elle seçilir. Aynı döküm (içerik parmak izi; dosya
  baytı değil, banka her indirmede başka bayt verir) ve aynı hareket (hesap + tarih + tutar + bakiye + referans + açıklama) ikinci
  kez eklenmez, sayılır. Ekran: mükellef kartında Banka ekstreleri — yükleme sonucu sayılarla, liste (dönem, banka ve IBAN, hesap
  ya da seçim kutusu, hareket sayısı, açılış → kapanış, durum), satır içinde hareketler ve kodlu uyarılar. Bayrak `EKSTRE_OKUMA`
  kapalı başlar.
- **Sonuç:** 22 yeni arka uç testi (204 yeşil), 5 yeni ekran testi (82 yeşil); sekiz kasıtlı bozma kırmızıya döndü. Canlıda dört
  sahte döküm: Ziraat benzeri Excel (devir + işaretli tutar), Halkbank benzeri CSV (Borç/Alacak, Windows-1254), TEB MT940, İş
  Bankası benzeri yeniden eskiye Excel (sayı hücreli) — hepsi okundu; IBAN tutmayanlar "hesap seç" ile bekliyor. Yolda bulunan:
  dosya baytı parmak izi aynı dökümün ikinci indirilişini yakalamıyordu → içerik parmak izi.
- **Nasıl bakılır:** `.env`'de `EKSTRE_OKUMA=true`, `python -m uygulama.kurulum` (göç 0007), arka ucu yeniden başlat; mükellef
  kartında "Ekstre yükle" ile Excel, CSV ya da MT940 seç; satırda "Hareketler". Sahte döküm üretmek için `arka-uc/testler/ekstre_fikstur.py`.

### T-9 · Banka eşleştirme, v1 (15.11.2026; arka ucun ilk hâli 04.11'de yazılmıştı)
- **Neydi:** Döngünün (K-4) banka halkası: ekstre hareketi hangi faturanın ödemesi / tahsilatı? Mihsap bunu elle yaptırıyor;
  Parity'de eşleştirme vardı ama "bir kaynak birden çok hedefe" bağlanınca yanlış kapatıyordu (paylaşılan dersi).
- **Ne yaptık:** Motor (saf, dil modeli yok): hareket başına tek sonuç. Önce açıklamadan sınıf — POS tahsilatı, banka gideri
  (yalnız para çıkışında), kendi hesapları arası transfer. Sonra fatura: para çıkışı alış, para girişi satış faturasına bakar;
  aday tutarı kuruşuna (ya da 1 TL içinde: yuvarlama) tutan, tarihi hareketten en çok 3 gün sonra ve 180 günden eski olmayan
  belgedir. Karşı tarafın adı (Türkçe harfsiz, hukuki ek atılmış) ya da VKN'si açıklamada geçiyorsa güven tam; geçmiyor ama
  tutarı tutan tek fatura oysa güven düşer. Tek aday yoksa adı geçen firmanın 2–4 faturasının toplamı denenir (toplu ödeme).
  Program bağlamadığında nedenini söyler: aynı tutarda birden çok fatura, bir faturanın birden çok hareketin tek adayı olması
  (ikisi de insana), tutarı tutan ama tarihi uymayan fatura (avans / gecikmiş ödeme), aynı firmadan en yakın tutarlı fatura
  (kısmi ödeme), hiç aday yok. Her neden kodlu, güvene etkisi sayısal; seviye eşikleri T-6 ile aynı (0,90 / 0,70).
  Müşavir öneriyi onaylar (hareket "eşleşti", fatura kilitlenir) ya da reddeder (hareket yeniden önerilmez); her hareketi elle
  bağlayabilir (bir ya da birden çok fatura — tutmasa da, söylenerek —, POS, banka gideri, transfer, belgesi yok) ve verilmiş
  kararı aynı panelden değiştirebilir. Yeniden çalıştırma kararlara dokunmaz, yalnız bekleyen önerileri yeniler. Ölçüm (K-8):
  seviye başına kalibrasyon önerinin hükmünden sayılır; reddedilip elle bağlanan ya da doğrudan değiştirilen öneri "red"
  olarak sayımda kalır. Ekran: mükellef kartında Banka eşleştirme — "Eşleştir" sonucu sayılarla, taranmamış hareket uyarısı,
  özet ve kalibrasyon satırı, üç sekme (Öneriler, Eşleşmeyenler, Kararlar; ilk dolu sekme açılır), satırda tür + güven +
  faturalar + nedenler, elle bağlama paneli (motorun adayları ve tutarı en yakın faturalar önde, arama, canlı toplam ve
  "tutuyor / tutmuyor"). Bayrak `BANKA_ESLESTIRME` kapalı başlar.
- **Sonuç:** 14 yeni arka uç testi (218 yeşil), 13 yeni ekran testi (95 yeşil); 15 arka uç ve 12 ekran bozması kırmızıya döndü.
  Canlıda sahte veriyle 14 hareket tarandı: 3 fatura (biri toplu ödeme), 2 POS, 2 banka gideri, 1 transfer, 6 eşleşmedi; onay,
  red ve elle bağlama ekrandan yapıldı, kalibrasyon satırı "Yüksek 1 karar %100 · Orta 1 karar %0" gösterdi. Yolda bulunan üç
  şey: (1) reddedilip elle bağlanan öneri kalibrasyon sayımından düşüyordu → hüküm ayrı sütunda; (2) elle bağlı harekete ikinci
  fatura eklenemiyordu (kendi kilidine takılıyordu) → hareketin kendi bağı kilit sayılmıyor; (3) tutarı tutan ama tarihi
  uymayan fatura varken ekran "bu tutarda fatura yok" diyordu → "tarihi uymuyor" nedeni. Bir tam koşuda ve bir bozma koşusunda
  test veritabanı bağlantısı zaman aşımına düştü (ilgisiz test; tek başına ve yeniden koşunca yeşil); bozma betiği bağlantı
  hatasını kanıt saymayacak şekilde sıkılaştırıldı.
- **Nasıl bakılır:** `.env`'de `BANKA_ESLESTIRME=true`, `python -m uygulama.kurulum` (göç 0008), arka ucu yeniden başlat; mükellef
  kartında "Banka eşleştirme" → "Eşleştir". Öneride Onayla / Reddet; "Eşleşmeyenler"de "Elle bağla"; "Kararlar"da "Değiştir".

### T-4 b · Gerçek faturalarla uyum (15.11.2026)
- **Neydi:** Tuğçe'nin örnek paketi gelince e-fatura okuyucu ilk kez gerçek veriyle denendi: 192 faturanın hepsi okundu ama
  doğrulama 17'sine "tutmuyor" dedi. "Tutmuyor" belge onay kuyruğunda olduğu gibi onaylanamıyor; yani hata bizdeyse müşaviri
  boşuna uğraştırıyoruz.
- **Ne yaptık:** 17 faturanın (ve KDV toplamı uyarısı alan 3 faturanın) her biri tek tek incelendi; ad, VKN, tutar depoya
  yazılmadan yapıları çıkarıldı ve sahte tutarlarla fikstüre alındı. Bulgular ve düzeltmeler: (1) tevkifatlı faturalarda
  başlıktaki vergi tutarı tevkifat düşülmüş yazılıyor → vergi toplamı alt toplamlardan okunuyor (7 fatura); aynı düzeltme
  KDV dışı vergisi başlıkta olmayan elektrik faturasını da çözdü; (2) belge matrahında kalemlerde görünmeyen tutar var
  (7 fatura) → "hata" değil "uyarı", metin farkı söylüyor, kayıt belge toplamından; (3) kalem toplamında 1 kuruş yuvarlama
  (2 fatura) → tolerans; (4) kalemlerine vergi yazılmamış faturada satır KDV toplamı karşılaştırılmıyor (5 fatura). Aynı
  ölçümde öneri motorunda çıkanlar: satış tutarı alt toplam matrahından yazıldığı için 119 satış faturasının 7'si 1 kuruş
  dengesizdi → vergiler hariç toplamdan dağıtılıyor; ödenecek tutardaki yuvarlama farkı kayda girmiyordu → ana satıra,
  nedeniyle; dövizli fatura TL gibi kaydedilecekti → öneri üretilmiyor; sıfır tutarlı kalem boş satır açıyordu → açmıyor.
  Ekranda belge uyarılarındaki tutarlar artık biçimli ("12.860,00").
- **Sonuç:** Aynı 192 gerçek faturada: "tutmuyor" 17 → 2 (biri ödenecek tutarında vergi dışı ek kalem olan fatura, biri belge
  toplamları 1 kuruş tutmayan dövizli fatura; ikisi de gerçekten insana düşmeli); dengesiz kayıt 10 → 1; olduğu gibi
  onaylanabilen kayıt 165 → 187 (kalan 5: üç iade, bir dövizli, bir gerçekten tutmayan). 3 yeni arka uç testi (221 yeşil),
  ekran 95 yeşil; 12 bozma kırmızı; düzeltmeden önce yeni testler kırmızıydı. Canlıda dört sahte fatura (gizli tutar, dövizli,
  elektrik tipi, tevkifatlı) yüklendi, sonuç API'den ve ekrandan görüldü (`docs/ekran/2026-11-15-t4b-uyari-ve-oneri.jpg`).
  Ölçüm plansız yapıldı (mükellefin mizanı pakette yok): hesap seçiminin doğruluğu ölçülmedi, yalnız tutar ve denge.
- **Nasıl bakılır:** Mükellef kartı → Belgeler → `GZL2026000000001` "Ayrıntı": iki uyarı ve dengeli öneri; `DVZ2026000000001`:
  "Dövizli fatura (USD): kur olmadan öneri üretilmez". Ölçümü yinelemek için örnek paket `veri/gercek/tugce-ornek-paket/`.

### T-5 b · PDF ekstre, b1: Yapı Kredi "Hesap Hareketleri" (18.11.2026)
- **Neydi:** Tuğçe'nin paketindeki üç ekstreden biri PDF (Yapı Kredi internet şubesi, Temmuz–Eylül, 4 sayfa); Constat okumuyordu,
  Tuğçe'nin programı okuyordu (70 hareket). İş listesindeki ilk iş: Parity'deki PDF okuyucularını almak ve gerçek dosyada denemek.
- **Ne yaptık:** Önce Parity'nin 11 metinli PDF okuyucusu hiç değiştirilmeden gerçek PDF'te denendi: **hiçbiri tanımadı** (Parity'nin
  Yapı Kredi okuyucuları günlük e-posta cetveli ve "Hesap Hareket Detay" içindir; bu belge internet şubesinin "Hesap Hareketleri"
  dökümü, başka düzen). Parity'den alınanlar: PDF metin katmanı (pypdf 6.1.1, aynı sürüm; iki kip, Türkçe harf düzleştirme), okuyucu
  kapısı deseni (tanıyan ilk okuyucu okur, tanımayan açık hata), test için kütüphanesiz PDF yazıcı. Yeni: Yapı Kredi "Hesap
  Hareketleri" okuyucusu — PDF iki bağımsız yoldan okunur (sütun yerleşimi ve düz metin akışı) ve her harekette karşılaştırılır;
  çelişirse belge okunmaz. İlk denemede bu karşılaştırma gerçek bir hatayı yakaladı: yerleşim okuması sayfa altındaki banka adresini
  bir sonraki sayfanın ilk hareketine yapıştırıyordu (3 hareket); sayfa altlığı kuralı eklendi. Döküm yeniden eskiye: sıra bakiye
  zincirinden bulunur ve çevrilir; açılış ilk hareketten çıkarılır (belgede yazmıyor), zincir her geçişte denetlenir; başlıktaki
  "Bekleyen İşlemler" sıfır değilse bilgi; açıklamaya işlem türü eklenir ("· Para Gönder"), anlamsız kanal yazılmaz. Metinsiz
  (taranmış), tanınmayan, bozuk ve açılış şifreli PDF açık hatayla söylenir; yalnız düzenleme kısıtlı PDF açılır. Bayrak
  `EKSTRE_PDF` kapalı başlar (kapalıyken PDF eskisi gibi "bu biçim okunmuyor", ekranda seçici PDF almaz, metinler PDF demez).
- **Sonuç:** Gerçek PDF (salt okuma, veritabanına yazılmadı): 70/70 hareket (24 giriş, 46 çıkış), zincir 69/69, açılış + hareketler =
  kapanış, IBAN geçerli, banka Yapı Kredi; tek not "sıra çevrildi". Paketteki iki Excel başka hesapların, karşılaştırılamadı.
  pytest 233 yeşil + 1 atlandı (gerçek mizan bu kopyada yok; 13 yeni test), vitest 98/98 (3 yeni), tip 0, build 0; 10 arka uç + 4 ekran
  bozması kırmızı, hepsi geri alındı. Canlıda (bayrak açık): sahte Yapı Kredi PDF'i mükellef kartından yüklendi, 5 hareket eklendi,
  eskiden yeniye, açıklamalar birleşik, "sıra çevrildi" bilgisi ve "102 hesabı yok" uyarısı görüldü
  (`docs/ekran/2026-11-18-t5b-pdf-ekstre.png`). Mehmet 18.11: Parity'nin 11 okuyucusu taşınmaz (K-21); OCR zorunlu, kurulum
  paketinde (K-22, T-18).
- **Nasıl bakılır:** `.env`'de `EKSTRE_OKUMA=true` ve `EKSTRE_PDF=true`, arka ucu yeniden başlat; mükellef kartında "Ekstre yükle" →
  Yapı Kredi internet şubesinden alınan "Hesap Hareketleri" PDF'i. Sahte belge üretmek için `arka-uc/testler/ykb_pdf_fikstur.py`.

### T-12 a · Tek komutla çalıştırma ve GitHub hazırlığı (18.11.2026)
- **Neydi:** Mehmet: Constat onun hesabıyla GitHub'a konacak; Tuğçe indirip tek terminal komutuyla çalıştırıp deneyebilmeli. Bugün
  çalıştırmak 8 adım ve üç araç (Docker, Python, Node) istiyordu; depoda ve geçmişinde gerçek veri izi olup olmadığı bilinmiyordu.
- **Ne yaptık:** (1) *Gizlilik taraması:* gerçek veri klasöründen çıkarılan 111 fatura tarafı adı, 117 VKN / TCKN, 37 kişi adı,
  51 IBAN, 551 cari / banka hesap adı ve 27 dosya adı depoda ve bütün geçmişte arandı (hiçbir değer yazdırılmadan). Bugünkü dosyalarda:
  gerçek mizandan alınmış yarı maskeli bir IBAN (7 dosya), bir banka hesap etiketi (2), gerçek mizan toplamı ve bir tutar (3), gerçek
  mizan dosya adı ve kısa bir banka hesap adı (2 not) — hepsi takma değerlerle değişti, testler aynı davranışı sınamaya devam ediyor.
  30 ekran görüntüsü tek tek açıldı: hepsi sahte veri. Eski commit'lerde izler duruyor: GitHub'a geçmiş değil temiz anlık görüntü
  gönderilmesi önerildi (Mehmet'in kararı). (2) *Paket:* depo kökünde `compose.yaml` (ad `constat-uygulama`: geliştirme veritabanı
  kutusu `constat` ile çakışmasın), `kutu/` altında arka uç imajı (Python 3.12, kök olmayan kullanıcı) ve kapı imajı (ekran Node ile
  derlenir, nginx sunar, /api arka uca). Veritabanı ve ilk yönetici şifresi ilk açılışta rastgele üretilir ("sirlar" birimi; ne
  depoya ne imaja girer). Açılışta kurulum (göçler, büro, ilk yönetici) ve NACE listesi kendiliğinden; başarısızsa kutu açılmaz.
  "Constat hazır" kutusu adresi ve ilk şifreyi yazar, şifre değişince bir daha yazmaz. Bütün özellikler açık. `.dockerignore` gerçek
  veriyi ve `.env`'i yapım bağlamına bile sokmaz. (3) README: Tuğçe için tek komut ve "nasıl denenir".
- **Sonuç:** Derleme 4,5 dakika (arka uç 248 MB, kapı 75 MB), açılış 33 saniye. Kapı üzerinden duman denemesi (sahte belgelerle): giriş,
  7 özellik açık, NACE araması, mükellef, mizan (92 hesap), e-fatura ve önerisi, Excel (3) ve Yapı Kredi PDF (5 hareket) ekstresi,
  eşleştirme (8 hareket), onay kuyruğu (1); tarayıcıda mükellef kartı görüldü. Kapat-aç: şifreler korunur, veri kalır; ilk şifre
  değişince kutu şifreyi yazmıyor. Depoya girecek 293 dosya boş klasöre çıkarılıp aynı komutla sıfırdan açıldı (24 sn). 3 yeni test
  (yapım bağlamı, paket adı, şifre kuralı), 4 bozma kırmızı; pytest 236 geçti + 1 atlandı, vitest 98/98, tip 0.
- **Nasıl bakılır:** Depo kökünde `docker compose up --build`; "Constat hazır" kutusu çıkınca http://localhost:5290. Kapatmak `Ctrl+C`,
  silmek `docker compose down -v`.

### T-20 · Cari hesap bulma — geçmiş defterden öğrenme (18.11.2026)
- **Neydi:** 15.11 doğruluk ölçümünün en büyük hatası: hesabı defterde zaten olan 166 faturanın 46'sında "yeni cari aç" önerildi,
  3'ünde yanlış cari. 35'inde programdaki hesap adı faturadaki unvanla neredeyse hiç örtüşmüyor (program cariyi bir adla açmış,
  fatura başka adla geliyor); isimle bulunamaz, geçmiş kayıttan öğrenilir.
- **Ne yaptık:** (1) *Yevmiye defteri okuyucusu* (`defter/okuyucu.py`, Luca dökümü; sütunlar başlıktan): fiş başlığı, ana hesap ve
  alt kademeler, yaprak satırın açıklaması, fiş açıklaması. İki yoldan doğrulama: yaprak toplamı = ana hesap, ana hesaplar = TOPLAM,
  borç = alacak; tutmayan fiş işaretlenir, öğrenmeye alınmaz. 🔴 Gerçek defterde program TOPLAM'ı kayan noktayla yazıyor
  ("…,3200000000006"): yalnız o satır, artık milyonda bir kuruşun altındaysa yuvarlanır ve bağımsız toplamla karşılaştırılır.
  (2) *Öğrenme* (`defter/ogrenme.py`): 120 / 320 carisi başına satır açıklaması (fatura numarası, tarih, "FT" atılarak) ve fişte tek
  cari varsa fiş açıklaması; toplu ödeme fişinin açıklaması hiçbir cariye yazılmaz. (3) Göç 0009 (`defter_yuklemeleri`,
  `cari_gecmisi`; satır yalıtımlı), uçlar (`POST …/defter`, `GET …/defter/ozet`; aynı defter ikinci kez hiçbir şey değiştirmez),
  mükellef kartında "Geçmiş yevmiye defteri" bölümü (yükleme, tutmayan fişler satırıyla, özet), TR / EN. (4) *Cari bulucu*
  (`oneri/cari_bulucu.py`; motordaki cari adımı buraya taşındı): onay eşlemesi → geçmiş defter (unvan her carinin adı ve geçmiş
  açıklamalarıyla; en iyi puan ≥ 0,50 ve TEK cariye aitse) → plandaki ad → yeni cari. Eşit puanlı iki cari seçilmez. Yeni nedenler
  `cari_gecmis` (≥ 0,85, ceza yok) ve `cari_gecmis_benzer` (0,50–0,85, −0,05). (5) Büro verisi tutan her tablonun yalıtımını
  denetleyen genel test (denetim kaydı ve giriş tabloları bilerek dışarıda, nedeni testte).
- **Fatura serisi alınmadı:** numaranın ilk üç harfinden cari bulma ölçüldü; yalnız başına 49 doğru, ama açıklama yolunun önüne
  konunca yeni doğru getirmedi, bir yanlış ekledi (144 doğru / 4 yanlış; serisiz 145 / 3).
- **Sonuç:** Gerçek defter: 995 fişin 995'i iki yoldan tuttu, ölçüm betiğinin okuyucusuyla 995/995 birebir aynı, okuma 1,5 sn.
  Ürün koduyla aynı 166 faturada (öğrenme yalnız faturadan önceki fişlerden): doğru cari **117 → 145 (%70 → %87)**, "yeni cari"
  önerisi 46 → 18, yanlış cari 3 → 3; carisi gerçekten yeni olan 18 faturada yanlış eşleme artmadı (1 → 1). Geçmiş yolunun
  isabeti: güçlü 41/42, zayıf 7/8. Kalan 18 faturanın defterde metin izi yok: ilk onayda öğrenilir (T-7). Kanıt: pytest 257 geçti
  + 1 atlandı, vitest 103/103, tip 0, build 0; 10 arka uç + 2 ekran bozması kırmızı → geri alınca yeşil; tarayıcıda sahte defter
  (4 fiş, 1'i bilerek bozuk) ve sahte faturayla görüldü: fatura, programda başka adla açılmış cariye "geçmiş defterden tanındı"
  nedeniyle gitti; geçici deneme kullanıcısı sonra pasife alındı.
- **Nasıl bakılır:** Mükellef kartı → "Geçmiş yevmiye defteri" → "Defter yükle" (programın yevmiye defteri Excel'i). Sonra
  yüklenen faturanın ayrıntısında "Önerilen kayıt" → "Neden bu kayıt?".

### T-17 · Dönem, tarih ve ters kayıt (18.11.2026)
- **Neydi:** Tuğçe'nin dört ilkesi (K-20): kayıt belge tarihinden ayrı bir fiş (muhasebeleştirme) tarihi ve KDV dönemi taşımalı,
  KDV'si beyan edilmiş aya kayıt düşmemeli, onaylanan kayıt silinmemeli ve yerinde değişmemeli — düzeltme ters kayıtla. Bugün kayıt
  yalnız belge tarihini biliyordu ve 🔴 bir açık vardı: öneri yeniden üretilip yeniden onaylanınca onaylı kayıt sessizce üzerine
  yazılıyor, aktarılmış kayıt "bekliyor"a dönüyordu.
- **Ne yaptık:** Tuğçe'nin tasarım notu ve ters kayıt / dönem kodu okundu, mantığı alındı (K-21, K-23). (1) *Dönem kuralları*
  (`donem/kurallar.py`, saf): fiş tarihi ve KDV dönemi belgeden gelir; belge kapanmış aya düşüyorsa varsayılan yok, insan seçer;
  fiş tarihi belgeden, KDV dönemi belge ayından önce olamaz; kapanmış aya kayıt yazılmaz (kapanmış ay paylaşımlı kilitle okunur,
  "ayı kapat" ile yarışta sessiz kayıt düşmez); fatura önceki yıla aitse kayıt yazılır ama 681 / 689 ve KDV süresi hatırlatılır
  (yasal süreler doğrulanmadan koda girmedi). (2) *Dönem kilidi*: mükellef başına kapanmış ay (o ay ve öncesi kapalı); kapatırken
  o aylara düşen bekleyen belge varsa sayısıyla sorulur; son kapanan ayı yalnız yönetici gerekçeyle açar; olaylar (kim, ne zaman,
  gerekçe) saklanır. (3) *Ters kayıt* (`onay/ters_kayit.py`): satırlar ters, aynı belgeye ve aslına bağlı, asıl "ters çevrildi"
  (satırları değişmez), bir kayıt bir kez; tarihi aslından önce ve kapanmış ayda olamaz; aslın KDV dönemi kapanmışsa ters kayıt
  o dönemin KDV'sini değiştirmez, "KDV düzeltmesi" diye insana düşer; istenirse belge yeniden onaya gider ve doğru kayıt aynı
  belgeye yeni geçerli kayıt olur. (4) Göç 0010: kayıtlara fiş tarihi, KDV dönemi, tür, asıl, durum; "belge başına tek kayıt"
  kısıtı "belge başına tek GEÇERLİ kayıt"a daraltıldı (veri taşınmadı). Onaylı kaydı olan belgenin önerisi artık yeniden
  üretilemez (409 kayit_var; bayraktan bağımsız: veri bütünlüğü). (5) Ekran: onay panelinde dönem seçici (sorun varken Onayla
  kapalı), mükellef kartında "Dönem ve KDV beyanı" ve "Onaylanan kayıtlar" (ters kayıt formu), TR / EN.
- **Sonuç:** pytest 274 geçti + 1 atlandı (yeni 17: kurallar 6, dönem ucu 3, tarih ve ters kayıt 8 — ilk koşuda gerçek bir hata
  yakaladı: ret ayrıntısının adı hata sınıfının alanıyla çakışıp 500 veriyordu), vitest 114/114 (yeni 11), tip 0, build 0; bozma
  15/15 kırmızı → geri alınca yeşil. Tarayıcıda sahte mükellefle: Ekim kapatılırken 1 bekleyen belge soruldu, "yine de kapat";
  onay panelinde tarihler boş ve uyarılı, Onayla kapalı; Kasım seçilince onaylandı; kayıt listesinde ters kayıt yazıldı ("fiş tarihi
  18.11.2026, belge yeniden onay kuyruğunda"), asıl "ters çevrildi"; İngilizce ekran da görüldü; geçici kullanıcı pasife alındı.
- **Nasıl bakılır:** Mükellef kartı → "Dönem ve KDV beyanı" → ay seç → "Ayı kapat". Onay kuyruğu → o aya düşen belge → "Dönem"
  kutusu. Mükellef kartı → "Onaylanan kayıtlar" → "Ters kayıt".

### T-8 · Luca aktarımı, v1: fiş aktarım dosyası (18.11.2026)
- **Neydi:** Onaylanan kayıtlar Constat'ta birikiyordu ("bekliyor"); büronun programına (Luca) gidecek yol yoktu. Tuğçe'nin verdiği Luca
  "Fiş Aktarım Şablon"u (15 sütun) ve 18.11 cevapları (fiş türü mahsup, Fiş No'yu Luca verir, belge türü kısa kod) hazırdı; T-17 ile
  her kayıt fiş tarihini taşıyor.
- **Ne yaptık:** (1) *Dosya* (`aktarim/luca.py`): şablonun sayfa adı, sütun sırası ve biçimleriyle; her kayıt kendi satırlarıyla, fiş
  açıklaması kaydı tanıtır ("Alış faturası … · karşı taraf"; ters kayıtta "Ters kayıt: …"), Fiş No boş, e-Fatura EF / e-Arşiv EA,
  kimlik metin (öndeki sıfır korunur). 🔴 İki yoldan doğrulama: yazılan dosya geri okunur, her satır kuruşu kuruşuna kaynakla, her
  kayıt borç = alacak; tutmazsa dosya üretilmez. (2) *Akış* (göç 0011, `aktarim/depo.py`, `api.py`): bekleyen kayıtlardan dosya
  hazırlanır ve saklanır (yeniden indirilir); bir kayıt aynı anda tek etkin dosyada; "Luca'ya aldım" deyince kayıtlar "aktarıldı",
  hazırken iptal (gerekçeyle) kayıtları serbest bırakır; aktarılmış kaydın düzeltmesi ters kayıtla sonraki dosyaya girer; fiş tarihi
  olmayan (T-17 öncesi) kayıt aktarılmaz, sayılır. (3) Ekran: mükellef kartında "Luca'ya aktarım" — bekleyen sayısı, çift kayıt uyarısı
  (Luca'nın kendi e-fatura aktarımı da açıksa aynı fatura iki kez girer), hazırla, İndir / Luca'ya aldım / İptal; dosya indirme de tek
  kapıdan (`istemci.ts` dosyaIndir), TR / EN.
- **Sonuç:** pytest 284 + 1 atlandı (yeni 10: dosya 6, uç 4), vitest 118/118 (yeni 4), tip 0, build 0; bozma 11/11 kırmızı → geri
  alınca yeşil. Tarayıcıda sahte mükellefle: 2 kayıt (T-17 denemesindeki kayıt ve ters kaydı) → dosya hazırlandı ve doğrulandı (6
  satır, borç = alacak 30.864,00), indirme sunucudan xlsx olarak geldi (diske kaydedilmeden denetlendi), "Luca'ya aldım" → iki kayıt
  aktarıldı; İngilizce görüldü. **Doğrulanmadı:** dosyanın Luca'ya gerçekten alınması — deneme mükellefinde görülecek (Fiş No boşken
  Luca satırları nasıl fişlere ayırıyor, TC/Vergi No sayı mı metin mi, TL'de Para Birimi boş mu).
- **Nasıl bakılır:** Mükellef kartı → "Luca'ya aktarım" → "Aktarım dosyası hazırla" → İndir → Luca'da içe al → "Luca'ya aldım".

### T-18 a · Görüntüden okuma katmanı ve motoru (18.11.2026)
- **Neydi:** Taranmış PDF, Z raporu ve fiş fotoğrafı metin katmanı taşımaz; okumak için görüntüden okuma (OCR) gerekir. K-22: motor
  müşteriye elle kurdurulmaz, kurulum paketinde gelir. Parity'nin görüntü kolu (Tesseract, sayfa çizimi, yön düzeltme, hücre yeniden
  okuma) okundu, mantığı alındı (K-21: okuyucular gerçek belgeden yazılır).
- **Ne yaptık:** (1) *Paket* (`kutu/arka-uc.Dockerfile`): Tesseract 5.3.0 + Türkçe, İngilizce (rakam hücresi) ve yön modelleri; apt
  sürümleri sabit (Debian değiştirirse yapım açık hata verir); Pillow ve pypdfium2 sabit sürümle. Dockerfile üç aşamalı: temel, deneme
  (testler; motor isteyen testler kutuda zorunlu), paket (compose bunu yapar; testler pakete girmez). Paket 248 → 427 MB. (2) *Katman*
  (`uygulama/goruntu/`): belge → gri görüntü (PDF 300 dpi, 🔴 bütün PDFium çağrıları tek kilit altında; fotoğrafta telefonun EXIF yönü
  uygulanır, yazdığı 72 dpi atılır; sayfa ve piksel sınırı), motor (yoksa ya da hata verirse açık hata; motorun İngilizce çıktısı yalnız
  günlükte), motor çıktısı → sözcük ve satır, yön düzeltme (güven düşükse yön tespiti, döndür, daha güvenliyse kalır; düzelmezse uyarı),
  rakam hücresini beyaz listeyle yeniden okuma, harfe benzeyen rakamlar, sağa hizalı sütun. Her sayfanın sonucu uygulanan açıyı,
  ortalama güveni ve uyarıları taşır (okuyucu saklar; kaç kez devreye girdiği sayılır). (3) *Testler:* motor gerektirmeyen 22 test bu
  bilgisayarda; gerçek motorla 5 test kutuda. Motor isteyen test, motor ya da model yoksa bu bilgisayarda gerekçesiyle atlanır, kutuda
  kırmızı olur (bu bilgisayardaki Parity motorunda Türkçe model yok — "motor var" sanılmasın diye hazır olmak üç modeli ister).
- **Sonuç:** pytest 306 + 6 atlandı (bu bilgisayarda motor Türkçe modelsiz: gerçek motor isteyen 5 test gerekçesiyle atlanır), kutuda gerçek motorla 5/5 (Linux'ta bütün görüntü testleri 27/27), bozma 22/22, tek komut paketi açıldı (sağlık ok, motor ve üç model içinde). Gerçek motor Türkçe harflerin hepsini (Ş, İ, Ğ, Ü, Ö, Ç, ı) doğru okudu; 180° ters PDF ve yan çekilmiş fotoğraf
  (EXIF'li ve EXIF'siz) düzeltildi; rakam hücresi yeniden okundu. 🔴 "%" işareti güvenilir okunmuyor ("“20", "X20"): Z raporu okuyucusu
  KDV oranını işaretten bağımsız aramalı. **Örnek paketteki 6 gerçek fotoğraf** (kutuda, ağsız; döküm maskeli — ad, kimlik, tutar
  yazılmadı): 3'ü tek Z raporu (dik; düzen okunuyor: Z RAPORU, NAKİT, YEMEK, TOPKDV, MALİ FİŞ SAYISI…; tutarlarda ayraçtan sonra boşluk
  ve "*" yerine "«" ya da "“"), 2'si yan yana dizilmiş birkaç ÖKC fişi (yan çekilmiş; katman 270° döndürdü; satırlar fişler arasında
  birleşiyor → okuyucu fişleri ayırmalı), 1'i okunamadı (ortalama güven 22; döndürme düzeltmedi → insana düşmeli). Ayar denemeleri
  (sayfa düzeni kipi, 2 kat büyütme, kontrast) belirgin iyileşme getirmedi. Taranmış banka ekstresi okuyucusu (b) gerçek taranmış örnek
  bekliyor.
- **Nasıl bakılır:** depo kökünde `docker build -f kutu/arka-uc.Dockerfile --target deneme -t constat-deneme:yerel .`, sonra
  `docker run --rm --network none constat-deneme:yerel` → "5 passed". Ekranda henüz bir şey yok (okuyucular bu katmanın üstüne kurulur).

### T-21 a · Z raporu fotoğraftan (18.11.2026)
- **Neydi:** Perakende satış yapan mükellefin günlük satışı yazar kasanın Z raporundadır; büroya fotoğraf olarak gelir, müşavir elle
  Luca'ya girer. Tuğçe'nin kodunda Z raporu okuma (yerel görsel dil modeli) ve kontroller vardı ama kayda bağlı değildi (inceleme 17.11).
  T-18 a ile görüntüden okuma katmanı hazırdı. K-23: ekran Constat'ınki, Tuğçe'nin fikri (Z raporu ekranı) Constat'a özel yazılır.
- **Ne yaptık:** (1) *Okuyucu* (`zraporu/`): gerçek fotoğraflardan (örnek paketteki 3 Z raporu, maskeli ölçüm) çıkan kurallarla — motor
  etiketi ve tutarı ayrı satır sanıyor, tutarları bölüyor ve bozuyor, "%" okumuyor: her etiket dikeyde en yakın sağdaki tutara bağlanır;
  tutar iki yoldan (sözcükler ve rakam beyaz listesiyle yeniden okuma) aday olur; KDV oranı tutarların matematiğinden bulunur; doğru
  okumayı üç bağımsız toplam (TOPLAM = ödemeler = KDV dahil tutarlar, TOPKDV = KDV'ler) seçer. Tutmayan değer kabul edilmez, alan boş ya da
  "tutmuyor" kalır. (2) *Kontroller*: Tuğçe'nin kuralları (oran başına KDV, 1,00 TL pay; ödemeler; kümülatif zincir — önceki Z'nin
  kümülatifi + bugünkü TOPLAM) + VKN mükellefin mi + gelecek tarih + atlanan Z + aynı cihazın aynı Z'si. (3) *Akış* (göç 0012, uçlar):
  fotoğraf her durumda saklanır (motor yoksa da); tutarlı Z belge olur (belgeler.tur 'z_raporu'), kayıt önerisi onay kuyruğuna düşer
  (borç 100 nakit, 108 kart — yemek kartı da 108 ama ayrı nedenle, Tuğçe'ye soruldu; alacak 600 satış = KDV dahil − KDV, 391 KDV; hesaplar
  mizan düzeninden), onaydan sonra Luca'ya "ZR" belge türüyle gider. Müşavir düzeltince kontroller yeniden çalışır; tutarsızlaşan Z'nin
  bekleyen önerisi kuyruktan çekilir; onaylı kaydı olan Z yerinde düzeltilmez (K-20, önce ters kayıt). (4) *Ekran*: mükellef kartında
  "Z raporları" — çoklu fotoğraf yükleme, liste (tarih, Z no, TOPLAM, durum, onayda / kayıtta), ayrıntıda solda fotoğraf, sağda
  düzeltilebilir alanlar (Türkçe ekranda "1.301,00") ve kontroller; onay kuyruğunda "Belgeyi göster" fotoğrafı ve okunan değerleri açar.
  Bayrak `Z_RAPORU_OKUMA` kapalı başlar (paket açar). 🔴 Göç 0012 belgeler.tur kısıtına 'z_raporu' ekledi (kısıt yeniden kuruldu,
  genişledi; veri taşınmadı) — bekleyen kural adayı (DURUM) Mehmet'in kararına bağlı.
- **Sonuç:** pytest 331 + 8 atlandı, kutuda gerçek motorla Z okuma 2/2 (düz ve yan çekilmiş fotoğraf), vitest 124/124, tip 0, build 0; bozma 18/18; tarayıcıda sahte mükellefle görüldü. Gerçek motorla uydurma Z raporu (düz ve EXIF'siz yan çekilmiş) bütün alanlarıyla okundu, toplamlar tuttu. Tarayıcıda:
  tarayıcıda çizilen sahte Z fotoğrafı okundu, 9 kontrol yeşil, öneri kuyrukta (borç 100 Kasa 301,00 + 108 POS 1.000,00 = alacak 600
  %1 100,00 + 391 %1 1,00 + 600 %20 1.000,00 + 391 %20 200,00); KDV'si bozuk basılmış ikinci Z "Eksik" düştü, KDV satırı elle girilince
  "Tutarlı" oldu ve kuyruğa geçti; İngilizce ekran görüldü. **Örnek paketteki 3 gerçek Z raporunda** (kutuda, ağsız, maskeli): biri tarih,
  VKN (sağlaması tuttu), TOPLAM, TOPKDV ve üç ödeme türünü okudu ama ödemeler toplamı tutmadı; ikisi Z no, cihaz no, ödemeler ve tarihin
  bir kısmını okudu; hiçbiri kendiliğinden tutarlı olmadı → bugünkü fotoğraflarla Constat alanları önden doldurur, müşavir fotoğrafa bakıp
  tamamlar, kontroller hatayı yakalar. **Yapılmadı:** alış fişi fotoğrafı (b), bir fotoğrafta birkaç fiş, POS ↔ Z eşleşmesi, faturalı satışın
  Z'den düşülmesi (Tuğçe'ye soruldu).
- **Nasıl bakılır:** Mükellef kartı → "Z raporları" → "Fotoğraf yükle" → satıra bas: solda fotoğraf, sağda alanlar ve kontroller → eksik
  alanı doldur → "Kaydet ve kontrol et" → Onay kuyruğu → Z raporu → "Belgeyi göster".

### T-19 · Yevmiye, mizan ve muavin görünümleri (18.11.2026)
- **Neydi:** Onaylanan kayıtlar Constat'ta duruyordu ama müşavir onları defter olarak göremiyordu (yalnız kayıt listesi). Tuğçe'nin
  uygulamasında "canlı mizan" ve "onaylı yevmiye fişleri" vardı (K-23: fikir alınır, Constat'a özel yazılır); muavin yoktu.
- **Ne yaptık:** (1) *Sunucu* (`rapor/`): onaylanan kayıtlardan (olağan ve ters; ters çevrilen asıl defterde kalır, ters kaydı onu
  sıfırlar) fiş tarihine göre — yevmiye (madde no dönemin içinde 1'den, madde ve genel toplam), mizan (satır yazılan hesap ve üstleri;
  üst hesap altlarının toplamı; borç ve alacak bakiyesi; adlar mükellefin planından), muavin (devir = dönem başından öncesi, yürüyen
  bakiye, madde no yevmiyeyle aynı). 🔴 Toplamlar iki yoldan: görünümün toplamı, veritabanının aynı dönemi jsonb satırlardan ayrıca
  toplamasıyla kuruşu kuruşuna tutmazsa rapor verilmez (500); mizan genel toplamı yevmiyeyle, muavin dönem toplamı mizanın aynı satırıyla da
  karşılaştırılır. Fiş tarihi olmayan (T-17 öncesi) kayıt deftere girmez, sayısı söylenir. (2) *Ekran*: mükellef kartında "Defterler" —
  dönem (yıl başı – bugün), Yevmiye / Mizan / Muavin sekmeleri; açıklama sözlükten (alış / satış faturası, Z raporu, ters kayıt); mizanda
  hesaba basınca muavin açılır; "borç = alacak" rozeti; TR / EN. Bu mizan yüklenen mizan değildir (açılış bakiyesi yok) — ekran söyler.
  Bayrak `DEFTER_RAPORLARI` kapalı başlar (paket açar).
- **Sonuç:** pytest 338 + 8 atlandı, vitest 128/128, tip 0, build 0, bozma 12/12; tarayıcıda sahte mükellefle görüldü. Tarayıcıda: yevmiyede deneme faturası, Z 41 (yeni onaylandı) ve ters kayıt fiş tarihi sırasıyla; genel toplam
  31.464,00 = 31.464,00; mizanda kasa 600 borç, satış 500 ve KDV 100 alacak, ters kayıtla kapanan alışın hesapları sıfır; Merkez Kasa
  muavininde devir 0, Z 41 nakit 600, kapanış 600; İngilizce görüldü (`docs/ekran/2026-11-18-t19-defterler-muavin.jpg`).
  **Yapılmadı:** Excel'e indirme; açılış bakiyesiyle (yüklenen mizanla) birleşik mizan; büyük dönemde sayfalama.
- **Nasıl bakılır:** Mükellef kartı → "Defterler" → dönem seç → Yevmiye / Mizan → mizanda bir hesaba bas → Muavin.

### T-22 · Alışta mal / gider ayrımı (18.11.2026)
- **Neydi:** Alış faturasında hesap kalem kelimesinden ya da sektörden (NACE) tahmin ediliyordu; ölçümde (`docs/arastirma/` ölçüm 2) alışta
  ana hesap %61 doğruydu, sektör bilinmezse %14. Oysa müşavirin geçmiş defteri bu satıcının alışlarını hep nereye yazdığını söylüyor.
- **Ne yaptık:** (1) *Öğrenme* (`defter/alis_ogrenme.py`): geçmiş defterin alış fişlerinden — tutarlı, tek satıcılı, cari alacakta —
  satıcı carisi başına alışın yazıldığı hesap (borçtaki en büyük ana satır; KDV, tevkifat, iskonto, kasa-banka dışı); iade, masraflı
  ödeme, satıcıdan gelen para ve toplu fiş alış sayılmaz. İzler göç 0013 `alis_izleri` (satır bazlı yalıtım; aynı fiş bir kez:
  cari, hesap, tarih, tutar). 🔴 Aynı defter ikinci kez yüklenince eksik alış izleri tamamlanır (T-22'den önce yüklenmiş defter
  başka yolla hiç öğrenilmezdi); yazan her yükleme denetim kaydına. (2) *Motor* (`oneri/hesap_gecmisi.py`, `motor.py`): cari önce
  bulunur; kural yoksa ve cari yeni açılacak değilse satıcının baskın hesabı (en az 2 fiş, en az %60) bütün tutarla önerilir; ≥ 3 fiş
  ve ≥ %80 güçlü (güvenden düşmez), değilse zayıf (−0,15, orta güven). Neden "Bu satıcıdan alışlar geçmiş defterde … yazılmış (5 fişten
  4 tanesi)", kaynak "Geçmiş defterden"; öneri sayılarında `gecmis` ayrı sayılır. Bayrak `ALIS_HESAP_GECMISI` kapalı başlar (paket açar;
  izler bayraktan bağımsız yazılır, gövdede ve ekranda yalnız açıkken). (3) *Ekran*: defter bölümünde "Alış hesabı belli" sayısı, yükleme
  sonucunda öğrenilen alış fişi; TR / EN. (4) Düzenleme: `motor.py` 313 satırdı, veri tipleri `oneri/model.py`'ye taşındı (ayrı commit).
- **Sonuç:** Tuğçe'nin örneğinde (zaman ayrımlı: her fatura yalnız kendinden önceki fişlerden öğrenir) alışta doğru hesap 40 → 52 / 66 (%61 → %79), kaydın tamamı aynı 32 → 43 (%48 → %65); sektör bilinmezse 9 → 37 (%14 → %56); doğru öneri bozulmadı, satış önerileri değişmedi. Geçmiş yolu 39 öneride 36 doğru (güçlü 34'te 33, zayıf 5'te 3); "yüksek güven" alış önerileri 27'de 26 doğru
  (önceden alışta hiç yüksek güven yoktu). Eşik denemesi: tek fişlik geçmiş 10'da 7 doğru — kural sayılmadı. Kalan hatalar: bir faturada
  hem mal hem gider olan 2 alış (bütün tutar tek hesaba gidiyor), 1 alt hesap; geçmişi olmayan ya da yeni cari 27 alış eski yoldan.
  pytest 354 + 8 atlandı, vitest 132/132, tip 0, build 0, bozma 20/20; gerçek örnekte ölçüldü; tarayıcıda sahte mükellefle görüldü. Tarayıcıda: Eylül defteri yeniden yüklenince "alış hesapları tamamlandı (1 alış fişi)", Ekim defteriyle "4 alış fişinden 2
  satıcının alış hesabı öğrenildi", yeni Yıldız Yem faturası ticari mala %95 yüksek güvenle, "3 fişten 3 tanesi" nedeniyle önerildi;
  İngilizce görüldü (`docs/ekran/2026-11-18-t22-gecmis-alis-hesabi.jpg`).
- **Nasıl bakılır:** Mükellef kartı → "Geçmiş yevmiye defteri" → defteri yükle → özetteki "Alış hesabı belli" → aynı satıcının yeni
  faturası → önerinin yanında "Geçmiş defterden" ve nedeni.

### T-16 · Dövizli fatura, v1 (18.11.2026)
- **Neydi:** Dövizli (USD, EUR …) fatura öneri almıyordu (K-19: kur olmadan TL kaydı önerilmez); üstelik ekranda dolar tutarı "₺" ile
  görünüyordu (metin gerçekte olanı söylemiyordu). Mehmet 15.11: "mutlaka olsun".
- **Ne yaptık:** (1) *Okuma*: okuyucu faturadaki kuru okuyor (UBL kur alanı: 1 döviz = oran TL ve tarihi); okunamayan oran belgeyi
  düşürmez (0 olur). Doğrulama: dövizli faturada kur yoksa `kur_yok`, kaynak / hedef / oran tutmazsa `kur_gecersiz` (uyarı). (2) *Motor*
  (`oneri/doviz.py`, bayrak `DOVIZLI_ONERI` kapalı başlar, paket açar): tutarlar faturanın kendi kuruyla TL'ye. Çapa ödenecek tutar (cari =
  ödenecek × kur); KDV, KDV dışı vergi ve tevkifat ayrı ayrı × kur; matrah farktan — fiş kuruşu kuruşuna dengeli. İkinci yol: matrah
  doğrudan da çevrilir, fark varsa tutarıyla nedende (`doviz_yuvarlama`). Güven orta (`doviz_kur` −0,10). Kur yoksa, geçersizse ya da
  ödenecek tutarda yuvarlama varsa (para birimi belli değil) öneri yok (`doviz_kur_yok`); bayrak kapalıyken eskisi gibi (`doviz_v1_yok`).
  Satış faturası aynı yolla. (3) *Ekran*: belge listesi, belge ayrıntısı, onay kuyruğu listesi ve panelinde tutarın yanında belgenin
  para birimi (₺ yalnız TL'de; bayraksız düzeltme); belge ayrıntısında "Kur: 1 USD = 34,5678 TRY · tarih"; neden metinleri TR / EN, kur
  bütün haneleriyle.
- **Sonuç:** Örnek paketteki tek dövizli fatura: kur faturada var ve büro tam o kuru kullanmış; dövizli cari açılmamış (TL carisi), fişte
  kur farkı yok. Constat'ın kaydı: cari satırı büronun fişiyle kuruşu kuruşuna aynı; KDV 4, tevkifat 22, matrah 26 kuruş farklı — büro KDV ve
  tevkifatı TL matrahın oranıyla hesaplamış, Constat faturadaki tutar × kur (yöntem sorusu Tuğçe'de). Fatura kendi içinde 1 sent tutmuyor:
  Constat bunu "tutmuyor" işaretliyor, öneri müşavire düşüyor (fark nedende). pytest 365 + 8 atlandı, vitest 136/136, tip 0, build 0, bozma 16/16; gerçek örnekte ölçüldü; tarayıcıda sahte mükellefle görüldü. Tarayıcıda: dolar faturası listede "14.146,00 USD",
  ayrıntıda kur satırı, öneri TL'de orta güvenle "1 USD = 34,5678 TL" nedeniyle (T-22 geçmiş hesabıyla birlikte); İngilizce görüldü
  (`docs/ekran/2026-11-18-t16-dovizli-fatura.jpg`). **Yapılmadı:** faturada kur yoksa müşavirin elle kur girmesi; resmi kaynaktan (TCMB)
  kur; Luca'ya döviz sütunları (şablonda Para Birimi / Kur / Döviz Tutar var; bugün TL); ödemede kur farkı (646 / 656, banka eşleştirmeyle).
- **Nasıl bakılır:** Mükellef kartı → Belgeler → dövizli faturanın "Ayrıntı"sı → "Kur" satırı ve toplamlar faturanın para biriminde; altta
  önerilen kayıt TL'de ve nedeni.

### T-9 b · Banka hareketinin carisi (19.11.2026)
- **Neydi:** Gerçek dökümde (3 ekstre, 638 hareket) eşleştirme yalnız 19 hareketi bir faturaya bağlayabiliyordu (%3); 512'si boş
  kalıyordu. Defter gösterdi ki büro banka hareketini faturaya değil cariye yazıyor (günlük toplu fiş; her 102 satırının eşi aynı tutar ve
  aynı açıklamalı tek satır: 638'in 632'si). Bankanın Excel'indeki VKN sütunu karşı tarafın değil mükellefin kendisi (tek değer); ama
  karşı tarafın adı en sağdaki AÇIKLAMA sütununda — okuyucu ilk eşleşen sütunu (İŞLEM, yalnız işlem türü) alıp onu atıyordu. Parity'nin
  mutabakatı bakiye düzeyinde; işlem eşleştirmesine alınacak yeni kural çıkmadı.
- **Ne yaptık:** (1) *Okuyucu* (hareket_tablosu sürüm 2): ikinci açıklama sütunu harekete "detay" olarak alınır; açıklama ve mükerrer
  parmak izi değişmez (eski dökümler çiftlenmesin). 🔴 Aynı döküm yeniden yüklenince eksik detay tamamlanır (denetim kaydıyla). Göç 0014:
  ekstre_hareketleri.detay, banka_eslesmeleri.cari_kodu / cari_adi, tür kısıtına 'cari' (kısıt kaldırılmadı, yalnız değer eklendi).
  (2) *Eşleştirme* (`eslestirme/cari.py`, motor v2, bayrak `BANKA_CARI_ESLESTIRME` kapalı başlar): sınıf ve fatura önce; faturası
  bulunamayan harekette açıklama + detayda bir carinin adının bütün anlamlı kelimeleri geçiyorsa "cari" (genel ekler, kısa kelime ve rakam
  sayılmaz; Türkçe harf / büyük harf farkı yok; tek aday, eşitlikte yöne uyan kök, yine eşitse insana). Belge bağlanmaz (onaylanan cari
  önerisi faturayı ödenmiş göstermesin); ipucu nedenleri kalır. Güven iki ve daha çok kelimede yüksek, tek kelimede orta. Aday cariler
  mizandaki 120 / 320 yaprakları ve (defter açıksa) defterde görülen cari adları. Elle "cari" bağlama bu sürümde yok (400). (3) *Ekran*:
  eşleştirme satırında bankanın ikinci açıklaması, "Cari" rozeti ve cari hesabı, neden; sonuç cümlesi cari sayısını söyler; TR / EN.
- **Sonuç:** gerçek dökümde (638 hareket, zaman ayrımlı, defterdeki gerçek kayıtla) cari önerisi 163 harekete: yüksek güvende cevabı bilinen 125'in 121'i doğru, ortada 4'te 4; eskiden faturayla eşleşen yalnız 19 hareketti. Hata: yüksek güvende 4 yanlış (aynı kelimeleri taşıyan başka cari). Kaçan: 57 hareketin carisi vardı ama adı
  açıklamada yoktu; 78 hareketin carisi o gün henüz açılmamıştı. pytest 380 + 8 atlandı, vitest 137/137, tip 0, build 0, bozma 17/17; gerçek dökümde ölçüldü; tarayıcıda sahte mükellefle görüldü. Tarayıcıda: sahte VakıfBank düzenli döküm → "3 hareket
  tarandı … 2 hareketin carisi açıklamadan bulundu", satırda ikinci açıklama ve cari, biri onaylandı, kalibrasyon güncellendi; İngilizce
  görüldü (`docs/ekran/2026-11-19-t9b-cari-eslesme.jpg`). **Yapılmadı:** eşleşmeden banka fişi önerisi (onay kuyruğu → Luca); elle cari
  bağlama; mizanda olmayan yeni cari; fatura numarasının açıklamadan okunması (satıcı ödemelerinde açıklamada çoğu zaman fatura no var).
- **Nasıl bakılır:** Mükellef kartı → Banka ekstreleri → dökümü yükle → Banka eşleştirme → "Eşleştir" → Öneriler'de "Cari" rozetli
  satır, cari hesabı ve nedeni → Onayla.

### T-11 · Ölçüm panosu (19.11.2026)
- **Neydi:** K-8 zekânın ölçülmesini istiyor (otomatik kayıt oranı, düzeltme oranı, kalibrasyon hatası, belge başına süre); onay
  kuyruğunda yalnız bugünkü sayılar ve seviye başına kalibrasyon vardı, dönem, mükellef ve hedefle karşılaştırma yoktu.
- **Ne yaptık:** (1) *Sunucu* (`uygulama/olcum/`, yalnız okur; bayrak `OLCUM_PANOSU` kapalı başlar): `GET /api/olcum?mukellef_id=&bas=&bit=`.
  Constat'ta her kaydı müşavir onaylar; "insan dokunmadan" = öneri olduğu gibi onaylandı (düzeltilmedi), "otomatik kayıt" = yüksek
  güvenli öneri. Ölçütler: değişmeden onay oranı, düzeltme oranı, yüksek güvende düzeltme oranı, kalibrasyon hatası (seviye başına
  |ortalama güven − değişmeden onay oranı|, karar sayısıyla ağırlıklı), güven seviyesine ve önerinin kaynağına (kural, geçmiş defter,
  kelime, varsayılan, Z raporu) göre isabet, belge başına süre (yüklemeden karara, ortanca), onay bekleyen ve önerisi çıkmayan ("şu an",
  döneme bağlı değil), sonradan ters çevrilen olağan kayıt (K-8'in "sonradan çıkan hata"sı; ters kaydın kendisi sayılmaz), banka
  eşleştirme önerilerinin hükmü, büro görünümünde mükellef tablosu (kararı ya da bekleyeni olanlar). Dönem karar tarihine göre (Türkiye
  saati). Oranlar üç haneli metin; karar yoksa oran yok (sıfır gösterilmez). (2) *Ekran*: rayda "Ölçüm" (Çalışma grubu, yalnız bayrak
  açıkken); dönem düğmeleri (tüm zamanlar / son 30 gün / bu ay), kapsam (bütün büro ya da tek mükellef); altı özet kutu hedef cümlesiyle,
  dört tablo; TR / EN.
- **Sonuç:** pytest 384 + 8 atlandı, vitest 143/143, tip 0, build 0, bozma 17/17 (10 sunucu, 7 ekran: bozunca kırmızı, geri alınca yeşil).
  Tarayıcıda (geçici personel kullanıcı): büro görünümü ve sahte mükellef görünümü, "Bu ay" sunucuya ayın 1'i – bugün olarak gitti,
  sahte mükellefte 1 karar → değişmeden onay %100, kalibrasyon 10 puan (güven 0,90, onay 1) elle hesapla aynı; İngilizce görüldü
  (`docs/ekran/2026-11-19-t11-olcum-panosu.jpg`). Gerçek veride ölçüm yok: rakamlar Tuğçe'nin gerçek onaylarıyla dolacak.
  **Sınır:** öneri belge başına tek satır; yeniden onaya gönderilen ya da yeniden üretilen belgenin eski kararı ölçümden düşer (ters
  çevrilen kayıt ayrıca sayılır). Belge başına süre kuyrukta beklemeyi de içerir; müşavirin ekranda geçirdiği süre ölçülmüyor.
  **Yapılmadı:** karar geçmişi tablosu, ekranda geçen süre, zaman içinde eğri (hafta hafta), banka eşleştirmede kalibrasyon hatası.
- **Nasıl bakılır:** Soldaki menüde "Ölçüm" → üstte dönem (Tüm zamanlar / Son 30 gün / Bu ay) ve kapsam (Bütün büro ya da bir
  mükellef) → kutularda oran ve hedef, altta tablolar.

### T-12 b · Güvenlik, yedek ve geri yükleme (19.11.2026)
- **Neydi:** Pakette uygulama veritabanına süper kullanıcıyla bağlanıyordu. Süper kullanıcı satır bazlı yalıtım politikalarını her zaman
  atlar: yalıtım o hesapta hiç çalışmıyordu (tek koruma koddaki açık büro süzgeciydi) ve süper şifre uygulamanın kutusundaydı. Yedek
  ve geri yükleme yoktu: veri tek bir Docker birimindeydi (`down -v` ya da disk arızası = her şey gider). Yeni yazılan bir ucun oturum
  isteyip istemediğine bakan bir şey yoktu.
- **Ne yaptık:** (1) *Sınırlı veritabanı hesabı* (`uygulama_hesabi.py`): kurulum adımı `VERITABANI_URL`'deki hesabı açar — süper
  değil, yalıtımı atlayamaz, tablo sahibi değil; yetkiler her kurulumda baştan yazılır (yeni göçün tablosu kapsanır, fazla yetki
  kalmaz); tabloyu boşaltamaz (TRUNCATE yalıtımı atlar); denetim kaydına yalnız ekler, göç kayıtlarını yalnız okur. Uygulama açılışta
  hesabına bakar: `SINIRLI_HESAP_ZORUNLU` açıkken sınırsız hesapla açılmaz, kapalıyken uyarır. 🔴 Testlerde çalışan uygulama artık
  sınırlı hesapla bağlanır: bütün uç testleri yalıtım gerçekten açıkken koşar (hiçbir uç bozulmadı: koddaki süzgeçler politikalarla
  tutarlıymış). (2) *Paket*: iki sır birimi — süper şifre arka uç kutusuna bağlanmaz; yeni `kurulum` hizmeti (göçler, büro, ilk
  yönetici, hesap, NACE) başarıyla bitmeden arka uç açılmaz; arka uç açılışı sınırlı hesabı zorunlu kılar (ortamdan kapatılamaz),
  süper adres ve ilk şifre sunucunun ortamına geçmez; eski düzendeki kurulum kendiliğinden yeni düzene geçer. (3) *Uç taraması*
  (`test_uc_guvenligi.py`; fikir Tuğçe'nin deposundan): uygulamanın bütün uçları (68) dolaşılır — elle liste yok; sağlık, giriş ve
  çıkış dışında her uç oturum ister (bağımlılık ağacında ve gerçek istekte), yazan her uç kaynak başlığı ister, her uç /api altında.
  (4) *Kapı*: nosniff, çerçeve yasağı, içerik güvenlik kuralı (yalnız kendi betiği / biçimi / yazı tipi), /api cevapları tarayıcıda
  saklanmaz, sürüm gizli. (5) *Yedek* (`uygulama/yedek/`): bütün tablolar tek anlık görüntüden tek zip dosyasına (PostgreSQL COPY
  metni; şema arşivde yok, göçlerden kurulur); her yedek alınır alınmaz geçici bir veritabanına geri yüklenir ve satır satır
  karşılaştırılır (içerik özeti sunucuda hesaplanır; dosya özeti ayrıca) — "yedek aldım" = geri yüklenebildiği görüldü. Sınırlı hesapla
  yedek alınmaz (yalıtım satırları saklardı); yarım dosya ve doğrulanmayan dosya yedek adını taşımaz. (6) *Geri yükleme*: hep yeni
  veritabanına; doğrulanınca canlıyla adları tek işlemde değişir; eski veritabanı SİLİNMEZ, bağlantıya kapanır; oturumlar silinir;
  denetim kaydı. Eski sürümün yedeği kendi sürümüne yüklenir, sonra ileri göç eder; daha yeni sürümün ya da başka soyun yedeği
  reddedilir. (7) *Güncelleme*: bekleyen göç varsa kurulum ÖNCE yedek alır ve provada o göçleri verinin kopyasında dener; tutmazsa
  canlıya dokunulmaz, arka uç açılmaz.
- **Sonuç:** pytest 410 + 8 atlandı (kutuda görüntü testleri 7/7), vitest 143/143, tip 0, build 0, bozma 58/58 (24 güvenlik + 34 yedek) (bozunca kırmızı, geri alınca yeşil). **Pakette gerçekten
  denendi:** eski kurulumun üstüne açıldı (ilk şifre yeni birime taşındı, hesap açıldı); temiz kurulumda uçtan uca akış sınırlı
  hesapla geçti (giriş, mükellef, mizan, fatura, iki ekstre, eşleştirme, Z raporu fotoğrafı okundu ve tutarlı çıktı, onay); arka uç
  kutusunda süper şifre yok, sunucu sınırlı hesapla bağlı; başlıklar hata cevaplarında da var; tarayıcıda içerik güvenlik kuralı
  uygulamayı hiç engellemedi, dışarıdan eklenen betik / biçim / resim / çerçeve engellendi. Yedek alındı ve doğrulandı (28 tablo,
  3999 satır); yedekten sonra girilen mükellef geri yüklemeyle gitti, eski veri ayrı adla durdu, aynı şifreyle girildi. Veride
  çalışmayan göç (boş tabloda geçen zorunlu sütun) canlıya uygulanmadan yakalandı: yedek alındı, kurulum durdu, canlı veri aynen
  kaldı; zararsız göçle güncelleme yedek + prova + göç sırasıyla geçti; eski sürümün yedeği yeni sürüme geri yüklendi.
  **Denenmedi:** Luca dosyasını indirme düğmesi içerik güvenlik kuralı altında (indirme yapmadım; kural indirmeyi kapsamıyor);
  Linux'ta kurulum (yedek klasörüne yazmak için kurulum ve yedek hizmetleri kök kullanıcıyla çalışır; Windows'ta denendi).
  **Yapılmadı (karar Mehmet'in):** yedek dosyasının şifrelenmesi (dosya bütün mükellef verisini açık taşır); zamanlanmış (günlük)
  yedek ve eski yedeklerin silinmesi; yedeğin ekrandan alınması; https (pilot aynı bilgisayarda); denetim kaydının büro bazında
  yalıtımı (tablo yalıtımın dışında; bugün okuyan uç yok). Kabul testleri Tuğçe'nin bilgisayarında yapılacak.
- **Nasıl bakılır:** Constat çalışırken ikinci pencerede `docker compose run --rm yedek al` → "alındı ve geri yüklenerek doğrulandı";
  dosya `yedekler` klasöründe. Geri dönmek: README "Yedek ve geri yükleme" (üç komut).

### T-56 · Pano, dördüncü parça: onay ekranında sohbetsiz üç düğme (25.11.2026)
- **Kapanış:** Neydi: taslaktaki yapay zekâ sohbetinin yerine dil modelsiz düğmeler konuşulmuştu ("Bu hesap neden?", "KDV kontrolü",
  "Benzer faturalar"; Mehmet 16:30 listesinde "panel sohbet olmadan da olur"); K-86'nın ilk hâlinde unutulmuştu, T-54'te (g) olarak yazıldı.
  Ne yaptık: PANO açıkken onay ekranında özetin altında üç düğme: ilk ikisi nedenlere / kontrollere götürür ve çerçeveler, üçüncüsü aynı
  karşı tarafın önceki faturalarını ve nasıl kaydedildiğini gösterir. Sonuç: ana kodda (Mehmet 19:19 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-86 g):** "Bu hesap neden?" ve "KDV kontrolü"nün cevabı zaten panelde ("Neden bu kayıt?" ve kontroller, T-51): düğmeler yeni
  hesap yapmaz, oraya götürür. "Benzer faturalar" yeni: aynı firmanın önceki faturası hangi hesaba yazılmış — müşavirin kararına yardım.
- **Ne yaptık:** Sunucu: `uygulama/onay/benzer.py` (`GET /api/onay/{id}/benzer`; PANO ve ONAY_KUYRUGU; aynı mükellefin aynı karşı taraftan
  — VKN / TCKN — aynı yöndeki öteki e-fatura / e-arşiv belgeleri, yeniden eskiye, en çok 5; durum: kayıtlı [hesap = kaydın ana satırı,
  `karar.ana_hesap`: cari, KDV, tevkifat, iskonto dışındaki en büyük satır — öğrenmeyle aynı], onay bekliyor, kaydı yok [ters çevrilmiş,
  uygulanamaz]; fatura olmayan belgede boş). Ekran: `api/benzerFaturalar.ts`; `bilesenler/onay/HizliSorular.tsx` (üç düğme; "Benzer
  faturalar" yalnız faturada, her açılışta sunucudan, ikinci basış kapatır, hata ayrı söylenir; sığmazsa hesap alt satıra iner);
  `KararPaneli.tsx` düğmeleri özetin altına koyar, nedenler ve kontroller bölümlerine kimlik verir, seçileni 1,6 sn çerçeveler. Sözlük
  TR + EN (`islem.soru.*`).
- **Sonuç:** pytest tam koşu 762 + 9 atlandı, 0 kırmızı (13 dk 53 sn); yeni `test_benzer_faturalar.py` (3 test: bayrak; aynı karşı taraf —
  onay bekliyor / ters çevrilmiş "kaydı yok" / düzeltilmiş kaydın ana hesabı, kendisi, başka karşı taraf ve satış faturası girmez, en çok 5;
  fatura olmayan belge ve bilinmeyen öneri). vitest 309/309 (4 yeni: `HizliSorular.test.tsx`), tip 0, build 0. Bozma 19/19
  (`bozma_t56.py`; sunucu 12, ekran 7): bayrak, öteki yön, başka karşı taraf, kendisi, ters çevrilmiş ve ters kayıt, Z raporu, fatura
  olmayan belgede arama, 5 sınırı, sıra, ana hesabın cari dahil seçilmesi, kaydı olmayanın "bekliyor" görünmesi; ekranda bayrak, yanlış
  bölümün çerçevelenmesi, düğmenin yanlış yere götürmesi, Z raporunda düğme, ikinci basış, hatanın boş liste görünmesi, kayıtlının hesabı —
  hepsi kırmızı; geri alınınca yeşil. Tarayıcıda deneme veritabanıyla (aynı sahte elektrik şirketinden iki fatura daha, biri onaylı):
  "Benzer faturalar · Akdeniz Elektrik Dağıtım A.Ş." — Ekim faturası "Onay bekliyor", Eylül faturası "770 GENEL YÖNETİM GİDERLERİ";
  "Bu hesap neden?" ve "KDV kontrolü" ilgili bölümü çerçeveledi; temiz sekmede konsol hatası yok —
  `docs/ekran/2026-11-25-t56-hizli-sorular.jpg`. Bulunan ve düzeltilen: dar panelde tarih ve tutar kesiliyordu — hesap alt satıra iniyor.
- **Nasıl bakılır:** onay kuyruğunda sağdaki özetin altında üç düğme; "Benzer faturalar"a basınca liste açılır.

### T-55 · Pano, üçüncü parça: üst çubukta arama ve bildirim zili (25.11.2026)
- **Kapanış:** Neydi: taslaktaki üst çubukta arama kutusu ("Fatura, cari veya hesap ara") ve bildirim zili vardı; programda yoktu.
  Ne yaptık: PANO açıkken üst çubukta genel arama (mükellef, fatura, hesap; büro içinde, Türkçe harf farkı gözetmeden) ve bildirim zili
  (onay bekleyen, mizanı eski / yok, lisans bitiyor, yedek). Sonuç: ana kodda (Mehmet 19:19 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-86 a, h):** taslağın üçüncü parçası. Kodla doğrulandı: veritabanının `lower()`'ı Türkçe I / İ'yi bilmiyor ("GIDA" → "gida",
  "gıda" ile tutmazdı) — katlama Python'da ve SQL'de aynı harf tablosuyla yazıldı; yedek uyarılarının kodları Yedekler sayfasında
  (`yedek/api.durum_govdesi`), mizanın eskime eşiği Bugün'de (`bugun/yapilacaklar.mizan_durumu`), lisans uyarısı oturumda (`lisans/kapi.ozet`)
  zaten vardı: zil bunları yeniden hesaplamaz, aynı kaynaktan okur.
- **Ne yaptık:** Sunucu: `uygulama/arama/` — `metin.py` (katla / katlama_sql: TURKCE → ASCII sonra küçült; LIKE işaretleri kaçırılır),
  `depo.py` (grup başına en çok 5: mükellef unvan / VKN başı; fatura — yalnız e-fatura / e-arşiv — numara, karşı taraf, karşı tarafın
  VKN başı, yeniden eskiye, önerisinin kimliği ve durumu; hesap kod başı / ad), `api.py` (`GET /api/ara?q=`; en az 2 harf, en çok 60;
  faturalar EFATURA_OKUMA, hesaplar MIZAN_ICE_AKTARMA açıkken); `uygulama/bildirim/api.py` (`GET /api/bildirimler`: onay_bekleyen,
  mizan_eski, mizan_yok, lisans_bitiyor, yedek [yalnız yöneticiye]; saklanmaz, sıfır yazılmaz). Yeni bayrak yok (PANO). Ekran:
  `api/arama.ts`, `api/bildirimler.ts`; `ust/aramaOgeleri.ts` (saf: tek liste ve gidilecek yer — mükellef sayfası; fatura onay
  bekliyorsa `/onay?oneri=`, değilse Belgeler; hesap Defterler `?hesap=`, defter görünümleri kapalıysa Ayarlar);
  `bilesenler/ust/GenelArama.tsx` (en az 2 harf, 250 ms bekleyip sorar; gruplu sonuç, onay bekleyen fatura sağda işaretli; ok / Enter /
  Esc / dışarı tıklama; eski cevap yenisini ezmez), `bilesenler/ust/BildirimZili.tsx` (sayı rozeti, liste, her bildirim işin yerine;
  lisans personelde bağlantısız + "yöneticinize"; yedekte en önemli uyarı — `oneCikanUyari`; sayfa değişince, dakikada bir ve onay
  kararından sonra yenilenir; yükleniyor / hata ayrı, hatada sayı yok); `Kabuk.tsx` ikisini üst çubuğa koyar; `rapor/DefterRaporlari.tsx`
  adresteki `?hesap=` ile muavini açar. Sözlük TR + EN (`pano.arama.*`, `pano.bildirim.*`).
- **Sonuç:** pytest tam koşu 759 + 9 atlandı, 0 kırmızı (12 dk 48 sn); yeni `test_arama_bildirim.py` (6 test: katlama Python ve SQL'de
  aynı — veritabanında; bayrak ve kısa / uzun arama; mükellef, fatura, hesap — Türkçe harfler, VKN başı, en çok 5, yeniden eskiye,
  önerinin durumu, banka fişi fatura değil, "%" ve "_" düz harf, başka büro yok; kapalı özelliğin grubu; zilde onay ve mizan — düzelince
  düşer, başka büro sayılmaz; lisans — bitişi uzakken yok, yakınken var — ve yedek, personele yedek yok). vitest 305/305 (10 yeni:
  `UstCubuk.test.tsx` 9, `Defterler.test.tsx` 1), tip 0, build 0. Bozma 35/35 (`bozma_t55.py`; sunucu 20, ekran 15): ı'nın katlanması,
  SQL katlaması, "%" ve "_", 5 sınırı, sıra, karşı tarafın ve mükellefin VKN'si, banka fişi, hesap kodu, bayraklar, kısa / uzun arama,
  kapalı grup, sıfır bekleyen, eski mizan, uzak lisans, yedeğin personele ve kapalıyken gitmesi; ekranda tek harfte istek, Enter'ın seçileni
  açması, ok adımı, kutunun temizlenmesi, Esc, onaylanmış faturanın yeri, hesabın yeri, bayrak, "0" rozeti, personelde lisans, mizanın yeri,
  en önemli yedek uyarısı, kararla yenilenme, hata, `?hesap=` — hepsi kırmızı; geri alınınca yeşil. İlk koşuda 34/35: tek harfte istek
  gitse test görmüyordu (ikinci harf bekleme süresinden önce geliyordu) — test bekleme süresini geçecek şekilde düzeltildi, bozma kırmızı.
  Tarayıcıda deneme veritabanıyla: "akdeniz" → fatura (onay bekliyor işaretli), Enter → onay ekranında o fatura (1 / 2); "gida" →
  "Deneme Gıda Ltd."; "320.01" → hesaplar; zil 3 bildirim (2 belge onay bekliyor, 1 mükellefin mizanı eski, otomatik yedek çalışmıyor) —
  Bugün'deki yedek satırıyla aynı; temiz sekmede konsol hatası yok — `docs/ekran/2026-11-25-t55-arama.jpg`, `docs/ekran/2026-11-25-t55-zil.jpg`.
  Bulunan ve düzeltilen: uzun satırda "Onay bekliyor" işareti kesiliyordu — satırın sağına ayrı alındı.
- **Nasıl bakılır:** üst çubukta tarihin yanındaki kutuya fatura no, firma adı ya da hesap kodu yazın; sağdaki zile basın.

### T-54 · Pano, ikinci parça: Bugün panosu — eğilimli kartlar, sıradaki belge, son işlemler (25.11.2026)
- **Kapanış:** Neydi: Bugün sayfasında dört sabit kutu ve "Sıradaki adım" vardı; taslaktaki eğilimli kartlar, dönem seçimi, sıradaki
  belge ve son işlemler yoktu. Ne yaptık: PANO açıkken Bugün'de dönem seçimi (son 7 / 30 / 90 gün), dört kart (işlenen fatura ve onaylanan
  fiş önceki döneme göre eğilimle; onay bekleyen ve kontrol gerekli anlık), sıradaki belge (onay ekranında açılır), son işlemler. Sonuç:
  ana kodda (Mehmet 19:19 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-86):** taslağın ikinci parçası; Mehmet 16:30 "bunları diyorum", 16:31 "çelişenleri yapma". 16:3x taslağında sıradaki belgenin
  altında Onayla / Düzelt da çizilmişti; Bugün'de konmadı (K-86 f): onaydan önce fiş tarihi ve KDV dönemi seçiliyor, kontroller ve belge
  onay ekranında. Kodla doğrulandı: uygulamanın veritabanı hesabı denetim kaydını okuyamaz (yalnız ekler) — son işlemler işlerin kendi
  tablolarından; faturalarda, ekstrede, banka fişinde, mizanda ve defterde yükleyen tutulmuyor.
- **Ne yaptık:** Sunucu: `uygulama/pano/` — `hesap.py` (saf: dönem son N gün bugün dahil, Türkiye günü; önceki dönem hemen öncesi; değişim
  tam sayı yüzde, yarım sıfırdan uzağa, önceki dönemde yoksa None), `depo.py` (işlenen fatura = yüklenen e-fatura / e-arşiv; onaylanan
  fiş = olağan kayıt, ters kayıt sayılmaz; sıradaki = onay kuyruğunun ilk öğesi), `son_islemler.py` (son 30 günün en yeni 8 işi: kayıt
  onay / düzeltme / ters, fatura yükleme — aynı mükellefe 5 dakikadan kısa aralıkla yüklenenler bir öbek, öbekler bir gün geriden hesaplanır
  —, ekstre, Z, banka fişi, Luca hazırlandı / alındı / iptal, mizan, defter; kullanıcı adı ad soyada çevrilir; kapalı türün sorgusu
  çalışmaz), `api.py` (`GET /api/pano?gun=7|30|90`; kartlar kendi özelliği açıkken, sıradaki ONAY_KUYRUGU ile; `simdi` sunucunun saati;
  dönem dışı 400; PANO kapalıyken 404). Yeni bayrak yok (PANO, T-53). Ekran: `api/pano.ts`; `pano/kurallar.ts` (saf: eğilim; ne zaman —
  sunucunun saatine göre, bir haftadan eskisi Türkiye günüyle tarih), `pano/donem.ts` (dönem tarayıcıda hatırlanır); `bilesenler/bugun/`
  `BugunPanosu` (tek istek), `PanoKartlari` (+ `DonemSecici`), `SiradakiBelge` (açıklama defter görünümleriyle aynı: `fisAciklamasi`, artık
  `FisOzeti` alır; "Onay kuyruğunda aç" → `/onay?oneri=`), `SonIslemler`; `Bugun.tsx` PANO açıkken eski dört kutu ve "Sıradaki adım" yerine
  pano, Yapılacaklar / mükellef özeti altta tam genişlikte; `OnayKuyrugu.tsx` `?oneri=` ile o öneriyi seçili açar (kuyrukta yoksa ilki).
  Sözlük TR + EN (`pano.*`).
- **Sonuç:** pytest tam koşu 752 + 9 atlandı, 0 kırmızı (12 dk 24 sn); yeni `test_pano.py` (6 test: dönem ve değişim; bayrak kapalıyken 404
  ve geçersiz dönem; kartlar ve sıradaki belge — önceki döneme kaydırılan yüklemeler, başka büronun faturası, yüksek / orta / düşük güven,
  erteleme, ters kayıt; son işlemlerin bütün türleri gerçek akışlarla — mizan, defter, üç fatura, onay, düzeltme, ters kayıt, Luca hazırla
  ve iptal, ekstre, eşleştirme ve banka fişi, motorsuz Z —, sıra, kim, öbekler; en çok 8 ve kapalı özellikler; 30 günden eski öbek yok).
  vitest 295/295 (12 yeni: `BugunPano.test.tsx` 11, `OnayKuyrugu.test.tsx` 1), tip 0, build 0. Bozma 42/42 (`bozma_t54.py`; sunucu 26,
  ekran 16): önceki dönem boşken %100, yarımın çifte yuvarlanması, bugünün sayılmaması, günün UTC'yle başlaması, ters kaydın ve banka
  fişinin sayılması, önceki dönemin alt sınırı, kontrol gerekli = bütün bekleyenler, sıradaki belgenin kuyruğun ilki olmaması, kapalı
  özelliğin kartı ve işi, dönem denetimi, bayrak, 8 sınırı, öbek kuralı ve aralığı, 30 gün, kim, ters / düzeltme / iptal türleri, sıra,
  belgenin yönü, Z'yi yükleyen, ekstrenin bankası, mizan; ekranda eğilim türleri ve rengi, Türkiye günü, sunucunun saati, dönemin
  hatırlanması ve sunucuya gitmesi, bilinmeyen kayıtlı dönem, "Onay kuyruğunda aç"ın adresi, vadesiz "Yok", açıklama, hata yerine sıfır,
  bayrak, `?oneri=`, alanı gelmeyen kart, kimsiz " · ", son işlemin açıklaması — hepsi kırmızı; geri alınınca yeşil. Tarayıcıda ayrı deneme
  veritabanıyla (sahte faturalar): kartlar 3 / 1 / 2 / 2, sıradaki belge Akdeniz Elektrik (5.100,00 ₺, KDV 850,00 ₺, vade 20.11.2026, borç
  = alacak), son işlemler "Kayıt onaylandı · 48 dk önce · Yönetici", "3 fatura yüklendi", "Mizan yüklendi"; "Onay kuyruğunda aç" o öneriyi
  açtı (1 / 2), adresle ikinci öneri seçili açıldı (2 / 2); dönem 7 → istek `gun=7`, seçim hatırlandı; bir yüklemeyi 10 gün geri alınca
  "↑ %100 · önceki 7 gün" (yeşil) ve öbek ikiye ayrıldı ("1 fatura yüklendi · 15.11.2026"); temiz sekmede konsol hatası yok —
  `docs/ekran/2026-11-25-t54-bugun-panosu.jpg`. Telefon genişliğinde pano kartları tek sütuna iniyor, taşma yok (kabuğun menüsü dar
  ekranda daralmıyor — eskiden de öyle).
- **Nasıl bakılır:** Bugün sayfası: sağ üstte dönem ("Son 30 gün"), altında dört kart; ortada "Sıradaki belge" ve "Onay kuyruğunda aç";
  sağda "Son işlemler".

### T-53 · Pano, birinci parça: menüde bekleyen sayısı, özette KDV ve vade, belge araçları (25.11.2026)
- **Kapanış:** Neydi: Tuğçe'nin 23.11 pano taslağının yalnız ortası (T-51) yapılmıştı. Ne yaptık: menüde "Onay kuyruğu"nun yanında bekleyen
  sayısı; onay ekranının özetinde KDV ve vade; belge bölmesinde küçült / büyüt / tam ekran / yazdır. Sonuç: ana kodda (Mehmet 19:19 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-86):** Mehmet 15:47 "atladığın var gibi"; taslağın kalanı sekiz parça çıktı; 16:30 "bunları diyorum", 16:31 "doğruluk koyma,
  çelişenleri yapma". Taslak programın renkleriyle gösterildi. Parçalar üç işe bölündü: onay ekranı ve menü (bu iş), Bugün panosu, üst çubuk.
- **Ne yaptık:** Sunucu: bayrak `PANO` (ayarlar, oturum `ozellikler.pano`, compose.yaml açık, .env.example); `onay/depo.py` kuyruk
  satırına `b.kdv` ve faturanın ödeme bilgisinden vade (`NULLIF(icerik->odeme->>vade, '')`); `onay/api.py` `_pano_suz`: bayrak kapalıyken
  kuyrukta ve erteleme cevabında `kdv` / `vade` yok (kural 8). Ekran: `bilesenler/Kabuk.tsx` menüde bekleyen sayısı (99'dan çoksa 99+;
  sayfa değişince, dakikada bir ve onay sayfasının duyurusuyla yenilenir — `onay/sayilarOlayi.ts`; `OnayKuyrugu` başarılı karardan sonra
  duyurur); `onay/KararPaneli.tsx` özette KDV ve vade (vadesiz faturada "Yok"); `onay/BelgeAraclari.tsx` (yeni): küçült / gerçek boyut /
  büyüt (yalnız faturada; oran tam sayı yüzde %50–%200, `onay/yakinlik.ts`), tam ekran (bölmenin kendisi; tarayıcının olayıyla), yazdır
  (`onay/yazdir.ts`: yazdırma süresince gövdeye sınıf; `stil.css` `@media print` yalnız `data-yazdir` alanını basar — başka sayfaların
  yazdırılması etkilenmez); `BelgePaneli` araçları bağlar (oran belge başına; sonraki belge %100 açılır); `belge/GibGorunumu.tsx` oran
  sığdırma ölçeğiyle çarpılır, büyütülünce yana kaydırılır. Sözlük TR + EN (`kabuk.onayBekleyen`, `onay.kdv`, `onay.vade`, `onay.vadeYok`,
  `islem.arac.*`). "İndir" yok (K-86 c).
- **Sonuç:** pytest tam koşu 746 + 9 atlandı, 1 kırmızı: oturumdaki özelliklerin tam listesini isteyen test (`test_belge_api.py`) — yeni
  bayrak listeye bilerek eklendi, o dosya yeniden geçti; yeni `test_pano_onay.py` (2 test: açıkken KDV ve vade — vadeli, ödemesiz ve ödemeli
  ama vadesiz fatura —, erteleme cevabı; kapalıyken alan yok). vitest 283/283 (9 yeni: `Pano.test.tsx`), tip 0, build 0. Bozma 19/19
  (`bozma_t53.py`): KDV / vade seçilmiyor, vadesizde boş metin, bayrak kapalıyken alan atılmıyor, erteleme süzülmüyor, kuyruk bayrağı
  geçirmiyor, oturumda bayrak yok, menü duyuruyu dinlemiyor, 99+ yok, kapalıyken sayı isteniyor, karar duyurulmuyor, özette KDV / vade yok,
  vadesizde "Yok" yok, büyütme adımı yanlış, GİB çerçevesine uygulanmıyor, yazdırma sınıfı konmuyor / kalkmıyor, tam ekran bütün sayfayı
  açıyor, kapalıyken araç var, yazdırılacak alan işaretsiz — kırmızı; geri alınınca yeşil. İlk koşuda 17/19: biri bozma betiğinin aradığı
  satır dosyadakiyle tutmadı, biri gerçek test eksiği (ödemesiz faturada vade zaten null; ödemeli ama vadesiz fatura yoktu) — test eklendi,
  ikisi de kırmızı. Tarayıcıda ayrı deneme veritabanıyla (sahte faturalar): menüde 3, karar verilince hemen 2; özette KDV 850,00 ₺ / vade
  20.11.2026 ve KDV 2.572,00 ₺ / vade 03.12.2026; standart görünümde %120 (kâğıt 1,2 kat), GİB görünümünde sığdırma 0,75 → %120'de 0,9 ve
  yana kaydırma; sonraki belge %100'den açıldı; yazdırma kuralı sayfada yüklü; temiz sekmede konsol hatası yok —
  `docs/ekran/2026-11-25-t53-onay-eklentileri.jpg`.
  **Denenmedi:** tarayıcıda gerçek yazdırma çıktısı ve tam ekran (yazdırma penceresi ve tam ekran Mehmet'in ekranını kaplardı; birim testleri
  tarayıcının bu işlevlerini sahteleyerek denetliyor).
- **Nasıl bakılır:** soldaki menüde "Onay kuyruğu"nun yanında sayı; onay kuyruğunda sağdaki özette KDV ve vade; belgenin sağ üstünde
  − / %100 / + (büyütme), tam ekran ve yazdır düğmeleri.

### T-52 · lxml'in gömülü LGPL parçası: psycopg yolu (25.11.2026)
- **Kapanış:** Neydi: T-51 ile gelen lxml'in resmî ikili paketi GNU libiconv'u (LGPL-2.1) gömülü taşıyordu; mühür onu kilitliyordu, lisans
  betiği görmüyordu. Ne yaptık: lxml mühürün dışında; lisans dosyasında iconv'un notu ve kaynak teklifi; ekranda telif notu; paket betiğine
  lisans metni incelemesi. Sonuç: ana kodda (Mehmet 15:45 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-85):** T-51'in paket denemesinde (25.11) imajın içinden okundu: lxml 6.1.3'ün lisans ifadesi BSD-3-Clause, ama `etree` ve
  `objectify` ikililerinde `libiconv_open` (GNU libiconv), lxml'in kendi lisans dosyası da "iconv: LGPL 2.1" diyor. Lisans betiği yalnız
  ifadeye bakıyordu; mühür yalnız psycopg'yi dışarıda tutuyordu (K-76 b) — teslim paketinde kullanıcı LGPL hakkını kullanırsa paket
  açılmazdı. Gömülü sürüm GNU libiconv 1.18 (ikilinin dışa açık `_libiconv_version` değişkeni 0x0112); telif satırı libiconv'un resmî
  deposundan (v1.18, include/iconv.h.in: "Copyright (C) 1999-2024 Free Software Foundation, Inc.", LGPL 2.1 ya da sonrası). Mehmet 14:58
  "psycopg yolu" (öteki: lxml'i kutuda Debian'ın libxml2 / libxslt'siyle kaynaktan derlemek).
- **Ne yaptık:** `uygulama/lisans/muhur.py` HARIC'e `site-packages/lxml*` (kitaplık klasörüne konan dosyalar yine yakalanır).
  `teslim/lisans_incelemesi.py` (yeni): kopyleft izi (GPL / LGPL / AGPL / MPL, "GNU … General Public License"; kelime sınırıyla — "IMPLIED"
  iz değil), INCELENDI (bugünkü 8 kitaplık ad==sürümle, nedenleriyle: psycopg × 3, lxml, Pillow, pypdfium2, typing_extensions, et_xmlfile;
  13 ekran kitaplığında iz yok), GOMULU_LGPL (lxml 6.1.3 → GNU libiconv 1.18), MUHUR_DISI; denetim: izli ama incelenmemiş Python ya da
  ekran kitaplığı, LGPL'li ama mühür dışı olmayan, mühür dışı ama bu sürümün LGPL bilgisi olmayan → paket yok. `teslim/lisans_metinleri.py`:
  1. bölüm "LGPL bileşenler" (1.1 psycopg; 1.2 GNU libiconv — lxml içinde: sürüm, telif, mühür dışı, değiştirme ve tersine mühendislik
  kısıtlanmaz, kaynak adresleri), LGPL-2.1 metni ya da 1. bölüm metni yoksa paket yok; yazılı teklifin örneklerine ve kaynak adreslerine
  libiconv. Ekran: açık kaynak satırı (giriş sayfası, sol menü) GNU libiconv'un telif notuyla, iki dilde (LGPL-2.1 md. 6). LICENSE
  değişmedi ("LGPL lisanslı bileşenleri (ör. psycopg)" libiconv'u da kapsıyor). Testler: `test_lisans_muhur.py` (+1: paketin gerçek
  desenleri; kutuda derlenmiş mühürle de koşar), `test_teslim_lisanslar.py` (+6 test, 12 durum; `test_lgpl_kitaplik_kabul_edilir`
  sıkılaştı: LGPL kitaplık artık yalnız mühür dışındaysa kabul — gevşetilmedi), `Telif.test.tsx` (yeni metin).
- **Sonuç:** pytest tam koşu 745 + 9 atlandı (13 yeni; 21 dk 22 sn); vitest 274/274, tip 0, build 0 (yeni satır derlenmiş betikte).
  Bozma 18/18 (`bozma_t52.py`): mühürde lxml (iki test ayrı ayrı yakaladı), mühür dışı listede lxml, iz bulucu hiç bulmuyor / kelime
  sınırı yok ("IMPLIED" iz sayılıyor), ekran kitaplıkları taranmıyor, LGPL olup mühür dışı olmayan kabul ediliyor, sürümü değişen mühür
  dışı kitaplığın LGPL bilgisi aranmıyor, incelenmiş listede ve gömülü bileşen bilgisinde başka sürüm, lisans dosyası incelemeyi çağırmıyor,
  LGPL-2.1 metni ve 1. bölüm metni aranmıyor, iconv'un bölümü yazılmıyor, yazılı teklifte iconv yok, değiştirme hakkı cümlesi yok, ekranda
  (TR ve EN) iconv'un telif notu yok — kırmızı; dosyalar bayt bayt geri alındı, testler yeniden yeşil. Ölçüm (imajın içinden,
  `lisans_toplama.arka_uc`): 27 Python kitaplığının 8'inde iz, 13 ekran kitaplığının hiçbirinde; Pillow fribidi'yi gömmüyor (ikilide
  `libfribidi.so` ve `dlopen` var, fribidi'nin kendi kodu yok).
  Deneme teslim paketi (geçici gizli anahtar ve "Örnek Büro A" izi — Mehmet'in anahtarı değil; `--deneme --sozlesmesiz`; 15:15–15:20):
  yedi adımın hepsi geçti (imaj içi denetimde mühür tuttu; lisans incelemesi gerçek imajlarla geçti); zip'teki lisans dosyasında 1.2
  bölümü (GNU libiconv 1.18, telif satırı), LGPL-2.1'in tam metni, teklifte ve kaynak adreslerinde libiconv; derlenmiş mühürde lxml'den
  ve psycopg'den 0, fastapi'den 111 dosya, derlenmiş HARIC lxml'i içeriyor. Kurcalama (paket imajından türetilen imajlarla): lxml'in
  dosyası değişip klasörüne dosya eklenince mühür tuttu ve değişmiş lxml çalıştı; fastapi değişince ve adı lxml ile başlayan .pth konunca
  mühür tutmadı, dosyayı söyledi. `kur.ps1` ile ayrı klasöre kuruldu ve açıldı (15:22–15:25). Müşterinin yolu (kurulu paketin
  compose.yaml'ında arka uç imajını değiştirmek): lxml'i değiştirilmiş imajla kurulum tamamlandı, arka uç sağlıklı; fastapi'si
  değiştirilmiş imajla kurulum "mühür tutmuyor (1 fark): …/fastapi/__init__.py değişmiş" diye durdu, arka uç açılmadı; asıl imaja dönünce
  yeniden açıldı. Tarayıcıda paketin giriş sayfası: açık kaynak satırı Türkçe ve İngilizce yeni metinle, taşmadan sarıyor (konsolda yalnız
  girişten önceki 401'ler). Sonra paket, imajlar, deneme zip'i ve geçici anahtar silindi.
  **Denenmedi:** sol menüdeki satır tarayıcıda (lisans ister; ekran testi kabukta denetliyor); derlenmiş kodla bütün testler kutuda
  (değişiklik uygulama kodunda yalnız mühür desenleri — derlenmiş hâli paketin imajında ayrıca görüldü).
- **Nasıl bakılır:** giriş sayfasının altındaki açık kaynak satırında "GNU libiconv © 1999-2024 Free Software Foundation"; teslim paketinin
  `UCUNCU-TARAF-LISANSLARI.txt` dosyasında 1.2 bölümü; lisans metninde iz olan yeni bir kitaplık eklenirse paket betiği "lisans incelemesi
  tutmadı" diye durur.

### T-51 · İşleme merkezi: iki sütun, Standart / GİB görünümü (25.11.2026)
- **Kapanış:** Neydi: onay ekranında belge ayrı bir düğmeyle açılıyordu, liste ve karar paneli yan yana ama belge yoktu; faturanın aslı
  saklanmıyordu. Ne yaptık: onay kuyruğu iki sütun (solda belge hep açık, sağda fiş ve karar), üstte sayı kartları, Önceki / Sonraki;
  faturada "Standart görünüm" ve "GİB görünümü" düğmeleri (seçim hatırlanır); GİB görünümü için faturanın aslı ve şablonu saklanır, şablon
  sunucuda güvenli çizilir. Sonuç: ana kodda (Mehmet 14:55 "Ana koda al"); pakette denendi; Tuğçe'nin bilgisayarına bir sonraki paketle
  gider — 🔴 o paketten önce lxml'in gömülü LGPL parçası (GNU libiconv) için karar gerekiyor.
- **Neydi (K-79'un 7. işi; K-84):** Tuğçe (23.11 taslağı, "işleme merkezi"): belge + önerilen fiş + kontrol + karar tek ekranda; üstte sayı
  kartları; sağda yapay zekâ sohbeti. K-79'un değerlendirmesi: "%98 doğruluk" yazısı konmaz (K-81), sohbet dil modeli ister (K-30) — dil
  modelsiz "Bu hesap neden?" (önerinin nedenler listesi zaten var). Mehmet (25.11): 10:09 "B: iki sütun" (üç sütun yerine); 10:17 iki
  görünümü yan yana görmek istedi; 10:25 "iki buton koy: standart görünüm ve GİB görünüm, hangisine basarsa onu kullansın". Kodla
  doğrulandı: faturanın aslı saklanmıyordu (yalnız okunan alanlar); uygulamanın tarayıcısında (Chrome 156) `XSLTProcessor` yok; ekranın
  içerik güvenlik kuralı şablonların satır içi biçimine izin vermez — şablon tarayıcıda uygulanamaz; Python'un kendi XSLT'si yok → lxml
  (BSD; resmî ikili paketi libxml2 ve libxslt'yi [MIT] gömülü taşır — pakette denenirken görüldü: zlib ve GNU libiconv [LGPL-2.1] de
  gömülü, aşağıda; "alt bağımlılığı yok" notum eksikti). Örnek pakette 192 faturanın hepsinde şablon var: 44 farklı şablon, en yaygını 119
  faturada (~230 KB).
- **Ne yaptık:** Sunucu: `efatura/asil.py` (yeni; faturanın aslı — tek fatura ya da zarftaki her fatura ayrı; gömülü şablon ayrılır,
  XML'de yalnız onun base64 metni boşaltılır, `\r\n`'li yazımda da), `efatura/gorunum.py` (yeni; şablon sunucuda: dosya ve ağ erişimi
  kapalı, DOCTYPE / ENTITY reddi; çıktı temizlenir — betik, çerçeve, form, link / meta / base, svg, olay öznitelikleri, dış adresler [yalnız
  gömülü resim kalır], biçimde url() / @import / expression(), yorumlar; sayfanın kendi içerik güvenlik kuralı), `efatura/depo.py`
  `asil_yaz` (asıl gzip'li belgede, şablon büro başına bir kez; yalnız aslı olmayan belgeye: aynı dosya yeniden yüklenince eski belge
  tamamlanır) / `gib_kaynagi` / `gib_var_mi`, `efatura/api.py` (yüklemede "asil" sayısı gövdede ve denetimde; tek belgede
  "gib_gorunumu"; GET …/belgeler/{id}/gib-gorunumu — yoksa 404 `gib_gorunumu_yok`, şablon uygulanamazsa 422 `gib_gorunumu_uretilemedi`,
  ayrıntı günlükte). Göç `0027_fatura_asli.sql` (belgeler.asil, sablon_ozeti; belge_sablonlari, büro bazlı yalıtım). `requirements.txt`
  lxml==6.1.3. Kapı: `kutu/nginx.conf` GİB adresi için ayrı blok (düzenli ifade; `/api/` önekinden önce seçilir), `kutu/nginx-gib-basliklar.conf`
  (çerçeve yalnız aynı kökenden; CSP arka uçtan), `kutu/arayuz.Dockerfile` kopyası. Bayrak `ISLEME_MERKEZI` (ayarlar, oturum
  `ozellikler.isleme_merkezi`, compose.yaml açık, .env.example). Ekran: `onay/BelgePaneli.tsx` (belge bölmesi; iki düğme, seçim
  localStorage'da, GİB görünümü olmayan faturada düğme kapalı + nedeni; Z raporunda fotoğraf, banka fişinde hareketler),
  `belge/FaturaKagidi.tsx` (standart görünüm), `belge/GibGorunumu.tsx` (sunucunun sayfası betiksiz çerçevede, bölmeye sığacak kadar
  küçültülür; hata cevabı sözlükten), `onay/IslemeParcalari.tsx` (sayı kartları, gezinme, borç = alacak satırı); `KararPaneli` belgeAyri
  ("Belgeyi göster" yok, fişin altında borç = alacak, karar düğmeleri bölmenin altına yapışık); `OnayKuyrugu` işleme merkezi düzeni
  (bayrak kapalıyken eski ekran); `api/belgeler.ts` `gibGorunumuAdresi`. Sözlük TR + EN (`islem.*`, `hata.gib_gorunumu_yok`,
  `hata.gib_gorunumu_uretilemedi`).
- **Sonuç:** pytest tam koşu 732 + 9 atlandı (7 yeni: `test_gib_gorunumu.py` — şablonun ayrılması ve boşaltılması [`\r\n` dahil], zarftaki
  faturalar, XSLT olmayan ek; kötü niyetli çıktının temizlenmesi; şablonun dosya okuyamaması, uzaktan dosya alamaması, DOCTYPE'lı şablonun
  reddi; bayrak kapalıyken 404, asıl yok, alan yok; asıl ve şablonun bir kez saklanması, güvenlik başlıkları, 404 `gib_gorunumu_yok`; eski
  belgenin aynı dosyayla tamamlanması; kötü şablonda 422 ve sunucudaki dosyanın sızmaması), vitest 274/274 (6 yeni: `IslemeMerkezi.test.tsx`),
  tip 0, build 0; nginx yapılandırması `nginx -t` ile geçti. Bozma 25/25 (`bozma_t51.py`): erişim denetimi, betik / olay özniteliği / dış
  adres / biçimdeki url() / yorum temizliği, DOCTYPE reddi, base64'ün boşaltılması, zarftaki faturalar, XSLT olmayan ek, `\r\n`, aslı olan
  belgeye yeniden yazma, bayrak kapalıyken uç ve alan, sayfanın kendi güvenlik kuralı, çerçevede betik, hata cevabının çerçevede kalması,
  seçimin kaydedilmemesi / okunmaması, GİB görünümü olmayan faturada açık düğme, bayrak kapalıyken yeni ekran, iki bölmede aynı anahtar,
  yeni ekranda "Belgeyi göster", borç = alacak satırının olmaması, "Sonraki"nin ilerlememesi — kırmızı; geri alınınca yeşil. İlk koşuda
  23/25 çıktı: iki test ölçmüyordu (gizli dosya düz metindi, şablon onu zaten okuyamıyordu; şablonun kendi yorumu çıktıya hiç geçmiyordu) —
  testler düzeltildi (gizli dosya XML, yorum `xsl:comment` ile), iki durum yeniden bozuldu: 2/2 kırmızı.
  Gerçek örnek paketle ölçüm (salt okuma, yalnız sayılar; `veri/gercek/tugce-ornek-paket/olcum/gib_gorunumu_olcum.py`): 192 faturanın
  192'si çizildi, 44 şablonun hiçbiri hata vermedi; faturanın numarası ve ödenecek tutarı 192 sayfanın hepsinde görünüyor; temizlikten
  sonra betik, olay özniteliği ya da dış adres kalmadı; 44 şablonun 38'inde betik var, hepsi QR kod için (QR görünmez, not yazılı);
  çizim ortanca 18 ms, en uzun 71 ms.
  Tarayıcıda ayrı, boş deneme veritabanıyla (sahte faturalar): sayı kartları, Önceki / Sonraki, borç = alacak satırı; standart görünüm;
  GİB görünümü uydurma şablonla ve örnek paketteki en yaygın şablonla (logolar ve şablona gömülü banka hesapları çıkarılmış hâli, yalnız
  deneme için); GİB'e basınca sonraki faturalar da GİB ile açıldı, sayfa yenilenince seçim kaldı; şablonsuz faturada düğme kapalı, nedeni
  yazılı, standart açıldı; "Onayla" çalıştı ("Kayıt onaylandı", 7 belge bekliyor); temiz açılan sekmede konsol hatası yok —
  `docs/ekran/2026-11-25-t51-standart-gorunum.jpg`, `docs/ekran/2026-11-25-t51-gib-gorunumu-uydurma-sablon.jpg` (gerçek şablonlu görüntü
  depoya girmez).
  **Pakette (25.11 14:21–14:52; SofGuard videosu bitip diskte yer açılınca):** deneme paketi ayrı adla (`docker compose -p
  constat-deneme`, geçici ek ayar dosyasıyla: imajlar `:t51-deneme` etiketiyle, yedekler geçici klasörde — Mehmet'in `constat-uygulama`
  paketine ve `:yerel` imajlarına dokunulmadı); yapım 0 hata (derleme denetimi: 198 modülün hepsi derlenmiş, kaynak kod yok), kurulum
  şema sürümü 27, arka uç sağlıklı ve uyarısız. Kapıdan (nginx → derlenmiş arka uç) 24 denetim geçti (geçici betik, sahte faturalar):
  GİB sayfası 200, numara var, betik yok; içerik güvenlik kuralı tek ve arka ucunki; X-Frame-Options tek SAMEORIGIN; no-store; şablonsuz
  faturada 404 `gib_gorunumu_yok` (o da SAMEORIGIN); kötü şablon temizlendi; sunucudaki dosyayı okuyan şablon 422, içerik sızmadı (karşı
  deneme: aynı şablon kutunun içinde erişim denetimi olmadan `/etc/fonts/fonts.conf`'u okuyor — denetim anlamlı); bozuk şablon 422,
  ayrıntı sızmıyor; örnek paketteki en yaygın şablonun temizlenmiş kopyası 200, 28 ms; ana sayfa, oturum ucu, tek belge ucu, ekranın kendi
  yolu ve sonu eğik çizgili GİB adresi genel başlıkları (DENY + genel kural) koruyor. Bilgi: nosniff, no-referrer, no-store GİB sayfasında
  iki kez geliyor (arka uç + kapı) — tarayıcı için zararsız. Tarayıcıda paketin kapısından (5290): 6 fatura, sayı kartları; GİB görünümü
  çerçevede (betik yok); şablonsuz faturada düğme kapalı + nedeni, GİB sayfası hiç istenmedi; bozuk ve dosya okuyan şablonda sözlükteki
  uyarı; sayfa yenilenince seçim kaldı; "Standart görünüm"e dönüş; konsolda yalnız girişten önceki iki 401 ve iki bozuk şablonun 422'si
  (çerçeve ya da güvenlik kuralı hatası yok). Yedek: `docker compose run --rm yedek al` geri yükleme provasıyla geçti — 37 tablo, 3.896
  satır, şema 27; faturaların aslı (6/6) ve 5 şablon yedekte. Derlenmiş kodla bütün testler (`--target deneme`, geçici PostgreSQL
  kutusuyla; §4): 692 geçti, 7 atlandı, kırmızı yok (15 dk 58 sn). Kaynakta 741 test toplanıyor, kutuda 694: kutuda olmayan 47 test
  geliştirici araçlarının (lisans aracı, teslim paketi — klasörleri hiçbir imaja girmez; 5 dosya dosya başına atlandı), 3 testin yalnız
  adı farklı; T-51'in 7 testi kutuda ayrıca koşturuldu: 7 geçti. Deneme paketi `down -v` ile silindi, geçici imajlar silindi.
  **Paketten önce karar (🔴, Mehmet):** lisans betiğinin imajdan okuduğu bilgiyle (`teslim/lisans_toplama.arka_uc`) lxml BSD-3-Clause;
  GPL sayılan ya da lisans metni olmayan kitaplık yok (27 kitaplık). Ama lxml'in resmî ikili paketi GNU libiconv'u (LGPL-2.1) gömülü
  taşıyor: `etree` ve `objectify` ikililerinde `libiconv_open` var, lxml'in kendi lisans dosyası da yazıyor. Lisans betiği bunu görmez
  (ifade yalnız BSD). Mühür LGPL kitaplığını dışarıda tutuyor ama yalnız psycopg'yi (K-74 g): teslim paketinde kullanıcı LGPL hakkıyla
  iconv'u değiştirip lxml'i yeniden kurarsa paket açılmaz. LICENSE'taki cümle ("LGPL lisanslı bileşenleri (ör. psycopg)") iconv'u da
  kapsıyor. Seçenekler: (a) lxml'i kutuda Debian'ın libxml2 / libxslt'siyle kaynaktan derlemek (iconv gömülmez; Debian 12'de libxml2
  2.9.14 kurulu, libxslt yok — eski sürümler, 192 faturalık ölçüm yeniden); (b) psycopg gibi mühürün dışına almak, lisans dosyasına iconv
  notu ve kaynak teklifi. Öteki kitaplıklar tarandı: Pillow temiz (fribidi gömülü değil, çalışırken sistemde aranıyor; lisansındaki LGPL
  metni xz'nin notundan).
- **Nasıl bakılır:** Onay kuyruğu → üstte sayı kartları; faturanın solunda "Standart görünüm" / "GİB görünümü"; birine bas, "Sonraki" ile
  geç: sonraki fatura da aynı görünümle açılır. Daha önce yüklenmiş bir faturada GİB düğmesi kapalıysa aynı XML'i yeniden yükle.

### T-50 · Toplu fatura yükleme (25.11.2026)
- **Kapanış:** Neydi: faturalar bir seferde bir dosya yükleniyordu (ZIP dışında). Ne yaptık: Belgeler'de birden çok dosya seçilir; üstteki
  kutuya birden çok dosya bırakılınca program hepsine bakar, faturaları birlikte yükler, fatura olmayanları adlarıyla söyler; sonunda tek
  özet. Sonuç: ana kodda (Mehmet 09:53 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-79'un 6. işi; K-83):** Tuğçe (23.11, 4. madde): aynı anda birden çok fatura — çoklu seçim, sürükle-bırak, ZIP; mükerrer
  kontrolü toplu yüklemede de çalışsın; sonunda özet ("48 yüklendi, 2 mükerrer atlandı"). Kodla doğrulandı: ZIP yükleniyordu (ETTN mükerreri
  sayılıyor), ama "Belge yükle" yalnız ilk dosyayı alıyordu, üst kutu birden çok dosyada yalnız ilkini alıp ötekilerin alınmadığını
  söylüyordu. Mehmet (25.11 08:47): üst kutuda "Faturalar birlikte". Yazarken T-46 bulundu (Türkçe harfli dosya adları hiç gönderilmiyordu)
  ve önce o düzeltildi: toplu yükleme bu düzeltmeye dayanır.
- **Ne yaptık (yalnız ekran; sunucuda yeni uç yok):** `yukleme/toplu.ts` (yeni): sıralı yükleyici `faturalariYukle` (dosyalar sırayla
  faturanın kendi ucuna; dosyaya özgü ret — 400 / 413 — özete yazılır, sıradakine geçilir; oturum, lisans, ağ ya da sunucu hatası durdurur,
  kalan dosyalar adlarıyla), üst kutunun tanıyıcısı `faturalariTani` (her dosyaya sırayla bakılır, faturalar ve ötekiler ayrılır), özet
  kuralları (bu mükellefin olmayan ile okunamayan ayrı; paketin içindeki dosya "paket.zip › ad"). `belge/TopluSonuc.tsx` (özet; sorunlu
  dosyalar kesilmeden, kaydırılarak), `mukellef/TopluTanima.tsx` (üst kutuda ne okunduğu, fatura olmayan dosyalar, "N dosyayı yükle").
  `BelgeYukleme`: çoklu seçim, ilerleme "3 / 12", özet; tek dosyada eskisi gibi. `TekYukleme`: birden çok dosyada hepsine bakılır →
  faturalar birlikte → yükle → özet → Belgeler sekmesi; hiç fatura yoksa ilk dosyayla bildik akış. `hataMesaji.ts` `kodAnahtari` (kod →
  sözlük tek yerde; BelgeYukleme'nin yerel kopyası kalktı). Sözlük TR + EN (`toplu.*`, `yukleme.bosToplu`). Bayrak `TOPLU_YUKLEME` (kapalı
  başlar; compose.yaml'da açık).
- **Sonuç:** pytest tam koşu 724 + 9 atlandı (sonra eklenen bayrak testi ayrıca geçti) (3 yeni test: `test_toplu_yukleme.py` — bayrak oturumda ve ortamdan, sırayla iki dosyada aynı fatura bir kez),
  vitest 268/268 (12 yeni: `topluYukleme.test.ts` 6, `Belgeler.test.tsx` 3, `TekYukleme.test.tsx` 3), tip 0, build 0; bozma 21/21 (`bozma_t50.py`: 400 reddinin yüklemeyi durdurması, her hatanın dosyaya özgü sayılması, bu mükellefin olmayan faturanın okunamayan sayılması, paketin içindeki dosyanın paket adını almaması, kalan dosyaların söylenmemesi, özet tonunun hep başarı olması, fatura olmayanın fatura sayılması, Belgeler'de çoklu seçimin olmaması / yalnız ilkinin yüklenmesi / listenin yenilenmemesi / bayraksız çoklu seçim, üst kutunun toplamaması, fatura yokken notun olmaması, Belgeler sekmesinin açılmaması, fatura olmayanların söylenmemesi, hiçbiri bu mükellefin değilken Yükle düğmesi, özette sorunlu dosyaların ve durma nedeninin olmaması, bayrağın oturuma gitmemesi ve ortamdan okunmaması — kırmızı; geri alınınca yeşil).
  Tarayıcıda ayrı, boş deneme veritabanıyla (sahte veri): üst kutuya 7 dosya bırakıldı (beş fatura dosyası — biri zaten yüklü, biri başka
  firmanın, biri iki faturalı paket —, bozuk XML, banka ekstresi; adlarında ı, İ, ş, ğ) → "Bu 5 dosyayı e-fatura olarak okudum: 6 fatura
  (5 alış, 0 satış)", fatura olmayan iki dosya adlarıyla → "5 dosyayı yükle" → "5 dosyada 6 fatura okundu: 4 eklendi, 1 zaten vardı
  (atlandı)", başka firmanın faturası ve paketteki not dosyası adlarıyla, Belgeler sekmesi açıldı; Belgeler'in "Belge yükle"siyle 3 dosya
  → "3 dosyada 3 fatura okundu: 0 eklendi, 3 zaten vardı", bozuk dosya adıyla; temiz açılan sekmede konsol hatası yok —
  `docs/ekran/2026-11-25-t50-*.jpg`.
- **Nasıl bakılır:** mükellef sayfası → birkaç fatura XML'ini (ve ZIP'i) birlikte üstteki kutuya bırak → ne okunduğunu söyler → "N dosyayı
  yükle" → özet; ya da Belgeler → "Belge yükle" → birden çok dosya seç.

### T-46 · Türkçe harfli dosya adları yüklenmiyordu (25.11.2026)
- **Kapanış:** Neydi: adında ı, İ, ş, ğ olan dosya hiç yüklenmiyordu, ekran yalnız "Sunucuya ulaşılamadı" diyordu — Tuğçe'nin kabul
  denemesindeki mizan sorunu büyük olasılıkla bu. Ne yaptık: ekran dosyanın adını yüzde kodlamasıyla gönderir, sunucu tek yerde geri
  çevirir; bütün yüklemelerde (mizan, fatura, ekstre, defter, Z raporu, tanıma). Sonuç: ana kodda (Mehmet 09:27 "Ana koda al");
  Tuğçe'nin bilgisayarına bir sonraki paketle gider, Tuğçe mizanını yeniden yükleyince kesinleşir (S8 buna göre değişti).
- **Neydi (K-79'un 2. işi):** Tuğçe (23.11): "Mizan yüklenirken bir sorunla karşılaşıldı" (cümle ekranımızın değil). T-50'yi yazarken
  bulundu: yükleme istekleri dosyanın adını `X-Dosya-Adi` başlığında HAM gönderiyordu; tarayıcı başlıkta ISO-8859-1 dışı harf taşımaz —
  fetch isteği hiç yollamadan TypeError verir, istemci bunu `sunucuya_ulasilamadi` sayar. Tarayıcıda (Chromium 156) denendi: "Kasım.xlsx",
  "MİZAN.xlsx", "Eylül mizanı.xlsx", "Şubat faturaları.zip", "Ağustos.xml" gönderilemiyor; "Ekim mizani.xlsx" ve "çö ü.xml" gidiyor.
  Tuğçe'nin örnek paketinde (101 dosya) adında bu harfler olan yalnız iki dosya var: ikisi de mizan, ikisinde de "İ" (betik yalnız sayı ve
  harf yazdırdı, ad yazdırmadı). 2. maddeyle de uyuşuyor: mizan yüklenemeyince mizansız çalışılmış, yeni cari kodu sorunu (T-45) oradan
  çıkmış. Testler göremiyordu: sahte sunucu başlığı denetlemiyordu, test dosyalarının adları ASCII'ydi.
- **Ne yaptık:** sunucu `uygulama/dosya_adi.py` (yeni): `yuklenen_dosya_adi` başlığın yüzde kodlamasını çözer, en çok 200 harf; kodlanmamış
  eski ad aynen kalır, bozuk kodlama düşürülmez. Sekiz okuma yeri buna geçti: fatura, ekstre, defter, mizan kaydı, mizan çözümleme, mizanın
  defter reddi, dosya tanıma, Z raporu. Ekran `api/istemci.ts`: `dosyaAdi` seçeneği (`DOSYA_BASLIGI`'na `encodeURIComponent` ile); altı
  yükleme isteği (belgeYukle, mizanYukle, defterYukle, ekstreYukle, zYukle, dosyaTani) adı bununla verir. Test yardımcısı `sahteFetch`
  başlıkları artık tarayıcı gibi denetler: ham Türkçe harfli başlıkta istek gitmez.
- **Sonuç:** pytest 722 + 9 atlandı (2 yeni test: `test_dosya_adi.py`), vitest 256/256 (8 yeni: `dosyaAdi.test.ts` 7, `TekYukleme.test.tsx` 1), tip 0,
  build 0; bozma 19/19 (`bozma_t46.py`: sunucunun adı çözmemesi, sınırın çözmeden önce kesilmesi, varsayılanın yok sayılması, sekiz ucun her birinin ham okuması, istemcinin kodlamaması, altı isteğin her birinin ham yazması, sahte sunucunun başlığı denetlememesi — kırmızı; geri alınınca yeşil). Tarayıcıda ayrı, boş deneme veritabanıyla: tek yükleme kutusuna "MİZAN Kasım.xlsx" bırakıldı → "Bunu mizan olarak
  okudum: 92 hesap …" → Yükle → "92 hesap okundu, 5 banka hesabı bulundu", Ayarlar'da "Kaynak: MİZAN Kasım.xlsx"; Belgeler'den
  "Şubat faturası Ağrı İnşaat.xml" → "1 belge okundu: 1 eklendi", belgenin kaynak dosyası çözülmüş adla; konsolda yalnız beklenen 401
  (giriş öncesi oturum sorgusu) ve 404 (mizan yokken düzen) kayıtları, betik hatası yok — `docs/ekran/2026-11-25-t46-*.jpg`.
- **Nasıl bakılır:** bir mizan dosyasının adını "MİZAN Kasım.xlsx" yap → mükellef sayfasında yükle: okunur ve yüklenir; Ayarlar → Mizan'da
  "Kaynak" o adı gösterir.

### T-49 · Banka kesintisinin türü ve hesabı (25.11.2026)
- **Kapanış:** Neydi: bütün banka kesintileri hesapsız "banka gideri" diye öneriliyor, müşavirin seçtiği hesaba bakılmıyordu. Ne yaptık:
  kesintinin türü açıklamadan tanınır, hesap önce büronun kendi geçmişinden, geçmiş yoksa Tuğçe'nin tablosundan seçilir, satırda görünür,
  elle değiştirilir ve öğrenilir; banka fişi o hesabı yazar. Sonuç: ana kodda (Mehmet 08:31 "Ana koda al"); Tuğçe'nin bilgisayarına
  bir sonraki paketle gider.
- **Neydi (K-79'un 5. işi; K-82):** Tuğçe (23.11, 1. madde): kesintiler yalnız "banka gideri", hesap görünmüyor; Tekdüzen'e göre ayrılsın
  (tablosu `docs/arastirma/tugce-geri-bildirim-2026-11-23.md`), kullanıcı bağlayınca program öğrensin. Kodla doğrulandı: motor kesinti
  kelimesini öğrenilen hesaptan önce uyguluyordu (`_sinif` → `continue`), banka fişi hep 780'in yaprağını yazıyordu. Ön ölçüm (gerçek defter,
  3 ay, `olcum/banka_kesinti_olcum.py`): büro EFT ücreti, komisyon, BSMV ve kredi faizini 780'e, POS kesintisini 760'a, kredi kartı ödemesini
  309'a yazmış; tablo EFT ücreti ve komisyona 770 / 653 diyor. Mehmet (25.11): "Evet, böyle" — önce büronun geçmişi, tablo yalnız geçmiş yoksa.
- **Ne yaptık:** `eslestirme/kesinti.py` (yeni, saf): tür (bsmv, faiz [KKDF dahil], pos [POS'la ilgili her ücret; açıklama ya da detayda],
  hizmet, kart_borcu [ücret kelimesi yoksa]; yalnız para çıkışı) · hesap sırası: açıklama öğrenmesi → tür belleği (müşavirin son kararı,
  yoksa geçmiş defterin tür başına çoğunluğu; türe uymayan hesap elenir; BSMV geçmişsizse hizmetinki) → Tuğçe'nin tablosu (7/A; 7/B
  794 / 793 / 797, S9; POS'ta komisyon 653 / 760, bakım ücreti hizmet gibi) → eski kural · BSMV tablodan hesap aldıysa aynı günün önceki
  masrafını izler · sayım. `kelimeler.py` (motorun sınıf kelimeleri tek yerde). Motor v7 `eslestir(kesinti=…)`: kesinti türü sınıftan ve fatura
  yollarından önce; gider hesabındaysa "banka_gideri", değilse "hesap" (kart borcu 309). `depo`: `kesinti_kararlari`, `defter_izleri`,
  öğrenme belleğine banka giderinin hesabı. `api`: bağlam, cevapta ve denetimde "kesinti" {kaynak: sayı} (kural 22), elle banka giderine
  `hesap_kodu` (yalnız gider hesabı — `gider_hesabi_mi`: 63 / 65 / 66 / 68 grupları, 710 … 780, 790 … 797; bayraklı). `fis.py` + `oneri/banka.py`: banka giderinin hesabı eşleşmeden (planda yoksa yeni
  hesap + hesap_ust). Bayrak `BANKA_KESINTI_HESABI` (kapalı başlar; compose.yaml'da açık). Ekran: satırda banka giderinin hesabı; elle
  bağlamada "Banka gideri" → yalnız gider hesapları (önerilen seçili, seçim zorunlu değil); neden cümleleri, kesinti türü adları (TR + EN).
  🔴 Ölçümle düzeltildi: POS ücretleri önce "hizmet"teydi; büro onları 760'a yazdığı için hizmetin öğrendiği hesap 760'a kaydı (ilk gün 15
  yanlış) — POS ayrı tür oldu. 🔴 Tarayıcıda görüldü ve düzeltildi: "6 / 7 ile başlayan" kuralı elle bağlama listesine satış (600), satılan
  malın maliyeti (621) ve yansıtma (761) hesaplarını da sokuyordu — `gider_hesabi_mi` / `giderHesabiMi` yalnız gider hesapları (sunucu ve ekran
  aynı kural; tür öğrenmesi de bununla süzülür).
- **Sonuç:** pytest 720 + 9 atlandı (10 yeni test: `test_banka_kesinti.py` 6, `test_banka_kesinti_api.py` 4), vitest 248/248 (3 yeni:
  `BankaKesinti.test.tsx`), tip 0, build 0; bozma 29/29 (`bozma_t49.py`; ilk koşuda iki banka fişi bozması yeşil kaldı — testte seçilen
  hesap eski kuralın seçeceğiyle aynıydı; test 653 ile kuruldu, ikisi de kırmızı). Tarayıcıda ayrı, boş deneme veritabanıyla görüldü:
  "Eşleştir" → altı kesintinin her satırında hesap ve nedeni (EFT ücreti 770.05.001 Tekdüzen önerisi, BSMV masrafını izledi, POS 653,
  kart ödemesi "Hesap" 309, kredi faizi 780); elle bağlamada yalnız gider hesapları; EFT ücreti 780'e bağlanıp yeniden eşleştirilince
  hesap işletim ücreti ve BSMV "Banka hizmet ücreti için daha önce seçtiğin hesap: 780.01.001"; Kararlar'da "Elle banka giderine
  bağlandı"; temiz açılan sekmede konsol hatası yok — `docs/ekran/2026-11-25-t49-*.jpg`; deneme veritabanı ve geçici şifre silindi.
  Gerçek veri, uygulamanın kendi koduyla (`olcum/banka_kesinti_uygulama_olcum.py`, zaman ayrımlı): 112
  kesintide 75 doğru, 4 yanlış (33'ünün gerçeği defterde yok) — ilk günde de (yalnız geçmiş defter) ve önceki günlerin kararlarıyla da aynı;
  yanlışların hepsi o türün geçmişi yokken tablodan gelen ilk kesintiler. Karşılaştırma: eski kural banka gideri sınıfında 56'da 52 doğru, 4
  yanlış (POS kesintileri 780'e), kredi faizi ve kart borcu (23) hiç öneri almıyordu; şimdi 23'ü de doğru hesapla.
- **Nasıl bakılır:** mükellef sayfası → Banka → Banka eşleştirme → "Eşleştir": kesinti satırında hesap ve nedeni; bir kesintide "Elle bağla" →
  "Banka gideri" → hesabı seç → "Bağla"; "Eşleştir"e yeniden basınca aynı türdeki kesintiler o hesaba önerilir.

### T-48 · Onaylanan banka kayıtlarının yeri (25.11.2026)
- **Kapanış:** Neydi: Tuğçe onayladığı banka hareketinin nereye gittiğini göremedi. Ne yaptık: karar mesajı hareketin taşındığı sekmeyi
  söyler ve oraya götüren düğme taşır, sekmelerin üstünde kısa akış satırı, banka fişi mesajında onay kuyruğuna bağlantı. Sonuç: ana kodda
  (Mehmet 03:44 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-79'un 4. işi):** Tuğçe (23.11): "Banka ekstresinde önerilen kayıtları onayladığımda nereye gidiyor? Görüntüleyemedim."
  Hareket gerçekte "Kararlar" sekmesine geçiyordu ama ekran yalnız "Eşleşme onaylandı." diyordu; banka fişinin onay kuyruğunda olduğu
  da yalnız sayıyla söyleniyordu, oraya yol yoktu.
- **Ne yaptık (yalnız ekran):** `EslestirmeBolumu.tsx` — onay / elle bağlama mesajı "… “Kararlar” sekmesine taşındı", ret mesajı
  "Eşleşmeyenler"i söyler; mesajda o sekmeyi açan düğme ("“Kararlar” sekmesine git"; sekme zaten ekrandaysa çizilmez — basınca bir şey
  olmayan düğme şaşırtır, tarayıcıda görülüp eklendi); sekmelerin üstünde akış satırı (banka fişi açıkken fişlerin onay kuyruğunda
  onaylandığını da söyler, kapalıyken fişten söz etmez); banka fişi önerisi çıkınca mesajda "Onay kuyruğunda gör" bağlantısı (/onay).
  Sözlükte dört yeni, iki değişen metin (TR + EN). Sunucu değişmedi. Testler: `Eslestirme.test.tsx` (1 yeni test: ret → Eşleşmeyenler
  düğmesi, banka fişi kapalıyken akış satırı; onay ve belgesiz elle bağlama testleri düğmeye basıp sekmenin açıldığını, sekme ekrandayken
  düğmenin olmadığını denetliyor), `BankaFisi.test.tsx` (bağlantı /onay).
- **Sonuç:** vitest 245/245, tip 0, build 0; bozma 9/9 (karar ve elle bağlama mesajında düğmenin olmaması, yanlış sekmeye götürmesi,
  sekme ekrandayken çizilmesi, sekmeyi değiştirmemesi, fiş mesajında bağlantının olmaması, akış satırının hep / hiç fişten söz etmesi ya
  da hiç olmaması: kırmızı; geri alınınca yeşil). Ayrı, boş deneme veritabanıyla tarayıcıda görüldü: "Eşleştir" → faturalı hareket
  onaylandı → "Eşleşme onaylandı; hareket “Kararlar” sekmesine taşındı. “Kararlar” sekmesine git" → düğme Kararlar'ı açtı, hareket
  orada; "Banka fişi önerilerini hazırla" → "1 günün 1 hareketi fişe girdi; 1 banka fişi önerisi onay kuyruğunda. Onay kuyruğunda gör"
  → bağlantı onay kuyruğunu açtı, banka fişi listenin başında; temiz açılan sekmede konsol hatası yok —
  `docs/ekran/2026-11-25-t48-*.jpg`; deneme veritabanı ve geçici şifre silindi.
- **Nasıl bakılır:** mükellef sayfası → Banka → Banka eşleştirme: "Eşleştir"e bas, bir öneriyi onayla; mesajdaki düğmeye bas.

### T-47 · Güven yüzdeleri ekrandan kalktı (25.11.2026)
- **Kapanış:** Neydi: güven yüzdeleri müşaviri incelemeden onaylamaya itebilirdi (Tuğçe). Ne yaptık: karar ekranlarında yüzde ve üç seviye
  yerine "Hazır / Kontrol gerekli", süzgeç bu iki başlığa göre, kalibrasyon satırları Ölçüm sayfasına bırakıldı. Sonuç: ana kodda
  (Mehmet 03:18 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-79'un 3. işi; K-81):** Tuğçe (23.11): "%85 Orta" gibi yüzdeler müşaviri incelemeden onaylamaya itebilir; yerine "Kontrol
  gerekli" işareti ve nedenler kalsın.
- **Ne yaptık (yalnız ekran):** `OneriParcalari.tsx` `kararDurumu` (yüksek → "Hazır", orta + düşük → "Kontrol gerekli") ve `GuvenRozeti`
  (yüzdesiz; onay paneli, belgenin önerilen kaydı, banka eşleşme satırı); `KuyrukListesi` durum rozeti ve iki renkli çizgi; `OnayKuyrugu`
  süzgeci Hepsi · Kontrol gerekli · Hazır (büronun sayımı orta + düşük / yüksek); `OlcumSeridi` ve banka özetinden (`EslestirmeBolumu`)
  güven seviyesine göre kalibrasyon satırı kalktı; sözlükte yeni metinler, kullanılmayan kalibrasyon metinleri silindi (TR + EN). Sunucu
  değişmedi. Testler: `OnayKuyrugu.test.tsx`, `Eslestirme.test.tsx`, `Oneri.test.tsx` yeni yazılara çevrildi ve eski yüzde / seviye /
  kalibrasyon yazılarının görünmediğini de denetliyor.
- **Sonuç:** vitest 244/244, tip 0, build 0; bozma 6/6 (rozette yüzde, orta güvenin "Hazır" sayılması, listede yüzde, süzgeç sayımı,
  onay sayfasında ve banka özetinde kalibrasyon satırının geri gelmesi: kırmızı; geri alınınca yeşil). Ayrı, boş deneme veritabanıyla
  tarayıcıda görüldü: listede ve panelde "Kontrol gerekli", süzgeçler "Hepsi · 1 · Kontrol gerekli · 1 · Hazır · 0", yüzde ve
  kalibrasyon satırı yok, konsolda yalnız girişten önceki 401'ler — `docs/ekran/2026-11-25-t47-durum.jpg`; deneme veritabanı silindi.

### T-45 · Mizan yokken yeni cari kodu (25.11.2026)
- **Kapanış:** Neydi: mizansız mükellefte ikinci yeni firma onaylanamıyordu (hepsine kökün kendisi öneriliyordu). Ne yaptık: her firmaya
  bilinen kodların üstünden sıralı kod, "mizan yok" uyarısı, 409'da kodun kimde olduğu ve sıradaki boş kod. Sonuç: ana kodda (Mehmet
  03:03 "Ana koda al"); Tuğçe'nin bilgisayarına bir sonraki paketle gider.
- **Neydi (K-79'un 1. işi; K-80):** Tuğçe'nin kabul denemesinde (23.11) mizan yüklenmemiş mükellefte ikinci yeni firma onaylanamadı:
  "Bu yeni cari kodu başka bir firmaya verilmiş". Tuğçe'nin tahmini doğruydu — mizan yokken `plan_secici.cari_sec` her yeni cariye
  kökün kendisini (120 / 320) veriyordu, onay kapısı ikinci firmayı reddediyordu.
- **Ne yaptık:** `oneri/cari_kodu.py` `mizansiz_cari_kodu` (bilinen kodların en kalabalık üst hesabının altında sıradaki; hiç yoksa
  120.01.001 / 320.01.001; kökün kendisi sayılmaz) ← `plan_secici.cari_sec` (mizan ya da plandaki kök yokken); `kod_belirsizligi` mizan
  yokken `mizan_yok` (öneride uyarı, güven düşer); `cari_bulucu` yeni cari nedenine `mizansiz` işareti (ekran "mükellefin düzeniyle"
  demesin — tarayıcıda görülüp düzeltildi); `oneri/servis.py` `siradaki_cari_kodu` + `onay/karar.py` 409 gövdesine `siradaki` (firmanın
  kendi bekleyen kodu dolu sayılmaz). Ekran: `hataMesaji.ts` `kararHataMetni` ("… carisine verilmiş; kayıt yazılmadı. Sıradaki boş kod:
  …"), `OneriParcalari` iki yeni neden cümlesi, sözlükte üç yeni metin (TR + EN). Testler: yeni `test_mizansiz_cari_kodu.py` (7);
  `test_yeni_cari_kodu_api.py` (+1 beklenti: sıradaki); eski davranışı bekleyen üç test yeni davranışa çevrildi (gevşetilmedi:
  `test_oneri_plan.py`, `test_oneri_motor.py` — kökün yerine 320.01.001 ve uyarı; `test_banka_elle_cari.py` — mizansız faturanın carisi
  artık kendi kodu, banka öğrenmesine girer); `yeniCariKodu.test.ts` (+2).
- **Sonuç:** pytest 710 + 9 atlandı, vitest 244/244, tip 0, build 0; bozma 9/9 (kökün kendisine dönüş, bilinen kodlara bakmama, uyarısızlık, kendi bekleyen kodunu
  dolu sayma, 409'da sıradakinin olmaması, ekranın sıradakini söylememesi, iki neden cümlesinin ve mizansız işaretinin kalkması: kırmızı;
  geri alınınca yeşil). Ayrı, boş deneme veritabanıyla tarayıcıda görüldü: mizansız mükellefe üç firma 320.01.001 / 002 / 003, ikinci
  firma onaylandı (eskiden 409); öneride iki yeni cümle; üçüncü firmayı birincinin koduna yazmak "320.01.001 kodu YILDIZ YEM SAN. A.Ş.
  carisine verilmiş; … Sıradaki boş kod: 320.01.003" (temiz açılan sayfada konsol hatası yok) — `docs/ekran/2026-11-25-t45-*.jpg`;
  deneme veritabanı silindi.
- **Sınır:** mizansız kod bir tahmindir (programdaki düzen bilinmez); uyarı bunu açıkça söyler. T-45'ten önce mizansız onaylanmış
  firmaların eşlemesi kökte kalır (sonraki faturada düzeltilir; AGENTS §6).

### T-44 · Deneme dağıtımı izi (22.11.2026)
- **Neydi (K-75):** Tuğçe aynı korumalı paketi birden çok müşteriye deneme için verecek. Gizli iz büroya özel olduğu için araç her
  müşterinin anahtarında "başka büronun paketi" diye duracaktı. Mehmet iki seçenekten "Tek deneme paketi" (öteki: her müşteriye ayrı paket).
- **Ne yaptık:** `araclar/lisans/paket_izleri.py` kayda `dagitim` işareti (defterde `"dagitim": true`; eski defterde işaretsiz iz büroya
  özel sayılır; işaret yalnız iz açılırken konur, var olan izde değişmez — açık hata); `lisans_araci.py` `paket-izi --dagitim`;
  `kaynak_denetimi` dağıtım izinde anahtarı müşterinin adıyla üretir ve satıra "deneme dağıtımı … anahtar '<müşteri>' adına" yazar;
  `numara` dağıtım izini söyler. Büroya özel izde uyarı aynen sürer.
- **Sonuç:** araç testleri 8/8 (test_lisans_araci.py + test_lisans_araci_iz.py, 1 yeni test), bozma 5/5; program kodu değişmedi (araç hiçbir pakete girmez): son tam koşular T-43'teki gibi geçerli.
- **Nasıl bakılır:** `paket-izi <gizli.pem> --buro "Tuğçe — müşteri denemeleri" --dagitim` → iz; bu izle yapılan paketten gelen
  numarada `uret --buro "<müşterinin adı>"` durmadan anahtar üretir.

### T-43 · Değişiklik kilidi: mühür (22.11.2026)
- **Neydi (K-58'in 5. işi; T-31 (4)):** paketin içindeki betik, göç ya da kitaplık değiştirilerek paket yeniden yapılabilir ya da çalışan
  kutuda dosya değiştirilebilirdi; program bunu fark etmezdi. Mehmet iki seçenekten "Mühür" (Claude'un önerisi; öteki "yalnız kilitli
  kutu": paketi değiştirip yeniden yapanı yakalamaz).
- **Ne yaptık (K-74):** `lisans/muhur.py` (özetler, farklar, açılış denetimi, yazıcı) ve `muhur_listesi.py` (geliştirmede boş); açılış
  (`kapi.acilis_denetimi`) ve kurulum (`kurulum.main`) önce mühürü denetler; `kutu/arka-uc.Dockerfile` mühür aşaması (teslim paketinde
  calisma ile aynı dosyalar aynı yerlerde özetlenir, liste derlemeden önce koda gömülür; geliştirmede boş liste: önbellek bozulmaz);
  `kutu/derleme_denetimi.py` mühürü de denetler; `compose.yaml` kutular salt okunur (arka uç imajının bütün hizmetleri ve ekran; yazılan
  yerler birimler ve tmpfs). Testler: `test_lisans_muhur.py` (7); kutu ve derleme denetimi testlerine salt okunur kutular ve mühür; paket
  kipindeki iki eski teste tutan küçük bir mühür (yeni kural; gevşetilmedi).
- **Sonuç:** pytest 660 + 9 atlandı (kaynak kod); derlenmiş kodla kutuda 661 + 3 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok); vitest 241/241, tip 0, build 0; bozma 14/14. Mühürlü teslim paketi geçici bir anahtar ve iziyle ayrı adla yapılıp kuruldu: mühür aşaması 5 klasörde 3.485 dosya, derleme denetimi "lisans her zaman zorunlu, gizli paket izi ve mühür gömülü"; kurulum ve sunucu mühür denetiminden geçip açıldı, kutular salt okunur (sunucu, yedekçi, ekran); deneme anahtarıyla uçtan uca akış (fatura → öneri → onay, Z raporu fotoğrafı okundu) ve elle yedek çalıştı. Kurcalama: çalışan kutuda dosya yazılamadı ("Read-only file system"); başlatma betiği değiştirilip kitaplığa .pth eklenerek yeniden yapılan imajda kurulum "mühür tutmuyor (2 fark): /kutu/baslat.py değişmiş; …/sizinti.pth eklenmiş" diye durdu, sunucu doğrudan da açılmadı; mühürlü imaja dönünce yeniden açıldı. Sonra paket, yedekleri, imajlar ve geçici anahtar silindi.
- **Nasıl bakılır:** mühürlü pakette bir dosyayı değiştirip paketi yeniden yapınca kurulum kaydında "mühür tutmuyor (N fark): …
  değişmiş" yazar ve Constat açılmaz; çalışan kutuda dosya yazılmak istenince "Read-only file system".
- **Ana koda alındı:** Mehmet 23:30'da "Ana koda al"; ana koda alınırken her gün kullanılan geliştirme paketi de (yapım argümansız) salt okunur kutularla son hâliyle kurulup denendi — sunucu, yedekçi ve ekran kutuları salt okunur; lisans zorunlu değil, iz ve mühür boş; kurulum ve otomatik yedek hatasız, uçtan uca akış (fatura → öneri → onay, Z raporu fotoğrafı) ve elle yedek çalıştı; sonra silindi (bıraktığı iki deneme yedeği de).
- **Sınır:** derlenmiş modül kendini özetleyemez; sistem kitaplıkları ve ekran kutusunun dosyaları mühürde değil; makine kodunu çözüp
  değiştireni mühür tek başına durdurmaz (derlenmiş kodla birlikte korur). Açılış yaklaşık 3 saniye uzar.

### T-42 · İki özel depo: açık ve korumalı (22–23.11.2026)
- **Kapanış (23.11):** Neydi: Tuğçe'nin kurcalayacağı açık depo ve müşterilere deneme için vereceği korumalı hazır paket (K-73).
  Ne yaptık: açık depo (bütün kaynak) gönderildi; korumalı paketi yapan, denetleyen ve kuran araçlar (T-42, K-76), müşteri kararları
  (K-77), sözleşme sürüm 1 (K-78), Mehmet'in gerçek anahtarıyla teslim paketi; korumalı depo `parity-finance-platform/constat-calistir`
  açıldı (özel; rehber, kur dosyaları, telif notu, lisans dosyası) ve paket ilk sürüm olarak Releases'e yüklendi. Sonuç: paket müşteri
  gibi kuruldu, 7 günlük anahtar ve sözleşme ekranı çalıştı; GitHub'daki zip'in özeti yereldekiyle aynı (SHA-256 4683bac5…). Sıradaki:
  K-58'in 6. adımı, kabul denemesi (Tuğçe).
- **Neydi (K-73):** Mehmet 22:34: biri tam korumalı (Tuğçe müşterilere deneme için verecek), biri her şey açık (Tuğçe kendisi
  deneyecek, kurcalayacak) iki özel depo; Parity'nin GitHub kuruluşunda (`parity-finance-platform`); hazır olan hemen gönderilsin.
- **Ne yaptık (açık depo):** README'nin başına iki deponun farkı (tablo) ve "bu depo müşteriye verilmez" uyarısı; gerçek klonlama
  adresi ve özel depo girişi; ilk açılışın süresi (program derlenir); kurcalamak için geliştirme ortamı adım adım (veritabanı kutusu,
  `.env`, sunucu, NACE listesi, ekran, testler); klasör tablosuna lisans aracı ve kayıt belgeleri. gönderimden önce main'in bütün geçmişi tarandı — IBAN (yalnız testlerde, sahte), e-posta (yalnız rakibin herkese açık adresi), telefon, gizli anahtar, erişim belirteci, şifreli bağlantı dizesi (yalnız geliştirme yer tutucuları); belgelerde ve ekran görüntülerinde gerçek müşteri verisi yok (gerçek veriyle çalışılan günlerin görüntüleri gözle bakıldı: sahte veri); izlenen gizli dosya yok; commit'ler GitHub'ın gizli e-postasıyla.
- **Gönderildi (22:46):** açık depo `parity-finance-platform/constat` açıldı (özel) ve main gönderildi (eb161f4; GitHub'daki main yereldekiyle aynı); Tuğçe kuruluşun üyesi olarak okuma izniyle görüyor (davet gerekmedi), ortak hesap yönetici.
- **Korumalı paket ana kodda (23.11; dal `t42-korumali-paket`; Mehmet 00:52'de "Ana koda al"):** `teslim/paketle.py` (ağaç temiz mi, imajlar
  sürümlü adlarla — arka uç açık anahtar ve gizli izle —, imajın içinde ikinci denetim, paket dosyası, lisans listesi, tek tar,
  zip; gizli iz zip'in metinlerinde ve imajın geçmişinde yok), `teslim/paket_dosyasi.py` (geliştirme compose.yaml'ından),
  `teslim/lisans_toplama.py` + `imaj_icinden.py` + `lisans_metinleri.py` (UCUNCU-TARAF-LISANSLARI.txt, K-76), `teslim/calistir/`
  (kur.cmd → kur.ps1: çift tıkla kurulum / güncelleme / onarım; müşteri rehberi README.md). LGPL uyumu (K-76): psycopg klasörleri
  mühürde değil (`muhur.HARIC`), giriş sayfasında ve sol menüde açık kaynak satırı. Testler: `test_teslim_paket_dosyasi.py`,
  `test_teslim_lisanslar.py`, `test_teslim_paketle.py`, `test_lisans_muhur.py` (+1), `Telif.test.tsx` (+3 beklenti). Kanıt: pytest 699 + 9 atlandı (kaynak kod); derlenmiş kodla kutuda 660 + 1 atlandı, 2 test kutunun saati yüzünden kırmızı (gece 00–03 arası kutu UTC'de, program Türkiye gününü sayıyor; Türkiye saatiyle yeniden koşunca 2/2 geçti — kodla ilgisiz, testlerdeki eski bir saat dilimi açığı; 23.11'de düzeltildi: testler "yarın"ı Türkiye gününden alıyor), görüntü testleri kutuda 8/8; vitest 241/241, tip 0, build 0; bozma 18/18 (17 sunucu + 1 ekran); deneme paketi geçici anahtar ve deneme dağıtımı iziyle yapıldı (239 MB; imajın içinde denetim tuttu, iz zip'in metinlerinde, yapım günlüğünde ve imajın geçmişinde yok), müşteri gibi kuruldu (kur.ps1, 3,5 dk), lisans yolu (anahtarsız veri 403 → numaradan deneme dağıtımı → müşterinin adıyla anahtar → kayıt → 200), ilk otomatik yedek kurulum klasöründe, tarayıcıda giriş sayfası ve sol menüde açık kaynak satırı (konsolda hata yok), onarım (kurulum klasöründen, 36 sn; lisans geçerli kaldı), eski sürüm temizliği (en yeni öteki kalır, yerel imajlara dokunulmadı), LGPL: değiştirilmiş psycopg ile mühür tutuyor, kitaplık klasörüne konan .pth yakalanıyor; deneme kurulumu, birimleri, imajları, geçici anahtar ve zip silindi.
- **Telif notuna LGPL cümlesi ana kodda (23.11; dal `t42-lgpl-cumlesi`; Mehmet "Evet, ekle", 02:09'da "Ana koda al"; K-76 e):** LICENSE'ın iki dilli bölümüne: LGPL
  lisanslı bileşenleri (ör. psycopg) değiştirmek ve bu değişikliklerin hatalarını ayıklamak için gereken ölçüde tersine mühendislik
  yasak değil; bileşenler ve lisansları UCUNCU-TARAF-LISANSLARI.txt'te. LICENSE teslim paketinin zip'ine olduğu gibi girer. Test:
  `Telif.test.tsx` (+1: iki dilde cümle, satır kırılımından bağımsız). Kanıt: vitest 242/242, tip 0, build 0; bozma 4/4 (Türkçe ya
  da İngilizce cümle silinince, "yasaklanmış sayılmaz" → "yasaktır", "not prohibited" → "prohibited": test kırmızı; geri alınınca
  yeşil); pytest çıkış 0, 708 test (Python değişmedi).
- **Müşteri kararları ana kodda (23.11; dal `t42-musteri-kararlari`; Mehmet: "Müşteride sözleşme ekranı açık olsun", "Telif notunda
  … 'Geliştirici' yaz", "Deneme süresi 7 gün"; K-77):** `teslim/paketle.py` sözleşme ekranını açan seçenek kalktı, varsayılan açık;
  `--sozlesmesiz` yalnız `--deneme` ile (metin taslakken teslim paketi zaten yapılmıyor: önce metin kesinleşir). Müşteri rehberi
  (`teslim/calistir/README.md`): iki "KARAR BEKLİYOR" işareti kalktı — 7 günlük anahtar (bitişe 3 gün kala uyarı), her girişte
  sözleşme; kurulum sırası düzeldi (önce lisans, sonra sözleşme, sonra şifre değiştirme: şifre değiştirme ikisinin arkasında — eski
  sıra yanlıştı). Geliştirici için anahtar tarifi: `araclar/lisans/TARIF.md`. Test: `test_teslim_paketle.py` (+1). Kanıt: teslim
  testleri 38/38 (1 yeni), lisans aracı testleri 8/8; bozma 3/3 (kapı kaldırılınca, varsayılan kapalıyken, seçenek etkisizken test kırmızı; geri alınınca yeşil); tarifin
  komutları Windows PowerShell'de geçici klasörde sahte parolayla baştan sona denendi (anahtar üretildi, aynı dosyanın üzerine
  yazmadı, deneme dağıtımı izi deftere yazıldı, klasör kopyalandı, bu izle yapılmış paketin numarasına `--gun 7` anahtarı
  23.11–30.11, izsiz numara reddedildi; parola sorusu ortam değişkeniyle geçildi), klasör silindi.
- **Kaynak kodu için yazılı teklif ana kodda (23.11; dal `t42-kaynak-kodu-teklifi`; Mehmet "Evet, ekle"; K-76 e):**
  `teslim/lisans_metinleri.py` lisans dosyasının 5. bölümüne iki dilde yazılı teklif (en az üç yıl; lisansı kaynak kodunun verilmesini
  şart koşan bütün bileşenlerin bu pakette kullanılan sürümleri, derleme ve kurulum betikleriyle; isteyen herkese, ücretsiz; istek
  Tuğçe aracılığıyla Geliştirici'ye; Constat'ın kendi kodu kapsam dışı), adresler kaldı; dosyanın başında iki dilde 5. bölüme gönderme.
  Müşteri rehberinin "Telif ve açık kaynak" bölümüne bir cümle. Test: `test_teslim_lisanslar.py` (+1). Kanıt: teslim testleri 39/39
  (1 yeni); bozma 5/5 (teklif bölümden çıkınca, "en az üç yıl" → "bir yıl", "anyone who asks" → "customers who ask", kapsam dışı
  cümlesi silinince, başlıktaki gönderme silinince kırmızı; geri alınınca yeşil); örnek veriyle bölüm yazdırıldı, satırlar 134 harfi
  geçmiyor.
- **Sözleşme metni sürüm 1 ana kodda (23.11; dal `t42-sozlesme-surum-1`; Mehmet "Evet, kesinleştir"; K-78):** `uygulama/sozlesme_metni.py`
  başlıktaki "(TASLAK)" kalktı, SURUM "taslak-3" → "1", 3. maddeye açık kaynak istisnası ve telif notundaki LGPL cümlesi. Test:
  `test_sozlesme.py` (+2: metin kesin ve yasaklar açık kaynağa uygulanmaz; LGPL istisnası telif notuyla aynı — kutuda LICENSE yok,
  orada atlanır). Kanıt: sözleşme + paket betiği testleri 19/19; bozma 5/5 (sürüm yeniden taslak, başlıkta yeniden "(TASLAK)", 3.
  maddeden açık kaynak cümlesi ya da LGPL cümlesi silinince, telif notunda LGPL cümlesi değişince kırmızı; geri alınınca yeşil).
  Ekranda görünüşü gerçek paketin kurulum denemesinde görülecek (lisans girildikten sonra açılan ekran).
- **Gerçek gizli anahtar ve deneme dağıtımı izi üretildi (23.11, Mehmet `araclar/lisans/TARIF.md` ile; anahtar ve parola yalnız
  onda):** paket izi `paket-izleri.json` defterinde; USB kopyası bekliyor (bilgisayarda takılı USB yoktu); açık anahtar ekran
  görüntüsünden okundu, yazıyla teyidi istendi (bir harf yanlış okunursa hiçbir anahtar geçmez).
- **Gerçek teslim paketi hazır (23.11 03:18):** `teslim/cikti/constat-0.1.0-20261123.0245.zip` (239 MB, SHA-256 4683bac5…, kaynak
  8c6ce7b = main; Mehmet'in açık anahtarı ve deneme dağıtımı izi). Müşteri gibi kuruldu (74 sn); Mehmet'in `uret --gun 7` anahtarı
  kabul edildi (imza tutuyor: açık anahtar doğru), lisans geçerli 7 gün, ardından kesinleşmiş sözleşme ekranı görüldü
  (`docs/ekran/2026-11-23-t42-paket-sozlesme.jpg`); deneme kurulumu silindi, zip duruyor.
- **Kalan:** ~~telif notuna LGPL cümlesi~~ (23.11), ~~sözleşme ekranı, sahibin adı, deneme süresi~~ (23.11, K-77), ~~kaynak kodu sözü~~
  (23.11, K-76 e), ~~sözleşme metninin kesinleşmesi~~ (23.11, K-78), ~~gerçek gizli anahtar ve deneme dağıtımı izi~~ (23.11, Mehmet),
  ~~gerçek paket ve kurulum denemesi~~ (23.11), ~~GitHub~~ (23.11, Mehmet "Gönder": açık depo güncel main 483ebb8 — gönderilmeyen 12
  commit gizli bilgi ve gerçek müşteri verisi için tarandı, temiz; korumalı depo açıldı, ilk commit d437f64 — README, kur.cmd, kur.ps1,
  LICENSE, UCUNCU-TARAF-LISANSLARI.txt, satır sonları korunarak; sürüm v0.1.0-20261123.0245 + zip, 250.253.773 bayt, GitHub özeti
  yereldekiyle aynı). Kalan yok; USB kopyası Mehmet'te (D:'ye kopyalandı, denetlenmedi).

### T-41 · Hazır paket: gizli iz (22.11.2026)
- **Neydi (K-58'in 5. işi; T-31 (4)):** paket bir yerde kopyalanırsa kimden çıktığı bilinmiyordu. Mehmet iki seçenekten "İz + lisans"
  (Claude'un önerisi; öteki "yalnız iz": lisansa dokunmaz, kopyanın açılmasını zorlaştırmaz).
- **Ne yaptık (K-72):** program: `lisans/iz.py` (iz ↔ kurulum numarası: ilk 13 harf kurulumun kimliğinden, son 7 harf iz + 2 harf
  sağlama, kimlikten türeyen örtüyle; `numaradaki_iz`); `kapi.py` numarayı paketin iziyle hesaplar (pakette gömülü iz, geliştirmede
  LISANS_PAKET_IZI), izsiz ya da bozuk izli teslim paketi açılmaz; `paket.py` IZ, `paket_yaz.py` izi zorunlu tutar; yapım: `PAKET_IZI`
  yapım argümanı, derleme denetimi izin derlenmiş koda gömüldüğünü de sınar. Lisans aracı: `paket_izleri.py` (defter gizli anahtarın
  yanında; her büroya bir iz, Türkçe harf ve boşluk farkı sayılmaz; bozuk defter açık hata, üstüne yazılmaz), `lisans_araci.py`
  `paket-izi`, `numara`, `uret` / `yenile` öncesi denetim (parola sorulmadan; `--yine-de`, `--izsiz`), `incele` numaradaki izi
  gösterir. Veritabanı değişmedi (göç yok); ekran değişmedi (numara aynı biçimde). Testler: `test_lisans_iz.py` (7),
  `test_lisans_araci_iz.py` (3); var olan lisans, araç ve derleme denetimi testleri yeni kurala uyduruldu (gevşetilmedi).
- **Sonuç:** pytest 653 + 8 atlandı (kaynak kod); derlenmiş kodla kutuda 653 + 3 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok); vitest 241/241, tip 0, build 0; bozma 17/17. Teslim paketi geçici bir gizli anahtar ve "Örnek Büro A" iziyle ayrı adla yapılıp kuruldu: derleme denetimi "lisans her zaman zorunlu, gizli paket izi gömülü"; kutudaki derlenmiş programda iz defterdekiyle aynı; lisans ucunun cevabında iz geçmiyor; lisans aracı ekrandaki kurulum numarasından paketin "Örnek Büro A"ya ait olduğunu okudu, "Örnek Büro B" adına anahtar üretmeden durdu; doğru büroya üretilen anahtar tarayıcıda girilince program açıldı (konsolda yalnız girişten önceki "oturum yok"); ekran görüntüleri docs/ekran/t41-*.jpg; sonra paket, yedeği, geçici anahtarlı imaj ve geçici anahtar silindi.
- **Nasıl bakılır:** lisans aracıyla `paket-izi <gizli.pem> --buro "Büro adı"` → iz ve paketin yapım argümanı; büro lisans ekranındaki
  kurulum numarasını gönderince `numara <gizli.pem> <numara>` → paketin kime verildiği; `uret` başka büronun paketinden gelen numarada
  anahtar üretmeden durur.
- **Ana koda alındı:** Mehmet 22:30'da "Ana koda al"; ana koda alınırken her gün kullanılan geliştirme paketi de (yapım argümansız) son hâliyle kurulup denendi — arka uç kutusunda uygulamanın .py dosyası 0, lisans zorunlu değil ve iz yok; kurulum ve otomatik yedek hatasız, uçtan uca akış (fatura → öneri → onay, Z raporu fotoğrafı) ve elle yedek çalıştı; sonra silindi (bıraktığı iki deneme yedeği de).
- **Sınır:** iz gizli değil örtülü: algoritmayı bilen çözer (koruma derlenmiş koddan, K-71). Lisansı kırılıp anahtar istemeden
  çalıştırılan kopyayı iz kendiliğinden yakalamaz; kopya ele geçerse iz içinden okunur. Güncelleme paketi aynı izle yapılmalı (araç
  aynı büroya hep aynı izi verir); başka izle yapılırsa büronun anahtarı geçmez olur. Defter kaybolursa izlerin kime ait olduğu
  bilinmez: gizli anahtarla birlikte yedeklenmeli.

### T-40 · Hazır paket: kod gizleme — makine kodu (22.11.2026)
- **Neydi (K-58'in 5. işi; T-31 (4)):** paket arka ucun kaynak kodunu olduğu gibi taşıyordu (kutuya `.py` dosyaları kopyalanıyordu):
  paketi alan herkes kodu okuyup kopyalayabilirdi. Mehmet "kod koruma vs ne oldu ?" → "Evet, hazır paket" → iki seçenekten
  "Makine kodu" (Claude'un önerisi; öteki "derlenmiş Python" kolayca geri çözülür).
- **Ne yaptık (K-71):** `kutu/arka-uc.Dockerfile` dört aşama: sistem (kaynaksız) → derleme (gcc + Nuitka 4.3.5, sürümler sabit; lisans
  dosyası derlemeden önce; `--mode=package`, belge metinsiz; ardından `kutu/derleme_denetimi.py`: kaynaktaki 190 modülün hepsi derlenmiş
  modülde ve derlenmiş mi, çıktıda kaynak var mı, lisans sabitleri doğru mu — tutmazsa yapım durur) → deneme (derlenmiş modül + testler,
  deponun düzeninde; `DERLENMIS_KOD`: kaynak içe aktarılırsa koşu hiç başlamaz, `testler/conftest.py`) → calisma (paket: yalnız derlenmiş
  modül). Derlenmiş modül `python -m` ile çalışmıyor (denendi: "nuitka_module_loader has no attribute get_code"): kurulumun, yedeğin ve
  otomatik yedeğin komutları yeni `kutu/calistir.py` ile (modülün main()'i, aynı argümanlar, aynı çıkış kodu). Dosya yolları derlenmiş
  hâlde de aynı çıkıyor (göç klasörü, yedek klasörü): uygulamanın kodu değişmedi. Testler: yeni `test_kutu_derleme.py` (4 test:
  çalıştırıcı, yedek ve otomatik yedeğin başlangıcı, derleme denetimi, derlenmiş kod kontrolü), kutu betiklerini yükleyen yardımcı
  ortak dosyada (`kutu_yardimci.py`; `test_kutu.py` 300 satırı geçmesin), kurulum sırası testine çalıştırıcı şartı; rehber güncel.
- **Sonuç:** pytest 643 + 8 atlandı (kaynak kod); derlenmiş kodla kutuda 646 + 2 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok), görüntü testleri kutuda 8/8; vitest 241/241, tip 0, build 0; bozma 12/12 (+ derleme denetimi gerçek derlenmiş dosyada 3/3). Paket ayrı adla, derlenmiş hâliyle kurulup denendi: arka uç kutusunda uygulamanın .py dosyası 0, içe aktarılan uygulama derlenmiş ve belge metinsiz; kurulum (göçler, NACE) ve otomatik yedek çalıştırıcıyla hatasız; giriş, mükellef, mizan, fatura → öneri → onay, Z raporu fotoğrafı görüntüden okundu (tutarlı), KDV durumu, ölçüm, Bugün, öğrenilenler, yedekler; elle yedek alındı ve geri yüklenerek doğrulandı (36 tablo); sonra silindi (bıraktığı iki deneme yedeği de). Lisanslı teslim paketi geçici bir açık anahtarla derlendi: derleme denetimi "lisans her zaman zorunlu", derlenmiş modülde anahtar aynı; imaj silindi.
- **Nasıl bakılır:** depo kökünden `docker build -f kutu/arka-uc.Dockerfile --target deneme -t constat-deneme:yerel .` → yapım kaydında
  "derleme denetimi tamam: 190 modülün hepsi derlenmiş, kaynak kod yok". Paketin arka uç kutusunda
  `docker compose exec arka-uc ls /uygulama` → yalnız `uygulama.cpython-312-x86_64-linux-gnu.so` ve `gocler`.
- **Ana koda alındı:** Mehmet 19:54'te "Ana koda al"; paket ana koda alınırken son hâliyle yeniden kurulup denendi — aynı sonuç: arka uç kutusunda uygulamanın .py dosyası 0, kurulum ve otomatik yedek hatasız, uçtan uca akış (fatura → öneri → onay, Z raporu fotoğrafı) ve elle yedek çalıştı; sonra silindi (bıraktığı iki deneme yedeği de).
- **Sınır:** fonksiyon, sınıf ve alan adları ile sabit yazılar (hata iletileri, ayar adları) derlenmiş dosyada okunur kalır — Python'un
  çalışması bunları ister; mantık makine kodunda. Ekran kodu zaten sıkıştırılmış (kaynak haritası yok); kutu betikleri (başlatma) okunur
  kalır, iş mantığı yok. Paketin yapımı derleme için ~2 dakika uzar (kod değişmediyse önbellekten). Nuitka'nın çalışma kodu derlenmiş
  dosyaya girer (Apache 2.0): lisans metinleri adımında listelenecek. Hazır paketin öteki parçaları sırayla Mehmet'e sorulacak: gizli
  iz, değişiklik kilidi, paketin Tuğçe'ye ulaşma yolu (hazır imaj), lisans metinleri.

### T-39 · Görünüş: beyaz menü, mavi ana renk (22.11.2026)
- **Neydi (K-58'in 4. işinin 6. ve son konusu):** Mehmet 22.11: "siyah mor gibi AI ile yapılmış hissi verme… mavi beyaz yeşil turkuaz".
  Ekranda siyaha yakın üç yer vardı: koyu lacivert sol menü, ana düğmeler ("Belge yükle", "Giriş yap"), seçili etiketler ("Tümü" gibi);
  giriş sayfasının sol paneli de koyu lacivertti. Mehmet: "Evet, görünüşe geç".
- **Ne yaptık (K-70):** `stil.css`: ana renk (#0B1F3B → #2459D6, koyusu #1D4AA8) — düğmeler ve `bg-ana` etiketler kendiliğinden mavi;
  `bg-slate-900` seçili etiketler (Ölçüm dönemi, Defterler sekmesi) `bg-ana`; giriş paneli mavi geçiş + turkuaz ışık (onay işaretleri açık
  turkuaz, küçük yazılar okunur). Soldaki menü için iki seçenek gerçek ekranda gösterildi (beyaz, mavi); Mehmet "Beyaz menü": `Kabuk.tsx`
  beyaz ray, ince çizgi, koyu gri yazı, seçili öğe açık mavi zemin + mavi yazı; mavi menünün artıkları (ray zemini, ray gölgesi, turkuaz
  rengi) silindi. Tasarım notu (`docs/tasarim/yon-2026-11-04.md`) güncel.
- **Sonuç:** vitest 241/241, tip 0, build 0 (sunucu tarafına dokunulmadı; davranış değişmedi — doğrulama tarayıcıda gözle). Tarayıcıda (ayrı deneme veritabanı, sahte dört mükellef, sonra silindi): giriş, Bugün, mükellef sayfası (Belgeler),
  Onay kuyruğu, Ölçüm; konsolda yalnız girişten önceki "oturum yok" cevapları. Ekran görüntüleri `docs/ekran/t39-*.png` (önce · iki
  seçenek · giriş · Bugün · Onay kuyruğu).
- **Ana koda alındı:** Mehmet 18:28'te "Ana koda al". Paketin ayarına ve kutulara dokunulmadı (yalnız renk): paket denemesi gerekmedi;
  derleme aynı yoldan geçti (`npm run build` 0).
- **Sınır:** Yalnız renk: yerleşim, yazı tipi ve boşluklar aynı.

### T-38 · KDV durumu sayfası (22.11.2026)
- **Neydi (K-58'in 4. işinin 5. konusu; T-30'un ikinci kısmı; K-50 d):** KDV durumunun hesabı vardı (T-30 ilk kısım, `GET /api/kdv-durumu`)
  ama sayfası yoktu; kapsam sorusu (mükellef başına Excel / PDF ve e-posta metni) 19.11'den beri Mehmet'in kararını bekliyordu.
  Mehmet: "Evet, KDV durumu", sonra kapsam için "Evet, çıkar" (K-69).
- **Ne yaptık:** (1) Oturumda `kdv_durumu` özelliği — ucun kendi koşuluyla (KDV_DURUMU + KAYIT_DONEMI + ONAY_KUYRUGU), menü 404'e
  götürmesin. (2) `sayfalar/KdvDurumu.tsx` (+ `api/kdvDurumu.ts`, saf kurallar `kdv/ay.ts`): soldaki menüde "KDV durumu"; ay seçilir
  (varsayılan geçen ay, bu aydan ileri gidilmez); her mükellef bir satır — hesaplanan, indirilecek, önceki aydan devreden, sonuç (ödenecek /
  devreden / fark yok), 2 No'lu (sorumlu sıfatıyla), durum (onay bekleyen belge → kuyruk o mükellefe süzülmüş, ay kapalı / açık, kayıt yok).
  En üstte "rakamlar yalnız Constat'ta onaylananlardan" notu; devreden bilinmiyorsa "Bilinmiyor" ve sonuç "devreden bilinmeden" (dipnotta
  açıklama); onay bekleyen belge varsa "rakam eksik olabilir". Tutarlar metin olarak biçimlenir (float yok).
- **Sonuç:** pytest 639 + 8 atlandı, vitest 241/241, tip 0, build 0, bozma 13/13 (betik scratchpad `bozma_t38.py`: ekran 12, sunucu 1); yeni testler: ekran 5, sunucu 2 iddia (oturum özelliği).
  Tarayıcıda (ayrı deneme veritabanı, sahte üç mükellef — devredeni mizandan bilinen, devredeni bilinmeyen ve onay bekleyen belgeli, ayı
  kapalı ve kaydı olmayan — sonra silindi): Ekim, Eylül, Kasım; Kasım'dan ileri gidilmedi; onay etiketi kuyruğu "Yalnız …" süzgeciyle
  açtı; konsolda hata yok. Ekran görüntüsü `docs/ekran/t38-kdv-durumu.png`.
- **Ana koda alındı:** Mehmet 17:18'te "Ana koda al"; rehber ve README güncel. Paketin ayarına dokunulmadı (KDV_DURUMU, KAYIT_DONEMI,
  ONAY_KUYRUGU zaten açık): paket denemesi gerekmedi; derleme aynı yoldan geçti (`npm run build` 0).
- **Sınır:** Devreden elle girilmez
  (K-50'deki "ilk ay için müşavirden" yok): bilinmiyorsa önceki ay sonu tarihli mizan yüklenir. Dar ekranda tablo yana kayar.

### T-37 · Vergi türü adları resmî listeyle (22.11.2026)
- **Neydi (T-35 yan bulgusu):** Programın vergi türü kod listesinde (`efatura/kodlar.py` `VERGI_TURLERI`) 4071 (elektrik ve havagazı
  tüketim vergisi) yoktu; Öğrenilenler'de "4071 4071" göründü. Listeyi resmî listeyle karşılaştırınca: 7 adın anlamı yanlıştı (1048'e
  "elektrik ve havagazı tüketim vergisi", 9021'e "kültür ve turizm bakanlığı kesintisi" yazılmıştı; 0073–0077 kaymıştı: 0077'ye "motorlu
  taşıtlar" yazılmıştı, resmîsi "kolalı gazozlar"), 4071 dahil 11 kod yoktu. Mehmet: "Evet, düzelt".
- **Ne yaptık (K-68):** Liste GİB UBL-TR Kod Listeleri vergi türleri (V1.43'ü izleyen tablo, 29 kod) ve GİB "Vergi Türleri" sayfası (intvrg.gib.gov.tr/vergi_turleri_tr.html) ile eşitlendi: 29 resmî kod (eklenen: 0022, 4071, 8002, 8004–8008, 9040, 9077, 9944; düzeltilen:
  0061 [tam adı], 0073–0077, 1048, 9021). 0059 iki kaynakta da yok, doğrulanamadı (silinmedi); 9015 UBL tablosunda yok, GİB'in genel
  listesinde var (kaldı). Ad yalnız faturada ad yazmıyorsa kullanılır (okuyucu, öneri nedeni, Öğrenilenler).
- **Sonuç:** pytest 639 + 8 atlandı, vitest 236/236, tip 0, build 0, bozma 4/4 (betik scratchpad `bozma_t37.py`); yeni test: okuyucu 1 (faturada ad yoksa resmî ad, varsa faturadaki, listede de
  yoksa kod). Tarayıcıda (ayrı deneme veritabanı, sahte tek mükellef, sonra silindi): vergi adı yazmayan elektrik faturasında belge
  ayrıntısında "Elektrik ve havagazı tüketim vergisi %1"; Öğrenilenler'de de aynı ad. Ekran görüntüsü `docs/ekran/t37-vergi-adi.png`.
- **Sınır:** T-37'den önce yüklenmiş, faturada vergi adı yazmayan belgelerde eski ad kalır (ad yükleme anında yazılır; göç veri
  taşımaz) — yalnız görünen ad, kayıt etkilenmez. Öteki kod listeleri (tevkifat, istisna…) bu işte karşılaştırılmadı.

### T-36 · Satış hesabı: oran yazmayan yaprak (22.11.2026)
- **Neydi (T-35 yan bulgusu):** Satış önerisi satışı faturadaki KDV oranının 600 alt hesabına yazıyor; planda adında oran ("%20") yazan
  hesap yoksa doğrudan 600 üst hesabına düşüyor ve nedenini söylemiyordu (KDV satırında söylüyor: `kdv_ust`). Planında yalnız
  "600.01.001 YURT İÇİ SATIŞLAR" olan mükellefin her satışı alt hesabı olan üst hesaba gidiyordu; güven de düşmüyordu. Mehmet: "Evet, düzelt".
- **Ne yaptık (K-67; bayraksız düzeltme):** `oneri/plan_secici.py` `satis_hesabi`: orana uyan yoksa oran yazmayan 600 yaprağı (birden
  çoksa en çok kullanılan, "ikili" işaretli; başka oranın hesabı seçilmez; tevkifata ayrılmış hesap hiçbir adımda), o da yoksa üst hesap.
  `satis_nedeni`: seçimin neden kodu — `satis_oransiz` (−0,05), `satis_oransiz_coklu` (−0,10), `satis_ust` (−0,10), `ikili_duzen`; fatura
  önerisi (`motor.py`) ve Z raporu önerisi (`z_raporu.py`) aynı işlevi kullanır. Neden cümleleri sözlükte (TR / EN).
- **Sonuç:** pytest 638 + 8 atlandı, vitest 236/236, tip 0, build 0, bozma 11/11 (betik scratchpad `bozma_t36.py`); yeni testler: seçici 1, fatura önerisi 1, Z raporu 1. Tarayıcıda (ayrı deneme
  veritabanı, sahte iki mükellef, sonra silindi): oran yazmayan tek satış hesabı olan mükellefte öneri o hesaba, neden cümlesiyle (güven
  %90, yüksek); %1 satış hesabı olmayan mükellefte 600 üst hesabı, "alt hesap seçilmeli" (güven %85, orta). Ekran görüntüleri
  `docs/ekran/t36-*.png`.
- **Sınır:** Bekleyen öneriler kendiliğinden değişmez (yeniden üretilince yeni kural). Üst hesaba düşen satırda "Yeni hesap" rozeti
  bugünkü gibi (KDV üst hesabında da öyle).

### T-35 · Öğrenilenler ekranı (22.11.2026)
- **Neydi (K-58'in 4. işinin 4. konusu; K-36 f, T-27 b sınırı e):** Program müşavirin kararlarından ve geçmiş defterden çok şey öğreniyor
  (cari eşlemeleri, tevkifat hesapları, KDV dışı vergi hesapları, banka açıklama kalıpları, kayıt kuralları) ama kurallar dışında hiçbiri
  bir ekranda görünmüyordu: müşavir programın neyi nereden bildiğini göremiyordu. Mehmet: "Evet, öğrenilenler".
- **Ne yaptık:** (1) `GET /api/mukellefler/{id}/ogrenilenler` (bayrak `OGRENILENLER`, kapalı başlar; `uygulama/ogrenilen/`): yalnız okur;
  her bölüm kendi özelliği açıkken — cari eşlemeleri (karşı tarafın adı en son belgesinden; kaynak onay / düzeltme), tevkifat tablosu
  motorun kullandığı hâliyle (`tevkifat.tablo_kur`, öğrenme açıksa `tevkifat_ogrenme.yukle` ile: hesap adından / geçmiş defterden /
  onayınızdan), KDV dışı vergi türü → hesap ("ana satıra katılır"; türün adı faturadan, yoksa resmî listeden — öneri ekranıyla aynı sıra),
  banka açıklama kalıbı → hesap (müşavirin kararlarından, ilk 100 ve sayısı; geçmiş defterin kalıp sayısı ayrıca). (2) Mükellef sayfasında
  "Öğrenilenler" sekmesi (Defterler ile Ayarlar arasında): en üstte açıklama (her satırın yanında nereden öğrenildiği; yanlış bir şey o
  türden bir öneriyi onay kuyruğunda düzelterek değişir, son karar kazanır), sonra kayıt kuralları (Ayarlar'dan buraya taşındı), sonra
  bölümler. Bayrak kapalıyken sekme yok, kurallar eskisi gibi Ayarlar'da.
- **Sonuç:** pytest 635 + 8 atlandı (yeni 9: saf 3, uç 6), vitest 236/236 (yeni 5), tip 0, build 0, bozma 33/33 (betik scratchpad
  `bozma_t35.py`). Tarayıcıda (ayrı deneme veritabanı, sahte tek mükellef — adlardan, geçmiş defterden ve onaydan öğrenilmiş satırlar,
  sonra silindi): ekran görüntüleri `docs/ekran/t35-*.png`; İngilizce ekran da denendi. Tarayıcıda görülüp düzeltilenler: vergi satırında
  "4071 4071" (resmî listede 4071 yok → ad faturadan), açıklama "sen" diliyle ve kurallarla bölümlerin arasındaydı (→ "siz", en üstte).
- **Yan bulgular (bu işte düzeltilmedi; Mehmet'e söylendi, ayrı iş):** (a) [T-36'da düzeltildi] Satış hesabı: planda adında oran ("%20") yazan 600 yaprağı yoksa
  öneri satışı 600 üst hesabına yazıyor ve neden göstermiyor (KDV'de gösteriyor: `kdv_ust`; `oneri/plan_secici.py` `satis_hesabi`,
  `oneri/motor.py`). (b) [T-37'de düzeltildi] Resmî vergi kod listesi (`efatura/kodlar.py` `VERGI_TURLERI`): 4071 (elektrik ve havagazı tüketim vergisi) yok,
  1048'e o ad yazılmış — muhasebe sitelerinin listelerine göre 1048 "5035 sayılı Kanuna göre damga vergisi"; GİB'in listesiyle doğrulanacak.
  Faturada ad yazdığı sürece ekranlar faturadaki adı gösterir.
- **Ana koda alındı:** Mehmet 13:54'te "Ana koda al"; paket bayrağı açık (`compose.yaml`), rehber, README ve K-66 güncel; paket ayrı adla kurulup denendi (öğrenilenler açık; tevkifat satırı hesap adından; düzeltmeden sonra cari eşlemesi ve faturadaki adıyla vergi hesabı; yeni ekran pakette), sonra silindi (bıraktığı deneme yedeği de).
- **Sınır:** Yalnız gösterir: elle düzeltme (K-36 f'nin ikinci yarısı) sonraki adım. Banka bölümü ilk 100 kalıbı listeler.

### T-34 · Bugün sayfası: yapılacaklar (22.11.2026)
- **Neydi (K-58'in 4. işinin 3. konusu):** Bugün sayfası büronun genel sayılarını ve son beş mükellefi gösteriyordu; hangi mükellefte ne
  işin beklediği görünmüyordu — müşavir mükellefleri tek tek açmak zorundaydı. Mehmet: "Evet, Bugün sayfası".
- **Ne yaptık:** (1) `GET /api/bugun` (bayrak `BUGUN_YAPILACAKLAR`, kapalı başlar; `uygulama/bugun/`): mükellef başına onay bekleyen belge,
  kararı bekleyen banka hareketi, Luca'ya aktarılmayı bekleyen kayıt, mizanı yok / eski (35 günden eski: yeni cari kodu kuralıyla aynı
  eşik); sayılar kendi modüllerinin tanımıyla (`onay/depo.bekleyen_sayilari`, `eslestirme/depo.bekleyen_hareket_sayilari`,
  `aktarim/depo.bekleyen_sayilari` — aktarımda "bekleyen" koşulu tek yerde, `_BEKLEYEN_KOSULU`); en çok işi olan önce; işi olmayan
  sayılır; kapalı türün alanı yok. (2) Bugün sayfasında "Yapılacaklar" kartı (`bilesenler/bugun/Yapilacaklar.tsx`): satır başına kısa
  etiketler, etiket işin yerine götürür (onay → kuyruk o mükellefe süzülmüş, banka → Banka, Luca → Kayıtlar, mizan → Ayarlar sekmesi);
  bayrak kapalıyken sayfa eskisi gibi. (3) Onay kuyruğunda `?mukellef=` süzgeci: yalnız o mükellefin önerileri, "Yalnız …" şeridi ve
  "Bütün mükellefler" bağlantısı, seviye sayıları listeden.
- **Sonuç:** pytest 626 + 8 atlandı (yeni 7: saf 4, uç 3), vitest 231/231 (yeni 4), tip 0, build 0, bozma 16/16 (betik scratchpad
  `bozma_t34.py`). Tarayıcıda (ayrı deneme veritabanı, sahte dört mükellef, sonra silindi): ekran görüntüleri `docs/ekran/t34-*.png`.
- **Ana koda alındı:** Mehmet 12:31'te "Ana koda al"; paket bayrağı açık (`compose.yaml`), rehber ve README güncel; paket ayrı adla kurulup denendi (yapılacaklar açık; onay bekleyen ve mizansız mükellef doğru sayıldı; mükellef süzgeçli kuyruk çalıştı; yeni ekran pakette), sonra silindi (bıraktığı deneme yedeği de).
- **Sınır:** Onay sayısı ertelenenleri de içerir (kuyruğun
  "bekliyor" tanımı). Bir mükellefin kuyruğu 500'de kesilir (sayı ise tam).

### T-33 · Mizan uçları yevmiye defterini reddeder (22.11.2026)
- **Neydi (T-32 bulgusu):** "Mizan yükle" ucu yevmiye defterini mizan diye kaydediyordu: mizan okuyucusu ilk 40 satırda HESAP KODU ·
  HESAP ADI · BORÇ · ALACAK başlığını arıyor, yevmiye defterinin sütun başlığında da bunlar var. Deneme veritabanında: 200, 9 hesap,
  "tutuyor", kartta "Mizan yüklü" — mükellefin hesap planı sessizce defterden kurulurdu.
- **Ne yaptık:** `mizan/defter_reddi.py`: dosyayı daha sıkı olan defter okuyucusu (fiş başlıkları, AÇIKLAMA, DETAY — mizanda hiç yok)
  okuyorsa iki mizan ucu da (`POST …/{id}/mizan`, `POST /api/mizan/cozumle`) 400 `mizan_yevmiye_defteri` döner, hiçbir şey yazılmaz; ret
  AYRI bağlantıyla denetime yazılır (`mizan_defter_reddi`, kural 22). Ekranda sözlükten: "Bu dosya bir yevmiye defteri, mizan değil; mizan
  olarak yüklenmedi." (TR / EN). Tek yükleme kutusunun kuralındaki yorum ve ad güncel (`SUNULMAZ`: defter diye tanınana mizan sunulmaz,
  çünkü sonucu belli). Bayraksız: yanlış kaydın düzeltmesi (T-25, T-27 gibi).
- **Sonuç:** pytest 619 + 8 atlandı (yeni 3: ayırt etme, mükellef ucu — reddeder, hiçbir şey yazmaz, ret sayılır, iki düzendeki gerçek mizan
  kabul —, çözümleme ucu), vitest 227/227 (yeni 1: ret sözlükten), tip 0, build 0, bozma 6/6 (5 sunucu, 1 ekran; betik scratchpad
  `bozma_t33.py`). Deneme veritabanında (sahte veri, sonra silindi): API'den defter → 400 `mizan_yevmiye_defteri`, mevcut mizan değişmedi;
  ekranda Ayarlar → Mizan yükle → kırmızı uyarı, mizan 92 hesap ve kaynak dosyasıyla yerinde (`docs/ekran/t33-mizan-defter-reddi.png`).
- **Sınır:** Defter okuyucusunun tanımadığı başka bir defter düzeni (Luca dışı program) mizan okuyucusundan yine geçebilir; o düzen
  gelince defter okuyucusuna eklenir.
- **Nasıl bakılır:** Mükellef → Ayarlar → Mizan yükle → yevmiye defteri Excel'i seç → kırmızı uyarı, mizan değişmez.

### T-32 · Sekmeli mükellef sayfası ve tek yükleme kutusu (22.11.2026)
- **Neydi (K-58'in 4. işi):** Mehmet 19.11: mükellef sayfası "sonsuz scroll gibi, hiç kullanışlı değil" (13 bölüm alt alta). Her belge
  türünün ayrı "Yükle" düğmesi vardı; müşavir dosyanın hangi düğmeye gideceğini bilmek zorundaydı. 22.11 konuşmada altı konu önerildi;
  Mehmet ilk ikisi için "Göster" dedi (gerçek programda, sahte veriyle; beğenmezse kullanılmaz) ve kutunun güvenceleri için "çok beğendim".
- **Ne yaptık:** (1) Sekmeler (`bilesenler/mukellef/Sekmeler.tsx`, adres `/mukellefler/:id/:sekme`): kapalı özelliğin sekmesi yok,
  bilinmeyen ya da kapalı sekme Özet'e düşer. (2) Özet'te "Bekleyen işler" (`BekleyenIsler.tsx`): onay bekleyen belge (yeni süzgeç
  `/api/onay/sayilar?mukellef_id=`; kuyruk listesi 500'de kesildiği için sayı listeden çıkarılmaz), kararı bekleyen banka hareketi, Luca'ya
  aktarılmayı bekleyen kayıt; satır işin yerine götürür; alınamayan sayı "—". (3) Tek yükleme kutusu (bayrak `TEK_YUKLEME`, kapalı
  başlar): `POST /api/mukellefler/{id}/dosya-tani` dosyayı KAYDETMEDEN tanır (`uygulama/yukleme/tanima.py`: biçim içerikten; Excel'de
  defter → mizan → ekstre, XML / ZIP'te e-fatura, CSV / MT940'ta ekstre, PDF'te tanınan banka dökümü; tek tür okursa "tanındı" ve özeti,
  iki tür ya da fotoğraf / tanınmayan PDF "sor", hiçbiri "tanınmadı" ve nedeni; özelliği kapalı tür aday olmaz; görüntüden okuma burada
  çalışmaz; her tanıma denetim kaydına: `dosya_tani`). Ekran (`TekYukleme.tsx`, `yukleme/kurallar.ts`): "Bunu banka ekstresi olarak
  okudum: …" (mizanda dosyadaki işletme adı, e-faturada bu mükellefin olmayan fatura sayısı), "Yükle" / "Başka tür seç" / "Vazgeç"; dosya
  türün kendi ucuna gider ve orada yeniden denetlenir, sonuç o türün kendi cümlesiyle, ardından türün sekmesi açılır; birden çok dosya
  bırakılırsa yalnız ilkinin alındığı söylenir. Eski düğmeler sekmelerinde duruyor.
- **Bulgular:** 🔴 bugünkü "Mizan yükle" ucu yevmiye defterini mizan diye kaydediyor (deneme veritabanında, ayrı sahte mükellefte: 200,
  9 hesap, "tutuyor", kartta "Mizan yüklü"). Tek kutu defteri mizandan önce dener (defter okuyucusu bayrağı kapalıyken de) ve defter diye
  tanınan dosyaya "Mizan olarak yükle" sunmaz; mizan ucunun kendisi ayrı iş (Mehmet'e soruldu). Tarayıcıda iki kusur daha yakalandı ve
  düzeltildi: Özet'te banka sayısı 4 yerine 6 (öneri sayısı "eşleşme yok"u da içeriyordu; artık kararı bekleyen hareket) ve sekme
  çubuğunda dikey kaydırma çubuğu (alt çizgi kenarlıktan iç gölgeye).
- **Sonuç:** pytest 616 + 8 atlandı (yeni 19: tanıma 16, uç 2, onay süzgeci 1; bayrak listesi testine `tek_yukleme` eklendi), vitest
  226/226 (yeni 18; 55 eski test sekme adreslerine taşındı), tip 0, build 0, bozma 41/41 (sunucu 18, ekran 23 — betik scratchpad
  `bozma_t32.py`; ilk koşuda hepsi yakalandı, defter bulgusundan sonraki 5'i ayrıca). Tarayıcıda (ayrı deneme veritabanı, sahte veri,
  sonra silindi): sekmeler, bekleyen işler (2 / 4 / 1); Kasım ekstresi bırakıldı → "Bunu banka ekstresi olarak okudum: Ziraat Bankası,
  01.11.2026 – 30.11.2026, 3 hareket" → Yükle → "1 ekstre okundu: 1 eklendi …", Banka sekmesi açıldı, ekstre listede; fotoğraf → "Bu bir
  fotoğraf. Z raporu olarak yükleyeyim mi?"; yevmiye defteri → "Bunu yevmiye defteri olarak okudum: 2 fiş …", "Başka tür seç"te mizan yok;
  İngilizce ekranda da. Tanıma ucu doğrudan da denendi: belge ve ekstre sayısı önce 3 / 1, sonra 3 / 1 (kayıt yok). Ekran görüntüleri
  `docs/ekran/t32-*.png`.
- **Ana koda alındı:** Mehmet 11:35'te "Ana koda al"; paket bayrağı açık (`compose.yaml`), rehber ve README'nin deneme adımları güncel; paket ayrı adla kurulup denendi (kutu açık; ekstre, defter, e-fatura tanındı, fotoğraf soruldu; tanırken kayıt yok 0 / 0 → 0 / 0; ekstre kendi ucunda eklendi; yeni ekran pakette), sonra silindi.
- **Sınır:** Bir seferde bir dosya.
  Tanınan dosya yüklemede bir kez daha okunur (büyük dosyada iki okuma). Onay satırı bütün kuyruğa götürür (kuyrukta mükellef süzgeci yok).
- **Nasıl bakılır:** Mükellefler → bir mükellef → üstte sekmeler; Özet'te bekleyen işler; sekmelerin üstündeki kutuya
  bir dosya bırak → program ne anladığını söyler → Yükle.

### T-31 (2) ek 2 · Saat sayacı (22.11.2026)
- **Neydi (K-57):** saat her gün bir günden az geri alınırsa "görülen en ileri zaman" yalnız bilgisayarın saatini izlediği için
  birikip süreyi uzatıyordu (aylık anahtar aylarca). Claude'un önerisi "şimdilik gerek yok"tu; Mehmet "Evet, ekle" dedi.
- **Ne yaptık:** her lisans denetiminde ayarlanamayan saatin (monoton) okuması ve o andaki program zamanı saklanır
  (`lisans/kapi.py` `uyg.state.lisans_saati`); sonraki denetimde aradaki gerçek süre eklenir (`kontrol.sayac_zamani`, geri gitmez)
  ve görülen en ileri zamana katılıp saklanır (`durum.oku(sayac)`). Fark bir günü geçince "saat geri alınmış"; kilit program yeniden
  açılınca da sürer; anahtar yeniden kaydedilince saklanan zaman ve sayaç sıfırlanır (`unut`).
- **Sonuç:** pytest 545 + 8 atlandı (2 yeni), bozma 7/7 (`bozma_k57.py`); ekranda yeni görünüm yok (kapı ekranı aynı). Kalan açık (açıkça): program kapalıyken geri alınan saatin o aradaki süresi sayılmaz; kesin çözüm internet.
- **Nasıl bakılır:** davranış testte (`test_lisans_api.py` `test_saat_sayaci_program_acikken_geri_almayi_yakalar`: sayaç 23 saat
  ilerleyince açık, 25 saatte kapalı, yeniden açılışta kilit sürüyor, anahtar kaydıyla açılıyor).

### T-31 (3) · Yazılı koruma notu (21.11.2026)
- **Neydi (K-52):** "tüm hakları saklıdır" notu — kod korumasının yazılı ayağı (Mehmet: "hepsini yap").
- **Ne yaptık:** depo kökünde `LICENSE` (Türkçe + İngilizce): telif hakkı © 2026 Geliştirici, tüm hakları saklıdır, 5846 sayılı FSEK;
  izinsiz kopyalama, değiştirme, dağıtma, satma, kiralama, tersine mühendislik yasak; kullanım yalnız lisans anahtarı ve sözleşmeyle;
  açık kaynak bileşenler kendi lisanslarında. Ekranda giriş sayfasının altında (her ekran boyunda) ve kabuğun sol rayının en altında
  "© 2026 Geliştirici · Tüm hakları saklıdır" (sözlükte `genel.telif`, İngilizcesi var). Derlenmiş her betiğin ilk satırında aynı not
  (`vite.config.ts` `postBanner` — `banner` ile verilince sıkıştırıcı siliyordu: ilk derlemede dosyada 0, `postBanner` ile 1).
  Sahibin adı tek yerde: `arayuz/package.json` "author" (ekran ve betik notu oradan); LICENSE'taki adla aynı olduğunu test denetler.
  package.json `license: UNLICENSED` (açık kaynak değil). README'ye "Telif" bölümü.
- **Sonuç:** vitest 192/192 (3 yeni), tip 0, build 0, bozma 7/7 (`bozma_t31c3.py`: giriş satırı, kabuk satırı, İngilizce metin,
  LICENSE'ın iki satırı, lisans alanı, tek yerde değişen ad); `npm ci --dry-run` paket kaydı ve kilit dosyası uyumlu. Sunucuya
  dokunulmadı (son tam koşu pytest 543 + 8 atlandı). Tarayıcıda ayrı, boş deneme veritabanıyla: giriş sayfası (masaüstü ve telefon
  genişliği), kabuk, İngilizce; satır taşmıyor (ekran görüntüleri `docs/ekran/2026-11-21-t31-telif-*.jpg`). Deneme veritabanı silindi.
- **(4) için not:** LICENSE ve üçüncü taraf lisans metinleri pakete girmeli (Vite 8 `build.license` bağımlılıkların lisans dosyasını
  üretir; Python paketleri, Tesseract ve Debian paketleri ayrıca).

### T-31 (2) ek · Kısa süreli anahtar ve aylık yenileme (21.11.2026)
- **Neydi (K-54):** uzaktan kapatma için Mehmet kısa süreli anahtarı seçti: anahtar bir aylık verilir, her ay yenisi gönderilir;
  gönderilmezse program süre sonunda kapanır (sunucu yok). Sabit "bitişe 30 gün kala" uyarısı aylık anahtarda ilk günden görünürdü.
- **Ne yaptık:** uyarı eşiği anahtarın süresine bağlandı (`lisans/kontrol.py` `uyari_gunu`: sürenin dörtte biri, en az 3, en çok 30
  gün — aylıkta 7, yıllıkta 30); oturumdaki uyarı ve Lisans sayfasındaki renk bu eşikle. Araçta `yenile`: eski anahtardan kurulum
  numarası, büro adı ve iz alınır, eski anahtarın imzası denetlenir; yeni anahtar bugünden başlar, kaydedilince eskinin yerine geçer.
- **Sonuç:** pytest 543 + 8 atlandı (2 yeni), vitest 189/189, tip 0, build 0, bozma 16/16 (`bozma_t31c.py`). Tarayıcıda ayrı, boş bir deneme
  veritabanıyla (deneme anahtarı; iş bitince silindi): 9 gün kalan aylık anahtarda uyarı yok, 6 gün kalanda var ve kalan gün
  renkli, `yenile` ile üretilen anahtarla (büro ve kurulum aynı, 21.11–31.12) uyarı kalktı (ekran görüntüleri
  `docs/ekran/2026-11-21-t31-aylik-anahtar-*.jpg`). Sınır aynı: saatin her seferinde bir günden az geri alınması yakalanmaz.
- **Nasıl bakılır:** her ay `arka-uc/.venv/Scripts/python araclar/lisans/lisans_araci.py yenile <gizli.pem> "<eski anahtar>" --bitis
  31.12.2026` → çıkan anahtar büroya; yönetici Yönetim → Lisans → Yeni anahtar gir.

### T-31 (2) · Süreli, kuruluma bağlı lisans anahtarı (21.11.2026)
- **Neydi (K-52):** Mehmet: "program bizim verdiğimiz bir anahtar olmadan açılmasın; kopyalansa başka bilgisayarda çalışmasın; süreli
  olsun."
- **Ne yaptık:** anahtar imzalı (Ed25519): içinde lisans no, büro, kurulum numarası, başlangıç ve bitiş var; imzayı yalnız Geliştirici'nin
  gizli anahtarı atar (araç `araclar/lisans/`, hiçbir imaja girmez; gizli anahtar parolalı, depo dışında). Program yalnız açık anahtarla
  doğrular: bir harf değişse anahtar geçmez. Kurulum numarası ilk açılışta rastgele (göç 0024, 20 harf, kopyala düğmeli). Kapı
  (`lisans/kapi.py`) sözleşmeden önce: anahtar yoksa, başka kurulumunsa, süresi dolduysa, başlamadıysa ya da saat bir günden fazla geri
  alındıysa bütün veri uçları 403 `lisans_gecersiz` (nedenle). Anahtarı yalnız yönetici girer; reddedilenin nedeni ekranda; geçerli
  anahtar hemen açar. Bitişe 30 gün kala kabukta uyarı; Yönetim → Lisans sayfası (durum, yenileme). Durum değişimleri ve anahtar kaydı
  denetimde. Teslim paketinde lisans HER ZAMAN zorunlu: açık anahtar yapımda gömülür (`kutu/arka-uc.Dockerfile`, `paket_yaz.py`), ortam
  ayarıyla kapatılamaz. 🔴 Lisans satırı yedeğe girmez: aynı bilgisayarda geri yükleme lisansı korur, yedek başka bilgisayara yüklenirse
  orada yeni anahtar gerekir (Mehmet onayladı, 21.11, K-55). Yedekci ve yedek aracı kapıdan geçmez: lisans bitse de yedek alınır.
- **Sonuç:** pytest 541 + 8 atlandı (16 yeni), vitest 189/189 (9 yeni), tip 0, build 0, bozma 35/35; tarayıcıda ayrı, boş bir deneme veritabanıyla görüldü. Paket denemesi (lisanslı imaj ayrı adla, deneme açık anahtarıyla; `constat-arka-uc:yerel` değişmedi): anahtarsız 403, bozuk anahtar reddedildi, doğru anahtarla açıldı; ortamda LISANS_ZORUNLU=false işlemedi; program kullanıcısı lisans dosyasını değiştiremedi (izin reddedildi); pakette alınan yedekte lisans tablosu yok (34 tablo, geri yüklenerek doğrulandı); bozuk açık anahtarla yapım durdu (imaj oluşmadı); deneme paketi `down -v` ile silindi. Kutu testi 8 geçti (araç testi kutuda bilerek atlanır: araç imaja girmez). Sınır (açıkça): saatin küçük küçük geri alınmasını tek başına yakalayamaz; uzaktan kapatma ayrı karar (seçenekler
  Mehmet'e sunuldu).
- **Nasıl bakılır:** geliştirmede `.env`'e `LISANS_ZORUNLU=true` ve deneme açık anahtarı → giriş → Lisans ekranı; anahtar
  `araclar/lisans/lisans_araci.py uret`.

### T-31 (1) · Açılış sözleşmesi (21.11.2026)
- **Neydi (K-52):** Mehmet: "program açılırken kısa bir sözleşme çıksın, okudum anladım demeden uygulama açılmasın; sözleşme çok katı olsun,
  beraber tartışırız."
- **Ne yaptık:** sunucuda kapı (`oturum.py`): bayrak `SOZLESME` açıkken bu oturum güncel sürümü kabul etmediyse bütün veri uçları 403
  `sozlesme_kabul_edilmedi`; kapısız yalnız oturum bilgisi ve sözleşmenin kendi uçları (uç güvenliği taraması bunu denetler). Metin tek
  kaynakta (`sozlesme_metni.py`, sürümlü); kabul oturuma yazılır (göç 0023), hukuki iz denetimde (kim, sürüm, metnin özeti, bilgisayar).
  Kabul oturum başına: her girişte yeniden; aynı anda açık başka oturumun kabulü bu oturumu açmaz; eski sürümle kabul edilmez (409).
  Ekranda kapı (`SozlesmeKapisi`): kutu işaretlenmeden "Kabul et" kapalı; "Kabul etmiyorum, çık"; metin değiştiyse güncel metin gelir.
  Metin TASLAK: bayrak pakette kapalı; Mehmet'le kesinleşip bir hukukçuya gösterilince açılır.
- **Sonuç:** pytest 525 + 8 atlandı (2 yeni + uç taraması genişledi), vitest 180/180 (3 yeni), tip 0, build 0, bozma 12/12. Tarayıcıda görüldü.
- **Nasıl bakılır:** `.env`'de `SOZLESME=true` → giriş → sözleşme ekranı.

### T-12 c · Şifreli, otomatik yedek ve Yedekler sayfası (21.11.2026)
- **Neydi (K-24, K-25, K-31):** yedek yalnız elle alınıyordu ve şifresizdi; unutulursa son yedek haftalar öncesinden kalırdı, dışarı
  kopyalanan dosya bütün mükellef verisini açık taşırdı.
- **Ne yaptık:** (1) Şifre (`uygulama/yedek/sifreleme.py`; yeni bağımlılık `cryptography` 50.0.2, sabit): kurulumda bir X25519 anahtar
  çifti; açık anahtarla her yedek parola sormadan şifrelenir (AES-256-GCM, 1 MiB parçalar; başlık, sıra ve son parça ek veride: dosya
  kesilemez, sona eklenemez, başlığı değiştirilemez). Gizli anahtar parolayla VE 25 karakterlik kurtarma koduyla sarılı; yedek dosyası
  ikisini de taşır: başka bilgisayarda parola YA DA kodla açılır. Parola unutulunca kodla yeni parola (aynı anahtar; eski yedekler açılır);
  ikisi birden kaybolursa açılmaz — ekranda yazıyor. (2) Tek yol (`islem.py`): elle, güncelleme öncesi ve otomatik yedek aynı adımlardan
  geçer — al → geri yükleme provası → parola varsa şifrele ve geri açarak doğrula → açık arşiv silinir. (3) Otomatik (`otomatik.py`,
  kutuda yeni hizmet `yedekci`, süper hesapla): iki dakikada bir bakar; bugün doğrulanmış yedek yoksa (bilgisayar kapalıydıysa açılınca)
  ya da "Şimdi yedek al" isteği varsa alır; ikinci yere (`CONSTAT_IKINCI_YER`) YALNIZ şifreli yedek kopyalanır, kopya özetle denetlenir;
  saklama 14 gün günlük + 12 ay aylık. (4) Yedekler sayfası (yalnız yönetici, bayrak `YEDEKLER`): uyarılar (parola yok, ikinci yer yok,
  yedek yok, iki günden eski, yedekci çalışmıyor, son hata), son yedek, "Şimdi yedek al" (istek bırakır, yedeği uygulama almaz — K-31),
  parola + kurtarma kodu (bir kez, "kâğıda yazdım"), yedek listesi, geri yükleme adımları (komutla). Bugün sayfasında yöneticiye "Son
  yedek: …, doğrulandı" satırı ve öne çıkan uyarı. Uygulama hesabı yedek durumunu yalnız okur, isteğe yalnız ekler.
- **Sonuç:** pytest 523 + 8 atlandı (yeni: şifreleme 5, otomatik 3, uçlar 2), vitest 177/177 (5 yeni), tip 0, build 0, bozma 28/28.
  Paket ayrı adla (`constat-deneme`) kuruldu: yedekci açılışta yedek aldı, sayfada parola belirlendi, "Şimdi yedek al" şifreli yedek
  üretti, `yedek dogrula` parolayla açtı.
- **Nasıl bakılır:** Yönetim → Yedekler. İlk iş parolayı belirlemek ve kurtarma kodunu kâğıda yazmak; ikinci yer için `.env`'e
  `CONSTAT_IKINCI_YER=...` (harici disk / ağ / bulut klasörü).

### T-30 ilk kısım · Ay sonu KDV durumu hesabı (21.11.2026)
- **Neydi (K-50):** ay sonunda her mükellefin KDV durumu (hesaplanan, indirilecek, sorumlu sıfatıyla, devreden, fark) Constat'ta yoktu;
  kayıtlar KDV dönemi taşıyordu (T-17) ama aylık özet hiç kurulmamıştı.
- **Ne yaptık:** `uygulama/kdv/` (bayrak `KDV_DURUMU`, kapalı başlar, pakette açık): `GET /api/kdv-durumu?ay=YYYY-AA[&mukellef_id=]` —
  büro geneli her mükellef bir satır ya da tek mükellef. Rakamlar yalnız onaylanan kayıtlardan, KDV dönemine göre (kapsam
  "yalniz_constat": programa doğrudan girilenler yok). Hesaplanan 391, indirilecek 191 (sorumlu sıfatıyla olanlar ayrı ve farka girmez:
  büro ödenmediyse 192'ye alıyor), sorumlu sıfatıyla ödenecek 360 KDV tevkifatı (T-26'nın ad kurallarıyla); fark = hesaplanan −
  indirilecek − önceki aydan devreden. Devreden zincirle: ilk ayda mizandaki 190 bakiyesi, yalnız mizan o ayın hemen öncesinde
  bitiyorsa; yoksa "bilinmiyor" (null, kesin değil — uydurulmaz). Ters kayıt kendi KDV döneminde sıfırlar. Onay bekleyen belge sayısı
  ("rakam eksik olabilir") ve ay kapalı mı. Her ayın toplamı iki yoldan (Python satırlardan, veritabanı jsonb'den); tutmazsa 500.
  Sayfa yok: K-50 d gereği arayüz elden geçirilirken (büro geneli "KDV durumu" sayfası); (3) e-posta / Excel Mehmet'in kararını bekliyor.
- **Sonuç:** pytest 513 + 8 atlandı (5 yeni), bozma 13/13. Uç dev sunucusunda sahte mükellefte gerçek istekle denendi (ekran işi yok).
- **Nasıl bakılır:** şimdilik yalnız uçtan: `/api/kdv-durumu?ay=2026-10` (giriş yapılmış tarayıcıda adres çubuğuna yazılabilir).

### T-17 b · Geç gelen fatura (21.11.2026)
- **Neydi (K-39, K-47):** önceki yıla ait alış faturası bu yıl kaydedilince program yalnız "önceki yıl faturası" uyarısı veriyordu;
  gideri 689'a almak ve KDV'nin indirim süresini izlemek müşavirin elindeydi — unutulursa önceki yılın gideri bu yılın giderine, süresi
  geçmiş KDV indirime girer. Müşavirin elle 689'a çevirdiği kayıt da satıcı için "689" kuralı öğretiyordu.
- **Ne yaptık:** `onay/gec_fatura.py` (saf kural): fiş yılı belge yılından sonraysa gider ve mal satırları 689'a, KDV 191'de kalır (en geç
  izleyen yılın aralık döneminde indirilir); KDV dönemi bunu aşarsa KDV de 689'a (KDVK 29/3); demirbaş satırına dokunulmaz ("geçmiş yıl
  için amortisman ayrılmaz"); mal satırı "kontrol edin" notuyla (Tuğçe teyit etti: T1). 689 alt hesabı plandan: müşavirin seçtiği →
  adında amacı geçen → genel "diğer olağandışı" → özel olmayan tek yaprak → "yeni hesap"; özel amaçlı yapraklar (ÖİV, finansman gider
  kısıtlaması, KKEG) kendiliğinden seçilmez. `onay/gec_api.py` önizleme ucu (kaydetmez, K-39 a). Onay ekranında tarih seçimi kaydı
  sonraki yıla taşıyınca satırlar düzeltme tablosuna kurala göre konur, nedenler yazılır; müşavir elle düzeltiyorsa üstüne yazılmaz,
  "Kurala göre yeniden kur" düğmesi çıkar. Kayıtta müşavirin 689 seçimi hatırlanır (göç 0020, yer eşlemesiyle), süresi geçmiş KDV
  191'de kalırsa açık uyarı (ekranda kayıttan önce, cevapta ve denetimde "sure_gecmis_kdv"). Bayrak `GEC_FATURA` (kapalı başlar,
  pakette açık). **Bayraksız düzeltme:** geç gelen alış faturasının kararından kural öğrenilmez (689 zamanlamadan gelir, hesabın
  niteliğinden değil; uygulanan kural da "yanlış" sayılmaz); cari eşlemesi yine öğrenilir.
- **Sonuç:** pytest 508 + 8 atlandı (8 yeni), vitest 172/172 (5 yeni), tip 0, build 0, bozma 22/22. Gerçek planda 689'un üç yaprağından genel
  olan (diğer olağandışı) seçilir; özel iletişim vergisi ve finansman gider kısıtlaması yaprakları seçilmez (testteki plan gerçeğin
  aynısı). Tarayıcıda sahte 2025 akaryakıt faturasında fiş tarihi 2026'ya (kasım; mükellefin ekimi kapalı) alınınca gider 689'a kuruldu, KDV 191'de kaldı, nedenler göründü; KDV dönemi 2027 ocağa alınınca KDV de 689'a geçti
  (`docs/ekran/2026-11-21-t17b-gec-fatura-satirlar.jpg`, `…-nedenler.jpg`).
- **Nasıl bakılır:** Onay kuyruğu → önceki yıla ait bir alış faturası → Dönem kutusunda fiş tarihini yeni yıla al → satırlar 689'la
  düzeltme tablosuna gelir; KDV dönemini iki yıl sonrasına alırsan KDV de 689'a.

### T-5 c · Tanınmayan PDF ekstrelerin bankaya göre sayımı (21.11.2026)
- **Neydi (K-29):** okunamayan PDF ekstreler iz bırakmıyordu; hangi bankanın PDF okuyucusunun önce yazılacağı tahminle seçilecekti (K-8).
- **Ne yaptık:** hiçbir okuyucunun tanımadığı ya da metin katmanı olmayan PDF yüklenince bankası tahmin edilir (`ekstre/pdf/banka_tahmini.py`:
  ilk sayfadaki bankası bilinen IBAN, yoksa ilk sayfanın üst 15 satırında banka adı; hareket açıklamasındaki karşı banka sayılmaz) ve
  `ekstre_pdf_taninmayan` tablosuna yazılır (göç 0019; aynı dosya bir kez, yeniden yükleme deneme olarak). Yükleme isteği hata döndürüp
  geri alındığı için sayım ve denetim satırı AYRI bağlantıda, büro bağlamıyla yazılır (onay kapısındaki ret sayımının deseni). Ölçüm
  panosunda yeni bölüm "Okunamayan PDF ekstreler": banka başına belge ve yükleme, en çok belgesi olan önce; mükellef ve dönem süzgeci.
  Yalnız `EKSTRE_OKUMA` ve `EKSTRE_PDF` açıkken (kapalıyken sayım yok, gövdede alan yok). Okuma davranışı değişmedi.
- **Sonuç:** pytest 500 + 8 atlandı (3 yeni), vitest 167/167 (1 yeni), tip 0, build 0, bozma 13/13. Gerçek örnek paketin iki PDF'i (Yapı
  Kredi) okunuyor; banka tahmini ikisinde de aynı bankayı buluyor (`veri/gercek/.../olcum/pdf_banka_t5c.py`). Gerçekte okunamayan PDF henüz
  yok: sayaç Tuğçe kullandıkça dolacak. Tarayıcıda sahte PDF'lerle (Garanti IBAN'lı iki kez, Akbank adlı, metinsiz) ölçüm sayfasında tablo:
  Akbank 1, Garanti BBVA 1 belge / 2 yükleme, taranmış 1 (`docs/ekran/2026-11-21-t5c-taninmayan-pdf.png`).
- **Nasıl bakılır:** Ölçüm sayfası → en altta "Okunamayan PDF ekstreler".

### T-21 c (2)(3) · Z raporu uyarıları (21.11.2026)
- **Neydi (K-40):** aynı gün hem Z raporu hem satış faturası olan günde iki öneri de sessizdi (aynı satış iki kez kaydedilebilir); tek
  fotoğrafta birden çok rapor çekilince program tek rapor sanıyordu.
- **Ne yaptık:** (2) `oneri/servis.py` `_ayni_gun_z_fatura`: Z raporunun ya da giden satış faturasının önerisi üretilirken aynı gün karşıtı
  varsa nedenine uyarı (güven −0,05); karşıtların onay bekleyen önerisine de aynı neden eklenir (`oneri/depo.py` `neden_ekle`: iki kez
  eklenmez, karar verilmiş öneriye dokunmaz) — hangisi önce gelirse gelsin iki öneride de uyarı. Tutar düşülmez (müşavirin cevabı:
  "fatura kesiyorsan fiş kesme", mükerrer risk mükellefte). Uyarı nedende kayıtlı: sayılabilir. (3) `zraporu/okuyucu.py`
  `birden_cok_rapor`: "Z NO" etiketi iki ya da daha çok satırda okunursa Z kontrollerine "Fotoğrafta tek rapor" uyarısı ("raporları tek
  tek çekin"); durumu değiştirmez, düzeltmede de kalır (okuma Z satırından geçer). Bayraksız (uyarı).
- **Sonuç:** pytest 497 + 8 atlandı (3 yeni), vitest 166/166 (2 yeni), tip 0, build 0, bozma 9/9. Tarayıcıda sahte mükellefte Z
  raporuyla aynı güne sahte satış faturası: önerinin nedenlerinde "Aynı gün (18.11.2026) hem Z raporu hem satış faturası var"
  (`docs/ekran/2026-11-21-t21c-ayni-gun-z-fatura.jpg`). Tek fotoğrafta iki rapor canlı denenemedi (bu bilgisayarda Türkçe görüntü modeli
  yok): sahte okumayla testte. Bu commit T-9 c'nin bir ekran testindeki eskimiş beklentiyi de düzeltir (kuyruk listesinde artık "Banka fişi").
- **Nasıl bakılır:** Z raporu yüklenen günün satış faturasının önerisi → nedenlerde uyarı; iki raporlu fotoğrafta Z ayrıntısının
  kontrollerinde "Fotoğrafta tek rapor".

### T-9 c ikinci kısım (4)(5) · Transfer (ertelendi) ve kapanış: ölçüm, POS düzeltmesi, bayraklar pakette (22.11.2026)
- **(4) Transferde öteki banka hesabı — yazılmadı (K-60):** gerçek defterde 3 ayda içinde 102 olan 108 fişte kendi hesapları arası
  doğrudan transfer 0; bankadan kasaya, kasadan başka bankaya 14 geçiş (büro kasaya yazıyor; (3)'ün kasa öğrenmesi karşılıyor). Eş hareket
  yolu 39, banka adı yolu 61 yanlış alarm verdi. Bugünkü davranış kalır (102 üst hesabı + neden, müşavir onayda seçer); gerçek transferi
  olan bir mükellef çıkınca o veriyle yazılır. Betikler `banka_transfer_olcum.py`, `banka_transfer_defter.py`.
- **(5) Kapanış ölçümü (gerçek paket, 638 hareket, uygulamanın kodu, gün gün; `banka_kapanis_olcum.py`):** ÖNCE (ikinci kısımdan önce)
  öneri 360, müşavire kalan 278, gerçeği bilinen önerilerde 259 doğru · 5 ana hesap doğru · 36 yanlış (%86,3); SONRA (fatura numarası +
  öğrenme belleği) öneri 492, müşavire kalan 146, 350 · 8 · 46 (%86,6). Ölçüm eski bir kusuru buldu (`banka_kapanis_inceleme.py`):
  motorun "POS" dediği 29 hareketin 26'sı para ÇIKIŞI (kredi kartı borcu ödemesi → defterde 309, POS gideri → 760), yüksek güvenle (0,90)
  POS tahsilatı deniyor, banka fişi 108'e yazıyordu. Mehmet "Evet, düzelt" → **POS yalnız girişte** (`eslestirme/motor.py` `_sinif`,
  motor v6): SONRA öneri 489, müşavire kalan 149, 362 doğru · 8 · 31 yanlış (%90,3); yüksek güvende 225 öneri, 193 doğru · 5 · 1 yanlış
  (%97,0; eskiden 19 yanlış). İkinci bulgu, sonraya: yalnız tutarla bağlanan 17 faturanın 9'unda defterdeki carinin adı faturanın karşı
  tarafına benzemiyor (orta güven, nedeni yazıyor).
- **Bayraklar pakette:** `compose.yaml`'a `BANKA_FATURA_NUMARASI`, `BANKA_ELLE_CARI`, `BANKA_KARSI_HESAP` (true). Paket ayrı adla kuruldu
  ve denendi (`docker compose -p constat-deneme up --build -d`): şema 25, bayraklar açık, sahte veriyle fatura numarayla bağlandı, POS
  girişi POS / kredi kartı ödemesi değil, elle hesap + yeni cari kodu + elle yeni cari 200, ikinci eşleştirmede öğrenilen hesap önerisi,
  banka fişleri hazır (betik scratchpad `paket_banka_dene.py`, ilk şifre kayıttan okundu, yazdırılmadı); sonra `down -v` ve denemenin
  aldığı tek yedek (yedekler/, sahte veri) silindi.
- **Sonuç:** pytest 571 + 8 atlandı (POS testi yeni), bozma 1/1 (POS koşulu kaldırılınca test kırmızı). Banka ikinci kısmı kapandı.

### T-9 c ikinci kısım (3) · Karşı hesabı öğrenme (22.11.2026)
- **Neydi (K-43, K-59):** fatura, cari ve beş tür dışındaki banka hareketi (maaş, ortaklar, kasa, kredi kartı borcu …) "yok" diye
  müşavire düşüyordu ve hesabı seçilemiyordu; (2)'deki öğrenme yalnız carili kararları bildiği için gerçek veride ortak / kasa hareketine
  cari önermişti (14 hareket).
- **Önce ölçüm (yazmadan):** planlanan yol gerçek pakette gün gün (`banka_karsi_hesap_olcum.py`): müşavirin kararları bellekteyken
  tanınmayan ve karşılığı bilinen 210 hareketin 104'üne öneri — 91 doğru · 3 ana hesabı doğru · 10 yanlış; ortak / kasa hareketine cari
  önerisi 0. Geçmiş defter tek başına (ilk ay) 13 öneri: 9 doğru · 2 ana hesabı doğru · 0 yanlış — büronun defter açıklaması
  bankanınkinden farklı; bütün defter satırları ile yalnız banka fişleri aynı sonucu verdi (K-43 b'nin sözü: banka fişleri alındı).
- **Ne yaptık:** bayrak `BANKA_KARSI_HESAP` (kapalı başlar; (2)'deki öğrenme de buna taşındı — bütün hesapları taşıyan bellek şart).
  Elle bağlamada "Hesap": planın yaprak hesapları (banka 102 ve cariler 120 / 320 dışında; ad plandan; `eslestirme/karsi_hesap.py`,
  fail-closed). Göç 0025: `defter_banka_izleri` (geçmiş defterin tutarlı banka fişlerindeki 102 dışı satırlar: hesap + temizlenmiş
  açıklama; `defter/banka_ogrenme.py`; bayraktan bağımsız, mükerrer yüklemede tamamlanır) ve eşleşmeye "hesap" türü (karşı hesap
  `cari_kodu` / `cari_adi` sütunlarında). Öğrenme belleği (`eslestirme/depo.py` `ogrenme_bellegi`): karar verilmiş cari ve hesaplar,
  faturalının carisi, geçmiş defterin izleri (defter bayrağıyla). Motor v5: öğrenilen hesabın kökü 120 / 320 ise "cari", değilse
  "hesap"; ortaklar ve kasa (100, 131, 231, 331, 431) "ortak_kasa" işaretiyle — önerilir, hiçbir zaman kendiliğinden yazılmaz (K-43 e);
  hepsi orta güven; en iyi eşleşmeyi iki hesap paylaşırsa öneri yok. Banka günü fişi seçilen karşı hesabı yazar. Ekranda HesapSecimi,
  satırda hesap, sonuç cümlesinde öğrenilen sayısı. Ölçülebilir: cevapta ve denetimde `ogrenilen`, `hesap`; defter yüklemesinde
  `yeni_banka_izi`.
- **Sonuç:** pytest 570 + 8 atlandı (8 yeni), vitest 201/201 (4 yeni), tip 0, build 0; bozma 34/34 (`bozma_t9c3.py`; ilk koşuda 2 bozma
  kaçtı — iki test gerçekten zayıftı: eşitlik testinde bellek metni temizlenmemişti, eşik zaten öneriyi kesiyordu; ekranda sahte sunucu
  "yalnız yaprak" sorgusuna bakmıyordu; ikisi düzeltildi, yeniden 2/2). Uygulamanın kendi koduyla gerçek veride (`banka_karsi_hesap_sonuc.py`):
  ölçümle birebir — 132 öneri: 91 doğru · 3 ana hesabı doğru · 10 yanlış · 28 bilinmiyor; ilk ay 13: 9 · 2 · 0 · 2; hepsi orta, 61'i
  ortak / kasa işaretli. Tarayıcıda sahte veriyle görüldü (`docs/ekran/2026-11-22-t9c3-hesap-*.png`): hesap listesi 19 (38 yaprağın
  102 / 120 / 320 dışındakiler), elle bağlama, sonra iki öneri (SGK hesabı; kasa işaretli).
- **Nasıl bakılır:** `.env`'de `BANKA_KARSI_HESAP=true` → Banka eşleştirme → Eşleşmeyenler → Elle bağla → Hesap → hesabı seç → Bağla;
  aynı kalıplı başka hareket varsa "Eşleştir"den sonra hesap önerisi gelir (kasa ve ortaklarda "program önerir, hiçbir zaman kendiliğinden
  yazmaz").

### T-9 c ikinci kısım (2) · Elle cari bağlama ve öğrenme (22.11.2026)
- **Neydi (K-28 a, K-59):** adı açıklamada geçmeyen banka hareketi bir cariye bağlanamıyordu ("cari" yalnız öneriydi); carisi
  seçilemeyen hareketten kayıt çıkmıyordu (ölçümde carili 292 hareketin 72'si). Seçim de öğrenilmiyordu.
- **Ne yaptık:** bayrak `BANKA_ELLE_CARI` (kapalı başlar). Elle bağlama panelinde "Cari": **Listeden seç** (Constat'ın bildiği bütün
  cariler: plan, geçmiş defter, onaylı faturadan öğrenilen, onay bekleyen faturadaki yeni cari, banka kararları — plan dışı olanın
  kaynağı rozette; hareketin yönündeki kök önce) ya da **Yeni cari aç** (ad + alıcı / satıcı; kodu sunucu mükellefin düzeniyle ve
  bilinen BÜTÜN kodların üstünden önerir, müşavir değiştirebilir; adı benzeyen bilinen cari "Bunu seç" ile gösterilir). Bağlamada
  fail-closed: listeden gelen kod bilinen bir cari olmalı (ad sunucudan), yeni kod 120 / 320 altında ve hiçbir bilinen kodla, planla
  çakışmamalı (409 `cari_kodu_baskasinda`, kimin olduğuyla). Öğrenme (`eslestirme/ogrenme.py`): müşavirin karar verdiği hareketler
  (elle bağlanan ya da onaylanan cari; onaylanan faturalının faturadaki carisi) bellektir; faturası ve adı geçen carisi bulunamayan
  harekette temizlenmiş açıklama ≥ 0,80 benziyor ve tek cari çıkıyorsa o cari, orta güvenle ("cari_ogrenildi"); eşitlikte öneri yok;
  adı geçen cari önce gelir. Fatura tarafı (`oneri/cari_bulucu.py`): banka kararlarındaki kodlar yeni fatura carisine verilmez; bankada
  elle açılan cari, adı unvana ≥ 0,85 benziyorsa faturada yeniden kullanılır ("cari_bankada" — firma ikinci cari açmaz). Banka günü
  fişi elle bağlanan yeni cariyi yazar. Ölçülebilir: eşleştirme cevabında ve denetimde `ogrenilen`; elle bağlamanın denetiminde
  `cari_kodu`, `yeni_cari`. Eşleştirme motoru 300 satırı geçmesin diye veri tipleri `eslestirme/model.py`'ye taşındı (davranış aynı).
- **Sonuç:** pytest 562 + 8 atlandı (11 yeni), vitest 197/197 (5 yeni), tip 0, build 0; bozma 43/43 (sunucu 29, ekran 14:
  `bozma_t9c2_elle.py`, `bozma_t9c2_elle_ekran.py`). Gerçek pakette (uygulamanın kendi koduyla, zaman ayrımlı; betik
  `veri/gercek/tugce-ornek-paket/olcum/banka_elle_cari_olcum.py` ve `…_inceleme*.py`): K-59 ölçümü aynen çıktı (adı geçmeyen 72 carili
  harekette 31 doğru · 1 yanlış · 40 öneri yok). 🔴 Motorun tamamıyla gün gün: öğrenme yolu 46 öneri verdi — 22 doğru cari, 1 yanlış
  cari, **14 hareketin gerçek hesabı cari değil** (8 ortaklara borçlar 331, 4 ortaklardan alacaklar 131, 2 kasa), 9 defterde yok; öteki
  592 sonuç değişmedi. Neden: bellekte yalnız carili kararlar var; aynı açıklama kalıbı büroda bazen ortak / kasa hesabına yazılıyor.
  Bellekte kararı bilinen BÜTÜN hareketler (ortaklar, kasa dahil) olsaydı ve en iyi eşleşme cari değilse öneri verilmeseydi: 22 doğru ·
  1 yanlış cari · 0 cari değil · 3 bilinmiyor · 20 öneri yok (simülasyon). O bellek K-43'ün (karşı hesabı öğrenme: geçmiş defterin
  satırları + müşavirin her hesap seçimi) işi: **öğrenme 3. adım gelmeden pakette açılmaz**; elle bağlama tek başına güvenli.
  Tarayıcıda sahte veriyle görüldü: öğrenilen öneri, yeni cari kodu, kararlar (`docs/ekran/2026-11-22-t9c2-elle-cari-*.png`).
- **Nasıl bakılır:** `.env`'de `BANKA_ELLE_CARI=true` → mükellef sayfası → Banka eşleştirme → Eşleşmeyenler → Elle bağla → Cari →
  Listeden seç ya da Yeni cari aç → Kod öner → Bağla; aynı kalıplı başka hareket varsa "Eşleştir"den sonra cari önerisi gelir.

### T-9 c ikinci kısım (1) · Açıklamadaki fatura numarası (22.11.2026)
- **Neydi (K-28 b):** eşleştirme tutara, tarihe ve ada bakıyordu; aynı tutarda iki fatura olunca seçemiyor, bir faturayı iki hareket
  isteyince ikisini de insana bırakıyordu — açıklamada faturanın numarası yazsa bile.
- **Önce ölçüm (K-28: işe başlarken):** Parity okundu (`eslesme.py`, `talimat/eslestirme.py`: tek aday, paylaşılan, tutmayan alan
  — ilkeler Constat'ta zaten var; açıklamadan numara okuma ve seçim öğrenme Parity'de yok). Gerçek pakette (638 hareket, 510'u
  defterdeki karşı satırla eşlendi) 33 harekette fatura numarası var; paketteki faturalar yalnız bir ay (31.08–30.09, hareketler üç ay):
  3'ü pakettekiyle tuttu (2'sini motor zaten bağlıyordu, 1'i "paylaşılan" diye insana düşüyordu), 30'unun yılı 2026 — büyük olasılıkla
  paketten önceki ayların faturaları. Bütün faturalar yüklüyken en çok ~33 hareket (%5). Betik `veri/gercek/tugce-ornek-paket/olcum/
  banka_ikinci_olcum.py`. Aynı ölçümün öteki bulguları (elle cari, karşı hesap, eşik) DURUM'da ve K-59'da.
- **Ne yaptık:** `eslestirme/motor.py` v3 `_numarayla`: açıklama + detayda bitişik e-fatura numarası (3 harf / rakam + yıl + 9 rakam)
  TAM geçen, yönü uyan, karşı tarafı (VKN ya da ad) metinde geçen TEK fatura; tutar tutuyorsa güçlü (%95), tutmuyorsa orta (%75,
  `fatura_no_tutar_farkli`: kısmi ödeme olabilir); pencere bir yıl önce – bir ay sonra. Numarayla alınan fatura başka hareketin tutar
  adayı olmaz; aynı faturayı iki hareket numarayla isterse ikisi de insana. 🔴 Numara tek başına yetmez (küçük firmalar aynı ön ekle
  fatura keser): aynı numara iki firmadaysa açıklamada adı geçen ayırır, ikisinin adı da geçiyorsa seçilmez. Bayrak
  `BANKA_FATURA_NUMARASI` kapalı başlar (pakete T-9 c ikinci kısmın sonunda eklenecek, paket denemesiyle). Ölçülebilir: eşleştirme
  cevabında ve denetim kaydında `numarayla` sayısı. Ekranda iki yeni neden cümlesi (TR / EN). `_taraf_nedeni` metin alacak biçimde
  genişletildi (eski kurallar yalnız açıklamayı verir: davranış aynı).
- **Sonuç:** pytest 551 + 8 atlandı (6 yeni), vitest 192/192, tip 0, build 0, bozma 11/11 (`bozma_t9c2_numara.py`). Gerçek pakette kural açıkken:
  1 hareket numarayla doğru faturaya (defterdeki karşı hesap faturanın carisi), 3 hareketin "yok" önerisi ipucusuz kaldı (defterde
  üçü de o faturanın carisi değil: yanlış bağlama yok). Tarayıcıda sahte veriyle görüldü (`docs/ekran/2026-11-22-t9c2-fatura-numarasi.jpg`).
- **Nasıl bakılır:** `.env`'de `BANKA_FATURA_NUMARASI=true` → mükellef sayfası → Banka eşleştirme → Eşleştir: açıklamasında fatura
  numarası ve karşı tarafın adı geçen hareket o faturaya bağlanır, nedenlerde "Açıklamada faturanın numarası geçiyor".

### T-9 c ilk kısım · Banka günü fişi (21.11.2026)
- **Neydi (K-27):** banka eşleşmesi onaylansa da kayda dönmüyordu; müşavir banka hareketlerini muhasebe programına yine elle giriyordu
  (örnek pakette 3 ekstrede 638 hareket; büro bunları günlük toplu fişle yazıyor: 632'si aynı düzende).
- **Ne yaptık:** `eslestirme/fis.py`: eşleşmesi onaylanmış ya da elle bağlanmış hareketler (fatura, cari, POS, banka gideri, transfer;
  "yok" girmez) banka hesabı (102) ve gün başına toplanır, her gün bir belge olur (göç 0018: `belgeler.tur` 'banka'; ETTN yerine
  "BANKA:<hesap>:<gün>" — aynı gün ikinci belge olmaz). Faturalı hareketin carisi faturanın onaylı kaydından (yoksa önerisinden) okunur.
  `oneri/banka.py`: her hareket iki satır (giriş: borç 102 / alacak karşı hesap; çıkış tersi); POS 108'in "pos" yaprağı, banka gideri
  780'in "banka / komisyon / masraf" yaprağı (örnek defterde büro masrafı 780'e yazıyor), transfer 102 üst hesabı + neden (öteki hesap
  bilinmiyor), carisi bulunamayan hareket 120 / 320 üst hesabı + neden (cari uydurulmaz); güven en çok orta (banka kaydı onaysız
  yazılmaz). Uç `POST …/banka-fisleri` ("Banka fişi önerilerini hazırla"): kaç gün, kaç hareket, kaç öneri; onaylı fişi olan güne
  dokunulmaz ve sayılır; 102 hesabı seçilmemiş ekstrenin hareketleri sayılır. Öneri onay kuyruğuna düşer ("Banka fişi"; "Belgeyi göster"
  fişe giren hareketleri listeler), onaylanınca Luca dosyasına "Banka <hesap> · <banka>" açıklamasıyla girer (belge türü kodu
  bilinmiyor: boş bırakıldı, Tuğçe'ye soru L4). Bayrak `BANKA_FISI` kapalı başlar (pakette açık). Yolda bulunan hata: T-17 kapalıyken onay
  kuyruğu öğelerinden belge türü de atılıyordu (kayıt türüyle aynı ad: "tur") — ekran Z raporunu ve banka fişini fatura sanabiliyordu;
  düzeltildi (yalnız kayıt türü atılır).
- **Sonuç:** pytest 494 + 8 atlandı (4 yeni), vitest 164/164 (2 yeni), tip 0, build 0, bozma 16/16. K-27 gereği önce sahte veriyle:
  ödeme günü fişi satıcının carisi / banka, banka gideri 780, POS yatışı banka / 108; onaylanan günün fişi yeniden hazırlamada değişmedi.
  Tarayıcıda sahte mükellefle görüldü (`docs/ekran/2026-11-21-t9c-*.jpg`): "1 günün 1 hareketi fişe girdi"; kuyrukta "Banka fişi", satırlar
  cari / banka, "Belgeyi göster" hareketi listeledi (denemede görülen iki kusur — listede tutar 0,00 ve "Giden" — düzeltildi: tutar fişin
  toplamı, yön yerine "Banka fişi").
  Gerçek veriyle ölçülmedi (ikinci kısımda K-43 ile birlikte: büronun günlük banka fişleriyle karşılaştırma).
- **Kalan (ikinci kısım):** elle cari bağlama ("cari seç", "yeni cari aç", seçimin öğrenilmesi); açıklamadaki fatura numarasından
  eşleştirme; K-43 (maaş, kredi kartı, kredi, çek, kasa … karşı hesabı geçmiş defterdeki banka fişlerinden; ortaklar ve kasa kendiliğinden
  yazılmaz); gerçek veriyle ölçüm; transferde öteki 102 hesabını bulma.
- **Nasıl bakılır:** Mükellef sayfası → Banka eşleştirme → önerileri onayla → "Banka fişi önerilerini hazırla" → Onay kuyruğu: "Banka
  fişi" öğeleri; "Belgeyi göster" o günün hareketlerini listeler.

### T-23 · İade faturası (21.11.2026)
- **Neydi (K-30 a):** iade faturası "uygulanamaz" diye müşavire düşüyordu; kaydı normal faturanın düz tersi değil ama kalıbı belli
  (örnek defterde satıştan iade 3, alıştan iade 8 fiş).
- **Ne yaptık:** `oneri/iade.py`. Satıştan iade (bize gelen iade faturası; müşteri faturada satıcı görünür): borç 610'un KDV oranı
  kırılımı (adında "%20"; "%1" "%10"a düşmez), borç 191'in "iade" kırılımı ("satış iadesi indirilecek KDV"), alacak müşterinin carisi
  (120). Alıştan iade (bizim kestiğimiz): borç satıcının carisi (320; satıcılarda yoksa alıcı olarak izlenen 120'deki tam eşleşme),
  alacak 153'ün "iade" kırılımı ("alıştan iade") ve 391'in "ilave edilecek" kırılımı. Hesaplar planın adlarından (geçmiş defterle
  tamamlanmış plan, T-24); kırılım yoksa yakın hesap ve neden, güven düşer. İade önerisi en çok 0,80 güven (onay şart). İade edilen
  faturanın numarası ve tarihi (UBL BillingReference) artık okunuyor: nedende ve belge ayrıntısında görünür. Çok oranlı iade oran oran.
  Tevkifatlı iade (TEVKIFATIADE) v1'de yine uygulanamaz. Bayrak `IADE_ONERISI` kapalı başlar (pakette açık).
- **Sonuç:** pytest 490 + 8 atlandı (6 yeni), vitest 162/162 (2 yeni), tip 0, build 0, bozma 13/13. **Gerçek veride**
  (`iade_bak_t23.py`, yalnız sayı ve hesap kodu): paketteki 3 iade faturasının (1 satıştan, 2 alıştan iade) 3'ünde de önerinin bütün
  satırları büronun fişiyle hesap koduna ve tutarına kadar aynı (geçmiş defterli ve geçmişsiz); hepsinde iade edilen fatura okundu. Tarayıcıda sahte müşteri iadesiyle görüldü (`docs/ekran/2026-11-21-t23-iade-onerisi.jpg`).
- **Kalan:** tevkifatlı iade (örnek yok); iade edilen faturanın Constat'taki belgesine bağlantı (bugün numara ve tarih gösteriliyor).
- **Nasıl bakılır:** Mükellef sayfası → Belgeler → türü "IADE" olan fatura → ayrıntıda "İade edilen fatura"; Önerilen kayıt: kaynak
  "İade kalıbı", nedenlerde satıştan / alıştan iade ve iade edilen fatura.

### T-16 b + T-16 c · Dövizli fatura yöntemi ve kur girişi (21.11.2026)
- **Neydi (K-37, K-41):** dövizli faturada her tutar ayrı ayrı kurla çevriliyordu; faturanın döviz yuvarlaması kurla büyüyor, TL'de KDV ≠
  matrah × oran ve tevkifat ≠ KDV × oran oluyordu (örnek paketin tek dövizli faturasında büronun fişinden KDV'de +4, tevkifatta −22,
  matrahta −26 kuruş). Faturada kur yoksa öneri hiç üretilmiyordu, müşavirin kur yazacağı yer yoktu. Ayrıca eski yol tevkifat satırlarını
  (`tevkifatlar`) çevirmiyordu: dövizli tevkifatlı faturada T-26'nın tablosu döviz tutarıyla karşılaştırıyordu.
- **Ne yaptık:** `oneri/doviz.py`. (a) Tek KDV oranlı faturada TL tutarlar ödenecekten geriye: cari = ödenecek × kur; matrah = cari ÷ (1 +
  oran × (1 − tevkifat oranı)); KDV = matrah × oran; tevkifat = KDV × tevkifat oranı; kalan kuruş matraha ve nedeni. (b) Birden çok KDV
  oranı, KDV dışı vergi, iskonto, ek ücret, kısmi ya da çok oranlı tevkifat varsa eski yol kalır ve nedeni ("Faturada birden çok KDV oranı
  var: tutarlar ayrı ayrı kurla çevrildi"); eski yolda tevkifat satırları da TL'ye çevrilir (kuruş farkı toplamla tutturulur). Motorun
  dövizli adımı `doviz.oneri_icin`'e taşındı (motor kısaldı). (c) Kur girişi (K-41): faturada kullanılabilir kur yoksa belgenin önerisinin
  altında kur kutusu ("1 USD = ? TL", fatura tarihinden bir gün önceki Merkez Bankası döviz alış kuru; isteğe bağlı tarih; internetten
  çekilmez); kur ayrı saklanır (göç 0017, `belgeler.elle_kur`; okunan fatura değişmez), öneri o kurla K-37 yoluyla yeniden üretilir,
  nedeni "müşavirin girdiği kur", denetim kaydı (`belge_kur`); faturanın kuru varsa (409 kur_var), TL belgede (400), onaylı kayıtta
  (409 kayit_var) ve bayrak kapalıyken (404) reddedilir. Ayrı bayrak yok: DOVIZLI_ONERI'nin arkasında (o da kapalı başlar).
- **Sonuç:** pytest 484 + 8 atlandı (8 yeni, 1 test K-37'ye göre güncellendi: tek oranlı bozuk belgede artık geriye yol), vitest 160/160
  (3 yeni), tip 0, build 0, bozma 19/19. **Gerçek veride** (`doviz_motor_t16b.py`, yalnız farklar): paketin dövizli faturası K-37 yoluna
  girdi, kalan kuruş 0; tevkifat tablosu (T-26) açıkken önerinin bütün satırları büronun fişiyle hesap koduna ve tutarına kadar aynı;
  tablo kapalıyken KDV, tevkifat ve cari aynı, yalnız matrahın hesabı farklı (tevkifat matrahı 740 yerine 153 — T-26'nın işi).
  Tarayıcıda: kur kutusu ve "kurla öneri üret" ekran testinde (KurGirisi.test.tsx); canlı denemede sahte kursuz dolar faturasıyla görüldü (`docs/ekran/2026-11-21-t16c-*.jpg`: kur yazılınca öneri geldi, KDV = matrah × oran).
- **Kalan:** Tuğçe'den iki üç dövizli fatura ve fişi (D4) — tutarsa dövizli önerinin güveni yükseltilir (K-37 c); kurun hangi gün
  kurundan girildiğinin denetimi (bugün müşavirin sorumluluğunda, tarih isteğe bağlı).
- **Nasıl bakılır:** Mükellef sayfası → Belgeler → kursuz dövizli fatura → Önerilen kayıt: "Faturada kur yok" kutusu; kuru yaz → öneri
  gelir, nedenlerde "müşavirin girdiği kur". Kurlu tek oranlı dövizli faturada nedenlerde "ödenecek tutardan geriye kuruldu".

### T-29 · Sabit kıymet değerlendirmesi (21.11.2026)
- **Neydi (K-49; Tuğçe'nin e-postası 2–8. bölüm):** demirbaş / taşıt / makine kelimesine düşen her kalem tutarına bakılmadan 255 / 254 /
  253'e öneriliyordu: 300 TL'lik sandalye de sabit kıymet. Yıl sınırı, kanundaki şartlar ve faydalı ömür yoktu.
- **Ne yaptık:** `oneri/sabit_kiymet.py`. (a) Yıllık sınır tablosu ayar (`SABIT_KIYMET_SINIRLARI`, varsayılan 2026:12000 — resmî metinden,
  K-49); faturanın yılına göre okunur; yılın tutarı ayarda yoksa tutar kontrolü yapılmaz, sınır uydurulmaz, neden söylenir; bozuk ayarla
  uygulama açılmaz. (b) Aday: kalem demirbaş / taşıt / makine kelimesine düşmüş ve mükellef o malı satmıyor (T-28 önce bakar: bilgisayar
  satan firmanın bilgisayarı maldır, değerlendirilmez). (c) Tutar yalnız demirbaşta: kalemin KDV hariç payı (belge iskontosu dağıtılmış)
  sınırın altındaysa gider — "doğrudan gider yazılabilir", 770'in (7/B'de 794) adında "küçük demirbaş" / "gider yazılabilen" geçen yaprağı
  (Tuğçe'nin cevabı), yoksa üst hesap "yeni hesap"; birim tutar altında ama kalem toplamı üstündeyse sabit kıymet, "takım değilse gider
  yazılabilir" notuyla (VUK 313: bütünlük arz edenlerde had topluca); makine ve taşıtta alt sınır yok. (d) Onay ekranında üç soru (bir yıldan
  uzun kullanım; ayrı varlık / yedek parça-bakım / değer artırıcı; kullanıma hazır): cevaba göre hesap söylenir (sabit kıymet, gider, bakım
  gideri, 258 yapılmakta olan yatırım), "Bu hesapla düzelt" düzeltme tablosunu o hesapla açar; müşavir yine Kaydet der. (e) Sabit kıymet
  önerisi en çok 0,80 güven (hiçbir zaman yüksek). (f) Resmî faydalı ömür listesinden yaygın kalemler (bilgisayar 4.1: 4 yıl %25; mobilya
  3.1: 5 yıl %20; otomobil 6.1: 5 yıl %20; kamyonet 6.3: 4 yıl %25 …; kamyon gibi iki sıraya girebilen kalemde yazılmaz). Bayrak
  `SABIT_KIYMET` kapalı başlar (pakette açık).
- **Sonuç:** pytest 475 + 8 atlandı (8 yeni), vitest 157/157 (3 yeni), tip 0, build 0, bozma 18/18. **Gerçek veride** (67 gelen fatura):
  sabit kıymet / demirbaş nedeni üretilen öneri 0, değişen öneri 0 — örnek firmanın üç aylık defterinde sabit kıymet alışı yok, kalemi
  demirbaş / taşıt / makine kelimesine düşen fatura da yok (K-49 ölçümüyle aynı); kural gerçek veriyle sınanamadı, sahte veriyle yazıldı.
  Tarayıcıda (`docs/ekran/2026-11-21-t29-*.jpg`) sahte faturalarla: 2 sandalye 3.000 TL → gider, "doğrudan gider yazılabilir"; dizüstü
  bilgisayar 30.000 TL → 255, güven orta, onay ekranında üç soru; "kullanıma hazır değil" seçilince 258 ile düzeltme tablosu açıldı.
- **Kalan:** gerçek sabit kıymet faturası ve fişiyle ölçüm (D1); S3 (sabit kıymet kaydından ne kastediliyor: kart / amortisman tablosu
  programın işi); cevapların denetim kaydına ayrıca yazılması (bugün seçilen hesap düzeltilmiş satırda kalır).
- **Nasıl bakılır:** Onay kuyruğu → demirbaş, taşıt ya da makine alışı: nedenlerde sınır ve tutar; sabit kıymet önerisinde altta üç soru,
  cevaplayınca hesap ve "Bu hesapla düzelt".

### T-28 · Sektöre göre sınıflandırma (21.11.2026)
- **Neydi (K-48; Tuğçe'nin e-postası 19.11, 1. ve 9. bölüm):** aynı alış bir firmada mal, başkasında gider ya da demirbaş olabilir.
  Program kalemin kelimesine bakıyordu ("bilgisayar" her firmada demirbaş); sektöre yalnız tanınmayan kalemde, yalnız ticaret için
  bakıyordu; kartta tek NACE kodu vardı.
- **Ne yaptık:** (a) kartta ana koda ek en çok 10 yan faaliyet kodu (göç 0016; `POST …/faaliyet`; her kod listede olmalı; değişince
  onay bekleyen öneriler yeniden üretilir, denetim kaydı; ekranda kartın "Yan faaliyet" satırı ve düzenleyicisi). (b) `oneri/sektor.py`:
  faaliyet kelimeleri ana ve yan kodların NACE tanımlarından ve meslek adlarından (kalıp kelimeler atılır, sondaki ekler atılır:
  "bilgisayarların" = "bilgisayar", "ekmeklik" = "ekmek"); kalem bu kelimelerle örtüşüyorsa kelime kategorisinden önce mal: ticaret 153,
  imalat 150, hizmet 740. Gevşek eşleşmeye iki fren: üç-dört harfli gövde yalnız eşitlikte ("kara" taşıtı "kargo"yu yakalamaz);
  kalem bir kelime kategorisine düştüyse örtüşen kelime o kategoriyi tetikleyen kelime olmalı (akaryakıtçıda "taşıt bakım hizmeti" bakım
  gideri kalır; bilgisayarcıda "bilgisayar" mal olur). Demirbaş / taşıt / makine yalnız ticarette mal: üreten ya da hizmet veren
  firmanın makinesi sabit kıymet adayıdır (K-49 b, T-29'a hazırlık). (c) Tanınmayan kalemde sektörün varsayılanı: imalat 150, hizmet
  740 (T-22 b / K-42 bu işle kapandı); ticaret bugünkü gibi 153, öteki sektörler 770. Öneri kaynağı "Faaliyet konusundan" /
  "Sektörün varsayılanı" (ölçüm panosunda ayrı satır); iki neden, güvene etkisi −0,10 ve −0,25. (d) Bayrak `SEKTOR_SINIFLANDIRMA`
  kapalı başlar (tek komut paketinde açık): kapalıyken öneri eskisi gibi, kartta yan kod yok, uç 404.
- **Sonuç:** pytest 467 + 8 atlandı (10 yeni), vitest 154/154, tip 0, build 0, bozma 19/19. **Gerçek veride** (salt okuma; açık mizan +
  örnek paket, 67 gelen fatura, ana hesabın kökü büronunkiyle aynı mı): geçmişsiz 52 / 67 hem bayrak kapalıyken hem açıkken, geçmişli
  61 / 67 ikisinde de — değişen öneri 0, bozulan 0. K-48'deki 47 / 67 o günden beri 52'ye çıkmıştı (T-26: tevkifatlı alışın matrahı
  büronun hesabına). Örnek firma ticaret firması ve gerçek NACE kodu bilinmiyor: dört vekil kodla denendi (satış kalemleriyle en çok
  örtüşen ticaret kodu, uzmanlaşmamış gıda toptancılığı …); kalemleri NACE tanımlarındaki kelimelerle örtüşmediği ve ticarette
  varsayılan zaten 153 olduğu için sonuç değişmedi. Asıl kazanç imalat / hizmet firmalarında ve malı NACE tanımında adıyla geçen
  firmalarda beklenir: Tuğçe'den hizmet firması (D2) ve çok kodlu mükellef (D3) örnekleri bekleniyor; firmanın NACE kodu soru listesine
  eklendi (S7). Ayrıca ölçüldü (uygulanmadı): faaliyet konusu firmanın KENDİ satış kalemlerinden çıkarılsa — 153'e yazılan 128 alış
  kaleminin 102'si satışlarla örtüşüyor ama yeniden faturalanan nakliye (14 kalem), hizmet (5), kira ve iletişim giderleri de örtüşüyor;
  ticarette varsayılan zaten 153 olduğu için kazanç yok, yanlış pozitif var. Tarayıcıda (`docs/ekran/2026-11-21-t28-*.jpg`): sahte
  bilgisayar faturası önce demirbaş (255) önerildi; kartta ana faaliyet bilgisayar perakende ticareti seçilip kaydedilince "onay bekleyen
  3 öneri yeni bilgiyle yeniden üretildi" yazdı, öneri ticari mal (153.01.001), kaynağı "Faaliyet konusundan", nedeni açık.
- **Kalan:** gerçek hizmet / imalat firmasıyla ölçüm (D2), çok kodlu mükellef örneği (D3); geçmişsiz isabet hâlâ %78 — dil modeli
  K-30 b'deki yolla ancak Mehmet'in açık onayıyla.
- **Nasıl bakılır:** Mükellef sayfası → Mükellef kartı → "Yan faaliyet" → "Faaliyet kodlarını düzenle": ana kodu ve yan kodları seç,
  Kaydet. Sonra Belgeler → bir alış faturası → Önerilen kayıt: kaynak "Faaliyet konusundan" ya da "Sektörün varsayılanı", nedeni altta.

### T-27 b · KDV dışı vergilerde öğrenme (22.11.2026)
- **Neydi (K-38 c, K-62):** T-27'de yalnız özel iletişim vergisi ayrı satıra gidiyordu (adlardan 689 kırılımına); öteki KDV dışı vergiler ana
  gider satırına katılıyordu. Gerçek örnekte büro elektrik tüketim vergisini ve yıllık kullanım ücretini ana satıra katmıyor, adında "vergi"
  yazmayan ayrı bir 770 alt hesabına yazıyor: program iki vergi satırının ikisini de büronunkinden farklı yazıyordu (birinde ana satır
  ticari mal hesabıydı). Müşavirin bir vergiyi başka hesaba taşıması öğrenilmiyordu.
- **Ne yaptık:** (1) `oneri/vergi_ogrenme.py`: onaylanan KDV dışı vergili alış kayıtlarından TÜR BAŞINA "vergi türü → hesap" — ayrı tablo
  yok (kayıtlar okunur), son karar kazanır, ters çevrilen düşer, geç gelen faturadan öğrenilmez. Kayıttan okuma: türün tutarı kadar borç
  yazılmış tek hesap → o hesap; türlerin toplamı tek hesapta → hepsi; matrah + vergiler tek hesapta → "ana" (ayrı satır yok; ÖİV için
  öğrenilmez — kanun gider yazılmasını yasaklar); belirsizde hiçbiri. (2) Öneride tür başına (Mehmet: "Tür başına"; `vergiler.ayri_satirlar`):
  öğrenilen tür ayrı satırda öğrenilen hesaba, nedeni "… ayrı satırda, onayınızdan öğrenilen hesaba"; öğrenilmemiş ÖİV bugünkü gibi adlardan;
  öteki vergiler ana satıra; bir türün hesabı öteki türe önerilmez. (3) Onayda cevapta ve denetimde "vergi"; düzeltmede onay bekleyen KDV
  dışı vergili öneriler hemen yenilenir — tevkifat öğrenmesiyle TEK yenileme (`onay/api.py` `_ogrenme_sonrasi`, `yenile` yalniz_vergili).
  (4) Ekran: neden cümlesi, onay bildiriminde öğrenilen vergi hesabı, yenileme cümlesi genel ("Bekleyen N öneri buna göre yenilendi").
  Bayrak `VERGI_OGRENME` kapalı başlar, pakette açık.
- **Sonuç:** pytest 597 + 8 atlandı (yeni 9: saf 4, uç 5), vitest 208/208 (yeni 2), tip 0, build 0, bozma 19/19 ilk koşuda (8 saf kural, 9 uç — ikisi T-26 b'nin onay ucunda birleşen yolları —, 2 ekran); gerçek veride büronun fişi bulunan 2 faturada ÖİV bugün de doğru, elektrik tüketim vergisi ve kullanım ücreti büroda ayrı bir 770 alt hesabında, öneride ana satırdaydı (2/2 farklı) — her tür bir düzeltmeden sonra doğru gelir; iki tür birer kez geçtiği için kazanç bu pakette zaman ayrımlı ölçülemedi, deneme verisiyle sınandı; tarayıcıda denendi (ekrandan düzeltme → ikinci elektrik faturası hemen ayrı vergi satırıyla, "onayınızdan öğrenilen hesaba"; telefon faturasında öğrenilmemiş kullanım ücreti ana satırda kaldı); paket ayrı adla kurulup denendi (şema 26; düzeltmeden sonra ikinci faturada vergi ayrı satırda), sonra silindi.
- **Sınır:** (a) öğrenmenin kazancı gerçek veride ölçülemedi (örnek az); (b) vergi başka bir tutarla birleşik ya da bölünmüş yazılırsa
  öğrenilmez; (c) yalnız alış faturası (satışta KDV dışı vergi ayrı yazılmıyor); (d) geçmiş defterden öğrenilmez (fişte vergi türü yok);
  (e) "vergi türü → hesap" tablosunun ekranı arayüz işinde.
- **Nasıl bakılır:** Onay kuyruğu → elektrik tüketim vergili bir alış faturası → Düzelt: vergiyi ayrı satırda istenen hesaba yaz → Kaydet:
  bildirimde "KDV dışı vergi hesabı öğrenildi"; aynı türden öteki faturada vergi ayrı satırda, nedeni "onayınızdan öğrenilen hesaba".

### T-27 · Özel iletişim vergisi ayrı satırda (21.11.2026)
- **Neydi (K-38):** Alış faturasındaki özel iletişim vergisi (e-fatura vergi kodu 4080 / 4081) öteki KDV dışı vergilerle birlikte ana
  gider satırına ekleniyordu. Kanun gider kaydını yasaklıyor (6802 sayılı Gider Vergileri Kanunu md. 39: "gelir ve kurumlar vergisi
  uygulamasında gider kaydedilmez"); büro bu tutarı ayrı satırda 689'un "özel iletişim vergisi" kırılımına yazıyor. Ayrıca program 4081
  koduna yanlışlıkla "Telsiz ücreti" diyordu.
- **Ne yaptık:** `oneri/vergiler.py`: ÖİV tutarı belgenin vergi alt toplamlarından (4080, 4081); hesap 689 altında adında "özel iletişim"
  (ya da "ÖİV") geçen yaprak, en çok kullanılan; yoksa 689 üst hesabı "yeni hesap" ve neden (güven −0,10); plan yoksa standart 689. Motor
  ÖİV'yi ana satıra eklemez, ayrı satır yazar; öteki KDV dışı vergiler (kullanım ücreti 8006, elektrik tüketim vergisi 4071 …) bugünkü
  gibi ana satıra. `efatura/kodlar.py`: 4081 "Özel iletişim vergisi (5035 sayılı Kanun)" (vergi türü kod listelerinde 4080 ve 4081 özel
  iletişim vergisi; ikincil kaynaklardan doğrulandı, GİB'in güncel UBL-TR kod listesi kılavuzu ayrıca açılmadı). Ekran: iki neden (TR /
  EN). Bayraksız: yanlış kaydın düzeltmesi (T-25 gibi).
- **Sonuç:** pytest 457 + 8 atlandı (3 yeni), vitest 153/153, tip 0, build 0, bozma 7/7 (6 sunucu, 1 ekran; ilk koşuda bir bozma
  testten kaçıyordu — güven düşüşü ETKI tablosunun kendisiyle karşılaştırılıyordu, döngüseldi; test sabit değerle güçlendirildi).
  **Gerçek veride** (salt okuma; bütün hesaplı mizan + geçmiş defter): KDV dışı vergili 3 gelen fatura (vergi türleri 4080, 4081, 8006,
  4071); 2'si ÖİV'li, birinin fişi pakette — önerinin 689 satırı büronun fişindekiyle kod ve tutarıyla aynı (689.01.003), büronun 689
  tutarı = faturanın ÖİV'si. Aynı faturanın önerisi dengesiz: ödenecek tutarda vergi toplamlarına girmeyen bir kalem var (belge zinciri
  farkı öneri farkına eşit; T-4 b'den beri bilinen tek dengesiz fatura, ÖİV ayrımıyla ilgisi yok). Tarayıcıda sahte telefon faturasıyla
  görüldü (`docs/ekran/2026-11-21-t27-oiv-ayri-satir.jpg`): telefon gideri 1.000 + kullanım ücreti 20, ÖİV 100 ayrı satırda 689.01.003.
  **Kalan:** müşavir bir vergi türünü başka hesaba taşırsa programın bunu öğrenmesi (K-38 c, T-27 b).
- **Nasıl bakılır:** Mükellef sayfası → Belgeler → ÖİV'li bir telefon / internet faturası → Önerilen kayıt: ÖİV ayrı satırda 689'un
  "özel iletişim vergisi" hesabında, nedenlerde "gider değil".

### T-26 b · Tevkifat tablosunun öğrenilmesi (22.11.2026)
- **Neydi (K-36 a, d; K-61):** T-26'da tevkifat tablosu yalnız hesap ADLARINDAN çıkıyordu. Müşavirin tevkifatlı öneride yaptığı 360 ve
  "sorumlu sıfatıyla" düzeltmesi öğrenilmiyordu (yalnız matrah, karşı taraf başına kural adayı olarak), geçmiş defterin tevkifatlı
  fişlerinden de bir şey öğrenilmiyordu. Adına "5/10", "tevkif", "sorumlu" yazmayan büroda tablo boş kalıyor, müşavir her tevkifatlı
  faturada aynı düzeltmeyi yapıyordu; ölçümde bu durumda tevkifatsız alışların KDV'si de "sorumlu" hesabına kayıyordu (59'da 57, sessiz).
- **Ne yaptık:** (1) *Geçmiş defterden* (`defter/tevkifat_ogrenme.py`, göç 0026 `defter_tevkifat_izleri`): tutarlı tevkifatlı fişler, ada
  bakmadan — alış: alacakta tek 360, borçta en az iki farklı 191 kodu, alacakta 320; oran satır satır tevkifat ÷ (olağan + tevkifat) =
  N/10 (kalem kalem bölünmüş fiş dahil); KDV oranı fişin matrahından; 191'siz ya da iki 360'lı fiş (stopaj) alınmaz. Satış: 120, 136 = 392,
  391, 600. Fiş başına iz (aynı fiş bir kez; izler bayraktan bağımsız, mükerrerde de); okurken aynı tevkifat türünde en çok fişte görülen
  hesap, eşitlikte hiçbiri. (2) *Onaydan* (`oneri/tevkifat_izi.py`): onaylanan tevkifatlı kayıt → 360 oranın kırılımı, sorumlu KDV
  oranına göre (toplamı tevkif edilen KDV'ye eşit 191 kodu; en az iki kod), matrah tevkifat koduna göre (tevkifatlı kalemlerin tutarı;
  geç gelen faturada değil), satışta satış / hesaplanan / izleme. Ayrı tablo yok (`oneri/tevkifat_ogrenme.py` onaylı kayıtları okur): son
  karar kazanır, ters çevrilen kayıt kendiliğinden düşer, bayrak sonradan açılınca eski onaylar da sayılır. (3) *5/10 eşitliği:* iki KDV
  satırı eşitken sorumlu yalnız kanıtla — biri zaten sorumlu biliniyorsa (ad, defter, önceki onay) ya da öteki tevkifatsız onaylı alışlarda
  en az 3 kez tek KDV hesabı olmuş, bu hiç olmamışsa; yoksa yalnız 360. (4) *Kullanım:* öncelik onay → defter → ad; hemen kullanılır
  (Mehmet: "Evet, hemen"); öneri kaynağını söyler (iki yeni neden; güvene etkisi 0); öğrenilen sorumlu olağan KDV seçiminde dışarıda
  (`tevkifat.ayrilmis_plan`, `Plan.tevkifat_ayrilmis`). (5) *Hemen:* düzeltme onay bekleyen öteki tevkifatlı önerileri yeniler (cevapta ve
  denetimde "tevkifat" ve "yenilenen_oneri"); ekran listeyi sunucudan tazeler. (6) KDV durumu öğrenilen sorumlu ve 360 hesaplarını sayar.
  (7) Ekran: iki neden cümlesi, onay bildiriminde öğrenilenler, defter sonucunda tevkifat satırı (TR / EN). Bayrak `TEVKIFAT_OGRENME`
  kapalı başlar, pakette açık. `elle_kurla` döngüsel içe aktarma olmasın diye `oneri/doviz.py`'ye taşındı (davranış aynı).
- **Sonuç:** pytest 588 + 8 atlandı (yeni 17), vitest 206/206 (yeni 5), tip 0, build 0, bozma 34/34 (31 + 3'ü testler güçlendirilince; 20 saf kural, 10 uç, 4 ekran); gerçek veride (uygulamanın koduyla, zaman ayrımlı) adlar varken öneri değişmedi (360 7/7, KDV satırları 7/7, fiş 6/7); adına tevkifat işareti yazmayan büro benzetiminde 360 2/7 → 7/7, KDV satırları 0/7 → 7/7, fiş 0/7 → 5/7, tevkifatsız alışların KDV'si 2/59 → 59/59 (defter + onay); defterin içinde sırayla öğrenme 17 doğru / 2 bilgi yok / 0 yanlış. Tarayıcıda denendi (ekrandan düzeltme → sıradaki tevkifatlı öneri hemen büronun kalıbıyla, "onayınızdan öğrenildi"; defterli mükellefte "geçmiş defterden öğrenildi"); paket ayrı adla kurulup denendi (şema 26; düzeltmeden sonra ikinci fatura büronun kalıbıyla, yüksek güvende), sonra silindi
- **Sınır:** (a) adsız plan bir benzetim: bu firmanın adları zaten düzgün, başka büroların adları bilinmiyor; (b) tevkifatlı satış gerçek
  belgeyle ölçülmedi (örnek pakette de defterde de yok); (c) defter yokken ve adlarda "sorumlu" yazmıyorken, ilk tevkifatlı düzeltmeye kadar
  olağan alışların KDV'si sorumlu hesabına kayabilir (ölçümde 59'da 12; kökü olağan KDV seçiminin tutarlar eşitken kod sırasına bakması —
  ayrı iş); (d) tablonun ekranı arayüz işinde (K-36 f); (e) ölçüm panosunda ayrı satır yok: öğrenilenle yazılan öneriler nedenlerinden,
  öğrenme olayları denetim kaydından sayılır.
- **Nasıl bakılır:** Onay kuyruğu → adlarında tevkifat yazmayan planlı mükellefin tevkifatlı faturası → Düzelt (360 kırılımı, iki KDV
  satırı) → Kaydet: bildirimde "Tevkifat hesapları öğrenildi …, bekleyen N tevkifatlı öneri buna göre yenilendi"; sıradaki tevkifatlı
  öneride satırlar düzeltmeyle aynı, nedeni "Tevkifat hesapları onayınızdan öğrenildi". Geçmiş defter yüklenince sonuçta "N tevkifatlı
  fişten tevkifat hesapları öğrenildi", önerilerde "geçmiş defterden öğrenildi".

### T-26 · Tevkifat: alış ve satış tevkifat tablosuyla (21.11.2026)
- **Neydi (K-36, K-46):** Tevkifatlı faturada program KDV'yi tek satıra yazıyor, 360'ta orana bakmadan en çok kullanılan tevkifat
  kırılımını seçiyor, matrahı tevkifat koduna özel hesaba yazmıyordu; satışta tevkifatlı satış ve hesaplanan KDV kırılımlarını ve
  136 / 392 izleme çiftini hiç yazmıyordu. Büronun defterinde 19 tevkifatlı alış fişinin hepsi aynı kalıpta (KDV iki satır: tevkif
  edilmeyen olağan hesaba, tevkif edilen "sorumlu sıfatıyla" hesabına; 360'ta orana göre kırılım; matrah adında tevkifat kodu yazan
  hesapta). Örnek paketteki 7 tevkifatlı alış faturasının 7'sinde öneri büronun fişinden farklıydı.
- **Ne yaptık:** (1) *Tevkifat tablosu* (`oneri/tevkifat.py`): mükellefin planındaki hesap ADLARINDAN çıkarılır (kodlar büroya özel, koda
  sabit yazılmaz): 360 kırılımı oran başına ("5/10", adında "tevkif"), "sorumlu sıfatıyla" 191 KDV oranı başına (kendi ya da üst hesabının
  adında "sorumlu"), matrah hesabı tevkifat kodu başına (6xx / 7xx yaprağının adında kod), tevkifatlı satış ve hesaplanan KDV oran başına,
  izleme çifti 136 / 392; "tevkifatsız" adlar sayılmaz; aynı anahtarda iki hesap varsa en çok kullanılan seçilir ve uyarılır. Plan T-24
  ile geçmiş defterden tamamlandığı için bakiyeli mizanda olmayan tevkifat hesapları da adlarıyla gelir. (2) *Alış:* hesap sırası kural →
  tevkifat tablosu → satıcının geçmiş alış hesabı → kelime → varsayılan; KDV iki satır; 360 oranın kırılımı; karışık faturada yalnız
  tevkifatlı kalemler matrah hesabına. (3) *Tabloda yoksa uydurulmaz:* o parça eski yolla yazılır, neden hangi hesabın bulunamadığını söyler
  ("360 kırılımı", "sorumlu sıfatıyla KDV hesabı" …), güven −0,30 (eskiden tevkifatın güvene etkisi 0). (5) *Satış (K-46):* alıcı ödenecek
  tutar, satış oranın tevkifatlı satış kırılımına, hesaplanan KDV (tevkifata konu KDV − tevkifat) oranın kırılımına, 136 borç / 392 alacak
  tevkif edilen KDV; tek tevkifat oranlı belgede. Bayraksız düzeltme: olağan KDV ve satış seçiminde "sorumlu sıfatıyla" ve tevkifatlı
  hesaplar dışarıda tutulur (T-24 ile iki hesap da defterden tutarsız gelince eşitlikte olağan alışın KDV'si sorumlu hesabına gidebiliyordu).
  Kontroller `oneri/kontroller.py`'ye ayrıldı (motor 300 satırı geçmesin; davranış aynı). Ekran: dört yeni neden ve kaynak adı "Tevkifat
  tablosundan" (TR / EN; eksik parçalar ekran dilinde). Bayrak `TEVKIFAT_TABLOSU` kapalı başlar, pakette açık.
- **Sonuç:** pytest 454 + 8 atlandı (yeni: tablo 5, öneri 8), vitest 153/153 (yeni 2), tip 0, build 0, bozma 23/23 (20 sunucu, 3 ekran). **Gerçek veride
  (salt okuma; plan = mizan + geçmiş defterin hesapları, T-24; cari ve alış geçmişi defterden):** 7 tevkifatlı alış faturası, bakiyeli
  mizanla da bütün hesaplı mizanla da aynı sonuç — bayrak kapalı / açık: 360 kodu 5 / 7 → 7 / 7, KDV iki satır 0 / 7 → 7 / 7, 191 satırları
  birebir 0 / 7 → 6 / 7, 360 tutarı 4 / 7 → 6 / 7, ana hesap 4 / 7 → 6 / 7, cari 7 / 7, **fiş bütünüyle büronunkiyle aynı 0 / 7 → 5 / 7**;
  güven 6 yüksek, 1 düşük. Kalan iki fatura: dövizli fatura (tutarlar büronun yönteminden kuruşlarla farklı, T-16 b) ve büronun tutarı iki
  hesaba böldüğü fatura (tevkifata giren kısım tevkifat hesabına, kalanı mal hesabına; kalem düzeyinde tevkifat bilgisi faturada yok).
  **Sınır:** (a) tevkifatlı satış gerçek belgeyle ölçülmedi (örnek pakette yok; kalıp müşavirin fişi ve mizandaki oranlarla doğrulanmıştı);
  (b) birden çok tevkifat oranlı satışta tablo uygulanmaz (eski yol + neden); (c) müşavirin düzeltmesi tabloyu henüz güncellemiyor (K-36 d,
  T-26 b) — düzeltilen matrah müşavirin kuralı olarak öğrenilir (karşı taraf başına), 360 ve sorumlu hesabı düzeltmesi öğrenilmez; (d)
  tablonun ekranı arayüz işinde (K-36 f).
- **Nasıl bakılır:** Mükellef sayfası → Belgeler → tevkifatlı bir alış faturası → Önerilen kayıt: iki KDV satırı (olağan ve "sorumlu
  sıfatıyla"), 360'ta faturanın oranının kırılımı, matrah tevkifat kodunun hesabında; kaynak rozeti "Tevkifat tablosundan".

### T-24 · Hesap planı: bakiyeli mizan, geçmiş defterle tamamlama, bekleyen önerilerin yenilenmesi (21.11.2026)
- **Neydi (K-34):** Müşavirin programından alınan mizan çoğu zaman yalnız bakiyesi olan hesapları taşıyor; bakiyesi sıfırlanan hesaplar
  listede yok. Gerçek örnekte defterin üç ayında kullanılan 351 hesabın 279'u bakiyeli mizanda yoktu (KDV, gider, cari hesapları);
  program yalnız "toplamlar tutarsız" diyor, nedenini ve çaresini söylemiyordu; öneri var olan hesaplara "yeni hesap" diyordu. Okuyucu bu
  düzende işletme adını (etiketsiz) okuyamıyor, dönem sonunu mali yıl sonu sanıyordu (30.09 yerine 31.12), "GENEL TOPLAM :" satırını
  hesap kodu sanıp okuma uyarısı veriyordu. Plan değişince (yeni mizan, defter) onay bekleyen öneriler eski kodları taşımaya devam
  ediyordu (T-25'te görüldü).
- **Ne yaptık:** (1) *Okuyucu:* ikinci düzen — etiketsiz işletme adı (tek aday varsa), "Tarih Aralığı :" tek hücrede iki tarih,
  "GENEL TOPLAM :". (2) *Tanıma:* her üst hesap altlarının toplamıyla karşılaştırılır (hareket ve net bakiye ayrı); hareketi tutmayan üst
  var, net bakiye tutuyor ve sıfır bakiyeli yaprak yoksa mizan "yalnız bakiyeli"dir → bulgu `yalniz_bakiyeli_mizan` nedeni ve çaresiyle
  ("açık mizanı ya da geçmiş defteri yükleyin"; müşavirin cevabına göre "hiç hareket görmemiş hesap açık mizanda da yok"), "toplamlar
  tutarsız"ın yerine; bakiyesi olan bir hesap eksikse yeni bulgu `alt_hesaplar_tutmuyor` (eskiden üst hesaplar yazıldığı için hiçbir bulgu
  çıkmıyordu: sessiz hata). Yeni cari kodu belirsizliği (T-25) yalnız bakiyeli mizanda da "mizan eksik" der. (3) *Plan defterle
  tamamlanır* (bayrak `HESAP_PLANI_DEFTERDEN`, kapalı başlar, pakette açık): defter yüklenince tutarlı fişlerde görülen bütün hesaplar
  (ana, ara, yaprak) saklanır (`defter_hesaplari`, göç 0015; her yüklemede, mükerrerde de); planda olmayanlar plana `kaynak = defter`
  ile eklenir (tutarları 0: tutarlar mizana ait), düzen (KDV, satış, gider, cari, maliyet) birleşik plandan yeniden çıkar; dosyanın kendi
  bulguları kalır. Mizan ya da defter hangi sırayla gelirse gelsin plan aynı; mizan yoksa plan kurulmaz ("mizan yüklenince eklenecek").
  (4) *Bekleyen öneriler yenilenir:* mizan yüklenince, defterden yeni bir şey öğrenilince ya da plan değişince onay bekleyen öneriler
  güncel planla yeniden üretilir; ertelenen ertelenmiş kalır, onaylıya dokunulmaz; kaç öneri yenilendiği cevapta ve denetim kaydında
  (kural 22). (5) *Ekran:* mizan yüklemede uyarı cümlesi, "defterden eklenen hesap" ve "yenilenen öneri" satırları; düzen özetinde
  "Defterden N hesap"; defter sonucunda plan satırı (TR / EN).
- **Sonuç:** pytest 441 + 8 atlandı (8 yeni: okuyucu 2, çözümleme 2, plan ve yenileme 4; ayrıca var olan testlere ek denetimler), vitest
  151/151 (3 yeni), tip 0, build 0, bozma 34/34 (25 sunucu, 9 ekran; bozunca kırmızı, geri alınca yeşil, kaynaklar sha256 ile geri
  yazıldı). **Gerçek veride (salt okuma, bellekte):** okuyucu bakiyeli ve açık mizanda işletme adını okudu, dönem sonu 30.09, GENEL
  TOPLAM okundu, okuma uyarısı 1 → 0; bakiyeli mizan "yalnız bakiyeli" (hareketi tutmayan üst 15 / 87, net bakiyesi tutmayan 0, sıfır
  bakiyeli yaprak 0), açık mizan ve bütün hesaplı mizan değil (568 ve 477 sıfır bakiyeli yaprak). Bakiyeli mizan (297 hesap) + örnek
  paketin yevmiye defteri (995 fiş, hepsi tutarlı, 408 hesap): plana 307 hesap eklendi (279 yaprak + üstleri), **307'sinin 307'si aynı
  firmanın açık mizanında da var** (yanlış ekleme yok); KDV düzeni 2 → 8 hesap, gider hesapları 0 → 17, cariler 88 / 44 → 271 / 101,
  maliyet seçeneği "yok" → 7/A (açık mizanla aynı). Tarayıcıda (geçici personel kullanıcı, sahte "Deneme Plan Ltd."; iş bitince kullanıcı
  pasife alındı): bakiyeli mizan yüklenince uyarı ve dönem 01.01–30.09; defter yüklenince "7 hesap plana eklendi"; sayfa yenilenince
  düzen özetinde "Defterden 7 hesap", satıcı 3 → 4.
  **Sınır:** (a) defterden gelen hesabın tutarı 0 olduğundan "en çok kullanılan" seçiminde mizandaki hesap öne geçer; iki hesap da
  defterden geldiyse eşitlikte kod sırası belirler (tevkifat işinde "sorumlu sıfatıyla" KDV hesabı olağan KDV seçiminden ayrıca dışarıda
  tutulacak, T-26). (b) Defter yüklenince düzen özeti sayfa yenilenene kadar eski sayıyı gösterir (bölümler ayrı yüklenir). (c) Hiç
  hareket görmemiş hesap ne açık mizanda ne defterde: bilinmez (Tuğçe'ye S6 sorusu duruyor).
- **Nasıl bakılır:** Mükellef sayfası → "Mizan yükle" → müşavirin programından alınmış bakiyeli mizan: yeşil satırın altında turuncu
  uyarı. "Geçmiş yevmiye defteri" → "Defter yükle": "… hesap plana eklendi"; sayfayı yenileyince mizan özetinde "Defterden N hesap".

### T-25 · Yeni cari kodu (19.11.2026)
- **Neydi:** Constat hesap planında bulamadığı karşı tarafa yeni cari kodu önerir. İki hata vardı (19.11 çözümlemesi, K-35):
  (1) cariler tek bir ara grubun altındayken (120.01.001 …) yeni kod kökün altına, yanlış basamakta
  öneriliyordu (120.004); (2) sıradaki numara yalnız mizandan hesaplanıyordu — birlikte gelen iki farklı yeni firmaya aynı kod
  veriliyor, ikisi de onaylanınca iki firmanın kaydı muhasebe programında tek cariye gidiyordu; borç = alacak tuttuğu için hiçbir
  kontrol bunu yakalamıyordu. Mizan eksik ya da eskiyse önerilen kodun programda dolu olabileceğini de söylemiyordu.
- **Ne yaptık:** Kod `oneri/cari_kodu.py`'ye ayrıldı. (1) *Basamak:* kod carilerin durduğu üst hesabın altında açılır (düz
  düzende en kalabalık ara grup). (2) *Numara bilinen her kaynaktan:* mizan, geçmiş defter, onaylanmış eşlemeler ve onay bekleyen
  öneriler; boşluk yeniden kullanılmaz (boş görünen numara mizanda olmayan eski bir carinin olabilir). Aynı karşı taraf her
  belgede aynı kodu alır (öneri yeniden üretilince de) — kod o arada dolmuşsa (mizan yenilendi ve kod planda, başka firmaya
  onaylandı, sonradan yüklenen defterde görüldü) eski kod bırakılır, sıradaki boş kod verilir; harf gruplu düzende aynı harfin
  ikinci yeni carisi önerilmiş yeni gruba girer, başka harfe önerilmiş grup dolu sayılır; önerilip kullanılmayan kod boşa çıkar. (3) *Onay kapısı (fail-closed):* cari
  satırındaki kod planda yoksa ve başka bir karşı tarafa verilmişse kayıt yazılmaz (409 `cari_kodu_baskasinda`, ekranda açık
  cümle); plandaki cariyi iki karşı tarafın paylaşması serbest (müşavirin bilerek yaptığı birleştirme). Geri çevrilen onay
  denetim kaydında sayılır (`onay_cari_kodu_reddi`; isteğin işlemi geri alındığı için ayrı bağlantıyla). (4) *Uyarı:* mizan eksikse
  (toplamları iki yoldan tutmuyor: bütün hesaplar yok) ya da 35 günden eskiyse yeni cari önerisinde "bu kod programda dolu
  olabilir" nedeni, güven −0,05. (5) *Luca dosyası:* hazır dosyanın altında hesap planında olmayan hesapların listesi ("Yeni cari"
  / "Yeni hesap"); mizan yüklenmemişse liste uydurulmaz. (6) Yeni carinin adı Türkçe büyük harfle ("Çimento" → "ÇİMENTO";
  eskiden "ÇIMENTO" — ekran denemesinde görüldü). Ayrı bayrak yok: (1), (2) ve (6) hata düzeltmesi, (3) güvenlik kapısı; (4) ve
  (5) var olan bayrakların altında (`KAYIT_ONERISI`, `LUCA_AKTARIM`).
- **Sonuç:** pytest 426 + 8 atlandı (16 yeni), vitest 146/146 (3 yeni), tip 0, build 0, bozma 30/30 (25 sunucu, 5 ekran).
  Tarayıcıda (geçici personel kullanıcı, sahte "Deneme Yapı Ltd."; iş bitince kullanıcı pasife alındı): cariler 320.01.001–003
  iken üç yeni satıcı 320.01.004 / 005 / 006 aldı, aynı satıcının ikinci faturası aynı kodu; ikinci firmanın kaydını birincinin
  yeni koduna yazma denemesi 409 döndü, ekranda cümle çıktı, kayıt yazılmadı; Luca bölümünde "hesap planında olmayan 1 hesap var …
  320.01.006 ZİRVE SERAMİK A.Ş. · Yeni cari", "Luca'ya aldım" denince liste kalktı (`docs/ekran/2026-11-19-t25-yeni-cari-luca.jpg`).
  Gerçek veride yeniden ölçülmedi: iki hata da sahte veriyle yeniden üretildi ve düzeltildi.
  **Sınır:** (a) programda Constat dışında açılan cari, mizan yenilenene kadar bilinmez — uyarı yalnız mizan eksik ya da 35 günden
  eskiyse çıkar; (b) Luca'nın açılmamış hesaba gelen satırda ne yaptığı bilinmiyor (Tuğçe'ye soru L2, henüz sorulmadı): liste
  "önce Luca'da aç" der, Luca kendisi açıyorsa cümle yumuşatılır; (c) T-25'ten önce üretilmiş öneri ve kayıtlarda yeni carinin adı
  eski yazımla kalır; (d) geri çevrilen onayların sayısı denetim kaydında, ölçüm sayfasında gösterilmiyor; (e) uyarının "mizan
  eski" cümlesi tarayıcıda görülmedi (sahte mizan bugün yüklendi), testte var; (f) mizan yenilenince onay bekleyen öneriler
  kendiliğinden yeniden üretilmiyor: önerilen yeni kod o arada programda başkasına açılmışsa eski öneri o kodu taşımaya devam
  eder ("yeniden üret" doğru kodu verir; kendiliğinden yenileme T-24'e yazıldı).
  **Yapılmadı:** yeni carinin Luca'da kendiliğinden açılması (cevap bekliyor); cari adı için ayrı düzenleme alanı.
- **Nasıl bakılır:** Carileri 320.01.001 … diye duran bir mükellefe planda olmayan iki ayrı satıcıdan fatura yükle → Onay
  kuyruğunda ikisinin cari satırı ardışık iki yeni kod (320.01.00N, N+1) → birini onayla, ötekinde "Düzelt" ile cari koduna
  birincinin kodunu yaz, kaydet → "Bu yeni cari kodu başka bir firmaya verilmiş…" → mükellef sayfasında "Luca'ya aktarım" →
  "Aktarım dosyası hazırla" → dosyanın altında yeni hesap listesi.

### T-21 c (ilk kısım) · Z raporunda çok sayfalı PDF (19.11.2026)
- **Neydi:** Z raporu yüklemesi PDF'in yalnız ilk sayfasını okuyor, öteki sayfaları sessizce atlıyordu: müşavirin ay sonunda
  topluca taradığı 30 sayfalık PDF'ten tek Z raporu çıkar, hiçbir uyarı da çıkmazdı (K-40 a; kural 9). Ayrıca PDF yüklenince
  ayrıntıda görüntü görünmüyordu (ekran resim çiziyor, saklanan şey PDF'in kendisiydi).
- **Ne yaptık:** (1) *Sunucu* (`zraporu/sayfalar.py`): yüklenen dosyanın her sayfası ayrı Z raporu — ayrı okunur, ayrı doğrulanır,
  kendi satırı ve kendi sayfa görüntüsüyle saklanır (JPEG; yan taranmış sayfa dik saklanır; fotoğraf eskisi gibi olduğu gibi).
  Sayfalar birbirinden bağımsız: motor bir sayfada çalışmazsa o sayfa boş alanlarla saklanır, ötekiler düşmez. Sayfalar Z no
  sırasıyla yerleştirilir: kümülatif zincir ters taranmış PDF'te de denetlenir; aynı Z iki sayfadaysa ikincisi belge olmaz
  (var olan kural). Aynı dosyanın aynı sayfası ikinci kez eklenmez; eski sürümde yüklenmiş PDF yeniden yüklenince ilk sayfa "zaten
  var" sayılır, atlanmış sayfalar eklenir; eklenecek sayfa yoksa 409. Cevapta sayfa sayfa sonuç; denetimde yükleme başına tek
  kayıt, sayılarla. Okuma dört sayfa yan yana (kutuda ölçüldü, aşağıda). (2) *Ekran*: çok sayfalı PDF'in sonucu sayılarla
  söylenir ("3 sayfanın her biri ayrı Z raporu olarak okundu — 3 tutarlı, 0 eksik, 0 tutmuyor"; daha önce yüklenmiş sayfa ayrıca),
  listede her satırda "dosya · sayfa n / N", ayrıntı kendiliğinden açılmaz. Ayrı bayrak yok: hata düzeltmesi, var olan
  `Z_RAPORU_OKUMA` altında.
- **Sonuç:** pytest 432 + 9 atlandı (6 yeni), kutuda gerçek motorla 8/8 (1 yeni: üç sayfalı PDF, ortadaki sayfa yan
  taranmış — her sayfa kendi Z no'su ve toplamlarıyla okundu), vitest 148/148 (2 yeni), tip 0, build 0, bozma 27/27 (18 sunucu, 9 ekran; 21.11'de yeniden koşuldu: ilk koşuda iki koruma testten kaçıyordu — sayfasız PDF kapısına test ulaşmıyordu, eski sürümün yüklemesinin izi testte yeni kodla yazılıyordu; iki test güçlendirildi [açıcı boş liste dönerse açık hata; satır eski sürümün yazdığı hâle getirilip yeniden yüklenir], sonra 27/27). **Süre (kutuda, uydurma 12 sayfa, fiş genişliğinde):** aynı anda 1 sayfa 14,3 sn · 2 sayfa 8,5 sn · 4 sayfa 4,8 sn ·
  8 sayfa 5,6 sn; hepsinde 12 / 12 sayfa doğru → 4 seçildi. Tarayıcıda (geçici personel kullanıcı, sahte mükellef, bu
  bilgisayardaki motorla; iş bitince kullanıcı pasife alındı): sahte üç sayfalık PDF ekrandan yüklendi → "3 tutarlı", üç satır
  (Z 41–43, üç ardışık gün), yan taranmış ikinci sayfanın ayrıntısında kendi görüntüsü dik ve alanları dolu; üçü de onay
  kuyruğunda; aynı PDF yeniden yüklenince "daha önce yüklenmiş" (`docs/ekran/2026-11-19-t21c-z-cok-sayfali-pdf-{liste,sayfa}.jpg`).
  **Sınır:** (a) gerçek taranmış çok sayfalı Z PDF'i elimizde yok (örnek pakette fotoğraflar var): süre ve isabet gerçek taramada
  ölçülmedi — A4 taranmış sayfa fiş görüntüsünden birkaç kat büyük; 40 sayfa sınırı ve 300 saniyelik istek süresi içinde kalması
  bekleniyor ama ölçülmedi; (b) yükleme tek istek: uzun PDF'te ekran okuma bitene kadar "okunuyor" der, ilerleme göstergesi yok;
  (c) tek sayfaya birden çok Z raporu dizilip taranmışsa ayrılmaz (K-40 c, sırada).
  **Değişen eski test (nedeniyle):** `Ekstreler.test.tsx` "ekstre PDF'i kapalıyken hiçbir metin PDF demez" denetimi bütün sayfada
  arıyordu; Z raporları bölümü artık PDF'ten söz ettiği için denetim ekstre bölümünün içine alındı. Koruduğu şey aynı; ekstre
  bölümü PDF derse yine kırmızıya döndüğü bozma ile görüldü. Eski Z testlerinde yalnız sahte motorun bağlandığı yer değişti
  (sayfa okuması); fotoğraf artık testte de gerçekten açılıyor.
  **Yapılmadı:** aynı gün Z + satış faturası uyarısı (2) ve tek fotoğrafta birden çok rapor uyarısı (3) — K-51'in 11. adımı.
- **Nasıl bakılır:** Mükellef sayfası → "Z raporları" → "Fotoğraf yükle" → çok sayfalı bir PDF seç → üstte sayfa sayılarıyla
  sonuç, listede her sayfa ayrı satır ("dosya · sayfa 2 / 3"); satıra basınca o sayfanın görüntüsü ve okunan alanlar.
