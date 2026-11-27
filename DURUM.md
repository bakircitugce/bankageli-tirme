# DURUM — son güncelleme 25.11.2026 (Claude Opus 5.5; kodda **main** (son kod işi T-53 … T-56 Tuğçe'nin pano taslağının kalanı, 25.11; öncesinde T-52 lxml'in LGPL parçası, T-51 işleme merkezi, T-50 toplu fatura yükleme, T-46 Türkçe harfli dosya adları, T-49 banka kesintisinin hesabı, T-48 onaylanan banka kayıtlarının yeri, T-47 güven yüzdeleri ve T-45 mizan yokken yeni cari kodu (25.11), T-42 korumalı teslim paketi (23.11); 21.11 akşam geçmiş temizlendi: commit kimlikleri değişti, eşleme `docs/gecmis-eslemesi-2026-11-21.txt`) = T-1 + T-2 + T-3 + T-4 (+ b) + T-5a + T-5 b1 (PDF ekstre) + **T-12 a (tek komut paketi, 18.11)** + T-6 + T-7 + T-7a + T-9 (v1) + T-13 + T-14 + T-15 + **T-20 (cari hesap bulma, 18.11)** + **T-17 (dönem ve ters kayıt, 18.11)** + **T-8 v1 (Luca aktarımı, 18.11)** + **T-18 a (görüntüden okuma katmanı ve motoru, 18.11)** + **T-21 a (Z raporu, 18.11)** + **T-19 (defter görünümleri, 18.11)** + **T-22 (alışta mal / gider ayrımı, 18.11)** + **T-16 v1 (dövizli fatura, 18.11)** + **T-9 b (banka hareketinin carisi, 19.11)** + **T-11 (ölçüm panosu, 19.11)** + **T-12 b (güvenlik, yedek ve geri yükleme, 19.11)** + **T-25 (yeni cari kodu, 19.11)** + **T-21 c ilk kısım (Z raporunda çok sayfalı PDF, 21.11)** + **T-24 (hesap planı, 21.11)** + **T-26 (tevkifat, 21.11)** + **T-27 (özel iletişim vergisi, 21.11)** + **T-28 (sektöre göre sınıflandırma, 21.11)** + **T-29 (sabit kıymet, 21.11)** + **T-16 b + T-16 c (dövizli fatura yöntemi ve kur girişi, 21.11)** + **T-23 (iade faturası, 21.11)** + **T-9 c ilk kısım (banka günü fişi, 21.11)** + **T-21 c (2)(3) (Z uyarıları, 21.11)** + **T-5 c (tanınmayan PDF sayımı, 21.11)** + **T-17 b (geç gelen fatura, 21.11)** + **T-30 ilk kısım (KDV durumu hesabı, 21.11)** + **T-12 c (şifreli otomatik yedek, 21.11)** + **T-31 (1)(2)(3) (açılış sözleşmesi, süreli lisans anahtarı, yazılı koruma notu, 21.11)** + **T-9 c ikinci kısım (1)(2)(3)(5) (fatura numarası, elle cari, karşı hesap, kapanış; transfer K-60 ile ertelendi, 22.11)** + **T-26 b (tevkifat öğrenmesi: geçmiş defterden ve onaylardan, 22.11)** + **T-27 b (KDV dışı vergilerde tür başına öğrenme, 22.11)** + **T-32 (sekmeli mükellef sayfası ve tek yükleme kutusu, 22.11)** + **T-33 (mizan uçları yevmiye defterini reddeder, 22.11)** + **T-34 (Bugün sayfasında yapılacaklar, 22.11)** + **T-35 (Öğrenilenler ekranı, 22.11)** + **T-36 (satış hesabı: oran yazmayan yaprak, 22.11)** + **T-37 (vergi türü adları resmî listeyle, 22.11)** + **T-38 (KDV durumu sayfası, 22.11)** + **T-39 (görünüş: beyaz menü, mavi ana renk, 22.11)** + **T-40 (kod gizleme: makine kodu, 22.11)** + **T-41 (gizli paket izi, 22.11)** + **T-43 (değişiklik kilidi: mühür, 22.11)** + **T-44 (deneme dağıtımı izi, 22.11)**; üstünde yalnız not commit'leri. T-12 b ile T-25 arasında 19.11'in not commit'leri var (kararlar K-24…K-51, Tuğçe'nin cevaplarının ve e-postadaki kuralın çözümlemesi). Çalışma kopyası ana klasörde (`Desktop\constat`), main'de; her iş kendi dalında açılır (Mehmet 18.11 15:22: her iş testten ve tarayıcıdan geçince sormadan commit + main). GitHub: iki özel depo (K-73) — açık `parity-finance-platform/constat` (bütün kaynak) ve korumalı `parity-finance-platform/constat-calistir` (hazır paket, Releases); gönderim yalnız Mehmet "gönder" deyince. GitHub öncesi temizlik bitti (21.11 akşam): geçmişte tek gerçek ad vardı (eski bir not dosyasında, bir dosya adının içinde), git-filter-repo ile değiştirildi; bugünkü kod aynı. Tarama: gerçek belgelerdeki 856 firma / kişi adı, 117 vergi kimlik numarası, 33 IBAN — hiçbiri geçmişte yok. Eski hâlin yedeği masaüstünde (`constat-gecmis-yedegi-2026-11-21.bundle`; Mehmet her şeyi görünce silinir). Depoda telif notu var (`LICENSE`, T-31 (3)); kod korumasında kalan: hazır paket (T-31 (4)).)

**Hedef:** `docs/vizyon/mehmet-notlari-2026-11-03.md` — mali müşavir bürosu için hiç yorulmayan ön muhasebeci; program önerir,
müşavir onaylar. Kararlar `docs/kararlar.md` (K-1…K-86), görevler `docs/gorevler.md` (T-1…T-22, T-9 b, T-12 b, T-25, T-24, T-26, T-27, T-28 + T-22 b, T-29, T-16 b, T-16 c, T-23, T-9 c ilk kısım, T-21 c (2)(3), T-5 c, T-17 b, T-30 ilk kısım, T-12 c, T-9 c ikinci kısım, T-26 b, T-27 b, T-32, T-33, T-34, T-35, T-36, T-37, T-38, T-39, T-40, T-41, T-42, T-43, T-44, T-45, T-47, T-48, T-49, T-46, T-50, T-51, T-52, T-53, T-54, T-55, T-56; bekleyen: T-9 c transferi örnek gelince, K-60).

