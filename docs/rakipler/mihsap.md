# Rakip dosyası: Mihsap

> **Tarandı:** 3 Kasım 2026, 23:00–24:00. Kaynak: mihsap.com'un bütün alt
> sayfaları, SSS'nin gömülü yapılandırılmış verisi, geliştirici sayfası ve
> iki Postman koleksiyonu, Google Play ve App Store listeleri, Şikayetvar,
> basın (AA 2022, egirisim 2024, Fintechtime 2024–2026, İnternet Haber 2026),
> Webrazzi 2023, kalfa360.com.tr, YouTube, HTTP başlıkları ve sayfa kaynağı.
> **Görülmeyen:** ürünün içi (hesap açmak gerekiyor), gerçek OCR kalitesi,
> entegrasyonların gerçekten çalışıp çalışmadığı, gerçek müşteri sayısı.
> Şirketin kendi rakamları "iddia" diye işaretlendi.

---

## 1 · Künye

| Alan | Bilgi |
|---|---|
| Marka | Mihsap ("Robotik muhasebe" → 2026'da "The AI Era of Accounting") |
| Tüzel kişi | Mağazalarda ve AA haberinde **Mihsap Yazılım A.Ş.**, sözleşme ve KVKK metninde **Mihsap Teknoloji A.Ş.** |
| Adres | Ehlibeyt Mh. Ceyhun Atuf Kansu Cd. Gözde Plaza 130/29 Çankaya/Ankara · +90 312 400 03 40 · info@mihsap.com |
| Kurucu | **Mustafa Çağrı Şafak** (basında "Kurucu", 2026'da "Kurucu Ortak"). Bir Play yorumu "mali müşavir biri tarafından yapıldı" diyor; bağımsız teyit yok |
| Kuruluş | LinkedIn: 2018. App Store'da görünen en eski sürüm 1.2.1, 10 Ağustos 2020; telif 2020. KOSGEB destekli (AA, Eylül 2022) |
| Ekip | Site "20+", LinkedIn 11–50. Açık ilanlar: Kıdemli Frontend, AI/ML Mühendisi, Ürün Yöneticisi, Müşteri Başarısı, Kıdemli Satış |
| Sahiplik ağı | **Sistem Global Danışmanlık** (Hüseyin Karslıoğlu) → spin-off **Kalfa** (2022; Mart 2023'te 15 milyon TL yatırım, 180 milyon TL değerleme; Boğaziçi Ventures lider, APY Ventures, Mindvest GSYF, **Mikro Yazılım**, Hedef Portföy). Sistem Global Mihsap'a yatırım yaptı; 22 Mayıs 2024'te Kalfa–Mihsap birleşme kararı duyuruldu |
| Kalfa bugün | kalfa360.com.tr, İstanbul Levent. "Mali Müşavirin Kopilotu": OCR, Z raporu, banka ekstresi, 2–3 yönlü mutabakat, AI defter denetimi, 60+ uzman, 400+ ek hizmet. Sitesinde Mihsap adı **geçmiyor**. Mart 2026'da mobil uygulama "Mihsap" ve "Kalfa Mobil" olarak ikiye ayrıldı |
| Ortaklıklar | QNB Dijital Köprü çözüm ortağı (ilk ay ücretsiz + %10), Ödeal PAS (POS → muhasebe; Mart 2025), Akbank entegrasyonu, Eylül 2026'da **InvisiDocs** (Serdar Turan) "belge zekâsı" ortaklığı |

**Yorum:** Üç marka (Mihsap, Kalfa, Sistem Global), üç alan adı (mihsap.com,
innokod.com, ekalfam.com) ve iki uygulama. Kalfa aynı özellikleri kendi adıyla
da satıyor. Bu dağınıklık müşteri için kafa karıştırıcı, bizim için fırsat.

---

## 2 · Zaman çizgisi

| Tarih | Olay |
|---|---|
| 2018 | Kuruluş (LinkedIn) |
| Ağu 2020 | Mobil uygulama 1.2.1 mağazada; mükellef fotoğraf çeker, müşavire gönderir |
| Oca 2022 | Müşavir ekranları mobilde (1.2.6) |
| Eyl 2022 | AA haberi: "iş yükünü %70 azaltıyor", "kullandıkça öde", "Türkiye'de belgeyi kendiliğinden tanıyan ilk uygulama" iddiası |
| Mar 2023 | Kalfa 15 milyon TL yatırım aldı (Mikro Yazılım dahil) |
| Kas 2023 | Mobil 2.0.0 sıfırdan yazıldı; "Banka modülü ile ekstre işleme" videosu (9.460 görüntülenme) |
| May 2024 | Kalfa–Mihsap birleşme kararı; hedef 3 yılda 60.000 ofisin tamamı |
| Ağu 2024 – Haz 2026 | Şikayetvar'da 10 şikâyet (Ödeal/Logo/Mikro entegrasyon, eksik fatura çekimi, destek, kesinti, onaysız iptal) |
| Mar 2025 | Ödeal PAS ortaklığı (POS verisi muhasebeye) |
| Eki 2025 | Mobil 3.0.0 yeniden tasarım "Kalfa tarafında"; App Store'da "artık hiç çalışmıyor" yorumları |
| Mar 2026 | Uygulama Mihsap / Kalfa Mobil diye ayrıldı |
| Haz 2026 | Yeni pazarlama sitesi (Lovable ile), rehberler ve blog yazıları (26–27 Haziran) |
| Eyl 2026 | InvisiDocs ile "yapay zekâ hamlesi"; mobil 3.4.0'da asistan sohbeti |
| Kas 2026 | Kasım kampanyası, mobil 3.4.1 (fiş taramada ışık parlaması düzeltmesi), Play güncellemesi 2 Kasım |

---

## 3 · Ürün: ne yapıyor, nasıl çalışıyor

Kaynak: SSS'nin 24 soru-cevabı (sayfada gizli, yapılandırılmış veriden
çıkarıldı), rehber sayfaları, API dokümanı, mağaza notları.

### 3.1 Belge girişi
- **Entegratörden otomatik çekme:** Entegratör ekranındaki "Talimat" düğmesi verilince faturalar gece arka planda "Gelen Dokümanlar"a iner. 29 entegratör logosu (Nilvera, Sovos, Uyumsoft, İzibiz, EDM, Türkkep, QNB eFinans, Logo İşbaşı, Kolaysoft, Mysoft, Dijital Smart...).
- **Manuel yükleme:** bulut simgesi, tek seferde en fazla 5 MB; XML, PDF, UBL, JPEG; "daha doğru okuma için XML önerilir".
- **Telefondan:** yükleme ekranındaki QR kodu okutularak ilgili mükellefe yükleme.
- **Mükellefin kendisi:** müşavir mükellefin e-postasını girip "Aktifleştir" der, sistem şifre gönderir; mükellef web panel ya da mobil uygulamadan fotoğraf çeker, belge müşavirin ekranına düşer.
- Rehberde ayrıca e-posta yönlendirme, WhatsApp ve tarayıcı kanalı anılıyor.

### 3.2 Okuma ve kayıt önerisi
- Belge "Gelen Dokümanlar"da; mükellefe çift tıklanıp belgeye girilince **hesap kodları OCR ile gelir, gelmezse boş alanlar elle doldurulur**.
- **"Varsayılan Tanımlar":** koşul → hesap kodu kuralı. Örnek: satış / e-fatura / %20 KDV için bir hesap kodu tanımlanırsa sistem bu koşulu görünce kodu getirir. Stok, KDV ve banka açıklaması için de tanım yapılabiliyor. **Yani "öğrenme" aslında kullanıcının yazdığı kural.**
- **Otomatik cari açılışı:** "Otomatik Cari Hesap Plan Tanımı"nda son kod seçilir; 120.09'dan sonra 120.10'u sistem açar, fatura işlerken "Cari Hesap Oluştur" düğmesiyle devam eder.
- **Toplu onay:** yalnız fatura türü **XML** ise. Gelen Dokümanlar'da seç → "Toplu Fatura Onayla" → tarih aralığı ve belge türü.
- Rehber iddiası: her belgeye güven skoru, düşük skor insana düşer, kural motoru ve ML doğrulaması (tutar + KDV = toplam, VKN ile cari eşleme, ürün kategorisine göre KDV oranı tutarlılığı, banka ödemesiyle eşleştirme, mükerrer fatura). API örneğinde güven skoru alanı **yok**.

### 3.3 Kontrol, arşiv, aktarım
- **"Dönem Kontrolü":** boş tarihli, geçmiş ay ya da ileri tarihli faturalar; işlenmiş mi, aktarılmış mı görünür.
- **"Arşivim":** muhasebeleşmiş belgeler; indirme; toplu "tekrar bekleme durumuna al". Saklama 5 yıl (planlara göre 2/3/5).
- **Aktarım:** "Aktarım" ekranı → fatura türü seçilir → sorgu → "Tek Fiş Olarak Faturaları Aktar". Öncesinde "Veri Tabanı Ayarları"nda muhasebe programı tanımlanmış olmalı. Masaüstü programlara veritabanı bağlantısı, web tabanlılara giriş bilgisi + doğrulama kutusu.
- **Excel ile aktarım:** "Veri Aktarımı > Excel ile Aktarım"; her programa ayrı Excel biçimi.
- **Geri alma:** "Aktarılmamış durumuna çek" yalnız Mihsap içinde çalışır; **programa giden fiş oradan elle silinir**.
- Adı geçen muhasebe programları: Logo, Mikro, Netsis, Zirve, ETA (rehber); Zenom, Altos, GMS (entegrasyon sayfası); Luca, Orka, Altos GMS, Zirve (Ödeal kayıt formu).
- **DBS:** API Key + Secret ile bağlanır, "DBS'den mükellef çek", onaylı kayıtlar DBS'ye gider; beyanname göndermez.

### 3.4 Banka modülü (Pro ve üstü)
- "Banka Listesi"nde **banka ve hesap kodu elle tanımlanır**, PDF/Excel ekstre yüklenir, **kullanıcı kendi sütun başlıklarını sistem başlıklarıyla elle eşleştirir**.
- API'de banka PDF okuyucu ayrı bir servis: istemci `bankName` verir (Akbank, Garanti, Halkbank, İş Bankası, QNB Finansbank, Vakıfbank, Ziraat Katılım örnekleri). Banka otomatik tanınmıyor.
- 2023 videosu: "pdf ve excel ekstreleri yapay zekâ desteği ile hızlıca muhasebeleştirin, ekstre orijinal biçimde saklanır".

### 3.5 Asistan ve raporlar
- SSS: "Geçen ayın gider kalemleri nedir?" gibi sorulara grafik ve özetle yanıt.
- Mobil 3.4.0 (Eylül 2026): sohbete kullanım kılavuzu eklendi; "fatura nasıl yüklenir" gibi soruları asistan cevaplıyor. AI planda 300 soru/ay.
- Rehber iddiaları: gerçek zamanlı bilanço/gelir tablosu/nakit akışı, 30 gün önceden nakit açığı uyarısı, KDV iade potansiyeli, cari yaşlandırma.

### 3.6 Mükellef mobil uygulaması
- Play: 5.000+ indirme, 4,1 puan, 46 yorum, güncelleme 2 Kasım 2026. App Store: 3,1 puan, 25 değerlendirme, iOS 15.1+, 49,9 MB.
- Olumlu yorumlar: "banka işleme modülü harika", "muadili yok", "zamandan 3 kat tasarruf", destek hızlı. Olumsuz: üye olamama, fişler görünmüyor, "beni hatırla" çalışmıyor, Ekim 2025 güncellemesiyle "hiç çalışmıyor", deklanşör sesi yok, çoklu çekimde sıra ters.

---

## 4 · Fiyatlandırma (3 Kasım 2026)

| | Dijital | Pro (en popüler) | AI |
|---|---|---|---|
| Aylık | ₺1.990 | ₺2.990 | ₺9.990 |
| Yıllık (2 ay bedava) | ₺19.900 | ₺29.900 | ₺99.900 |
| Belge kotası | 5.000 | 10.000 + 5.000 hediye | 20.000 |
| Arşiv | 2 yıl | 3 yıl | 5 yıl |
| OCR/IDP ile fiş, fatura, Z raporu | ✓ | ✓ | ✓ |
| GİB e-Arşiv ve e-Fatura entegrasyonu | ✓ | ✓ | ✓ |
| Mükellefe özel mobil ve web uygulaması | ✓ | ✓ | ✓ |
| Sınırsız mükellef ve kullanıcı | ✓ | ✓ | ✓ |
| AI banka ekstresi analizi, banka transfer robotu | – | ✓ | ✓ |
| Stok bilgili e-Fatura, toplu fatura onayı | – | ✓ | ✓ |
| Akıllı Müşavir Asistanı | – | ✓ (kota yazmıyor) | ✓ 300 soru/ay |
| **AI Onay** (rutin kayıtları kendisi onaylar) | – | – | ✓ |
| DBS entegrasyonu | – | – | ✓ ücretsiz |

- Aşım: **₺0,30/belge**. KDV dahil mi belirsiz. Bonus kartla taksit. "Boost" planı yalnız ortaklıklara. 3 gün kartsız deneme. Kasım kampanyası (oran yazmıyor).
- Sözleşme: üyelik hangi sebeple biterse bitsin **iade yok**; alt pakete geçişte mahsup yok; "kesintisiz hizmet taahhüdü yok"; yapay zekâ doğruluğuna dair ayrı sorumluluk reddi yok, "bilgilerin doğruluğu kullanıcının sorumluluğunda". Yetkili mahkeme Türkçe metinde Ankara, İngilizce özette İstanbul (çelişki).
- **Okuma:** gelir modeli belge hacmine bağlı; zekâ (AI Onay, asistan) en pahalı plana kilitli. Bir büro için 20.000 belge/yıl düşük bir sınır: 100 mükellef × 20 belge/ay = 24.000.

---

## 5 · Teknoloji ve mimari (kanıtlı)

| Katman | Kanıt | Sonuç |
|---|---|---|
| Pazarlama sitesi | `/__l5e/assets-v1/` varlıkları, `~flock.js` analitiği, Cloudflare | **Lovable** ile üretilmiş; metinlerin çoğu İngilizce, TR içerik meta ve yorumlarda. Haziran 2026'da hızla yeniden yapılmış |
| Web uygulaması `app.mihsap.com` | `vendor-react`, `vendor-antd`, Vite modül parçaları (`invoice-forms`, `desktop-components`, `entegrator-components`); S3 + CloudFront, CodeBuild `prod_mihsap_front-end_v2`, **eu-central-1** | React + Ant Design + Vite; AWS Frankfurt |
| Arka uç | `api.mihsap.innokod.com`, `POST /api/authenticate` → `id_token` (HS512 JWT; payload: `ROLE_MM_ADMIN`, `firma`, `musavirMi`, `kalfamUserMi`, `disEntegrasyonId`) | Java/Spring, JHipster deseni; "innokod" ayrı bir alan adı (dış geliştirici ya da eski marka) |
| Banka PDF servisi | `sparkentegrasyon.ekalfam.com`, `/Authorazation/Authenticate` (yazım hatası dahil), `/PdfReader/PdfRead`; örnek PDF'ler Cloudinary "solvera" hesabında | ASP.NET tarzı ayrı servis, **Kalfa** alan adında |
| OCR / AI | "Kendi motoru", "200+ format", bulut; Eylül 2026'da InvisiDocs ortaklığı; AI/ML mühendisi ilanı açık | AI katmanı kısmen dışarıdan; iç ekip kuruluyor |
| Mobil | iOS 15.1+, 49,9 MB; Kasım 2023 ve Ekim 2025'te iki kez sıfırdan yazıldı | Çapraz platform sarmalayıcı olasılığı; kararsız sürüm geçmişi |
| Güvenlik iddiası | TLS 1.3, AES-256, alan düzeyi şifreleme, OWASP ASVS L2 rozeti, sızma testi, günlük yedek | Denetçi adı yok. KVKK politikasında **barındırma yeri ve alt işleyici adı yok**; AWS Frankfurt izi yurt dışı barındırma ihtimali |

### 5.1 API (geliştiriciler sayfası + Postman)
- `POST /api/syncFileUploadForEntegrasyon/{faturaTuru}/{extraId}` — **istemci belge türünü vermek zorunda:** `ALIS, SATIS, ODEME_BELGESI, TAHSILAT_BELGESI, TEVKIFATLI_ALIS, STOPAJLI_ALIS, TEVKIFATLI_VE_STOPAJLI_ALIS, TEVKIFATLI_SATIS, STOPAJLI_SATIS, TEVKIFATLI_VE_STOPAJLI_SATIS, ISTISNALI_SATIS`.
- Yanıt alanları (örnek, 2023): `belgeTuru=FATURA`, `tahsilatSekli=NAKIT`, `tamamlanmamisAlanVarMi=true`, `onayDurumu=BEKLIYOR`, `imageOran=0.85`, `dovizTuru`, `dovizKuru`, `kordinatList` (alan koordinatları), `ocrDataId`, `stokList`, `matrahKdvOraniVarMi`, `yabanciFaturaMi`, `miktarVarMi`, `stokVarMi`, `kalfamAktarimiYapildiMi`; `tutarlar`, `musavirTutarlar`, `defterData` örnekte boş. **Güven skoru alanı yok.**
- Webhook, hız limiti, SDK yok; Postman koleksiyonu ve "ekiple iletişime geçin".

---

## 6 · İddia ile kanıt

| İddia (Mihsap) | Kanıt tarafı |
|---|---|
| 10.000+ mali müşavir; müşteri haritasında 10.449 "toplam müşteri", 79 il; "Türkiye'deki muhasebecilerin 1/5'i" | Play 5.000+ indirme, 46 yorum; App Store 25 değerlendirme; YouTube 623 abone; LinkedIn gönderilerinde ~4.000 kullanıcı. Kayıt ile ödeyen müşteri ayrımı yok |
| 500M+ işlenmiş belge | 10.000 müşavir × 6 yıl için bile belge başına 50.000 demek; entegratörden çekilen her XML sayılıyor olabilir. Doğrulanamaz |
| %98 tanıma doğruluğu, 10× hız, %70 iş yükü azalması | Yöntem ve örneklem yok; %70 rakamı 2022'de kurucu beyanı |
| 200.000+ şirket | Kalfa'nın bülteniyle aynı rakam; iki marka aynı sayıyı kullanıyor |
| 9 müşteri yorumu, hepsi 5 yıldız; gömülü veride 4,8 / 5.800 yorum | Şikayetvar 10 şikâyet, App Store 3,1 |

---

## 7 · Zayıf noktalar (kanıtlı)

1. **Güvenilirlik ve destek.** Şikayetvar: "3 günde bir sistem arızası", eksik fatura çekimi, Ödeal/Logo/Mikro entegrasyon hataları aylarca çözülmemiş, telefona dönüş yok, onaysız üyelik iptali, Tüketici Hakem Heyeti tehdidi. App Store: giriş yapamama, fişlerin kaybolması, Ekim 2025 yeniden tasarımı sonrası işlev kaybı. Geliştirici cevapları kopyala-yapıştır.
2. **"Zekâ" kural tabanlı.** Hesap kodu "Varsayılan Tanımlar" ile kullanıcının yazdığı kural; belge türünü kullanıcı ya da API istemcisi seçiyor; bankayı ve hesap kodunu kullanıcı tanımlıyor; ekstre sütunlarını kullanıcı eşleştiriyor; toplu onay yalnız XML'de; OCR getiremezse elle doldurma; hatalı aktarımı programdan elle silme. Pazarlamadaki "öğrenen model", "güven skoru" API ve SSS'de görünmüyor.
3. **Fiyat yapısı.** Belge başına kota ve ₺0,30 aşım; zekâ ₺9.990/ay plana kilitli; asistan 300 soru/ay; banka ekstresi Pro'da.
4. **Kurumsal dağınıklık.** Mihsap / Kalfa / Sistem Global; Kalfa aynı özellikleri ayrı satıyor; uygulama ikiye ayrıldı; üç alan adı; sözleşmede iki ayrı unvan ve iki ayrı mahkeme.
5. **Pazarlama ile gerçek arasındaki açı.** İngilizce, AI üretimi site; SSS cevapları gizli; "500M belge", "1/5" gibi rakamlar.
6. **KVKK belirsizliği.** Verinin nerede tutulduğu yazılmıyor; AWS eu-central-1 izi.
7. **Tek yönlü sadakat.** Programdaki fişi geri alamıyor; büro Mihsap'ı bıraksa arşiv 2–5 yılla sınırlı, iade yok.

## 8 · Güçlü yanlar (hafife alınmamalı)

- 6+ yıl sahada, kurucu meslekten geliyor, sorunu biliyor.
- **Dağıtım:** QNB Dijital Köprü, Ödeal POS, Akbank, Kalfa/Sistem Global ağı (4.000–6.000 müşavir), Mikro Yazılım yatırımcı. Bu ağları kurmak yıllar aldı.
- **Entegrasyon kapsamı:** 29 entegratör, DBS, Logo/Mikro/Netsis/Zirve/ETA/Luca/Orka/Altos aktarımı, Excel biçimleri.
- Mükellef mobil uygulaması ve QR ile yükleme: evrak toplama derdini gerçekten azaltıyor; sadık kullanıcılar var ("muadili yok").
- Gece otomatik fatura çekme, "Dönem Kontrolü", 5 yıl arşiv, sınırsız kullanıcı, kartsız deneme: ürün hijyeni yerinde.
- 2022'den beri basın görünürlüğü, müşteri haritası, kampanya kasları.

---

## 9 · Constat için sonuçlar

### 9.1 Pazar gerçekleri
- Bürolar bu işe **ayda 2.000–10.000 TL ödüyor.** Mihsap'ın fiyatı bizim referansımız.
- Pazar "bir rakibe alışmış ama memnuniyetsiz" durumda. Yeni girişe en uygun an bu.
- Tek gerçek rakip Mihsap (ve kardeşi Kalfa). Luca/Zirve/Datasoft defter programı, Faturaport gibiler evrak taşıyıcı, yabancılar Türkiye'de yok.

### 9.2 Yeneceğimiz yerler (somut)
| Mihsap'ta | Constat'ta |
|---|---|
| Belge türünü kullanıcı seçiyor | Belge türü (alış/satış/tevkifat/stopaj/istisna) modelden, güven skoruyla |
| Hesap kodu için "Varsayılan Tanım" yazılıyor | Firmanın geçmişi + satıcının geçmişi + NACE'den öneri; düzeltme kural adayı olur, gölgede denenir, tutunca otomatiğe geçer; her kaydın "neden"i yazılır |
| Banka: banka ve hesap elle, sütun eşleme elle | Banka ve biçim otomatik tanınır (Parity okuyucular), ekstre satırı belgeyle ve T-Base benzeri kaynakla eşleşir, eşleşmeyenin nedeni söylenir |
| Toplu onay yalnız XML | Güven eşiği üstü her belge otomatik; "onay bekleyenler" tek kuyruk |
| "%98 doğruluk" iddiası | Ölçülen otomatik kayıt oranı, düzeltme oranı, kalibrasyon hatası; büroya kendi panosunda gösterilir |
| Hatalı aktarım programdan elle silinir | Aktarım geri alınabilir ya da düzeltme fişi önerilir; aktarım günlüğü |
| 3 günde bir arıza, destek yok | Parity disiplini: fail-closed, kabul ve bozma testleri, sürüm notu, günlük; destek SLA'sı |
| Zekâ 9.990 TL/ay planda, belge başına ceza | Zekâ her planda; fiyat mükellef sayısına ya da sabit büro ücretine bağlı, belge sayısı cezalandırmaz |
| Veri yeri belirsiz | Veri Türkiye'de, KVKK metninde yazılı |

### 9.3 Kısa vadede yenemeyeceğimiz yerler
- 29 entegratör bağlantısı ve banka ortaklıkları. **Karşı hamle:** UBL-TR XML/ZIP içe aktarma ile entegratörden bağımsız başla; ilk büronun entegratörünü ve bankalarını birinci sırada bağla; QNB/Akbank gibi ortaklıklar ürün kanıtlandıktan sonra.
- Kalfa/Sistem Global satış ağı. **Karşı hamle:** Tuğçe'nin ağı ve odalar; ilk 10 büro referansla.

### 9.4 Mihsap'tan alınacak iyi fikirler
- Mükellefe QR ile yükleme ve e-posta ile aktifleştirme.
- Gece otomatik çekme "talimatı".
- "Dönem Kontrolü" ekranı (tarihsiz / geçmiş ay / ileri tarihli).
- Aktarım günlüğü ve "aktarılmamış durumuna çek".
- Sıralı cari açılışı (120.09 → 120.10) ama bizde otomatik ve mükerrer VKN kontrollü.
- Mükellef bazlı fiyat sayfası netliği, kartsız deneme.

---

## 10 · Doğrulanmadı / açık sorular

- Ürünün içi: Mehmet 3 günlük deneme hesabı açarsa ekranlar birlikte incelenir (hesap Claude tarafından açılamaz).
- Gerçek OCR kalitesi, Türkçe fiş ve Z raporu başarımı.
- Entegrasyonların hangi programlarda gerçekten çalıştığı (Luca birincil soru).
- Ödeyen müşteri sayısı; 10.449 "toplam müşteri" kayıt mı abone mi.
- Tuğçe Mihsap'ı kullandı mı, çevresinde kullanan var mı, neden bıraktı ya da neden kaldı.
- Kalfa ile Mihsap bugün aynı şirket mi (Mart 2026 ayrışması).

---

## 11 · Kaynaklar

- https://mihsap.com/ · /fiyat · /sss · /entegrasyonlar · /gelistiriciler · /dijital-kopru · /kurumsal/hakkimizda · /kurumsal/kariyer · /kurumsal/basin · /musteri-haritasi · /blog · /rehber/fatura-isleme · /rehber/robotik-muhasebe · /rehber/mihsap-vs-manuel-muhasebe · /rehber/yapay-zeka-muhasebe-programlari · /defter-beyan-sistemi · /legal/kullanici-sozlesmesi · /legal/kvkk-politikasi
- Postman koleksiyonları: https://mihsap.com/api/mihsap-invoice-interpretation.postman_collection.json · https://mihsap.com/api/pdf-reader.postman_collection.json
- https://odeal.mihsap.com/ · https://app.mihsap.com/
- Google Play: https://play.google.com/store/apps/details?id=com.mihsap.android · App Store: https://apps.apple.com/tr/app/mihsap/id1512495106
- Şikayetvar: https://www.sikayetvar.com/mihsap
- AA, 16 Eyl 2022: https://www.aa.com.tr/tr/ekonomi/turk-sirketinin-uygulamasi-muhasebe-sureclerindeki-is-yukunu-yuzde-70-azaltiyor/2686602
- Webrazzi, 13 Mar 2023 (Kalfa yatırımı): https://webrazzi.com/2023/03/13/mali-musavirlik-ofislerini-dijitallestiren-kalfa-15-milyon-tl-yatirim-aldi/
- egirisim, 22 May 2024 (birleşme): https://egirisim.com/2024/05/22/dijital-is-platformu-kalfa-ve-robotik-muhasebe-uygulamasi-mihsap-guclerini-birlestiriyor/
- Fintechtime, 13 Haz 2024 (60 bin ofis hedefi): https://fintechtime.com/2024/06/kalfa-turkiyedeki-yaklasik-60-bin-mali-musavir-ofisinin-tamamina-ulasmayi-hedefliyor/
- Fintechtime, 3 Mar 2025 (Ödeal): https://fintechtime.com/2025/03/odeal-ile-vergi-mevzuatina-uyum-kolaylasiyor/
- İnternet Haber, 21 Eyl 2026 (InvisiDocs): https://www.internethaber.com/mihsaptan-mali-musavirler-icin-yapay-zeka-hamlesi-2460347h.htm
- Kalfa: https://kalfa360.com.tr/ · Hayat Finans bülteni (Nis 2026): https://hayatfinans.com.tr/getmedia/b22253af-3091-4dc6-a390-1ec67845b58d/HayatFinans_MaliMusavir_Basin_Bulteni
- YouTube: https://www.youtube.com/channel/UCB_NnXRAJm00mI5kcF-QW1g · Banka modülü videosu (16 Kas 2023): https://www.youtube.com/watch?v=Qc7iga8JdmY
- LinkedIn: https://www.linkedin.com/company/mihsapyazilim/