## Şu an ne var
- **Tuğçe'nin kabul denemesi geri bildirimi (23.11; Mehmet 25.11'de iletti; K-79):** altı madde + ekran taslağı (`docs/arastirma/tugce-geri-bildirim-2026-11-23.md`). Sıra (Mehmet 25.11 "Evet, bu sırayla"): T-45 mizansız cari kodu → T-46 mizan yükleme sorunu (25.11'de neden bulundu: dosya adındaki "İ"; düzeltmesi ana kodda) → T-47 güven yüzdeleri → T-48 onaylanan banka kayıtlarının yeri → T-49 banka kesinti hesapları → T-50 toplu yükleme → T-51 işleme merkezi ekranı.
- **T-51 işleme merkezi ana kodda (25.11; dal `t51-isleme-merkezi`; K-84; Mehmet 10:09 "B: iki sütun", 10:25 iki düğme — Standart / GİB görünümü, "hangisine basarsa onu kullansın"; 14:55 "Ana koda al"):** onay kuyruğu iki sütun: üstte sayı kartları (onay bekleyen, kontrol gerekli, hazır, bugün onaylanan), altında Önceki / Sonraki çubuğu; solda belge hep açık, sağda önerilen fiş, nedenler, kontroller, borç = alacak satırı ve karar düğmeleri. Faturada iki düğme: "Standart görünüm" (okunan bilgilerle düzenli fatura) ve "GİB görünümü" (faturanın kendi şablonuyla, portaldaki gibi); seçim hatırlanır, GİB görünümü olmayan faturada düğme kapalı. GİB görünümü sunucuda çizilir (tarayıcı fatura şablonunu artık çalıştırmıyor); şablon dosyaya ve ağa erişemez, çıktısı temizlenir, betiksiz çerçevede gösterilir — QR kod gibi betikli parçalar görünmez. Faturanın aslı artık saklanıyor (göç 0027; şablon büro başına bir kez); bu özellikten önce yüklenmiş fatura aynı dosya yeniden yüklenince GİB görünümünü kazanır. Yeni kitaplık lxml (sabit sürüm); kapıda (nginx) GİB adresi için ayrı blok. Bayrak `ISLEME_MERKEZI` (kapalı başlar, pakette açık). Kanıt `docs/gorevler.md` T-51. Pakette denendi (25.11 14:21–14:52; deneme paketi ayrı adla, iş bitince silindi; Mehmet'in `constat-uygulama` paketine dokunulmadı): kapıdan 24 denetim, tarayıcı, yedek + geri yükleme provası, derlenmiş kodla bütün testler (692 geçti, 7 atlandı; T-51'in 7 testi kutuda 7/7). 🔴 Bulgu: lxml'in resmî ikili paketi GNU libiconv'u (LGPL-2.1) gömülü taşıyor; mühür yalnız psycopg'yi dışarıda tutuyordu (K-74 g) — Mehmet 14:58 "psycopg yolu" (K-85) → T-52. Sıradaki: yeni paket hazır (T-45 … T-52; aşağıda), GitHub'a yükleme Mehmet "gönder" deyince. Disk: SofGuard videosu bitti (SofGuard oturumu bildirdi; önbellekler temizlenmiş); paket denemesinden hemen önce C: diskinde 21,9 GB boş — paket yapımına yer var.
- **T-52 lxml'in gömülü LGPL parçası ana kodda (25.11; dal `t52-lxml-lgpl`; K-85; Mehmet 14:58 "psycopg yolu", 15:45 "Ana koda al"):** lxml 6.1.3'ün resmî ikili paketi GNU libiconv 1.18'i (LGPL-2.1) gömülü taşıyor. psycopg'deki yol: lxml'in klasörleri mühürün dışında (kullanıcı LGPL hakkıyla değiştirebilir; kitaplık klasörüne konan dosya yine yakalanır); lisans dosyasının 1. bölümü "LGPL bileşenler" (psycopg + lxml'in içindeki GNU libiconv: sürüm, telif, değiştirme hakkı, kaynak), yazılı teklifte libiconv; ekrandaki açık kaynak satırında GNU libiconv'un telif notu (giriş sayfası, sol menü); LICENSE değişmedi. Paket betiğine yeni denetim: lisans METNİNDE GPL / LGPL / AGPL / MPL izi olan her kitaplık adı ve sürümüyle incelenmiş olmalı (`teslim/lisans_incelemesi.py`), yoksa paket yapılmaz — lisans ifadesi her şeyi söylemiyor. Kanıt `docs/gorevler.md` T-52. Tuğçe'nin bilgisayarındaki pakette yok: bir sonraki paketle gider.
- **Tuğçe'nin yeni paketi GitHub'da (25.11 20:41; Mehmet 19:59 "Paketi hazırla; hem açık kodu yolla hem de kapalı olanı"):** sürüm 0.1.0-20261125.2022, kaynak ddb4e92 (T-45 … T-56; 16:03'te yapılan 0.1.0-20261125.1603 hiç yüklenmedi, içeriği bunda), korumalı depoda (constat-calistir) Releases'te "Latest" — zip 255.936.024 bayt, SHA-256 e8667cd0dba3f6b2f8f67bbfbe50b33318ee1935723b33f8d15dceff7ee3c1bf (GitHub'ın özeti yereldekiyle aynı). Açık anahtar Mehmet'inki; gizli paket izi defterden ("Tuğçe müşteri denemeleri", dağıtım), Tuğçe'nin kurulum numarası bu izi taşıyor. Paket betiği yedi adımda geçti. Denendi: geliştirme paketi ayrı adla, kapıdan 24 denetim (pano, arama — "gida" ile "Gıda" —, zil, benzer faturalar, kuyrukta KDV / vade, ekranın yeni uçları; derleme denetimi 210 modül; yedek + geri yükleme provası 37 tablo); teslim paketiyle ayrı klasöre yeni kurulum (şema 27, giriş 200, pano açık) ve 23.11 paketinin üstüne güncelleme (güncelleme öncesi yedek geri yüklenerek doğrulandı, şema 26 → 27, kurulum numarası aynı: Tuğçe'nin lisansı geçerli kalır); deneme kurulumları, birimleri ve imajları silindi. Korumalı depoda üçüncü taraf lisans dosyası da güncellendi (912a39c; T-52'nin libiconv bölümü — 16:03 notundaki "yalnız zip" eksikti; kurulum dosyaları ve LICENSE gerçekten aynı). Açık depo (constat) güncel main'le gönderildi (gönderilen commit'ler tarandı: gizli anahtar, belirteç, şifre, paket izi, lisans anahtarı, kurulum numarası, gerçek ad / kimlik no / IBAN yok). Tuğçe'nin yapacağı: zip → Engellemeyi kaldır → Tümünü ayıkla → kur.cmd (veri ve lisans kalır). Tuğçe'ye haber Mehmet'te.
- **T-56 pano dördüncü parça ana kodda (25.11; dal `t56-hizli-sorular`; K-86 g; Mehmet 19:19 "Ana koda al"):** PANO açıkken onay ekranında özetin altında sohbetsiz üç düğme — "Bu hesap neden?" nedenlere, "KDV kontrolü" kontrollere götürür ve çerçeveler (bilgi zaten panelde), "Benzer faturalar" aynı karşı tarafın önceki faturalarını ve kaydedildiği ana hesabı gösterir (onay bekliyor / kaydı yok). Yeni bayrak yok. Kanıt `docs/gorevler.md` T-56. Böylece Tuğçe'nin 23.11 pano taslağının kalanı bitti (K-86); bilerek yok: "%98 doğruluk", gerçek sohbet, koyu menü; Bugün'de Onayla düğmesi (K-86 f). Dördü 19:19'da ana koda alındı (main'de sırayla T-53 → T-56); Tuğçe'nin paketi 0.1.0-20261125.2022 bunları taşıyor (GitHub'da).
- **T-55 pano üçüncü parça ana kodda (25.11; dal `t55-arama-bildirim`; K-86 a, h; Mehmet 19:19 "Ana koda al"):** PANO açıkken üst çubukta genel arama (mükellef unvan / VKN, fatura numara / karşı taraf / VKN, hesap kod / ad; büro içinde; Türkçe harf farkı yok; grup başına 5; onay bekleyen fatura onay ekranında, öteki Belgeler'de, hesap Defterler'de muavinle açılır) ve bildirim zili (onay bekleyen, mizanı eski / yok, lisans bitiyor, yedek — yalnız yöneticiye; saklanmaz, durum düzelince düşer). Yeni bayrak yok. Kanıt `docs/gorevler.md` T-55.
- **T-54 pano ikinci parça ana kodda (25.11; dal `t54-bugun-panosu`; K-86; Mehmet 19:19 "Ana koda al"):** PANO açıkken Bugün sayfası pano gibi — sağ üstte dönem (son 7 / 30 / 90 gün, tarayıcıda hatırlanır), dört kart (işlenen fatura ve onaylanan fiş önceki döneme göre eğilimle; önceki dönemde yoksa yüzde yazılmaz; onay bekleyen ve kontrol gerekli "şu an"), sıradaki belge (onaylanmaz: "Onay kuyruğunda aç" o öneriyi onay ekranında seçili açar — K-86 f), son işlemler (son 30 günün en yeni 8 işi; kaynak işlerin kendi tabloları, denetim kaydı uygulamaya kapalı; yükleyeni tutulmayan işte kim yok). Yeni bayrak yok. Kanıt `docs/gorevler.md` T-54.
- **T-53 pano birinci parça ana kodda (25.11; dal `t53-pano-onay`; K-86; Mehmet 16:30 "bunları diyorum", 16:31 "doğruluk koyma, çelişenleri yapma", 19:19 "Ana koda al"):** menüde "Onay kuyruğu"nun yanında bekleyen sayısı (karar verilince hemen, yoksa dakikada bir yenilenir); onay ekranının özetinde KDV ve vade (vadesiz faturada "Yok"); belge bölmesinde küçült / %100 / büyüt (yalnız faturada, %50–%200), tam ekran ve yazdır (yalnız belge basılır; "indir" yok, K-86 c). Bayrak `PANO` (kapalı başlar, compose'da açık). Kanıt `docs/gorevler.md` T-53. Tuğçe'nin paketi 0.1.0-20261125.2022 bunları taşıyor (GitHub'da, 25.11 20:41).
- **Pano: Tuğçe'nin 23.11 pano taslağı bitti (K-86; T-51 ortası, T-53 … T-56 kalanı; ana kodda 25.11 19:19):** yapılan — menüde onay sayısı, onay özetinde KDV ve vade, belge büyütme / tam ekran / yazdır (T-53); Bugün panosu: dönem, eğilimli kartlar, sıradaki belge, son işlemler (T-54); üstte arama ve bildirim zili (T-55); onay ekranında "Bu hesap neden? · KDV kontrolü · Benzer faturalar" (T-56). Bilerek yok: "%98 doğruluk" (K-81), gerçek sohbet (K-30), koyu menü (T-39), "İndir" (yerine Yazdır, K-86 c), Bugün'deki sıradaki belgede Onayla (K-86 f). Tuğçe'nin paketi: 0.1.0-20261125.2022 (GitHub'da, 25.11 20:41). Taslağın resmi depoda yok: oturum kaydında (25.11 02:18, ek olarak).
- **T-50 toplu fatura yükleme ana kodda (25.11; dal `t50-toplu-yukleme`; K-83, Mehmet 08:47 "Faturalar birlikte", 09:53 "Ana koda al"):** Belgeler'de birden çok XML / ZIP seçilir; üstteki yükleme kutusuna birden çok dosya bırakılınca program hepsine bakar, faturaları tek "Yükle" ile sırayla yükler, fatura olmayanları adlarıyla söyler (tek tek yüklenir); sonunda tek özet (eklendi, zaten vardı, bu mükellefin değil, okunamadı; sorunlu dosyalar adlarıyla); oturum ya da ağ hatasında durur, yüklenmeyen dosyaları söyler. Yalnız ekran; bayrak `TOPLU_YUKLEME` (kapalı başlar, pakette açık). Kanıt `docs/gorevler.md` T-50. Tuğçe'nin bilgisayarındaki pakette yok: bir sonraki paketle gider.
- **T-46 Türkçe harfli dosya adları ana kodda (25.11; dal `t46-dosya-adi`; Mehmet 08:52 "Önce hatayı düzelt", 09:27 "Ana koda al"):** adında ı, İ, ş, ğ olan dosya hiç yüklenmiyordu (tarayıcı isteği göndermiyor, ekran "Sunucuya ulaşılamadı" diyordu); Tuğçe'nin örnek paketinde bu harfli iki dosya var, ikisi de mizan — kabul denemesindeki mizan sorunu büyük olasılıkla bu. Ekran adı yüzde kodlamasıyla gönderir, sunucu tek yerde çözer; bütün yüklemeler. Tuğçe yeni paketle mizanını yeniden yükleyince kesinleşir (S8 buna göre değişti). Kanıt `docs/gorevler.md` T-46. Tuğçe'nin bilgisayarındaki pakette yok: bir sonraki paketle gider.
- **T-49 banka kesintisinin hesabı ana kodda (25.11; dal `t49-banka-kesinti-hesabi`; K-82, Mehmet "Evet, böyle": önce büronun kendi geçmişi, tablo yalnız geçmiş yoksa; Mehmet 08:31 "Ana koda al"):** para çıkışındaki kesintinin türü açıklamadan tanınır (BSMV, kredi faizi, POS kesintisi, banka hizmet ücreti, kredi kartı borç ödemesi); hesap önce müşavirin aynı açıklamada seçtiği hesaptan, sonra büronun aynı türde kullandığı hesaptan (müşavirin son kararı, yoksa geçmiş defter), geçmiş yoksa Tuğçe'nin tablosundan (mükellefin planında adı uyan yaprak) seçilir; BSMV bağlı olduğu masrafı izler; hesap eşleşme satırında nedeniyle görünür; elle banka giderinde hesap seçilir (yalnız gider hesapları), program hatırlar; banka fişi bu hesabı yazar; kart borcu 309'a "Hesap" olarak. Bayrak `BANKA_KESINTI_HESABI` (kapalı başlar, pakette açık). Gerçek defterde (3 ay, zaman ayrımlı): 112 kesintide 75 doğru, 4 yanlış (33'ünün gerçeği defterde yok); eski kural yalnız banka gideri sınıfında 52 doğru, 4 yanlış (POS kesintileri), kredi faizi ve kart borcu (23) hiç öneri almıyordu. 7/B karşılıkları ve mevduat faizi örneği Tuğçe'ye soru S9 olarak biriktirildi. Kanıt `docs/gorevler.md` T-49. Tuğçe'nin bilgisayarındaki pakette (v0.1.0-20261123.0245) yok: bir sonraki paketle gider.
- **T-48 onaylanan banka kayıtlarının yeri ana kodda (25.11; dal `t48-banka-karar-yeri`; Mehmet 03:44 "Ana koda al"):** banka eşleştirmede onay / elle bağlama mesajı hareketin "Kararlar" sekmesine taşındığını söyler ve oraya götüren düğme taşır (sekme zaten ekrandaysa düğme yok); ret mesajı "Eşleşmeyenler"i söyler; sekmelerin üstünde kısa akış satırı (banka fişi açıkken fişlerin onay kuyruğunda onaylandığını da söyler); banka fişi önerisi çıkınca mesajda "Onay kuyruğunda gör" bağlantısı. Yalnız ekran; kanıt `docs/gorevler.md` T-48; tarayıcıda ayrı deneme veritabanıyla görüldü. Tuğçe'nin bilgisayarındaki pakette yok: bir sonraki paketle gider.
- **T-47 güven yüzdeleri ekrandan kalktı, ana kodda (25.11; dal `t47-guven-yuzdesi`; Mehmet 03:18 "Ana koda al"; K-81):** onay kuyruğunda, belgenin önerisinde ve banka eşleştirmede yüzde ve "Yüksek / Orta / Düşük" yok; yüksek güven "Hazır", öbürleri "Kontrol gerekli"; süzgeç Hepsi · Kontrol gerekli · Hazır; kalibrasyon satırları yalnız Ölçüm sayfasında. Yalnız ekran; kanıt `docs/gorevler.md` T-47.
- **T-45 mizan yokken yeni cari kodu ana kodda (25.11; dal `t45-mizansiz-cari-kodu`; Mehmet 03:03 "Ana koda al"; K-80):** mizan yokken her firmaya ayrı sıralı kod (eskiden kökün kendisi 120 / 320, ikinci firma onayda reddediliyordu), öneride "mizan yok" uyarısı, 409'da kodun kimde olduğu ve sıradaki boş kod. Kanıt `docs/gorevler.md` T-45; tarayıcıda ayrı deneme veritabanıyla görüldü. Tuğçe'nin bilgisayarındaki pakette (v0.1.0-20261123.0245) yok: bir sonraki paketle gider.
- **Korumalı teslim paketi (T-42) ana kodda (23.11; dal `t42-korumali-paket`; Mehmet 00:52'de "Ana koda al"; K-73, K-76):** paketi tek komutla yapan,
  içini denetleyen ve tek zip'e koyan betik (`teslim/paketle.py`); müşteride çift tıkla kuran, güncelleyen ve onaran kurulum betiği
  (`kur.cmd`); Tuğçe için müşteri rehberi; paketin içinden çıkarılan açık kaynak lisans listesi. Lisans taramasında veritabanı
  sürücüsünün (psycopg) LGPL olduğu çıktı: klasörleri mühürden çıkarıldı, ekranda açık kaynak satırı eklendi (K-76). Geçici
  anahtarla müşteri yolu baştan sona denendi. Kanıt: pytest 699 + 9 atlandı (kaynak kod); derlenmiş kodla kutuda 660 + 1 atlandı, 2 test kutunun saati yüzünden kırmızı (gece 00–03 arası kutu UTC'de, program Türkiye gününü sayıyor; Türkiye saatiyle yeniden koşunca 2/2 geçti — kodla ilgisiz, testlerdeki eski bir saat dilimi açığı; 23.11'de düzeltildi: testler "yarın"ı Türkiye gününden alıyor), görüntü testleri kutuda 8/8; vitest 241/241, tip 0, build 0; bozma 18/18 (17 sunucu + 1 ekran); deneme paketi geçici anahtar ve deneme dağıtımı iziyle yapıldı (239 MB; imajın içinde denetim tuttu, iz zip'in metinlerinde, yapım günlüğünde ve imajın geçmişinde yok), müşteri gibi kuruldu (kur.ps1, 3,5 dk), lisans yolu (anahtarsız veri 403 → numaradan deneme dağıtımı → müşterinin adıyla anahtar → kayıt → 200), ilk otomatik yedek kurulum klasöründe, tarayıcıda giriş sayfası ve sol menüde açık kaynak satırı (konsolda hata yok), onarım (kurulum klasöründen, 36 sn; lisans geçerli kaldı), eski sürüm temizliği (en yeni öteki kalır, yerel imajlara dokunulmadı), LGPL: değiştirilmiş psycopg ile mühür tutuyor, kitaplık klasörüne konan .pth yakalanıyor; deneme kurulumu, birimleri, imajları, geçici anahtar ve zip silindi. Telif notuna LGPL cümlesi ana kodda (23.11, Mehmet "Evet, ekle" ve "Ana koda al"; K-76 e;
  dal `t42-lgpl-cumlesi`): LGPL bileşenlerini değiştirmek ve bunun hatasını ayıklamak için tersine mühendislik yasak değil (iki dilde;
  `Telif.test.tsx` denetler). Müşteri kararları ana kodda (23.11, Mehmet; K-77; dal `t42-musteri-kararlari`): sözleşme ekranı
  müşteri paketinde hep açık (paket betiği sözleşmesiz teslim paketi yapmaz; metin taslakken teslim paketi yapılmaz), telif notunda ad
  "Geliştirici", deneme süresi 7 gün; müşteri rehberi buna göre (iki "KARAR BEKLİYOR" kalktı, kurulum sırası düzeldi: lisans →
  sözleşme → şifre); Geliştirici için anahtar tarifi `araclar/lisans/TARIF.md`. Kaynak kodu için yazılı teklif ana kodda (23.11, Mehmet
  "Evet, ekle"; K-76 e; dal `t42-kaynak-kodu-teklifi`): lisans dosyasının 5. bölümünde iki dilde — en az üç yıl, isteyen herkese,
  ücretsiz; Constat'ın kendi kodu kapsam dışı. Sözleşme metni sürüm 1 kesin (23.11, Mehmet "Evet, kesinleştir"; K-78; dal
  `t42-sozlesme-surum-1`): "(TASLAK)" kalktı, 3. maddeye açık kaynak ve LGPL istisnası (telif notuyla aynı); hukukçu görüşü paralel.
  Gerçek gizli anahtar ve deneme dağıtımı izi üretildi (23.11, Mehmet tarifle; USB kopyası D:'ye alındı). **Gerçek teslim paketi
  hazır:** `teslim/cikti/constat-0.1.0-20261123.0245.zip` (239 MB, kaynak 8c6ce7b); müşteri gibi kuruldu, Mehmet'in 7 günlük anahtarı
  kabul edildi, kesinleşmiş sözleşme ekranı görüldü, deneme kurulumu silindi. **GitHub'a gönderildi (23.11 03:20–03:24, Mehmet
  "Gönder"):** açık depo güncel main; korumalı depo `parity-finance-platform/constat-calistir` açıldı (özel), ilk sürüm
  v0.1.0-20261123.0245 (zip) Releases'te; Tuğçe ikisini de okuma izniyle görüyor. **T-42 bitti.** Sıradaki: K-58'in 6. adımı, kabul
  denemesi (Tuğçe) — 23.11 03:29 Mehmet WhatsApp'tan haber verdi: Tuğçe önce kendi bilgisayarına kurup deneyecek, kurulum numarasını
  Mehmet'e gönderecek → 7 günlük anahtar (`araclar/lisans/TARIF.md`; parolayı Mehmet yazar, çıktı dosyaya, gerisini Claude yapar). Yeni sürüm yolu AGENTS §4'te. Depo kökündeki Mehmet'in `Yeni Metin
  Belgesi.txt` dosyası (okunmaz, commit edilmez) 25.11'de paket öncesi açılmadan Masaüstüne alındı: `Yeni Metin Belgesi (constat).txt` (orada aynı adlı başka dosya vardı); depo kökü temiz.
- **Deneme dağıtımı izi (T-44) ana kodda (22.11; Mehmet 23:35'te "Tek deneme paketi"; K-75):** Tuğçe'nin müşteri denemeleri için tek
  paket; lisans aracında izi "deneme dağıtımı" diye işaretleniyor (`paket-izi --dagitim`), bu paketten gelen numaraya anahtar her
  müşterinin adıyla üretiliyor (araç durmuyor, hangi paket olduğunu söylüyor). Yalnız araç değişti. Kanıt: araç testleri 8/8 (test_lisans_araci.py + test_lisans_araci_iz.py, 1 yeni test), bozma 5/5; program kodu değişmedi (araç hiçbir pakete girmez): son tam koşular T-43'teki gibi geçerli.
- **Değişiklik kilidi (T-43) ana kodda (22.11; K-58'in 5. işinin üçüncü parçası; dal `t43-muhur`; Mehmet
  23:30'da "Ana koda al"; K-74):** teslim paketinde paketin dosyalarının özetleri derlenmiş koda gömülüyor (Mehmet 22:50'de "Mühür");
  değişen, eklenen ya da silinen dosya varsa program açılmıyor, kurulum duruyor ve hangi dosya olduğunu söylüyor; kutular salt okunur.
  Kanıt: pytest 660 + 9 atlandı (kaynak kod); derlenmiş kodla kutuda 661 + 3 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok); vitest 241/241, tip 0, build 0; bozma 14/14. Mühürlü teslim paketi geçici bir anahtar ve iziyle ayrı adla yapılıp kuruldu: mühür aşaması 5 klasörde 3.485 dosya, derleme denetimi "lisans her zaman zorunlu, gizli paket izi ve mühür gömülü"; kurulum ve sunucu mühür denetiminden geçip açıldı, kutular salt okunur (sunucu, yedekçi, ekran); deneme anahtarıyla uçtan uca akış (fatura → öneri → onay, Z raporu fotoğrafı okundu) ve elle yedek çalıştı. Kurcalama: çalışan kutuda dosya yazılamadı ("Read-only file system"); başlatma betiği değiştirilip kitaplığa .pth eklenerek yeniden yapılan imajda kurulum "mühür tutmuyor (2 fark): /kutu/baslat.py değişmiş; …/sizinti.pth eklenmiş" diye durdu, sunucu doğrudan da açılmadı; mühürlü imaja dönünce yeniden açıldı. Sonra paket, yedekleri, imajlar ve geçici anahtar silindi. Ana koda alınırken geliştirme paketi de salt okunur kutularla kurulup denendi (aynı sonuç), sonra silindi. Sırada:
  korumalı deponun kalan kararları (~~deneme izi~~ T-44, sözleşme, sahibin adı, gerçek gizli anahtar).
- **İki özel depo (T-42) sürüyor (22.11; Mehmet 22:34; K-73):** GitHub `parity-finance-platform` altında `constat` (açık: bütün
  kaynak kodu, Tuğçe kurcalar) ve `constat-calistir` (korumalı hazır paket, Tuğçe müşterilere deneme için verir). Açık deponun
  rehberi güncellendi (amaç, klonlama, kurcalama ortamı), bütün geçmiş tarandı (temiz) ve 22:46'de gönderildi: açık depo `parity-finance-platform/constat` açıldı (özel) ve main gönderildi (eb161f4; GitHub'daki main yereldekiyle aynı); Tuğçe kuruluşun üyesi olarak okuma izniyle görüyor (davet gerekmedi), ortak hesap yönetici.
  Korumalı depo için sırada:
  ~~değişiklik kilidi~~ (22.11 bitti: mühür, T-43), ~~lisans metinleri, hazır imajlar ve rehberi~~ (23.11: ana kodda),
  Geliştirici'nin gerçek gizli anahtarı.
- **Gizli paket izi (T-41) ana kodda (22.11; K-58'in 5. işinin ikinci parçası; dal `t41-gizli-iz`; Mehmet
  22:30'da "Ana koda al"; K-72):** her teslim paketine büroya özel gizli bir iz gömülüyor (Mehmet 21:49'da "İz + lisans"). Kurulum
  numarası izi örtülü taşıyor; lisans aracı numaradan paketin kime verildiğini okuyor, başka büronun paketinden gelen numaraya
  anahtar üretmeden duruyor; anahtar yalnız o pakette geçiyor. İzsiz teslim paketi yapılmıyor ve açılmıyor.
  Kanıt: pytest 653 + 8 atlandı (kaynak kod); derlenmiş kodla kutuda 653 + 3 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok); vitest 241/241, tip 0, build 0; bozma 17/17. Teslim paketi geçici bir gizli anahtar ve "Örnek Büro A" iziyle ayrı adla yapılıp kuruldu: derleme denetimi "lisans her zaman zorunlu, gizli paket izi gömülü"; kutudaki derlenmiş programda iz defterdekiyle aynı; lisans ucunun cevabında iz geçmiyor; lisans aracı ekrandaki kurulum numarasından paketin "Örnek Büro A"ya ait olduğunu okudu, "Örnek Büro B" adına anahtar üretmeden durdu; doğru büroya üretilen anahtar tarayıcıda girilince program açıldı (konsolda yalnız girişten önceki "oturum yok"); ekran görüntüleri docs/ekran/t41-*.jpg; sonra paket, yedeği, geçici anahtarlı imaj ve geçici anahtar silindi. Ana koda alınırken geliştirme paketi de son hâliyle kurulup denendi (aynı sonuç), sonra silindi. Sırada: hazır paketin kalan
  parçası (değişiklik kilidi), lisans metinleri. Tuğçe'ye göndermeden önce (Mehmet 22:31 "tuğçeye göndermeye hazır mı ?" → henüz değil): Claude'da değişiklik kilidi (seçenekler sunuldu), paketin içinde lisans metinleri (Nuitka dahil), teslim biçimi (kaynak kodsuz hazır imajlar + Tuğçe için kurulum belgesi); Mehmet'te gerçek gizli anahtar (kendi bilgisayarında, USB kopyası), LICENSE'ta sahibin adı, sözleşme kararı (hukukçu / ilk denemede kapalı), GitHub özel deposu. Sonra Tuğçe'nin izi ve anahtarıyla paket, depoya yükleme, kabul denemesi.
- **Kod gizleme (T-40) ana kodda (22.11; K-58'in 5. işinin ilk parçası; dal `t40-makine-kodu`; Mehmet
  19:54'te "Ana koda al"; K-71):** pakette arka ucun okunur kodu yok: program kutuda makine koduna derleniyor (Mehmet 18:38'de
  "Makine kodu"). Yapım her modülün derlendiğini, çıktıda kaynak olmadığını ve lisans ayarını denetliyor; tutmazsa paket çıkmıyor.
  Testler derlenmiş hâliyle koşuyor. Kurulum, yedek ve otomatik yedek komutları yeni çalıştırıcıyla (derlenmiş kod `python -m` ile
  çalışmıyor). Kanıt: pytest 643 + 8 atlandı (kaynak kod); derlenmiş kodla kutuda 646 + 2 atlandı (lisans aracı kutuya girmez, gerçek mizan bu makinede yok), görüntü testleri kutuda 8/8; vitest 241/241, tip 0, build 0; bozma 12/12 (+ derleme denetimi gerçek derlenmiş dosyada 3/3). Paket ayrı adla, derlenmiş hâliyle kurulup denendi: arka uç kutusunda uygulamanın .py dosyası 0, içe aktarılan uygulama derlenmiş ve belge metinsiz; kurulum (göçler, NACE) ve otomatik yedek çalıştırıcıyla hatasız; giriş, mükellef, mizan, fatura → öneri → onay, Z raporu fotoğrafı görüntüden okundu (tutarlı), KDV durumu, ölçüm, Bugün, öğrenilenler, yedekler; elle yedek alındı ve geri yüklenerek doğrulandı (36 tablo); sonra silindi (bıraktığı iki deneme yedeği de). Lisanslı teslim paketi geçici bir açık anahtarla derlendi: derleme denetimi "lisans her zaman zorunlu", derlenmiş modülde anahtar aynı; imaj silindi. Ana koda alınırken paket son hâliyle yeniden kurulup denendi (aynı sonuç), sonra silindi. Sırada: hazır paketin öteki parçaları tek
  tek (gizli iz,
  değişiklik kilidi, Tuğçe'ye ulaşma yolu, lisans metinleri — Nuitka da listelenecek).
- **Görünüş (T-39) ana kodda (22.11; K-58'in 4. işinin son konusu; Mehmet 18:28'te "Ana koda al"; K-70):** siyaha yakın lacivert kalktı: ana düğmeler ve seçili etiketler mavi, giriş sayfasının sol paneli mavi, soldaki menü beyaz
  (Mehmet iki seçenekten "Beyaz menü"yü seçti; K-70). Yalnız renk; davranış aynı. Kanıt: vitest 241/241, tip 0, build 0 (sunucu tarafına dokunulmadı; davranış değişmedi — doğrulama tarayıcıda gözle); tarayıcıda
  sahte veriyle görüldü. Paketin ayarına dokunulmadı. **Arayüzün altı konusu bitti.** Sırada: K-58'in 5. adımı (hazır paket: kod
  koruması — yöntemi Mehmet'e sorulacak —, gizli iz, değişiklik kilidi, lisans metinleri).
- **KDV durumu sayfası (T-38) ana kodda (22.11; K-58'in 4. işinin 5. konusu; Mehmet 17:18'te "Ana koda al"; bayrak `KDV_DURUMU`, pakette
  zaten açık; K-69):** soldaki menüde "KDV durumu": ay seçilir (varsayılan geçen ay), her mükellef bir satır — hesaplanan, indirilecek,
  önceki aydan devreden, sonuç, 2 No'lu, durum (onay bekleyen belge, ay kapalı / açık, kayıt yok). Devreden bilinmiyorsa "Bilinmiyor";
  onay bekleyen belge varsa "rakam eksik olabilir". Excel / PDF ve e-posta metni yok (Mehmet "Evet, çıkar", K-69). Kanıt: pytest 639 + 8 atlandı, vitest 241/241, tip 0, build 0, bozma 13/13;
  tarayıcıda sahte veriyle görüldü. Paketin ayarına dokunulmadı (bayraklar açık). Sırada: arayüzün son konusu (görünüş).
- **Vergi türü adları resmî listeyle (T-37) bitti (22.11; T-35'in ikinci yan bulgusu; Mehmet "Evet, düzelt"; bayraksız düzeltme, K-68):**
  programın vergi türü listesi GİB'in resmî listesiyle eşitlendi: 7 yanlış ad düzeltildi (1048, 9021, 0073–0077), 4071 dahil 11 eksik
  kod eklendi. Faturada vergi adı yazmıyorsa ekranda artık doğru ad görünür. Kanıt: pytest 639 + 8 atlandı, vitest 236/236, tip 0, build 0, bozma 4/4; tarayıcıda sahte veriyle görüldü.
  Sırada: arayüzün kalan konuları (KDV durumu sayfası, görünüş); Öğrenilenler'de elle düzeltme önerildi.
- **Satış hesabı: oran yazmayan yaprak (T-36) bitti (22.11; T-35 yan bulgusu; Mehmet "Evet, düzelt"; bayraksız düzeltme, K-67):**
  satış önerisi faturadaki oranın 600 alt hesabını bulamayınca artık oran yazmayan 600 yaprağına yazıyor (birden çoksa en çok
  kullanılan); o da yoksa üst hesap. Her düşüş öneride nedeniyle görünür ve güveni düşürür; Z raporu önerisi de aynı. Eskiden üst
  hesaba nedensiz yazılıyordu. Kanıt: pytest 638 + 8 atlandı, vitest 236/236, tip 0, build 0, bozma 11/11; tarayıcıda sahte veriyle görüldü. İkinci yan bulgu (vergi kod listesi) T-37'de düzeltildi.
- **Öğrenilenler ekranı (T-35) ana kodda (22.11; K-58'in 4. işinin 4. konusu; Mehmet 13:54'te "Ana koda al"; bayrak `OGRENILENLER`
  kapalı başlar, pakette açık; K-66):** mükellef sayfasında "Öğrenilenler" sekmesi: kayıt kuralları (Ayarlar'dan taşındı), cari eşlemeleri, tevkifat
  hesapları, KDV dışı vergi hesapları, banka açıklama kalıpları; her satırda nereden öğrenildiği (hesap adından / geçmiş defterden /
  onayınızdan / düzeltmenizden). Yalnız gösterir; elle düzeltme sonraki adım. Bayrak `OGRENILENLER` kapalı başlar. Kanıt: pytest
  635 + 8 atlandı, vitest 236/236, tip 0, build 0, bozma 33/33; tarayıcıda sahte veriyle görüldü. Ana koda alınırken paket ayrı adla kurulup denendi (öğrenilenler açık; tevkifat satırı hesap adından; düzeltmeden sonra cari eşlemesi ve faturadaki adıyla vergi hesabı; yeni ekran pakette), sonra silindi (bıraktığı deneme yedeği de). İki yan bulgu (ayrı iş, Mehmet'e
  söylendi; `docs/gorevler.md` T-35 notu): satış hesabı planda oranlı değilse öneri 600 üst hesabına nedensiz yazıyordu (T-36'da düzeltildi); resmî vergi kod
  listesinde 4071 yok, 1048'in adı yanlıştı (T-37'de düzeltildi). Sırada: arayüzün kalan konuları (KDV durumu
  sayfası, görünüş); Öğrenilenler'de elle düzeltme (K-36 f'nin ikinci yarısı) önerildi.
- **Bugün sayfasında yapılacaklar (T-34) ana kodda (22.11; K-58'in 4. işinin 3. konusu; Mehmet 12:31'te "Ana koda al"; bayrak
  `BUGUN_YAPILACAKLAR` kapalı başlar, pakette açık):** Bugün sayfasında "Yapılacaklar": mükellef başına onay bekleyen belge, kararı bekleyen banka hareketi, Luca'ya
  aktarılacak kayıt, mizanı yok / eski; etiket işin yerine götürür; onay kuyruğu tek mükellefe süzülebilir. Bayrak `BUGUN_YAPILACAKLAR`
  kapalı başlar. Kanıt: pytest 626 + 8 atlandı, vitest 231/231, tip 0, build 0, bozma 16/16; tarayıcıda sahte veriyle görüldü. Ana koda alınırken
  paket ayrı adla kurulup denendi (yapılacaklar açık; onay bekleyen ve mizansız mükellef doğru sayıldı; mükellef süzgeçli kuyruk çalıştı; yeni ekran pakette), sonra silindi (bıraktığı deneme yedeği de). Sırada: arayüzün kalan konuları (KDV durumu sayfası, öğrenilenler ekranı, görünüş).
- **Mizan uçları yevmiye defterini reddeder (T-33) bitti (22.11; T-32 bulgusu; Mehmet 11:42'de "Evet, düzelt"; bayraksız düzeltme):**
  "Mizan yükle"ye yanlışlıkla verilen yevmiye defteri artık mizan diye kaydedilmiyor: açık uyarı ("Bu dosya bir yevmiye defteri, mizan
  değil"), hiçbir şey yazılmaz, ret sayılır. Gerçek mizanlar (iki düzen) eskisi gibi. Kanıt: pytest 619 + 8 atlandı, vitest 227/227, tip 0,
  build 0, bozma 6/6; tarayıcıda görüldü (mevcut mizan yerinde kaldı). Sırada: arayüzün kalan konuları tek tek (Bugün sayfası, KDV durumu
  sayfası, öğrenilenler ekranı, görünüş).
- **Sekmeli mükellef sayfası ve tek yükleme kutusu (T-32) ana kodda (22.11; K-58'in 4. işinin ilk iki konusu; Mehmet 11:35'te "Ana koda al"; bayrak `TEK_YUKLEME` kapalı başlar, pakette açık):**
  altı konu önerildi (mükellef sayfası düzeni, tek yükleme kutusu, Bugün sayfası, KDV durumu sayfası, öğrenilenler ekranı, görünüş);
  Mehmet ilk ikisi için "Göster" dedi. (1) Mükellef sayfası 6 sekme (Özet, Belgeler, Banka, Kayıtlar, Defterler, Ayarlar), Özet'te
  "Bekleyen işler" (onay / banka / Luca sayıları, satır işin yerine götürür). (2) Tek yükleme kutusu (bayrak `TEK_YUKLEME`, kapalı
  başlar): dosya bırakılır, program içine bakıp türünü KAYDETMEDEN söyler ("Bunu banka ekstresi olarak okudum: …"), emin değilse sorar
  (fotoğraf, taranmış ya da tanınmayan PDF), "Yükle" ya da "Başka tür seç"; dosya türün kendi ucunda yeniden denetlenir.
  🔴 Bulgu: bugünkü "Mizan yükle" ucu yevmiye defterini mizan diye kaydediyor (deneme veritabanında görüldü); tek kutu defteri ayırıyor,
  mizan ucunun düzeltilmesi ayrı iş (Mehmet'e soruldu). Kanıt: pytest 616 + 8 atlandı, vitest 226/226, tip 0, build 0, bozma 41/41; tarayıcıda
  sahte veriyle görüldü, ekran görüntüleri `docs/ekran/t32-*.png` (Mehmet'e gönderildi). Ana koda alınırken paket ayrı adla kurulup denendi (kutu açık; ekstre, defter, e-fatura tanındı, fotoğraf soruldu; tanırken kayıt yok 0 / 0 → 0 / 0; ekstre kendi ucunda eklendi; yeni ekran pakette), sonra silindi.
  Sırada: arayüzün kalan konuları tek tek (Bugün sayfası, KDV durumu sayfası, öğrenilenler ekranı, görünüş); "Mizan yükle" ucunun
  yevmiye defterini reddetmesi T-33 ile bitti.
- **KDV dışı vergilerde öğrenme (T-27 b) bitti (22.11; K-58 sırasının 3. işi; K-62; bayrak `VERGI_OGRENME` kapalı başlar, pakette açık):**
  müşavir bir KDV dışı vergi türünü bir hesaba taşıyınca program o türü (yalnız o türü) bir sonraki faturada ayrı satırda o hesaba
  önerir; düzeltme bekleyen öteki KDV dışı vergili önerileri yeniler; son karar kazanır; özel iletişim vergisinin gidere katılması
  öğrenilmez (kanun). Ölçüm: büro elektrik tüketim vergisini ve kullanım ücretini ayrı bir 770 alt hesabına yazıyor, program ana satıra
  katıyordu (2/2 farklı).
  Kanıt: pytest 597 + 8 atlandı (yeni 9: saf 4, uç 5), vitest 208/208 (yeni 2), tip 0, build 0, bozma 19/19 ilk koşuda (8 saf kural, 9 uç — ikisi T-26 b'nin onay ucunda birleşen yolları —, 2 ekran); gerçek veride büronun fişi bulunan 2 faturada ÖİV bugün de doğru, elektrik tüketim vergisi ve kullanım ücreti büroda ayrı bir 770 alt hesabında, öneride ana satırdaydı (2/2 farklı) — her tür bir düzeltmeden sonra doğru gelir; iki tür birer kez geçtiği için kazanç bu pakette zaman ayrımlı ölçülemedi, deneme verisiyle sınandı; tarayıcıda denendi (ekrandan düzeltme → ikinci elektrik faturası hemen ayrı vergi satırıyla, "onayınızdan öğrenilen hesaba"; telefon faturasında öğrenilmemiş kullanım ücreti ana satırda kaldı); paket ayrı adla kurulup denendi (şema 26; düzeltmeden sonra ikinci faturada vergi ayrı satırda), sonra silindi.
  Sırada: K-58'in 4. işi — arayüz (önce konuşulur).
- **Tevkifat öğrenmesi (T-26 b) bitti (22.11; K-58 sırasının 2. işi; K-61; bayrak `TEVKIFAT_OGRENME` kapalı başlar, pakette açık):**
  tevkifat tablosu artık hesap adlarının üstüne geçmiş defterin tevkifatlı fişlerinden ve müşavirin onayladığı tevkifatlı kayıtlardan
  öğrenilir (öncelik onay → defter → ad), hemen kullanılır; öneri kaynağını söyler, düzeltme bekleyen öteki tevkifatlı önerileri yeniler.
  5/10'da "sorumlu" hesap yalnız kanıtla öğrenilir. Öğrenilen sorumlu hesap olağan KDV seçiminde dışarıda; KDV durumu da sayar.
  Kanıt: pytest 588 + 8 atlandı (yeni 17), vitest 206/206 (yeni 5), tip 0, build 0, bozma 34/34 (31 + 3'ü testler güçlendirilince; 20 saf kural, 10 uç, 4 ekran); gerçek veride (uygulamanın koduyla, zaman ayrımlı) adlar varken öneri değişmedi (360 7/7, KDV satırları 7/7, fiş 6/7); adına tevkifat işareti yazmayan büro benzetiminde 360 2/7 → 7/7, KDV satırları 0/7 → 7/7, fiş 0/7 → 5/7, tevkifatsız alışların KDV'si 2/59 → 59/59 (defter + onay); defterin içinde sırayla öğrenme 17 doğru / 2 bilgi yok / 0 yanlış; tarayıcıda denendi (ekrandan düzeltme → sıradaki tevkifatlı öneri hemen büronun kalıbıyla, "onayınızdan öğrenildi"; defterli mükellefte "geçmiş defterden öğrenildi"); paket ayrı adla kurulup denendi (şema 26; düzeltmeden sonra ikinci fatura büronun kalıbıyla, yüksek güvende), sonra silindi.
  Sırada: K-58'in 3. işi — KDV dışı vergilerde öğrenme (T-27 b).
- **Banka ikinci kısmı (T-9 c) kapandı (22.11; K-58 sırasının 1. işi):** (1) fatura numarası, (2) elle cari, (3) karşı hesap öğrenmesi
  bitti; (4) transferde öteki hesap gerçek veride 0 transfer çıktığı için örnek gelene kadar ertelendi (K-60). Kapanış ölçümü (gerçek
  paket, 638 hareket): müşavire kalan hareket 278 → 149, doğru öneri 259 → 362, doğru oranı %90,3; yüksek güvende %97. Ölçüm eski bir POS
  kusurunu buldu ve düzeltildi (Mehmet "Evet, düzelt"): çıkıştaki kredi kartı ödemesi ve POS gideri artık POS tahsilatı sayılmıyor.
  Üç bayrak pakette açık; paket ayrı adla kurulup denendi, sonra silindi. pytest 571 + 8 atlandı. Sırada: K-58'in 2. işi — tevkifat
  öğrenmesi (T-26 b).
- **T-9 c ikinci kısım (3) karşı hesabı öğrenme bitti (22.11; K-43, K-59; bayrak `BANKA_KARSI_HESAP` kapalı başlar, (2)'deki öğrenme de
  bununla):** banka hareketi elle bir karşı hesaba bağlanır (planın yaprağı; banka ve cari dışında). Müşavirin kararları ve geçmiş
  defterin banka fişleri öğrenilir: benzer açıklamalı harekete o hesap (120 / 320 ise cari) orta güvenle önerilir; ortaklar ve kasa
  önerilir ama hiçbir zaman kendiliğinden yazılmaz. Gerçek veride: 132 öneri, 91 doğru · 3 ana hesabı doğru · 10 yanlış; ortak / kasa
  hareketine cari önerisi 0 ((2)'nin bulgusu kapandı). pytest 570 + 8 atlandı (8 yeni), vitest 201/201, tip 0, build 0, bozma 34/34;
  tarayıcıda görüldü.
- **T-9 c ikinci kısım (2) elle cari bağlama ve öğrenme bitti (22.11; K-28 a, K-59; bayrak `BANKA_ELLE_CARI` kapalı başlar):** banka
  hareketi elle bir cariye bağlanır — listeden (Constat'ın bildiği bütün cariler, kaynağıyla) ya da yeni cari (kodu program bilinen bütün
  kodların üstünden önerir; çakışan kod bağlanmaz). Müşavirin kararları öğrenilir: benzer açıklama (≥ 0,80, tek cari) bir daha gelince
  cari orta güvenle önerilir. Bankada açılan cari aynı adlı firmanın faturasında yeniden kullanılır. pytest 562 + 8 atlandı (11 yeni),
  vitest 197/197, tip 0, build 0, bozma 43/43; tarayıcıda görüldü. 🔴 Gerçek veride öğrenme 46 öneri verdi: 22 doğru, 1 yanlış cari,
  14'ünün gerçek hesabı ortaklar / kasa (bellekte yalnız carili kararlar var). Karşı hesap belleği (sıradaki adım, K-43) eklenince
  simülasyonda bu 14'ün hepsi kalkıyor, 22 doğru kalıyor (3. adımda kapandı: öğrenme artık BANKA_KARSI_HESAP ile, bütün hesapları
  taşıyan bellekle).
- **T-9 c ikinci kısım (1) açıklamadaki fatura numarası bitti (22.11; K-28 b; bayrak `BANKA_FATURA_NUMARASI` kapalı başlar — pakete
  T-9 c ikinci kısmın sonunda eklenecek, paket denemesiyle):** numarası TAM geçen, yönü ve karşı tarafı (ad / VKN) tutan fatura en güçlü
  aday; tutar farklıysa güven orta; numarayla alınan fatura başka hareketin tutar adayı olmaz; aynı numara iki firmadaysa adı geçen
  ayırır. Gerçek pakette 1 hareket numarayla doğru faturaya bağlandı (defterle doğrulandı), yanlış bağlama yok. pytest 551 + 8 atlandı (6 yeni),
  vitest 192/192, tip 0, build 0, bozma 11/11; tarayıcıda görüldü.
- **T-9 c ikinci kısım başladı — başlangıç ölçümü (22.11; K-58 sırasının 1. adımı; kod yok):** gerçek pakette (638 hareket, 510'u
  defterle eşlendi) açıklamada fatura numarası 33 harekette; paketteki faturalar yalnız bir ay olduğu için 3'ü tutuyor (1'i yeni
  kazanç), kalan 30'unun yılı 2026 (paketten önceki aylar). Carisi olan 292 hareketin 72'si "yok" (elle cari). Karşı hesabı öğrenme
  (beş tür dışı 146): eşik 0,80'de 73 doğru · 11 yanlış · 62 öneri yok; 0,50'de 88 · 26 · 32. Elle cari öğrenmesi 0,80'de 31 · 1 · 40.
  Betik ve çıktı `veri/gercek/tugce-ornek-paket/olcum/banka_ikinci_olcum*`. Öğrenme eşiği: sıkı, 0,80 (K-59, Mehmet 22.11).
  Sırada: açıklamadaki fatura numarası (K-28 b), elle cari bağlama ve öğrenme, karşı hesabı öğrenme (K-43), transferde öteki hesap.
- **Saat sayacı eklendi (K-57, 22.11; Mehmet: "Evet, ekle"):** program açıkken geçen gerçek süre ayarlanamayan saatle sayılır;
  bilgisayarın saati her gün biraz geri alınsa da programın zamanı geri gitmez, fark bir günü geçince program "saat geri alınmış"
  der ve kapanır; kilit yeniden açılışta sürer; anahtar yeniden kaydedilince sıfırlanır. Kalan açık: program kapalıyken geri alınan
  saatin aradaki süresi (kesin çözüm internet). pytest 545 + 8 atlandı (2 yeni), bozma 7/7. Ayrıca tarihe bağlı eski bir test düzeltildi (`test_yedek_otomatik`: "bugün" 21.11 diye sabitti, 22.11'de kırmızı çıktı).
- **T-31 (3) yazılı koruma notu bitti (21.11):** depo kökünde `LICENSE` (TR + EN: tüm hakları saklıdır, 5846 sayılı FSEK, izinsiz
  kopyalama / değiştirme / dağıtma / satma / tersine mühendislik yasak, kullanım yalnız lisans anahtarı ve sözleşmeyle); giriş
  sayfasının altında ve kabuğun sol rayının en altında "© 2026 Geliştirici · Tüm hakları saklıdır"; derlenmiş betiğin ilk satırında
  aynı not. Sahibin adı tek yerde (`arayuz/package.json` "author"), LICENSE ile aynı olduğunu test denetler. vitest 192/192 (3 yeni),
  tip 0, build 0, bozma 7/7; tarayıcıda görüldü. Sıradaki: (4) hazır paket.
- **Uzaktan kapatma: kısa süreli anahtar (K-54, 21.11; Mehmet'in seçimi):** anahtar bir aylık verilir, her ay yenisi gönderilir;
  gönderilmezse program süre sonunda kapanır (sunucu yok). Bitiş uyarısı anahtarın süresine göre (aylıkta son 7, yıllıkta son 30
  gün). Aylık yenileme tek komut: `araclar/lisans/lisans_araci.py yenile <gizli.pem> "<eski anahtar>" --bitis …` (kurulum numarası
  ve büro eski anahtardan). pytest 543 + 8 atlandı (2 yeni), vitest 189/189, tip 0, build 0, bozma 16/16; tarayıcıda ayrı deneme veritabanıyla
  görüldü (9 gün kala uyarı yok, 6 gün kala var, yenilenen anahtarla kalktı).
- **T-31 (2) süreli lisans anahtarı bitti (21.11; kod korumasının ikinci parçası; teslim paketinde hep açık, geliştirmede
  `LISANS_ZORUNLU`):** program yalnız Geliştirici'nin imzaladığı, bu kuruluma bağlı ve süresi dolmamış anahtarla açılır; saat bir günden
  fazla geri alınırsa kapanır; anahtarı yönetici girer, bitiş yaklaşınca uyarı (K-54'ten beri eşik anahtarın süresine göre). Lisans yedeğe girmez (başka bilgisayara taşınmaz; Mehmet onayladı, K-55).
  Anahtar aracı `araclar/lisans/` (yalnız Geliştirici'de). Paket denemesi (lisanslı imaj ayrı adla, deneme açık anahtarıyla; `constat-arka-uc:yerel` değişmedi): anahtarsız 403, bozuk anahtar reddedildi, doğru anahtarla açıldı; ortamda LISANS_ZORUNLU=false işlemedi; program kullanıcısı lisans dosyasını değiştiremedi (izin reddedildi); pakette alınan yedekte lisans tablosu yok (34 tablo, geri yüklenerek doğrulandı); bozuk açık anahtarla yapım durdu (imaj oluşmadı); deneme paketi `down -v` ile silindi. Kutu testi 8 geçti (araç testi kutuda bilerek atlanır: araç imaja girmez). pytest 541 + 8 atlandı (16 yeni), vitest 189/189 (9 yeni), tip 0, build 0, bozma 35/35; tarayıcıda ayrı, boş bir deneme veritabanıyla görüldü. **Gerçek imza anahtarını Mehmet üretecek** (paket aşamasında tek
  komut; parolası onda kalır). Sırada: yazılı koruma notu, hazır paket (gizleme, iz, değişiklik kilidi).
- **T-31 (1) açılış sözleşmesi bitti (21.11; K-52 sırasının 2. adımı kod korumasının ilk parçası; bayrak `SOZLESME` kapalı, pakette de
  kapalı — metin TASLAK):** her girişte sözleşme; "okudum, anladım, kabul ediyorum" denmeden hiçbir veri ucu açılmaz; kabul denetimde
  (sürüm, metin özeti). pytest 525 + 8 atlandı, vitest 180/180, bozma 12/12. Metin taslak 3 (K-53, K-56): sahibi şimdilik "Geliştirici", tek
  taraflı iptal ve kapatma hakkı, cezai şart 25.000.000 TL; yetkili mahkeme Adana (Mehmet'in kararı, K-56; madde yalnız iki taraf da tacirse bağlar, HMK 17 — hukukçuya sorulacak). Metinde boş yer kalmadı; hukukçuya gösterilmeden pakette açılmaz. Sırada: yazılı koruma notu, hazır paket (gizleme, iz, değişiklik kilidi). (23.11: metin sürüm 1 kesin, müşteri paketinde ekran hep açık, hukukçu görüşü paralel — K-77, K-78.)
- **T-12 c şifreli otomatik yedek bitti (21.11; K-51 sırasının 12. adımı; bayrak `YEDEKLER` kapalı başlar, pakette açık):** yedekler
  parolayla şifreli (kurtarma kodu da açar), günde bir kendiliğinden alınır (kutuda `yedekci` hizmeti), geri yüklenerek doğrulanır, ikinci
  yere kopyalanır (`CONSTAT_IKINCI_YER`), 14 gün + 12 ay saklanır; yöneticiye Yedekler sayfası ve Bugün'de son yedek satırı. Yeni bağımlılık:
  `cryptography` 50.0.2. pytest 523 + 8 atlandı, vitest 177/177, bozma 28/28; paket denendi. Ayrıntı: `docs/gorevler.md` T-12 c.
- **T-30 ilk kısım KDV durumu hesabı bitti (21.11; K-51 sırasının 11. adımından; bayrak `KDV_DURUMU` kapalı başlar, pakette açık):**
  `GET /api/kdv-durumu?ay=` mükellef başına hesaplanan, indirilecek, sorumlu sıfatıyla, devreden (mizandan ya da önceki aydan; bilinmiyorsa
  söyler), fark, onay bekleyen belge; yalnız Constat'ta onaylanan kayıtlardan; toplamlar iki yoldan. Sayfası arayüz işinde (K-50 d).
  pytest 513 + 8 atlandı, bozma 13/13. Ayrıntı: `docs/gorevler.md` T-30 ilk kısım.
- **T-17 b geç gelen fatura bitti (21.11; K-51 sırasının 11. adımından; bayrak `GEC_FATURA` kapalı başlar, pakette açık):** önceki
  yıla ait alış faturasında fiş tarihi yeni yıla alınınca satırlar kurala göre yeniden kurulur (gider ve mal 689'a, KDV süresi geçtiyse
  KDV de; demirbaşa dokunulmaz), müşavir bakıp kaydeder; 689 seçimi hatırlanır; süresi geçmiş KDV 191'de kalırsa uyarı. Bayraksız:
  geç gelen alıştan kural öğrenilmez. pytest 508 + 8 atlandı, vitest 172/172, bozma 22/22; tarayıcıda görüldü. Ayrıntı: `docs/gorevler.md` T-17 b.
- **T-5 c tanınmayan PDF sayımı bitti (21.11; K-51 sırasının 11. adımından):** okunamayan PDF ekstreler bankasıyla sayılıyor (banka
  PDF'teki IBAN'dan ya da addan tahmin); ölçüm sayfasında "Okunamayan PDF ekstreler" tablosu — hangi bankanın PDF okuyucusunun önce
  yazılacağını rakam söyler (K-29). pytest 500 + 8 atlandı, vitest 167/167, bozma 13/13; tarayıcıda görüldü. Ayrıntı: `docs/gorevler.md` T-5 c.
- **T-21 c (2)(3) Z uyarıları bitti (21.11; K-51 sırasının 11. adımından):** aynı gün hem Z raporu hem satış faturası varsa iki önerinin
  nedeninde de uyarı (tutar düşülmez); tek fotoğrafta birden çok Z raporu sezilirse "raporları tek tek çekin" uyarısı. pytest
  497 + 8 atlandı, vitest 166/166, bozma 9/9; tarayıcıda görüldü. Ayrıntı: `docs/gorevler.md` T-21 c (2)(3).
- **T-9 c ilk kısım bitti (21.11; K-51 sırasının 10. adımının ilk yarısı; bayrak `BANKA_FISI` kapalı başlar, pakette açık):** onaylanan
  banka eşleşmelerinden gün başına tek banka fişi önerisi (büronun düzeni) üretiliyor ve onay kuyruğuna düşüyor, oradan Luca'ya:
  tahsilat / ödeme carisi faturanın kaydından, POS 108, banka masrafı 780; bilinmeyen öteki hesap ya da cari üst hesaba ve nedeniyle.
  Onaylı günün fişine dokunulmuyor. Kalan: elle cari bağlama, açıklamadaki fatura numarasından eşleştirme, kalan hareketlerin geçmiş
  defterden öğrenilmesi (K-43), gerçek veriyle ölçüm. pytest 494 + 8 atlandı, vitest 164/164, bozma 16/16. Ayrıntı: `docs/gorevler.md` T-9 c.
- **T-23 iade faturası bitti (21.11; K-51 sırasının 9. adımı; bayrak `IADE_ONERISI` kapalı başlar, pakette açık):** iade faturası artık
  öneri alıyor: müşteri iadesi 610 + iade KDV'si / müşteri carisi, satıcıya iade satıcı carisi / alıştan iade + ilave edilecek KDV;
  hesaplar planın adlarından, iade edilen faturanın numarası gösteriliyor, güven en çok orta. Gerçek pakette 3 iade faturasının 3'ünde
  öneri büronun fişiyle bire bir (eskiden 3'ü de uygulanamaz). pytest 490 + 8 atlandı, vitest 162/162, bozma 13/13. Ayrıntı: `docs/gorevler.md` T-23.
- **T-16 b + T-16 c dövizli fatura bitti (21.11; K-51 sırasının 8. adımı; DOVIZLI_ONERI'nin arkasında):** tek KDV oranlı dövizli
  faturada TL tutarlar artık ödenecek tutardan geriye kuruluyor (büronun yöntemi): gerçek örnekte önerinin bütün satırları büronun
  fişiyle kuruşu kuruşuna aynı (eskiden KDV'de 4, tevkifatta 22 kuruş fark vardı). Çok oranlı / iskontolu / KDV dışı vergili faturada eski
  yol ve nedeni. Faturada kur yoksa belgenin önerisinin altına müşavir kuru yazabiliyor, öneri o kurla geliyor (internetten kur çekilmez).
  pytest 484 + 8 atlandı, vitest 160/160, bozma 19/19. Ayrıntı: `docs/gorevler.md` T-16 b.
- **T-29 sabit kıymet bitti (21.11; K-51 sırasının 7. adımı; bayrak `SABIT_KIYMET` kapalı başlar, pakette açık):** demirbaş alışı
  artık tutarına bakılarak öneriliyor: yılın sınırının (2026: 12.000 TL; ayar, her yıl güncellenir) altındaysa "doğrudan gider
  yazılabilir" notuyla 770'in küçük demirbaş hesabına, üstündeyse sabit kıymete. Makine ve taşıtta alt sınır yok. Sabit kıymet önerisi
  hiçbir zaman yüksek güvenle gelmiyor; onay ekranında üç soru (bir yıldan uzun mu, ayrı varlık mı / bakım mı / değer artırıcı mı,
  kullanıma hazır mı) cevaba göre hesabı değiştiriyor. Resmî listeden faydalı ömür yazılıyor. Örnekte sabit kıymet alışı olmadığı için
  gerçek veriyle sınanamadı (değişen öneri 0). pytest 475 + 8 atlandı, vitest 157/157, bozma 18/18; tarayıcıda görüldü. Ayrıntı: `docs/gorevler.md` T-29.
- **T-28 sektöre göre sınıflandırma bitti (21.11; K-51 sırasının 6. adımı, T-22 b dahil; bayrak `SEKTOR_SINIFLANDIRMA` kapalı başlar,
  tek komut paketinde açık):** mükellef kartına yan faaliyet kodları eklenebiliyor. Alış kalemi mükellefin faaliyet konusundaysa (NACE
  tanımıyla örtüşüyorsa) kelimesine bakılmadan mal sayılıyor: bilgisayar satan firmanın bilgisayar alışı artık demirbaş değil ticari
  mal. Tanınmayan kalem hizmet firmasında 740, imalatçıda 150'ye gidiyor. Makine, taşıt, demirbaş yalnız o malı satan firmada mal
  sayılıyor. Gerçek veride (ticaret firması) değişen öneri 0, bozulan 0; asıl kazanç hizmet / imalat örneği gelince ölçülecek.
  pytest 467 + 8 atlandı, vitest 154/154, bozma 19/19; tarayıcıda görüldü. Ayrıntı: `docs/gorevler.md` T-28.
- **T-27 özel iletişim vergisi bitti (21.11; K-51 sırasının 5. adımı; bayraksız düzeltme):** alış faturasındaki özel iletişim vergisi
  artık gider satırına eklenmiyor; ayrı satırda 689'un "özel iletişim vergisi" hesabına yazılıyor (kanun gider kaydını yasaklıyor; büro da
  böyle yazıyor). Hesap planda yoksa 689 üst hesabı "yeni hesap" diye öneriliyor. 4081 koduna yanlışlıkla "Telsiz ücreti" deniyordu,
  düzeltildi. Gerçek veride 689 satırı büronun fişiyle aynı. pytest 457 + 8 atlandı, vitest 153/153, bozma 7/7; tarayıcıda görüldü.
  Ayrıntı: `docs/gorevler.md` T-27.
- **T-26 tevkifat bitti (21.11; K-51 sırasının 4. adımı; bayrak `TEVKIFAT_TABLOSU` kapalı başlar, tek komut paketinde açık):** tevkifatlı
  faturalar artık büronun kalıbıyla öneriliyor: alışta KDV iki satır (olağan ve "sorumlu sıfatıyla"), 360'ta faturanın oranının
  kırılımı, matrah adında tevkifat kodu yazan hesapta; satışta tevkifatlı satış ve hesaplanan KDV kırılımı, 136 / 392 izleme çifti.
  Hesaplar mükellefin planındaki adlardan bulunuyor (kod ezberlenmiyor); bulunamayan parça eski yolla yazılıp nedeni söyleniyor, güven
  düşüyor. Gerçek veride 7 tevkifatlı alış faturası: fiş bütünüyle büronunkiyle aynı 0 / 7 → 5 / 7 (360 kırılımı 7 / 7, KDV bölünmesi
  7 / 7). pytest 454 + 8 atlandı, vitest 153/153, tip 0, build 0, bozma 23/23 (20 sunucu, 3 ekran). Kalan: müşavirin düzeltmesiyle tablonun öğrenmesi (T-26 b),
  tablonun ekranı (arayüz işinde). Ayrıntı: `docs/gorevler.md` T-26.
- **T-24 hesap planı bitti (21.11; K-51 sırasının 3. adımı; plan tamamlama bayrağı `HESAP_PLANI_DEFTERDEN` kapalı başlar, tek komut
  paketinde açık):** müşavirin programından alınan "yalnız bakiyeli" mizan artık tanınıyor ve nedeni-çaresiyle söyleniyor ("açık mizanı
  ya da geçmiş defteri yükleyin"); bakiyesi olan bir hesabı eksik döküm de sessiz geçmiyor. Okuyucu bu düzende işletme adını, dönem
  sonunu (30.09; eskiden 31.12 sanıyordu) ve GENEL TOPLAM satırını okuyor. Geçmiş defter yüklenince defterde görülüp planda olmayan
  hesaplar plana "defterden" ekleniyor, düzen yeniden çıkıyor. Mizan ya da defter yüklenince onay bekleyen öneriler yeni planla yeniden
  üretiliyor (ertelenen ertelenmiş kalıyor). Gerçek veride bakiyeli mizan + defter: plana 307 hesap eklendi, 307'si firmanın açık
  mizanında gerçekten var; KDV hesabı 2 → 8, gider hesabı 0 → 17. pytest 441 + 8 atlandı, vitest 151/151, tip 0, build 0, bozma 34/34;
  tarayıcıda görüldü. Ayrıntı: `docs/gorevler.md` T-24.
- **T-21 c ilk kısım bitti (19.11 yazıldı, 21.11 doğrulanıp commit edildi; K-51 sırasının 2. adımı; ayrı bayrak yok — hata
  düzeltmesi):** Z raporu yüklemesinde PDF'in her sayfası artık ayrı Z raporu olarak okunuyor (eskiden yalnız ilk sayfa okunuyor,
  ötekiler sessizce atlanıyordu). Her sayfa ayrı doğrulanıyor, kendi görüntüsüyle ayrı satır oluyor; bir sayfa okunamazsa ötekiler
  düşmüyor; yan taranmış sayfa dik saklanıyor; ters sırayla taranmış PDF'te de kümülatif zincir denetleniyor. Yükleme sonunda "N sayfa
  — kaç tutarlı, kaç eksik, kaç tutmuyor" yazıyor, listede her satırın hangi dosyanın kaçıncı sayfası olduğu görünüyor. Önceden
  yüklenmiş çok sayfalı PDF yeniden yüklenirse atlanan sayfalar eklenir. Kutuda gerçek motorla 12 sayfa 4,8 saniye. pytest 432 + 9
  atlandı, kutuda 8/8, vitest 148/148, tip 0, build 0, bozma 27/27 (21.11'de yeniden koşuldu; ilk koşuda kaçan iki koruma için iki
  test güçlendirildi); tarayıcıda görüldü (19.11). Gerçek taranmış çok sayfalı örnek yok: gerçek taramada süre ve isabet
  ölçülmedi. Aynı gün Z + fatura uyarısı ve "tek fotoğrafta birden çok rapor" uyarısı 11. adımda. Ayrıntı: `docs/gorevler.md` T-21 c.
- **T-25 yeni cari kodu bitti (19.11; K-51 sırasının 1. adımı):** yeni cari kodu artık doğru basamakta açılıyor (cariler
  120.01.… altındaysa orada; eskiden 120.004 çıkıyordu) ve bilinen bütün kodların üstünden veriliyor (mizan, geçmiş defter,
  onaylananlar, onay bekleyenler): iki ayrı yeni firmaya aynı kod çıkmıyor, aynı firma her belgede aynı kodu alıyor. Onayda, hesap
  planında olmayan bir cari kodu başka firmaya verilmişse kayıt yazılmıyor (açık cümle; ret denetim kaydında sayılıyor). Mizan
  eksik ya da 35 günden eskiyse öneride "bu kod dolu olabilir" uyarısı. Hazır Luca dosyasının altında hesap planında olmayan
  hesapların listesi ("önce Luca'da aç"). Yeni carinin adı Türkçe büyük harfle ("ÇİMENTO"). Ayrı bayrak yok (hata düzeltmesi +
  kapı). pytest 426 + 8 atlandı, vitest 146/146, bozma 30/30; tarayıcıda görüldü. Luca'nın açılmamış hesapta ne yaptığı
  Tuğçe'ye sorulacak (L2). Ayrıntı: `docs/gorevler.md` T-25.
- **T-12 b güvenlik, yedek ve geri yükleme bitti (19.11):** kurulum paketinde uygulama artık veritabanına sınırlı hesapla bağlanıyor
  (bürolar arası yalıtım gerçekten çalışıyor; ana şifre uygulamanın kutusunda yok). Yedek tek komut: alınır alınmaz ayrı bir yere
  geri yüklenip satır satır karşılaştırılır. Geri yükleme eski veriyi silmez, ayrı adla saklar. Güncellemeden önce kendiliğinden
  yedek alınır ve değişiklik verinin kopyasında denenir; tutmazsa veriye dokunulmaz. Her adresin giriş istediğini tarayan test
  eklendi (68 adres). pytest 410 + 8 atlandı (kutuda görüntü testleri 7/7), vitest 143/143, bozma 58/58 (24 güvenlik + 34 yedek); paket gerçekten kurulup denendi. Ayrıntı:
  `docs/gorevler.md` T-12 b. 🔴 Geliştirme `.env`'i hâlâ tek (süper) hesapla: uygulama uyarıyla açılır; iki hesaba geçmek için
  `.env.example`'daki iki adres (Mehmet yapar; `.env`'e Claude dokunmaz).
- **T-11 ölçüm panosu bitti (19.11; bayrak `OLCUM_PANOSU` kapalı başlar, tek komut paketinde açık):** soldaki menüde "Ölçüm":
  önerilerin ne kadarının olduğu gibi onaylandığı (hedef en az %70), yüksek güvenli önerilerin ne kadarının düzeltildiği (hedef %5
  altı), güvenin gerçek isabete ne kadar yakın olduğu (kalibrasyon hatası), belge başına süre, onay bekleyen ve sonradan ters çevrilen
  kayıt; güven seviyesine ve önerinin kaynağına göre isabet, banka eşleştirme, mükellefler. Dönem (tüm zamanlar / son 30 gün / bu ay)
  ve kapsam (bütün büro ya da tek mükellef) seçilir. Gerçek rakamlar Tuğçe'nin onaylarıyla dolacak. pytest 384 + 8 atlandı, vitest 143/143,
  bozma 17/17; tarayıcıda görüldü. Ayrıntı: `docs/gorevler.md` T-11.
- **T-9 b banka hareketinin carisi bitti (19.11; bayrak `BANKA_CARI_ESLESTIRME` kapalı başlar, tek komut paketinde açık):** faturası
  bulunamayan banka hareketinin carisi açıklamadaki addan bulunuyor ("cari" önerisi); bankanın ikinci açıklama sütunu artık okunuyor.
  Gerçek dökümde 163 harekete cari önerildi, yüksek güvende cevabı bilinen 125'in 121'i doğru (eskiden yalnız 19 hareket faturayla
  eşleşiyordu). pytest 380 + 8 atlandı, vitest 137/137, bozma 17/17; tarayıcıda görüldü. Banka fişi önerisi sonra.
  Ayrıntı: `docs/gorevler.md` T-9 b.
- **T-16 dövizli fatura v1 bitti (18.11; bayrak `DOVIZLI_ONERI` kapalı başlar, tek komut paketinde açık):** faturadaki kur okunuyor,
  tutarlar o kurla TL'ye çevrilip kayıt öneriliyor (cari = ödenecek × kur; fark nedende). Gerçek örnekteki dolar faturasında cari satırı
  büronun fişiyle kuruşu kuruşuna aynı, KDV / tevkifat birkaç on kuruş farklı (yöntem sorusu Tuğçe'de). Ekranda dövizli tutarın yanında
  artık ₺ değil belgenin para birimi yazıyor. pytest 365 + 8 atlandı, vitest 136/136, bozma 16/16; tarayıcıda görüldü.
  Ayrıntı: `docs/gorevler.md` T-16.
- **T-22 alışta mal / gider ayrımı bitti (18.11; bayrak `ALIS_HESAP_GECMISI` kapalı başlar, tek komut paketinde açık):** geçmiş
  defterden her satıcının alışlarının hangi hesaba yazıldığı öğreniliyor; satıcının alışları çoğunlukla aynı hesaptaysa (en az 2
  fiş, %60) yeni faturası oraya önerilir (müşavirden öğrenilen kural yine önce gelir). Gerçek örnekte alışta doğru hesap %61 → %79,
  sektör bilinmezse %14 → %56; doğru öneri bozulmadı. Daha önce yüklenmiş defter yeniden yüklenince alış hesapları tamamlanır.
  pytest 354 + 8 atlandı, vitest 132/132, bozma 20/20; tarayıcıda görüldü. Ayrıntı: `docs/gorevler.md` T-22.
- **T-19 defter görünümleri bitti (18.11; bayrak `DEFTER_RAPORLARI` kapalı başlar, tek komut paketinde açık):** mükellef kartında
  "Defterler" — onaylanan kayıtlardan yevmiye (madde numaralı), mizan (ana hesaplara toplanmış, bakiyeli) ve muavin (devir, yürüyen
  bakiye); mizandan hesaba basınca muavin. Toplamlar iki yoldan (veritabanı ayrıca toplar), tutmazsa rapor gösterilmez. Açılış bakiyesi
  yok (yüklenen mizan değil). pytest 338 + 8 atlandı, vitest 128/128, bozma 12/12; tarayıcıda görüldü. Ayrıntı:
  `docs/gorevler.md` T-19.
- **T-21 a Z raporu bitti (18.11; bayrak `Z_RAPORU_OKUMA` kapalı başlar, tek komut paketinde açık):** mükellef kartında "Z raporları":
  yazar kasa gün sonu raporunun fotoğrafı yüklenir, Constat okur ve toplamları kontrol eder (KDV oran oran, ödemeler, kümülatif
  zincir, VKN); okunamayanı müşavir fotoğrafa bakıp doldurur. Tutarlı Z'nin kayıt önerisi (100 nakit · 108 kart · 600 satış · 391 KDV)
  onay kuyruğuna, onaydan Luca'ya (ZR) gider. Gerçek 3 Z raporu fotoğrafında alanların bir kısmı okundu, hiçbiri kendiliğinden tutarlı
  olmadı (müşavir tamamlar). pytest 331 + 8 atlandı, vitest 124/124, bozma 18/18; tarayıcıda görüldü. Alış fişi
  fotoğrafı (b) Tuğçe'nin cevabını bekliyor. Ayrıntı: `docs/gorevler.md` T-21 a.
- **T-18 a görüntüden okuma katmanı ve motoru bitti (18.11; henüz uç ve ekran yok, okuyucular üstüne kurulacak):** kurulum paketi
  okuma motorunu (Tesseract 5.3.0) Türkçe, İngilizce ve yön modelleriyle taşıyor; müşteriye bir şey kurdurulmaz (K-22). Katman PDF
  sayfasını ya da telefon fotoğrafını görüntüye çevirip okuyor, ters ya da yan çekilmiş sayfayı düzeltiyor, rakam hücresini yeniden
  okuyor. Gerçek motor Türkçe harflerin hepsini doğru okudu; "%" işaretini okuyamıyor (okuyucu oranı işaretten bağımsız arayacak).
  Örnek paketteki 6 gerçek fotoğraf maskeli incelendi: 3 Z raporu okunuyor (tutarlarda boşluk ve yıldız karışıyor), 2 fotoğrafta
  yan yana birkaç fiş var (döndürüldü; fişleri ayırmak gerekiyor), 1'i okunamadı. pytest 306 + 6 atlandı (motor isteyen
  5 test bu bilgisayarda atlanır: buradaki Parity motorunda Türkçe model yok), kutuda 5/5, bozma 22/22, paket açıldı. Taranmış banka
  ekstresi okuyucusu gerçek taranmış örnek bekliyor. Ayrıntı: `docs/gorevler.md` T-18 a.
- **T-8 Luca aktarımı v1 bitti (18.11; bayrak `LUCA_AKTARIM` kapalı başlar, tek komut paketinde açık):** onaylanan kayıtlar (ters
  kayıtlar dahil) mükellef kartından Luca'nın fiş aktarım Excel'ine yazılıyor; dosya geri okunup kuruşu kuruşuna doğrulanıyor,
  tutmazsa üretilmiyor; "Luca'ya aldım" deyince kayıtlar aktarıldı, iptal edilen dosyanın kayıtları sonraki dosyaya giriyor. pytest
  284 + 1 atlandı, vitest 118/118, tip 0, build 0, bozma 11/11; canlıda sahte mükellefle görüldü. **Luca'ya gerçek içe alma
  denenmedi** (deneme mükellefi gerekiyor). Ayrıntı: `docs/gorevler.md` T-8.
- **T-17 dönem, tarih ve ters kayıt bitti (18.11; bayrak `KAYIT_DONEMI` kapalı başlar, tek komut paketinde açık):** onayda kayıt
  fiş tarihi ve KDV dönemi alır (varsayılan belgeden; belge kapanmış aya düşüyorsa program kaydırmaz, müşavir seçer); mükellef
  kartında dönem kilidi (KDV'si beyan edilmiş son ay; bekleyen belge varsa sorar; son ayı yalnız yönetici gerekçeyle açar) ve
  onaylanan kayıtlar listesi (ters kayıt: aslına bağlı, asıl silinmez; kapanmış KDV döneminde "KDV düzeltmesi" insana; istenirse
  belge yeniden onaya). 🔴 Kapanan açık: yeniden üretilen öneri onaylı kaydın üstüne yazabiliyordu; artık onaylı kaydı olan belgenin
  önerisi yeniden üretilmez (409). pytest 274 + 1 atlandı, vitest 114/114, tip 0, build 0, bozma 15/15; canlıda sahte mükellefle
  görüldü. Ayrıntı: `docs/gorevler.md` T-17.
- **T-20 cari hesap bulma bitti (18.11; bayrak `DEFTER_ICE_AKTARMA` kapalı başlar, tek komut paketinde açık):** mükellefin geçmiş
  yevmiye defteri (programın Excel dökümü) mükellef kartından bir kez yüklenir; Constat carilerin geçmiş kayıt açıklamalarını öğrenir;
  öneri motoru cariyi sırasıyla onay eşlemesi → geçmiş defter → plandaki ad → yeni cari ile bulur (eşit puanlı iki cari seçilmez).
  Gerçek defterde (995 fişin hepsi iki yoldan tuttu) aynı 166 faturada **doğru cari 117 → 145 (%70 → %87)**, "yeni cari" önerisi
  46 → 18, yanlış cari 3 → 3. Fatura serisinden bulma ölçüldü, yeni doğru getirmediği için alınmadı. pytest 257 + 1 atlandı, vitest
  103/103, tip 0, build 0; 12 bozma kırmızı. Canlıda sahte defter ve sahte faturayla görüldü (geçici deneme kullanıcısı, sonra pasif).
  🔴 Geliştirme veritabanındaki eski deneme mükellefinde ("Örnek Tavukçuluk Ltd.", sahte VKN) gerçek bir mizan yüklü (ölçümden kalma):
  ekran görüntüsünde kullanılmaz; canlı deneme için ayrı sahte mükellef "Deneme Yem Ltd." açıldı. Ayrıntı: `docs/gorevler.md` T-20.
- **T-12 a tek komut paketi ve GitHub hazırlığı bitti (18.11, main'de — 93d9cac):** depo kökünde
  `docker compose up --build` → http://localhost:5290. Veritabanı, arka uç ve ekran Docker'da; şifreler ilk açılışta rastgele üretilir,
  kurulum ve NACE listesi kendiliğinden, "Constat hazır" kutusu giriş bilgisini yazar. Tuğçe'ye yalnız Git ve Docker Desktop gerekir.
  Gizlilik taraması: bugünkü dosyalardaki gerçek veri izleri (yarı maskeli IBAN, hesap etiketi, mizan toplamı, dosya adı) takma
  değerlerle değişti; 30 ekran görüntüsü temiz; **eski commit'lerde izler duruyor** → GitHub'a geçmiş değil temiz anlık görüntü
  önerildi. Kanıt: temiz kopyada sıfırdan açılış, kapı üzerinden duman denemesi, pytest 236 + 1 atlandı, vitest 98/98. Ayrıntı:
  `docs/gorevler.md` T-12 a kapanış notu. Cari hesap bulma işi o sırada bekletildi; aynı gün T-20 olarak bitti (yukarıda).
- **Ekran tek: Constat'ınki (K-23, Mehmet 18.11).** Tuğçe'nin arayüzü kullanılmaz; iyi fikirleri unutulmayacak ve Constat'a
  özel yazılacak: ters kayıt ekranı ve dönem kilidi (T-17), yevmiye / mizan / muavin görünümleri (T-19), Z raporu (T-18).
- **T-5 b1 PDF ekstre bitti (18.11, main'de — 8519df8; bayrak `EKSTRE_PDF` kapalı başlar):** Yapı Kredi internet
  şubesinin "Hesap Hareketleri" PDF'i okunuyor. Tuğçe'nin gerçek PDF'inde 70/70 hareket, bakiye zinciri 69/69, açılış + hareketler =
  kapanış (Tuğçe'nin programıyla aynı sayı; salt okuma, veritabanına yazılmadı). Önce Parity'nin 11 metinli PDF okuyucusu hiç
  değiştirilmeden denendi: hiçbiri bu belgeyi tanımadı (Parity'ninkiler kurumsal günlük ekstre düzenleri). Parity'den PDF metin
  katmanı, okuyucu kapısı deseni ve test PDF yazıcısı alındı; Yapı Kredi okuyucusu yeni. PDF iki ayrı yoldan okunup her harekette
  karşılaştırılır, tutmazsa belge okunmaz — ilk denemede sayfa altlığının bir sonraki sayfanın hareketine yapıştığını bu yakaladı.
  Metinsiz (taranmış), tanınmayan, bozuk ve açılış şifreli PDF açık hata. pytest 233 + 1 atlandı, vitest 98/98, tip 0, build 0;
  10 + 4 bozma kırmızı. Ayrıntı: `docs/gorevler.md` T-5 b kapanış notu. **Mehmet 18.11:** Parity'nin 11 okuyucusu taşınmaz,
  okuyucular gerçek belge geldikçe Constat'a özel yazılır (K-21); taranmış PDF de okunacak, OCR motoru kurulum paketine girer,
  müşteriye elle hiçbir şey kurdurulmaz (K-22, T-18). **Canlıda görüldü (18.11 09:56):** Mehmet'in onayıyla açılan geçici deneme
  kullanıcısıyla sahte Yapı Kredi PDF'i mükellef kartından yüklendi (5 hareket, eskiden yeniye, uyarılar sözlükten;
  `docs/ekran/2026-11-18-t5b-pdf-ekstre.png`); kullanıcı sonra pasife alındı.
- **İlk doğruluk ölçümü yapıldı (15.11; salt okuma, kod değişmedi):** örnek paketteki üç aylık yevmiye defteri (995 fiş, hepsi
  dengeli okundu) "doğru cevap" alındı; 192 faturanın 190'ı defterde bulundu, 187'si tek fişle eşleşti ve ölçüldü. Program 183'üne
  öneri verdi (4'ü iade / dövizli). Müşavirin kaydıyla **birebir aynı** (bütün hesap kodları ve tutarlar): öğrenmeden **99/183
  (%54)**, öğrenerek 109/183 (%60). Parça parça (öğrenmeden): KDV %96, ana hesap %86, cari hesabı %62; ana hesap grubu düzeyinde
  (kök) %89. Satışta ana hesap ve KDV %100, cari %66; alışta ana hesap %61, cari %56, KDV %89. **Güven skoru ayırıyor:** "yüksek"
  denen 69 önerinin 67'si birebir doğru (%97), "orta" %38, "düşük" %6. En büyük eksik **cari hesabı bulma:** hesabı defterde
  zaten olan 166 faturanın 46'sında yeni hesap önerdi, 3'ünde yanlış cariye yazdı; 35'inde defterdeki hesap adı faturadaki adla
  neredeyse hiç örtüşmüyor (isimle bulunamaz, geçmiş kayıttan öğrenilir). İkinci eksik alışta mal / gider ayrımı; NACE bilinmezse
  alışta ana hesap %14'e düşüyor. Aynı karşı taraf defterde iki ayrı cariye yazılmışsa öğrenilen eşleme yüksek güvenle yanlış
  çıkabiliyor (4 öneri). Tuğçe'nin kuralı kök düzeyinde %89 (155/175); alt hesap seçmediği için birebir ölçülemedi.
  **Sınırlar:** tek mükellef, neredeyse tek ay; hesap planı defterden çıkarıldı (gerçek mizan yok); NACE defterdeki kayıtlara
  bakılarak ticaret varsayıldı; öğrenme gerçek kodla değil kuralların bellekte benzetimiyle ölçüldü. Betikler
  `veri/gercek/tugce-ornek-paket/olcum/` altında (git dışı).
- **T-4 b gerçek faturalarla uyum bitti (15.11, main'de):** örnek paketteki 192 gerçek e-faturayla doğrulama ve
  öneri motoru ayarlandı. Vergi toplamı artık alt toplamlardan okunuyor (tevkifatlı faturalarda başlık tutarı tevkifat düşülmüş
  yazılıyor); "hata" yalnız belge toplamlarının zinciri için; kalemlerle belge toplamı arasındaki fark "uyarı" (kalem başına 1 kuruş
  tolerans), kayıt belge toplamından; satır KDV toplamı yalnız kalemlerde KDV varsa karşılaştırılıyor. Motor: satış tutarı vergiler
  hariç toplamdan dağıtılıyor (1 kuruş dengesizlik bitti), yuvarlama farkı ana satıra nedeniyle, dövizli fatura öneri almıyor,
  sıfır tutarlı kalem boş satır açmıyor. Aynı 192 faturada "tutmuyor" 17 → 2 (ikisi gerçekten tutmuyor), dengesiz kayıt 10 → 1,
  olduğu gibi onaylanabilen kayıt 165 → 187. pytest 221/221, vitest 95/95, tip 0, build 0, 12 bozma kırmızı; canlıda dört sahte
  fatura ile görüldü (`docs/ekran/2026-11-15-t4b-uyari-ve-oneri.jpg`). Karar K-19. Ölçüm plansız (pakette mizan yok): hesap seçiminin
  doğruluğu ölçülmedi. Dev veritabanında dört sahte fatura daha var (GZL / DVZ / ELK / TVK numaralı).
- **Tuğçe'nin örnek paketi geldi (15.11):** bir mükellefin Temmuz–Eylül 2026 belge seti, `veri/gercek/tugce-ornek-paket/` (git
  dışı; aynı zip iki kopya): 192 e-fatura XML'i (73 gelen, 119 giden; neredeyse hepsi Eylül), üç banka ekstresi (iki Excel, bir
  PDF), üç Z raporu ve üç ÖKC fişi fotoğrafı, üç aylık yevmiye defteri (Excel; 15.578 satır, 408 hesap). **İlk ölçüm (salt
  okuma, veritabanına yazılmadı):** e-fatura okuyucu 192/192 okudu, yön 192/192 doğru; doğrulama ilk hâliyle 17 faturaya "tutmuyor" dedi
  (16'sında fatura doğruydu; T-4 b ile kural düzeltildi, şimdi 2). Ekstre
  okuyucu iki Excel'i okudu (457 ve 111 hareket, ikisi de tutuyor; birinde IBAN ve banka adı dosyada yok), PDF'i okumuyor
  (T-5 b). Eşleştirme motoru 568 hareketten 19'una fatura önerdi (18'i ad eşleşmesi olmadan, orta güven), 29 POS, 53 banka
  gideri; 467 hareket eşleşmedi (359 aday yok, 83 tarihi uymuyor, 10 paylaşılan, 8 birden çok aday, 7 kısmi ödeme). Ekstre üç ay,
  faturalar bir ay olduğu için düşük kapsama beklenir; yine de gerçek hayatta tek fatura = tek ödeme az. Yevmiye defteri
  "doğru cevap": öneri ve eşleştirmenin doğruluğu bununla ölçülebilir (K-8).
- **Tuğçe kendi deposunda ayrı bir uygulama yazmış** (GitHub `bakircitugce/MaliMusavir`, herkese açık; klon
  `C:\Users\ASUS\Desktop\MaliMusavir`, kod çalıştırılmadı): Python + FastAPI + SQLite/PostgreSQL + tek sayfalık panel; 29
  commit (04–15.11), ~12.900 satır kod, 326 test. Kapsamı Constat'la büyük ölçüde aynı ve bazı yerlerde ötesinde (OCR, PDF
  ekstre, yevmiye / mizan / muavin, ters kayıt, dönem kilidi, Logo XML ve genel CSV aktarımı, POS mahsubu). Panelde "Constat"
  adı ve sloganı kullanılmış. 🔴 Depo herkese açık ve içinde gerçek görünen izler var: bir test dosyasında ve panel HTML'inde
  sağlaması tutan IBAN'lar (biri örnek paketteki ekstrenin IBAN'ıyla aynı son dört haneyi taşıyor), değişiklik günlüğünde bir
  kişi adı ve örnek mükellefin adı. İki kod tabanının ilişkisi (birleştirme, biri, fikir alışverişi) Mehmet'in kararı.
  **Kod okunarak incelendi (15.11, çalıştırılmadı):** para Decimal, geniş `except` 8 yerde, sahte adaptörler yalnız e-fatura
  entegratörü ve ERP demo için; emin olmadığını incelemeye atan temkinli bir akış. Fatura kuralı: tür SATIS / ISTISNA ve TL ise
  vergiler hariç + başlıktaki vergi = ödenecek tutuyorsa taslak; tek gider/gelir satırı ve tek KDV satırı, genel hesap kodlarıyla
  (153 / 600 / 191 / 391; cari alt hesabı mükellefin numaralandırmasından açılıyor). Aynı 192 gerçek faturaya bu üç koşul
  uygulanınca (tahmin; kod çalıştırılmadan): 180 taslak, 12 inceleme (7 tevkifatlı, 3 iade, 2 tutmayan). Bulgu: kalemdeki KDV
  oranını `Item/ClassifiedTaxCategory` altından okuyor; gerçek faturalarda oran `TaxTotal/TaxSubtotal` altında (579 kalemin
  579'u), yani hiç okunmuyor — iki oranlı 6 faturada KDV tek satıra yazılır (toplam doğru, oran kırılımı yok). "Sorunsuz
  çalışıyor" iddiası **çalıştırılarak sınandı (15.11 akşam, Mehmet'in izniyle; ayrı sanal ortam Tuğçe'nin klonunda, Constat'a
  dokunulmadı):** kendi testleri **937 geçti, 3 atlandı** (ikisi PostgreSQL yok, biri müşteri dosyası yok; yani yalnız SQLite
  yolu sınandı). Gerçek pakette kendi okuyucuları: e-fatura 192/192, yön 192/192; kayıt kuralı 180 taslak (hepsi üç satır),
  12 inceleme (7 tevkifatlı, 3 iade, 2 dengesiz); kalemde KDV oranı okunan 0/595. Ekstre: iki Excel 457 ve 111 hareket, **PDF 70
  hareket**; üçünde de bakiye zinciri tam; IBAN'sız dosyada bankayı tanıdı (dosya adından). Sınanmayanlar: panel ve yükle → onayla
  → aktar akışı elle denenmedi, PostgreSQL yolu, OCR (bu makinede Tesseract yok), gerçek entegratör ve Logo'ya gerçek aktarım
  (kendi notlarına göre sahte adaptör). Aynı veride karşılaştırma: Constat 187 onaylanabilir kayıt (tevkifatlıyı öneriyor, KDV'yi
  orana göre alt hesaba ayırıyor, hesabı mükellefin planından seçiyor), PDF ekstreyi okumuyor; Tuğçe'ninki 180 taslak (genel
  hesap kodu, tek KDV satırı), PDF'i okuyor.
- **T-9 banka eşleştirme v1 bitti (15.11, main'de):** mükellef kartında "Banka eşleştirme" → "Eşleştir" bekleyen
  ekstre hareketlerini faturalarla eşler. Program yalnız emin olduğunu önerir: tutar kuruşuna (ya da 1 TL içinde) tutmalı, tarih
  uymalı; karşı tarafın adı ya da VKN'si açıklamada geçiyorsa güven yüksek. 2–4 faturanın toplamı (toplu ödeme), POS tahsilatı,
  banka gideri ve transfer de tanınır. Bağlamadığında nedenini söyler (aynı tutarda birden çok fatura, paylaşılan fatura, tarihi
  uymayan fatura, kısmi ödeme olabilir, aday yok). Müşavir onaylar, reddeder ya da elle bağlar (birden çok fatura, tutmasa da;
  POS / banka gideri / transfer / belgesi yok); verilmiş karar "Değiştir" ile açılır. Yeniden çalıştırma kararlara dokunmaz.
  Kalibrasyon satırı önerinin hükmünden sayılır (düzeltilen öneri "red" kalır). Bayrak `BANKA_ESLESTIRME` kapalı başlar (dev
  `.env`'de açık; göç 0008 uygulandı, şema 8). pytest 218/218, vitest 95/95, tip 0, build 0, 15 + 12 bozma kırmızı; canlıda sahte
  veriyle 14 hareket tarandı, onay / red / elle bağlama görüldü (`docs/ekran/2026-11-15-t9-*.jpg`). Dev veritabanında sahte bir
  Yapı Kredi ekstresi (9 hareket), dört sahte fatura ve üç deneme kararı kaldı. **Henüz yok:** POS ↔ Z raporu (çok güne bir
  eşleşme), çek-senet, eşleşmeden banka fişi önerisi, yükleme sonrası kendiliğinden eşleştirme.
- **T-5 banka ekstresi, a: temel bitti (04.11, main'de):** mükellef kartında "Ekstre yükle" ile
  internet şubesi Excel/CSV hesap hareketleri dökümü ya da MT940 yüklenir; sütunlar başlık adından bulunur, yön Borç/Alacak · tür
  sütunu · işaret · bakiye farkından (yoksa açık hata), ters sıra çevrilir, bakiye zinciri ve açılış + hareketler = kapanış
  denetlenir (tutmayan saklanır, "tutmuyor"). IBAN → 102 hesabı: birebir, maskeli desen, bankanın tek hesabı (uyarıyla,
  değiştirilebilir), yoksa satırdan elle seçilir. Aynı döküm ve aynı hareket ikinci kez eklenmez. Bayrak `EKSTRE_OKUMA` kapalı
  başlar (dev `.env`'de açık; göç 0007 uygulandı). pytest 204/204, vitest 82/82, tip 0, build 0, 8 bozma kırmızı; canlıda dört sahte
  döküm yüklendi, tarayıcıda görüldü (`docs/ekran/2026-11-04-t5-*.jpg`). **b-parçası** (bankaya özel PDF okuyucular; başlık
  listesinin gerçek biçimlerle doğrulanması) Tuğçe'nin ekstreleri gelince. .xls ve PDF bu sürümde açık hata. Dev veritabanında
  iki sahte ekstre "hesap seç" bekliyor.
- **T-7 onay kuyruğu bitti (04.11, main'de):** rayda "Onay kuyruğu" → büro genelindeki
  bekleyen öneriler tek kuyrukta (ertelenmemişler önce, güven yüksekten düşüğe; güven süzgeci); sağda karar paneli: belge
  özeti (istenince tam belge), önerilen satırlar, nedenler, kontroller; Onayla (belge tutmuyorsa kapalı) · Düzelt (hesap
  kodu/adı, borç/alacak; canlı toplam ve fark; TR tutar biçimi) · Sonra. Karar kayıt yazar (`kayitlar`, aktarım bekler),
  uygulanan ve gölgedeki kurala geri bildirim verir, ana hesap için kural adayı açar (gölgede), karşı taraf → cari eşlemesini
  öğrenir; motor sonraki belgede cariyi oradan alır. Köklü kural tek istisnayla yeniden yazılmaz. Ölçüm şeridi: bugün
  onaylanan / düzeltilen, değişmeden onaylanan oranı, seviye başına kalibrasyon (K-8). Bugün sayfası gerçek sayılar. Bayrak
  `ONAY_KUYRUGU` kapalı başlar (dev `.env`'de açık; göç 0006 uygulandı). pytest 182/182, vitest 77/77, tip 0, build 0, 8 bozma
  kırmızı; canlıda onay, düzeltme, erteleme, tutmayan belge görüldü (`docs/ekran/2026-11-04-t7-*.jpg`). Prototip ve örnek
  veri silindi. Dev veritabanında iki deneme kaydı ve öğrenilen kurallar var (sahte).
- **T-6 kayıt önerisi motoru v1 bitti (04.11, main'de):** belge yüklenince ya da "Öneri üret"
  deyince motor mükellefin KENDİ hesap planından kayıt önerir: cari (eşleşti / benzer / yeni; yeni kod mükellefin düzeniyle,
  eksik harf grubu alfabe konumuyla), KDV ve satış alt hesabı orana göre, gider yaprağı kelimeye göre, tevkifat; her seçim
  kodlu "neden" ve güvene etkisiyle; güven seviyesi yüksek / orta / düşük. Değişmez kontroller: borç = alacak, belge
  doğrulaması, mükerrer, mizan dönemi, belge tarihi. Öğrenen kurallar (karşı taraf + yön + kelime → hesap): elle eklenen etkin,
  öğrenilen gölgede başlar, tutunca etkinleşir, yanlışta geri düşer. İade faturası v1'de "uygulanamaz". Bayrak `KAYIT_ONERISI`
  kapalı başlar (dev `.env`'de açık; göç 0005 uygulandı). Ekran: belge ayrıntısının altında Önerilen kayıt, mükellef kartında
  Kurallar. pytest 166/166, vitest 67/67, tip 0, build 0, 8 bozma kırmızı; canlıda dört belgeye öneri, elle kural, tarayıcıda
  görüldü (`docs/ekran/2026-11-04-t6-*.jpg`). 3. katman (sınıflandırıcı) T-10 ile.
- **T-4 e-fatura / e-arşiv okuyucu bitti (04.11, main'de):** UBL-TR XML ve ZIP
  paketi mükellef kartına yüklenir; taraflar, kalemler, KDV, tevkifat, ödeme okunur; toplamlar doğrulanır (tutmayan belge
  işaretlenir); yön mükellefin kimliğinden; ETTN mükerrer; bayrak `EFATURA_OKUMA` kapalı başlar (dev `.env`'de açık; göç 0004
  uygulandı). pytest 148/148, vitest 62/62, 6 bozma kırmızı; canlıda XML + ZIP yüklendi, tarayıcıda görüldü. Gerçek örnekle
  doğrulama Tuğçe'nin XML'i gelince. Dev veritabanında deneme belgeleri var (sahte faturalar; gerçek değil).
- **T-15 arayüz premium geçişi bitti, Mehmet beğendi (04.11, main'de):**
  yön belgesi `docs/tasarim/yon-2026-11-04.md` ("sakin lüks"); Inter + Instrument Serif, lacivert ray, tek vurgu, ince çizgi,
  iskelet ve boş durumlar, sayfa geçişi; Bugün'de saate göre selam ve gerçek mükellef özeti, Mükellefler'de arama, bulgular
  gruplu ve katlanır. vitest 57/57, tip 0, build 0, 4 bozma kırmızı. Görüntüler `docs/ekran/2026-11-04-t15-*.jpg`.
- **T-14 şifre değiştirme ve sıfırlama bitti (04.11, main'de):** Hesabım sayfası (kendi şifresi;
  mevcut şifre doğrulanır, yanlışı giriş kilidine sayılır, öteki oturumlar kapanır), yönetici Kullanıcılar'da çalışanın şifresini
  satır içinde yeniler (oturumları düşer). 🔴 Yolda bulunan yarış düzeltildi: bağlantı bağımlılığı işlemi cevaptan SONRA
  kaydediyordu; artık `BAGLANTI` / `YALITIMLI_BAGLANTI` (scope="function") ve bunu ölçen test var. pytest 126/126, vitest 51/51,
  tip 0, build 0, 5 bozma kırmızı. Görüntü `docs/ekran/2026-11-04-hesabim.jpg`.
- **T-13 giriş, oturum, roller bitti (04.11, main'de):** göç 0003 (kullanıcılar,
  oturumlar, giriş denemeleri), bcrypt şifre, HttpOnly çerezli kayan oturum, roller yönetici/personel, büro bağlamı oturumdan,
  mükellef sorgularında açık büro süzgeci (K-13 çift emniyet), beş hatalı girişte 15 dk kilit, denetim kaydında gerçek kişi,
  kurulumda ilk yönetici `.env`'den. Ekran: giriş sayfası, üst çubukta büro adı + kullanıcı çipi + çıkış, yöneticiye
  Kullanıcılar ekranı (yeni kullanıcı, zayıf şifre nedeni, iki adımlı hesap kapatma); süresi dolan oturum giriş sayfasına
  düşer. pytest 121/121, vitest 44/44, tip 0, build 0, 6 bozma kırmızı. Görüntüler `docs/ekran/2026-11-04-{giris,kabuk-oturum,
  kullanicilar}.jpg`. Geliştirme veritabanı şema 6, ilk yönetici "yonetici" (şifre `.env`'de).
- **T-7a tasarım dili ve ekranlar bitti (04.11, main'de):** lacivert raylı kabuk, Bugün, onay kuyruğu prototipi (T-7 ile
  gerçeğe döndü), gerçek Mükellefler ve Mükellef kartı ekranları (NACE arama, mizan yükleme, düzen ve bulgular, araç kartı).
- **T-3 mükellef kartı bitti (04.11, main'de):** göç 0002 (büro, mükellef, düzen, hesap planı, araç kartı, NACE, denetim; satır
  bazlı yalıtım), `/api/nace?ara=`, `/api/mukellefler` (oluştur, liste, kart, hesaplar, araçlar), `/api/mukellefler/{id}/mizan`
  ve `/duzen`. Geliştirme veritabanında "Varsayılan Büro", gerçek NACE listesi, gerçek mizanlı bir mükellef.
- **T-2 mizan içe aktarıcı bitti (04.11, main'de):** `POST /api/mizan/cozumle` ham Excel baytı alır; hesap planı, düzen, banka ve
  POS hesapları, kodlu bulgular. Bayrak `MIZAN_ICE_AKTARMA` kapalı başlar (geliştirme `.env`'inde açık).
- **T-1 proje iskeleti bitti (04.11, main'de):** FastAPI + numaralı SQL göçleri (fail-closed) + tek hata biçimi; React + Vite +
  Tailwind, tek kapı istemci, TR/EN sözlük, gömülü metin testi; `kutu/compose.yaml` (postgres 5490); AGENTS.md, .env.example
  (şablon `.gitignore`'daki `.env.*` kuralı yüzünden 04.11'e kadar depoya girmemişti; istisnayla düzeltildi, 6dfaf32).
- Belgeler: sektör taraması, veri notları (NACE listesi + gerçek mizan analizi), Mihsap rakip dosyası.
- Veri: `veri/referans/` NACE listesi; `veri/gercek/` gerçek mizan (git dışı).

## Ne yok
- Programa aktarım yok (T-8: onaylanan kayıtlar `kayitlar`da "bekliyor" durumunda birikir; Tuğçe'nin programı ve şablonu
  gerekli). Banka eşleştirme v1 var (T-9) ama eşleşme henüz kayıt (banka fişi) önerisi üretmiyor; POS ↔ Z raporu ve çek-senet
  eşleşmesi yok. PDF ekstrede yalnız Yapı Kredi "Hesap Hareketleri" okunuyor (T-5 b1); öteki bankaların PDF düzenleri gerçek belge
  geldikçe eklenecek (K-21). Görüntüden okuma katmanı ve motoru var (T-18 a) ama üstünde okuyucu yok: taranmış banka ekstresi
  (gerçek taranmış örnek bekleniyor), Z raporu ve fiş fotoğrafı (sıradaki iş). Bu makinede Parity'nin Tesseract'ı var ama Türkçe
  modelsiz; görüntü testleri kutuda koşar (AGENTS §4). Kayıtta geri alma yok (T-8 ile).
- Öneride 3. katman (sınıflandırıcı / dil modeli) yok; iade faturası öneri almıyor (T-10). Kelimeli kural yalnız elle açılır;
  karardan öğrenilen kural kelimesizdir.
- GitHub yok (K-9: Mehmet "aç" deyince).
- Sunucular kapalı (15.11'de 8190 ve 5190 boş). Görmek için iki pencerede backend ve frontend başlatılır (AGENTS §4).
- Aktarım (T-8) için hedef programlar belli oldu: **Luca, Netsis, SAP** (Tuğçe, 15.11). **Büro Luca kullanıyor ve Luca'nın
  Excel fiş aktarım şablonu geldi** (Tuğçe, 16.11; `veri/gercek/luca-sablon/`, yalnız başlık satırı, 15 sütun; çözümleme
  `docs/arastirma/luca-sablonu-ve-tugce-ilkeleri-2026-11-18.md`). İlk sürücü Luca olur. **Tuğçe 18.11 cevapladı:** fiş türü
  mahsup; belge türü Luca'nın kısa kodları (e-Fatura EF, e-Arşiv EA, dekont DK, Z raporu ZR…); fiş numarasını Luca veriyor, tek
  fişte de olabilir (Luca "Toplu Fiş Böl" ile böler); hesap kodu boş kalırsa Luca fişe izin vermiyor; SAP yok (büro Luca,
  mükellefler entegratör). **Büro faturaları normalde Luca'nın kendi e-fatura aktarımıyla, KDV oranı başına tek tip hesapla
  çekiyor** — Constat'ın karşılaştırıldığı asıl şey bu; aynı faturanın iki kez girmemesi için süreç kararı gerekiyor. 3–4 farklı mizan da
  bekleniyor. Belge seti geldi.
- Geç gelen faturada yasal süreler (VUK 219, KDVK 29/3) koda girmedi: önceki yıla düşen kayıtta yalnız uyarı (kural 19.11'de
  netleşti: Tuğçe ve müşavir 689 diyor; "Sıradaki iş"). KDV düzeltmesi işaretli ters kaydı "yapıldı" diye kapatma yolu henüz yok
  (sayılıyor; T-11 / T-19'da).
- 🔴 Bilinen yanlışlar (19.11 çözümlemesi; düzeltilmedi, "Sıradaki iş"te): ~~yeni cari kodu tek ara gruplu düzende yanlış
  basamakta~~ (düzeltildi, T-25, 19.11); tevkifatlı alışta KDV bölünmüyor ve 360 kırılımı orana bakmıyor; özel iletişim vergisi
  gidere ekleniyor; dövizli faturada KDV ve tevkifat büronun hesabından kuruşlarla farklı; yalnız bakiyeli hesapları taşıyan
  mizanda hesap planı eksik kalıyor ve program bunu söylemiyor (yeni cari önerisinde artık "kod dolu olabilir" uyarısı var; asıl
  çare T-24).
- ~~Pilotta uygulama süper kullanıcıyla bağlanıyor~~ çözüldü (T-12 b, 19.11): pakette sınırlı hesap zorunlu. Yedek şifreli değil;
  zamanlanmış yedek yok (elle ve güncellemeden önce); https yok (pilot aynı bilgisayarda).

## Sıradaki iş
- **Uygulama başladı (Mehmet 19.11 13:29: "Evet, başla"; Tuğçe'nin cevapları beklenmeden).** K-51 sırasının **1. adımı T-25
  (yeni cari kodu) ve 2. adımı (Z raporunda çok sayfalı PDF, T-21 c'nin ilk kısmı) bitti** (21.11). 3. adım hesap planı (T-24) de bitti (21.11). 4. adım tevkifat (T-26), 5. adım özel iletişim vergisi
  (T-27), 6. adım sektöre göre sınıflandırma (T-28), 7. adım sabit kıymet (T-29), 8. adım dövizli fatura (T-16 b, T-16 c) ve 9. adım
  iade faturası (T-23) de bitti; 10. adım bankanın ilk kısmı (T-9 c: gün başına banka fişi önerisi) bitti (21.11). 11. adım küçükler
  (Z uyarıları T-21 c (2)(3), tanınmayan PDF sayımı T-5 c, geç gelen fatura T-17 b, KDV durumu hesabı T-30 ilk kısım) ve 12. adım yedek
  (T-12 c) de bitti (21.11). **K-51 sırası tamam.** K-52'den geçmiş temizliği ve kod korumasının (1)–(3) parçaları bitti
  ((1) sözleşme, (2) süreli anahtar + kısa süreli anahtar K-54 + saat sayacı K-57, (3) yazılı koruma notu; 21–22.11).
  **Sıradaki (K-58, Mehmet 22.11):** ~~1 banka ikinci kısım (T-9 c)~~ (22.11 kapandı; transfer K-60) → ~~2 tevkifat öğrenmesi (T-26 b)~~ (22.11 bitti) → ~~3 KDV dışı vergilerde öğrenme
  (T-27 b)~~ (22.11 bitti) → ~~4 arayüz~~ (22.11 bitti: altı konu — T-32, T-34, T-35, T-38, T-39; arada yan bulgular T-33, T-36, T-37) → ~~5 hazır paket~~ (23.11 bitti: kod gizleme T-40, gizli iz T-41, mühür T-43, deneme dağıtımı T-44,
  korumalı paket ve iki GitHub deposu T-42; ilk sürüm v0.1.0-20261123.0245) → **6 kabul denemesi (Tuğçe) — sıradaki**. Geri kalanı (GitHub,
  LinkedIn, örnek bekleyen işler, Mehmet'in kararları) bunlar bitince yeniden konuşulur.
  Her adımdan önce Mehmet'e kısa, basit cümlelerle yazılır.
  T-24 için ön bakış yapıldı (kod yok): müşavirin yolladığı mizan düzeninde üst bilgi A sütununda, etiketsiz işletme adı 2.
  satırda, "Tarih aralığı" ayrı satırda ve son satır "GENEL TOPLAM" — okuyucunun üç eksiği bunlar.
  Tuğçe'ye sorular Mehmet'e 13:22'de verildi (5 soru, 3 teyit, 7 örnek isteği); cevap gelince ilgili karar güncellenir. Luca
  soruları (L1–L3) en sona, Mehmet "sor" deyince. Geliştirme ayar dosyasının iki hesaba geçirilmesi (K-26): satırlar T-25
  raporunun sonunda Mehmet'e yazılacak (bu satır yazılırken henüz gitmedi); Mehmet yapıştırınca kurulum komutu çalıştırılır.
- **Dördüncü dalga — 13:22'de verilen sorulara cevaplar (19.11 14:00–14:05; Mehmet 14:35 dolayında paylaştı, uygulama sürerken):**
  çözümleme notunun §8 c'si. Z raporu + aynı gün fatura: büro düşmüyor, ne gelirse kaydediyor (K-40'ın uyarısı yeter). Sınırın
  altındaki demirbaş: genelde 770 altında "gider yazılabilen küçük demirbaşlar" (T-29'a yazıldı). **"KDV raporu diye bir şey yok,
  kimseye bir şey gitmiyor"; mükellefe yalnız tahakkuk fişi → K-50 / T-30'un kapsamı Mehmet'in kararını bekliyor** (öneri: mükellef
  başına Excel / PDF ve e-posta metni çıkar). Tevkifatlı alışta KDV'nin ikiye ayrılması doğrulandı, örnek fiş geldi (kırılımlar
  mükellefe göre değişiyor: K-36 doğru); ay sonu tahakkuk fişi örneği: ödenmemiş 2 No'lu beyannamede 191.109 → 192 (T-30'a
  yazıldı). 🔴 Açık mizan hiç hareket görmemiş hesabı göstermiyor: hareketsiz bir carinin kodu bilinmez (T-24'e ve soru listesine
  yazıldı: S6). Cevap gelmeyenler: S3 (sabit kıymet kaydı ne demek), S5 (Netsis), örnek dosyalar. Karar metinleri (K-40, K-49,
  K-50) değiştirilmedi: Mehmet'le konuşulunca.
- **Üçüncü dalga — e-postadaki kural (19.11 13:02):** alış faturasının sektöre göre sınıflandırılması, sabit kıymet
  değerlendirmesi, ay sonu KDV raporu. Kaynak `docs/arastirma/tugce-eposta-kurali-2026-11-19.md`, çözümleme
  `docs/arastirma/tugce-eposta-kurali-analiz-2026-11-19.md` (yasal iddialar resmî metinle tutuyor; örnek firmada sabit kıymet
  alışı yok; ana hesap geçmişli 60 / 67, geçmişsiz 47 / 67). Konular: ~~1 sektöre göre sınıflandırma~~ → **K-48** (dil modelsiz
  dört adım; dil modeli rakamı getirildi, ölçüm yinelenince yeniden bakılır; iş listesinde T-28) → ~~2 sabit kıymet~~ → **K-49** (program aday bulur, sınırı ve
  takım toplamını hesaplar, bilemediği şartları onay ekranında sorar; hiçbir zaman yüksek güven; iş listesinde T-29) → ~~3 ay sonu KDV
  durumu~~ → **K-50** (büro geneli sayfa, eksik rakam uyarısı, Excel / PDF ve e-posta metni; program e-posta göndermez; sayfa
  arayüz işinde; iş listesinde T-30) → ~~4 iş sırası~~ → **K-51** (yukarıda). Aynı saatte iki mesaj daha: geç gelen fatura kuralı (689 + 191 / 320) ve geçmiş yıl amortismanı — K-39 ve
  K-47'yi doğruluyor.
- **İş sırası (K-51; K-45 ve K-47'nin yerine, Mehmet onayladı 19.11):** 1 yeni cari kodu (T-25) → 2 Z raporunda çok sayfalı PDF
  (T-21 c'nin ilk kısmı) → 3 hesap planı (T-24) → 4 tevkifat, alış ve satış (T-26) → 5 özel iletişim vergisi (T-27) → 6 sektöre
  göre sınıflandırma (T-28; T-22 b dahil) → 7 sabit kıymet (T-29) → 8 dövizli fatura yöntemi ve kur girişi (T-16 b, T-16 c) →
  9 iade faturası (T-23) → 10 banka (T-9 c) → 11 küçükler (Z uyarıları, T-5 c, geç gelen fatura T-17 b, KDV durumu hesabı
  T-30'un ilk kısmı) → 12 yedek (T-12 c). Sonra arayüz (KDV durumu sayfası burada) → GitHub → kabul denemesi (K-33). İşe
  başlarken K-26: Claude iki satırı ve komutu verir, Mehmet ayar dosyasına yapıştırır. Her iş test ve tarayıcıdan geçince commit
  + main, kısa rapor.
- **İkinci dalga (19.11 12:33'te iletilenler; Mehmet 12:50'de paylaştı):** tevkifatlı satış fişi → **K-46**; geç gelen faturada
  mal ve demirbaş cevabı ve "artık neredeyse hiç olmuyor" bilgisi → **K-47** (iş sona alındı); "açık mizan" = bakiyeli mizanın
  aynı tarihli, bütün hesapları gösteren hâli (K-34 ile uyumlu; okuyucunun üç eksiği bu düzende de var). Çözümleme notunun §8 b'si.
- **Tuğçe'nin 19.11 cevapları çözümlendi ve Mehmet'le tek tek konuşuldu (on bir madde, K-34…K-45).** Çözümleme:
  `docs/arastirma/tugce-cevaplari-2026-11-19.md` (cevaplar gerçek defter, fatura ve aynı gün gelen iki mizanla ölçülerek
  karşılaştırıldı; betikler ve çıktılar `veri/gercek/tugce-2026-11-19/olcum/`, depo dışı). Ayrıntı:
  - **Maddeler Mehmet'le tek tek konuşuluyor (19.11 11:41'den beri; her madde onaylanınca `docs/kararlar.md`'ye yazılıyor, kod
    yok):** ~~1 eksik mizan ve hesap planı~~ → **K-34** (bütün hesaplı mizan + geçmiş defterden tamamlama + açık uyarı; "hesap
    planı" adıyla gelen dosya bütün hesapları taşıyan mizan çıktı, bugünkü okuyucu okuyor; iş listesinde T-24) → ~~2 yeni cari
    kodu~~ → **K-35** (iki hata, numara her kaynaktan, onayda kapı, belirsizlik uyarısı, Luca dosyasında yeni cari listesi; iş
    listesinde T-25) → ~~3 tevkifatlı alış~~ → **K-36** (mükellef başına tevkifat tablosu, program kendisi öğrenir; KDV iki
    satır, 360 orana göre, matrah tevkifat türüne göre; iş listesinde T-26; **K-46 ile satış tarafı da:** oranın satış ve
    hesaplanan KDV kırılımı, 136 / 392 izleme çifti — kalıp fiş ekran görüntüsünden, mizandaki yıl toplamlarıyla doğrulandı) → ~~4 dövizli fatura~~ → **K-37** (tek KDV oranlı
    faturada TL tutarlar ödenecekten geriye, oranlarla; ötekilerde bugünkü yol; güven orta; iş listesinde T-16 b) → ~~5 özel
    iletişim vergisi~~ → **K-38** (ayrı satır, 689'un ilgili kırılımı; öteki vergiler gidere; kanun maddesi resmî metinden; iş
    listesinde T-27) → ~~6 geç gelen fatura~~ → **K-39** (izleyen yıl gider 689 + KDV indirilir, sonrası ikisi de 689; onayda
    tarih seçilince program satırları yeniden önerir; şimdilik yalnız gider satırları; iş listesinde T-17 b) → ~~7 Z raporu
    işleri~~ → **K-40** (çok sayfalı PDF sayfa sayfa, aynı gün Z ve fatura varsa çift satış uyarısı, çoklu rapor uyarısı; iş
    listesinde T-21 c) → ~~8 kur girişi ve 740~~ → **K-41** (kur yoksa müşavir girer, program internetten kur çekmez; Mehmet:
    ileride ek özellik olabilir; iş listesinde T-16 c) ve **K-42** (hizmet sektöründe tanınmayan alışın varsayılanı 740; kapalı
    başlar, örnekle ölçülünce açılır; iş listesinde T-22 b) → ~~9 banka kararı~~ → **K-43** (K-27 genişledi: beş tür kalır, kalan
    hareketlerin karşı hesabı geçmiş defterden öğrenilir, müşavirin seçimi hatırlanır, ortaklar ve kasa kendiliğinden yazılmaz,
    isabet işe başlarken ölçülür; T-9 c) → ~~10 Netsis~~ → **K-44** (K-32 değişmez; Netsis ikinci programın ilk adayı, örnek ve
    deneme ortamı gelince; şirket içi muhasebe ikinci müşteri türü olarak not edildi) → ~~11 iş sırası~~ → **K-45** (yukarıda).
  - 🔴 **Tuğçe'ye sorular BİRİKTİRİLİYOR (Mehmet 19.11: "soruları biriktir; yeni bilgiler de geldi, onları da vereceğim"):** tek
    liste çözümleme notunun §9'unda (sorular, istenen örnek dosyalar, en sona bırakılanlar). Tek tek gönderilmez; Mehmet "gönder"
    deyince kısa hâli hazırlanır. Mehmet'in vereceği yeni bilgiler gelince liste ve kararlar ona göre güncellenir.
  - **Düzeltilecek (bugün yanlış ya da eksik öneri):** (a) yeni cari kodu yanlış basamakta (cariler tek ara grubun altındayken
    120.01.004 yerine 120.004; uydurma planla doğrulandı), iki farklı yeni cariye aynı kod öneriliyor (sıradaki numara yalnız
    plandan hesaplanıyor; uydurma veriyle doğrulandı) ve eksik ya da eski planda önerilen numara var olan bir cariye denk gelebilir;
    (b) tevkifatlı alışta KDV iki satıra bölünmüyor (7 faturanın 7'si) ve 360 kırılımı tevkifat oranına bakmıyor (7'de 2 yanlış);
    (c) dövizli faturada büronun yöntemi başka (tek örnekte kuruşu kuruşuna bulundu); (d) özel iletişim vergisi 689 yerine gidere
    ekleniyor; (e) geç gelen fatura kuralı yok (yalnız uyarı; kural belli: izleyen yıl gider 689 + KDV indirilir, sonrası ikisi de
    689 — KDVK 29/3 resmî metinden doğrulandı, "beş yıl" yanlış).
  - **Yeni iş:** hesap planı — yeni mizan yalnız bakiyeli hesapları taşıyor (defterde kullanılan 351 hesabın 279'u yok; yalnız bu
    mizanla cari önerisinin %23'ü doğru, geçmiş defterle %97; bütün hesaplı mizanla %71, o da defterle %99): açık uyarı, planın
    geçmiş defterden tamamlanması, bakiyeli mizan düzeninde okuyucunun üç küçük eksiği (K-34); Z raporunda çok sayfalı PDF ve çift
    satış uyarısı; kur yoksa kur girişi; hizmet sektöründe işle ilgili gider 740.
  - **Kararlara etkisi:** K-27 (beş tür banka karşı satırlarının %65'i: karşı hesap geçmiş defterden öğrenilsin), K-30 a (iade
    hesapları defterden belli; Tuğçe'ye soru düştü), K-32 (Netsis istendi). Ötekiler etkilenmedi.
  - Sıra: yukarıda (K-45). Sabahki dört adımlı sıra (banka birinci) bununla değişti.
- **Sabahki tartışma (19.11): açık kararlar ve sonraya bırakılan işler Mehmet'le tek tek konuşuldu**; on karar verildi:
  K-24…K-33 (`docs/kararlar.md`). O turdan gelen işler K-45 sırasının içinde: T-9 c banka (K-27, K-28; K-43 ile genişledi),
  T-23 iade faturası (K-30 a), T-5 c tanınmayan PDF sayımı (K-29), T-12 c yedek (K-24, K-25, K-31).
  Kod istemeyenler: K-26 (geliştirme ayarını Mehmet değiştirir; iki satırı ve komutu Claude verecek — henüz verilmedi), K-29'un
  örnek isteği (Tuğçe'ye soru Mehmet'te; K-30'un hesap sorusu 19.11'de defterden cevaplandı), K-30 b dil modeli (ertelendi; aşağıda
  UNUTMA), K-32 (ertelendi), K-33 (en sonda).
  Kararların özeti:
  - **(1) Yedek şifreleme — KARAR (K-24, Mehmet onayladı): şifreli; parola + programın ürettiği uzun kurtarma kodu.** İki
    düzeltme kabul edildi: şifreli dosyada parola "sıfırlanamaz", bu yüzden kurtarma kodu ikinci anahtar olur
    (dosya parola YA DA kurtarma koduyla açılır); kısa PIN deneme yanılmayla bulunur, bu yüzden kodu program üretir ve uzundur.
    Parola unutulursa kurtarma koduyla yeni parola belirlenir, eski yedekler de açılır; ikisi birden kaybolursa yedek açılmaz
    (ekranda açıkça yazar). Parolayı müşavir bir kez belirler (iki kez yazar), program o bilgisayarda hatırlar; yedek başka
    bilgisayara geri yüklenirken parola ya da kurtarma kodu sorulur.
  - **(2) Otomatik yedek ve yedeklerin yeri — KARAR (K-25, Mehmet onayladı):** günde bir otomatik (Constat açıkken; kapalıysa
    açılınca), her yedek doğrulanır; son 14 gün günlük + ayda bir 12 ay; iki yer (bilgisayardaki klasör + müşavirin gösterdiği
    ikinci klasör); ana ekranda "son yedek" satırı ve gerektiğinde kalıcı uyarı; internete kendiliğinden gönderme yok.
  - **(3) Geliştirme ayarı — KARAR (K-26, Mehmet onayladı):** iki hesaba geçirilecek; satırları Claude verir, ayar dosyasını
    Mehmet değiştirir, sonra kurulum adımı bir kez çalışır (toplu uygulama sırasında).
  - **(4) Banka hareketinden kayıt önerisi — KARAR (K-27, Mehmet onayladı):** yapılacak; onaylanan eşleşme → kayıt önerisi →
    onay kuyruğu → Luca; ilk sürüm beş tür (tahsilat, ödeme, banka masrafı, POS yatışı, kendi hesapları arası transfer), gerisi
    müşavire; gün başına tek fiş; masraf ve POS hesabı geçmiş defterden; onaysız kayıt yok; kapalı başlar.
  - **(5) Elle cari bağlama ve fatura numarasından eşleştirme — KARAR (K-28, Mehmet onayladı):** "cari seç", "yeni cari aç",
    seçimin öğrenilmesi; açıklamada geçen fatura numarası en güçlü aday (tam eşleşme + aynı karşı taraf; tutar tutmazsa güven orta).
  - **(6) Öteki bankaların PDF ekstreleri — KARAR (K-29, Mehmet onayladı):** K-21 sürer (gerçek örnek gelince, banka başına
    okuyucu; genel okuyucu yok); tanınmayan PDF'ler bankaya göre sayılır; Tuğçe'den iki üç bankanın PDF örneği istenir.
  - **(7) İade faturası ve dil modeli — KARAR (K-30, Mehmet onayladı):** iade faturası için öneri yapılacak (iki kalıp, düzen
    geçmiş defterden, güven orta; Tuğçe'ye hesap sorusu eklenecek); dil modeli şimdi açılmayacak — önce ölçüm, sonra Mehmet'in açık
    onayıyla maskeli veriyle gölgede deneme.
  - **(8) Yedeği ekrandan alma — KARAR (K-31, Mehmet onayladı):** yöneticiye ayrı "Yedekler" sayfası (durum, liste, "şimdi
    yedek al", uyarılar, parola ve kurtarma kodu kurulumu); düğme yedeği alan ayrı parçaya istek bırakır (program ana şifreyi
    görmez); geri yükleme komutla kalır.
  - **(9) Luca dışındaki programlara aktarım — KARAR (K-32, Mehmet onayladı):** şimdi yazılmayacak; önce Luca'nın gerçek
    denemesi, ikinci program onu kullanan gerçek büro + dosya örneği + deneme kurulumu gelince.
  - **(10) Kabul denemesi — KARAR (K-33, Mehmet onayladı):** en sonda (kararların uygulanması → arayüz → GitHub → Tuğçe'nin
    bilgisayarında, kendi verisiyle, kontrol listesiyle: oldu / olmadı / anlamadım); arayüz tasarımına başlarken Tuğçe'ye iş sırası
    soruları.
- 🔴 **Sonra: arayüz ciddi biçimde elden geçirilecek (Mehmet 19.11: "hiç kullanışlı değil, sonsuz scroll gibi saçma sapan bir
  arayüz").** Bugün mükellef sayfasında 15'e yakın bölüm alt alta duruyor. Yukarıdaki maddeler bitince bu iş başlar; o zamana kadar
  mükellef sayfasına yeni bölüm yığılmaz. Önce yapı (gezinme, sekmeler, neyin nerede duracağı) Mehmet'le konuşulur, sonra kod.
- **Çalışma sırası (Mehmet 18.11 15:21: "cari hesap bulmaya devam et, 12'ye kadar bitir; 1'i en son, onayımla"; 15:22: her iş test
  ve tarayıcıdan geçince sormadan commit + main, her işten sonra kısa rapor):** ~~2. cari hesap bulma (T-20)~~ bitti → ~~3. T-17~~
  fiş tarihi, KDV dönemi, dönem kilidi, ters kayıt bitti → ~~4. T-8 Luca aktarımı (v1)~~ bitti → ~~5. T-18 OCR~~ katman ve motor bitti (taranmış ekstre
  okuyucusu gerçek örnek bekliyor) → ~~6. Z raporu~~ bitti (T-21 a; alış fişi fotoğrafı b, Tuğçe'yi bekliyor) → ~~7. T-19 yevmiye / mizan / muavin~~ bitti → ~~8. alışta mal / gider ayrımı~~ bitti (T-22) → ~~9. T-16 dövizli fatura~~ bitti (v1) → ~~10. banka
  eşleştirmeyi geliştirme~~ bitti (T-9 b: cari) → ~~11. T-11 ölçüm panosu~~ bitti → ~~12. güvenlik, yedek, geri yükleme~~ bitti (T-12 b) → **en son 1. GitHub'a
  gönderim (Mehmet hesabı söyleyip onaylayınca; temiz anlık görüntü).
- 🔴 **UNUTMA — dil modeli (Mehmet 19.11: "aklımızda kalsın, not al"):** K-30 ile ertelendi, vazgeçilmedi. Ne zaman yeniden
  konuşulur: gerçek kullanım başlayıp Ölçüm sayfası tanınmayan satıcı önerilerinin (kaynak "varsayılan" ve "kelime") isabetini
  gösterince — Claude bu rakamı kendiliğinden Mehmet'e getirir. Açılırsa sıra: Mehmet'in açık onayı → maskeli veri → gölgede ölçüm
  → tutarsa açılır. Görev numarası T-10 (maskeleme + dil modeli).
0. **Kalınan yer.** Eski oturum 15.11 23:03'te kesildi (bağlam doldu, ardından eski hesabın aboneliği ödeme hatası verdi);
   17.11'de yeni hesapla bu çalışma kopyasında devam. **Tuğçe'nin deposu baştan sona okundu ve sahte veriyle çalıştırıldı
   (17.11, bitti):** bulgular `docs/arastirma/tugce-kodu-inceleme-2026-11-17.md`. Özü: altyapı ve güvenlik özenli (uçları
   otomatik tarayan güvenlik testi, eşzamanlılık, göç yedeği, Z raporu zincir kontrolü, dönem / üç tarih tasarımı); muhasebe
   zekâsı sığ (153/600, tek KDV satırı, sabit güven, NACE yok) ve birçok parça bağlı değil (Z → kayıt, dönem kilidi, fiş no, POS,
   aktarım, entegratör). Canlıda aynı fatura iki kez kayda girdi; ERP / e-fatura düğmeleri işlevsiz; Mükellefler sayfası gerçek
   mükellefimizin IBAN ve bakiyelerini sabit taşıyor (herkese açık depo); arayüz Constat'ın ekranlarından ve sözlüğünden alınmış.
   PDF okuyucusunda Parity izi yok (kendi genel kalıbı). Sıradaki 1. iş (PDF ekstre) 18.11'de yapıldı: T-5 b1 (yukarıda; dal
   `t5b-pdf-ekstre`, Mehmet'in onayıyla commit edildi ve 18.11'de main'e alındı). Doğruluk ölçümü notları, bu inceleme
   (17.11, iki commit) ve 18.11 notları (Luca şablonu, T-17, K-20; bir commit) Mehmet'in onayıyla bu çalışma kopyasının
   dalında commit edildi ve **18.11'de main'e alındı** (düz ilerletme; ana klasörde commit edilmeden duran ölçüm notlarının
   ilk commit'le birebir aynı olduğu doğrulandı, sonra temizlendi). GitHub'a gönderilmedi; uzak depo yok.
1. T-9 ve T-4 b main'e alındı (düz ilerletme, a7ffe04). Dallar t1…t9, t4b ve
   tasarım dalı main'in gerisinde ya da aynı noktada; silinebilir.
2. **İş listesi (son hâli 15.11 22:58'de Mehmet'e verilen sıra):** (1) PDF banka ekstresi — Parity'deki okuyucuları almak
   (T-5 b; gerçek örnek var; "bize uymaz" diye ertelemek yok, önce al ve gerçek dosyada dene) — **b1 bitti 18.11:** Parity'nin 11
   okuyucusu gerçek PDF'i tanımadı (denendi), Yapı Kredi okuyucusu yazıldı; Mehmet: 11'i taşınmaz, yeni bankalar gerçek belge
   geldikçe (K-21); taranmış PDF için OCR zorunlu (T-18, K-22; sırası Mehmet'in); (2) cari hesabı bulma (doğruluk
   ölçümünde en büyük hata: geçmiş kayıttan öğrenme, kurulumda geçmiş dönemi içe alma, aynı karşı tarafın birden çok carisi
   varsa güveni düşürme); (3) banka eşleştirmeyi geliştirmek — önce Parity'nin eşleştirme ve mutabakat kodu okunup alınacaklar
   çıkarılır (T-9 yazılırken Parity'nin kodu açılmamış, yalnız hafızadaki dersleri kullanılmıştı; Mehmet sordu, kayıtla
   doğrulandı), tek fatura yerine cari bakiyeden kapama; (4) alışta mal / gider ayrımı; (5) dövizli fatura (T-16; Mehmet:
   "mutlaka olsun"); (6) dönem, tarih ve ters kayıt (T-17, K-20: fiş tarihi, KDV dönemi, kapanmış ay, ters kayıt), ardından
   programa aktarım (T-8; önce Luca — şablon 16.11'de geldi); (7) Z raporu ve fiş fotoğrafı okuma
   (Parity'nin okuma hattından). Ayrıca: ölçüm aracını testleriyle depoya alma, eşleşmeden banka fişi önerisi (T-9'un devamı),
   T-10 maskeleme + dil modeli. Bitenler: Tuğçe'nin kodunu çalıştırıp sınamak, doğruluk ölçümü.
3. Gerçek veriden çıkan işler (öneri; Mehmet sıralar): (a) e-fatura doğrulaması — yapıldı (T-4 b); (b) T-5 b: PDF ekstre okuyucu ve IBAN'sız Excel'de hesap seçimi; (c) yevmiye defteri okuyucu +
   doğruluk ölçümü (öneri ve eşleştirme gerçek kayıtla karşılaştırılır, K-8); (d) eşleştirmede tek fatura yerine cari bakiye
   üzerinden kapama (gerçek veride kapsama düşük); (e) Z raporu / ÖKC fişi fotoğrafları (OCR halkası). T-8 aktarım için
   programın adı ve şablonu hâlâ gerekli.
5. Kural adayı (Mehmet onaylarsa AGENTS §1.19'a; T-17): "Göç kısıtı gevşetmez ama daraltabilir" — 0010'da "belge başına
   tek kayıt" → "belge başına tek geçerli kayıt" (ters kayıt için gerekli; veri taşınmadı, silinmedi). Aynı soruya bağlı: 0012 ve 0014
   tür kısıtlarına yeni değer ekledi ('z_raporu', 'cari'); kısıt kaldırılmadı.
4. Kural adayı (Mehmet onaylarsa AGENTS §1'e): "Yönlendirici bağlantıyı yalnız `BAGLANTI` / `YALITIMLI_BAGLANTI` ile alır."

## Bekleyen sorular
- **Kapandı (22.11):** "Mizan yükle" ucunun yevmiye defterini reddetmesi (T-32 bulgusu) T-33 ile bitti. T-32 ana koda alındı (Mehmet 11:35 "Ana koda al").
- **T-31 kararlarının hepsi verildi (21–22.11):** (a) uzaktan kapatma kısa süreli anahtarla (K-54); (b) lisans yedeğe girmez, yedek
  başka bilgisayara kurulunca yeni anahtar istenir (K-55); (c) sözleşmede yetkili mahkeme Adana (K-56; madde yalnız iki taraf da
  tacirse bağlar — sözleşme metni pakette açılmadan önce bir hukukçuya gösterilecek); (d) saat sayacı eklendi (K-57). Açık kalan:
  hukukçu görüşü (sözleşme metni) ve gerçek sahip adı (LICENSE + `arayuz/package.json` "author"; şimdilik "Geliştirici").
- **Kapandı (22.11 15:39):** K-50 / T-30'un kapsamı — Mehmet "Evet, çıkar": Excel / PDF ve e-posta metni yok, sayfa büronun kendi
  kontrolü (K-69; sayfa T-38 denemesinde).
- **Tuğçe'ye yeni soru (S6, henüz verilmedi):** hareketsiz hesapları da içeren hesap planı listesi muhasebe programından
  alınabiliyor mu. Açık kalanlar: S3, S5, örnek dosyalar D1–D7; Luca soruları L1–L3 en sonda.
- **Tuğçe'nin cevapları 19.11'de geldi** (Tuğçe, bir şirket muhasebecisi ve bir mali müşavir): Z raporu hesapları, çift satış
  riski, gider hesabı ve kartla ödeme, fotoğrafların gelişi, dövizli fatura ve kur, geç gelen fatura, tevkifat hesabı. Çözümleme:
  `docs/arastirma/tugce-cevaplari-2026-11-19.md`. **Yeni sorular (Mehmet iletecek; notun §9'u):** tevkifatlı satış fişi nasıl
  kaydediliyor (ya da yılın ilk altı ayının defteri); geç gelen faturada mal ve demirbaş alışı da 689'a mı; Netsis için içe alma
  dosyası örneği ve deneme imkânı; bütün hesaplı mizan muhasebe programında hangi seçenekle alınıyor (uyarı metni için; "alınabilir
  mi" sorusu düştü, dosya geldi). Önceden bekleyenler: iki üç bankanın PDF
  ekstre örneği (K-29), taranmış ekstre örneği, 3–4 farklı mizan. 🔴 **Luca denemesi ve çift kayıt sorusu (aşağıda, T-8) Mehmet'in
  kararıyla EN SONA bırakıldı**; "yeni cari Luca'da nasıl açılıyor, numarayı kim veriyor" sorusu da onunla birlikte. Mehmet "sor"
  deyince sorulur.
- Mehmet (19.11): e-postayla gelen "çok önemli muhasebe kuralı"nı paylaşacak; gelince çözümleme notuna ve iş sırasına işlenir.
  (Geldi 19.11 11:52) "hesap planı" adıyla paylaşılan dosya: aynı firmanın bütün hesapları taşıyan mizanı çıktı; taşındı, incelendi
  (çözümleme notunun §5'i, K-34).
- (Karara bağlandı 19.11) yedek şifreleme, otomatik yedek ve yeri, geliştirme ayarı: K-24, K-25, K-26.
- (Cevaplandı 19.11) dövizli fatura: kur faturadaki kur; kur yoksa fatura tarihinden bir gün önceki TCMB döviz alış kuru; mali
  müşavirde dövizli cari takibi yok. Büronun KDV / tevkifat yöntemi tek örnekte ölçülerek bulundu (notun §3'ü). Açık kalan: Luca'ya
  döviz sütunlarıyla mı aktarılsın (Luca denemesiyle birlikte)?
- Mehmet (GitHub, 18.11): hangi hesap ve depo adı; depo gizli (özel) mi; geçmiş yerine temiz anlık görüntü gönderilsin mi (öneri:
  evet — eski commit'lerde gerçek veri izi var; yerel geçmiş bozulmaz, yalnız bugünkü temiz hâl gider); Tuğçe'ye erişim. GitHub girişini
  Mehmet yapar (hesap şifresi ya da anahtarı Claude'a verilmez).
- Tuğçe (T-18 b, 18.11): taranmış banka ekstresi örneği — hangi banka, bir iki sayfa yeter (OCR katmanı ve motoru hazır; okuyucu
  gerçek belgeden yazılacak, K-21).
- (Cevaplandı 19.11) Z raporu: 100 / 108 / yemek kartı 108 doğru; faturalı satışların Z toplamına karışması gerçek bir risk
  (mükellefler uyarıya uymuyor) → çift satış uyarısı yeni iş. Alış fişinde gider hesabı işletmenin yapısına göre (mal / üretim 770;
  hizmet sektöründe işle ilgili 740, genel 770), firmanın kartıyla ödeme 309.
- Mehmet (göç kuralı, 18.11): 0012 belge türü kısıtına 'z_raporu' ekledi (kısıt yeniden kuruldu, genişledi; veri taşınmadı) — bekleyen
  kural adayı "göç kısıtı gevşetmez" ile birlikte karar verilecek.
- (Cevaplandı 19.11) fotoğraflar: iki türlü de gelir; genelde ayın Z raporları ay sonunda toplu gelir, her gün ayrı işlenir →
  çok sayfalı PDF'te her sayfanın ayrı Z olarak okunması yeni iş (bugün yalnız ilk sayfa okunuyor).
- Tuğçe: entegratör hangisi; mizan hangi programdan (büro Luca kullanıyor — cevaplandı 16.11); 600.01 ile 600.99 ikiliği; POS
  komisyonu hesabı; harf gruplarını program mı numaralıyor (A=01, B=02, D=05 … Q ve X var, Ğ yok görünüyor).
- Tuğçe (T-8, 18.11): deneme mükellefinde Constat'ın hazırladığı dosyayı Luca'ya alalım: Fiş No boşken satırları nasıl fişlere
  ayırıyor, TC/Vergi No sayı mı metin mi olmalı, TL'de Para Birimi boş mu kalmalı. (Mehmet + Tuğçe) Constat kullanılan mükellefte Luca'nın
  kendi e-fatura aktarımı kapatılacak mı (yoksa aynı fatura iki kez girer)?
- Luca şablonu soruları 18.11'de cevaplandı (`docs/arastirma/luca-sablonu-ve-tugce-ilkeleri-2026-11-18.md` §4). Yeni açık
  sorular: (Mehmet + Tuğçe) Constat kullanılan mükellefte Luca'nın kendi e-fatura aktarımı kullanılmayacak mı (yoksa aynı fatura
  iki kez girer)? (Kapandı 19.11: geç gelen faturada maliyet için müşavir de 689 diyor; büronun düzeni izlenir.)
  Deneme mükellefinde aktarım denemesi ne zaman (şablonda "Fiş No" boşken satırları nasıl fişlere ayırıyor, yeni cari kodunu
  kendisi açıyor mu)? Netsis hâlâ hedef mi?
- Mehmet: Tuğçe'nin deposu — herkese açık depodaki gerçek görünen IBAN ve adlar (Tuğçe'ye gizliye almasını söyleyecek). İki kod
  tabanının ilişkisi cevaplandı (K-23, 18.11): ekran tek, Constat'ınki; Tuğçe'nin iyi fikirleri Constat'a özel yazılır.
- (Çözüldü 18.11, T-12 a) `docs/arastirma/veri-notlari-2026-11-04.md`'deki gerçek mizan dosya adı ve tutarlar bugünkü dosyada
  takma değerlerle değişti; eski commit'lerde duruyor (GitHub'a geçmiş gönderilmezse sorun değil).
- Mehmet: sıradaki iş (banka fişi önerisi mi T-10 mu); K-13…K-18 onayı; GitHub zamanı; yeni kural
  adayı (bağlantı bağımlılığı).
- Tuğçe: bankalardan ekstreyi nasıl indiriyor (Excel mi, CSV mi, PDF mi; hangi bankalar); bir aylık örnek (IBAN'ı maskeli olabilir).
  Kısmen cevaplı: paketteki Yapı Kredi dökümü internet şubesinin PDF'i (18.11'den beri okunuyor); öteki bankalar ve biçimleri hâlâ sorulacak.
- Tuğçe: entegratör hangisi, indirdiği paket zarf mı tek XML mi; tevkifatlı ve iade faturası örneği var mı.
