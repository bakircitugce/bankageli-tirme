# Constat — yapay zekâ için proje rehberi

> Kodla doğrulandı: 25.11.2026 (T-1 iskelet, T-2 mizan içe aktarıcı, T-3 mükellef kartı, T-4 e-fatura okuyucu, T-5 banka ekstresi (a: temel, b1: PDF — Yapı Kredi), T-6 kayıt önerisi motoru, T-7 onay kuyruğu, T-9 banka eşleştirme (v1), T-7a tasarım dili ve ekranlar, T-13 giriş ve oturum, T-14 şifre, T-15 arayüz premium geçişi, T-12 a tek komut paketi, T-20 geçmiş defter ve cari bulma, T-17 dönem ve ters kayıt, T-8 Luca aktarımı v1, T-18 a görüntüden okuma katmanı ve motoru, T-21 a Z raporu, T-19 defter görünümleri, T-22 alışta mal / gider ayrımı, T-16 dövizli fatura v1, T-9 b banka hareketinin carisi, T-11 ölçüm panosu, T-12 b güvenlik, yedek ve geri yükleme, T-25 yeni cari kodu, T-21 c (ilk kısım) Z raporunda çok sayfalı PDF, T-24 hesap planı, T-26 tevkifat, T-27 özel iletişim vergisi, T-28 sektöre göre sınıflandırma, T-29 sabit kıymet, T-16 b dövizli fatura yöntemi, T-16 c kur girişi, T-23 iade faturası, T-9 c ilk kısım banka günü fişi, T-21 c (2)(3) Z uyarıları, T-5 c tanınmayan PDF sayımı, T-17 b geç gelen fatura, T-30 ilk kısım KDV durumu hesabı, T-12 c şifreli otomatik yedek, T-31 (1) açılış sözleşmesi, T-31 (2) süreli lisans anahtarı, K-54 kısa süreli anahtar ve yenileme, T-31 (3) yazılı koruma notu, K-57 saat sayacı, T-9 c ikinci kısım (1) fatura numarası, T-9 c ikinci kısım (2) elle cari, T-9 c ikinci kısım (3) karşı hesap, T-9 c ikinci kısım (5) kapanış: POS yalnız girişte, banka bayrakları pakette, T-26 b tevkifat öğrenmesi, T-27 b KDV dışı vergilerde öğrenme, T-32 sekmeli mükellef sayfası ve tek yükleme kutusu, T-33 mizan uçları yevmiye defterini reddeder, T-34 Bugün sayfasında yapılacaklar, T-35 Öğrenilenler ekranı, T-36 satış hesabı: oran yazmayan yaprak, T-37 vergi türü adları resmî listeyle, T-38 KDV durumu sayfası, T-39 görünüş: beyaz menü, mavi ana renk, T-40 kod gizleme: makine kodu, T-41 gizli paket izi, T-43 değişiklik kilidi: mühür, T-42 korumalı teslim paketi: paketleme, kurulum betiği, açık kaynak lisansları, T-45 mizan yokken yeni cari kodu, T-47 güven yüzdeleri ekrandan kalktı, T-48 onaylanan banka kayıtlarının yeri, T-49 banka kesintisinin hesabı, T-46 Türkçe harfli dosya adları, T-50 toplu fatura yükleme, T-51 işleme merkezi: Standart / GİB görünümü, T-52 lxml'in LGPL parçası: mühür dışı, lisans incelemesi, T-53 pano birinci parça: menüde bekleyen sayısı, özette KDV ve vade, belge araçları, T-54 pano ikinci parça: Bugün panosu — eğilimli kartlar, sıradaki belge, son işlemler, T-55 pano üçüncü parça: üst çubukta arama ve bildirim zili, T-56 pano dördüncü parça: onay ekranında sohbetsiz üç düğme). Her yeni oturum önce bu dosyayı okur (Claude Code `CLAUDE.md` üzerinden
> otomatik). Ad araca göre değişmez: kurallar tek dosyada, herkes aynı yere bakar. Kod değişip rehber değişmediğinde
> ortaya yanlış bilgiyi kendinden emin anlatan bir dosya çıkar; bu yüzden üstteki tarih güncel tutulur.

## 0 · Bu proje ne

Mali müşavir büroları için yapay zekâ destekli ön muhasebe asistanı. Vizyon: `docs/vizyon/mehmet-notlari-2026-11-03.md`
(Mehmet'in metni olduğu gibi) ve `docs/vizyon/analiz-2026-11-03.md`. Kararlar: `docs/kararlar.md` (K-1…K-14).
Özü: mükellefin belgeleri (e-fatura XML, banka ekstresi, sonra fiş fotoğrafı ve Z raporu) okunur, muhasebe kaydı
**önerilir**, müşavir onay kuyruğunda onaylar ya da düzeltir, kayıt büronun muhasebe programına (Logo, Mikro, Luca,
Zirve…) gider. Constat programın **yerine değil önüne** oturur; resmi defter ve beyanname programda kalır.

- **Birinci kural (K-12):** Parity'den daha ileri, çok daha zeki, kullanıcı dostu, pratik. Her tasarım kararında
  "Parity'de nasıldı, burada daha zeki hâli ne?" sorulur. Zekâ ölçülür (K-8): otomatik kayıt oranı, düzeltme oranı,
  kalibrasyon hatası, belge başına süre.
- **Altın kural:** program önerir, mali müşavir onaylar. Yasal sorumluluk müşavirde; emin olunmayan her kayıt "onay
  bekleyenler"e düşer.
- Sahibi: Mehmet (mimari, karar). Alan uzmanı ve ilk kullanıcı: Tuğçe (mali müşavir bürosu). Kod: Mehmet + yapay zekâ.
- Rakip: Mihsap (`docs/rakipler/mihsap.md`). Onun yapmadıkları: öğrenen kayıt, güven skoru, "neden" açıklaması, otomatik
  tanınan banka ekstresi, ölçülen doğruluk.

## 1 · Çalışma kuralları (Mehmet'in kuralları — Parity, HUAYSI ve Sofkar tecrübesi)

1. **Kısa, sade Türkçe; tane tane.** Mehmet'e teknik terim, dosya adı, commit hash ile anlatma.
2. **Her teslim = "ne değişti + nereden nasıl kontrol ederim"** (şuraya gir, şuna bas).
3. **Görsel işi görmeden "yaptım" deme.** Tarayıcıda aç, bak, kanıtla.
4. **Kanıt:** "test ettim" derken komutu ve sonucu yaz. Yeşil test tek başına kanıt değil: kontrolü boz → test kırmızı →
   geri al. Bozmadan önce dosyayı yedekle (kaydedilmemiş kod `git checkout` ile uçar).
5. **Para:** ondalık kesin sayı (Python `Decimal`), asla float. Toplamlar iki bağımsız yoldan hesaplanır, tutmazsa belge
   üretilmez. Mizan ve ekstre tutarları metin olarak gelir, Türkçe biçim ("1.234,56") tek yerde çözülür.
6. **Gerçek mükellef verisi koda ve depoya girmez.** `veri/gercek/` git dışıdır (K-11). Belgelerde mükellef adı, IBAN,
   kesin tutar yazılmaz; örneklerde kişi, firma, IBAN takma.
7. **Gizli bilgi** (şifre, anahtar, bağlantı dizesi) koda girmez; `.env` git dışı, `.env.example` şablon. Hata metni ve
   günlük şifreden ayıklanır (`uygulama/gizlilik.py`).
8. **Yeni özellik kapalı başlar** (ayar bayrağı, `uygulama/ayarlar.py`): kapalıyken uç yok (404), gövdede alan yok,
   ekranda düğme yok. Önce sahte veriyle denenir; öğrenen kurallar önce gölgede çalışır, tutunca otomatiğe geçer.
9. **Sessiz hata yok.** Okunamayan belge, tutmayan KDV, belirsiz eşleşme → açık uyarı ve insana düşer; asla "yaklaşık"
   değer. `except: pass` yazılmaz; en az `logger.warning`. Güvenlik ve açılış kapıları fail-closed.
10. **Git:** yerel depo (K-9); GitHub deposunu Mehmet "aç" deyince, projeye özel. Türkçe commit `tür(alan): ne yapıldı`;
    yapay zekâ atfı yok; bir görev = bir dal (`t<N>-kisa-ad`) ve Mehmet'in onayıyla commit; `main`'e doğrudan push yok.
11. **Her oturumun sonunda** `docs/gunluk/` ve `DURUM.md` güncellenir. Yazmadan bitirilmez.
12. **Tek kural kitabı:** bu dosya. Değişiklik yalnız Mehmet'in onayıyla; tarih düşülür.
13. **Tek sorumluluk, küçük dosya:** her dosya tek iş yapar, 300 satırı geçmez. Dosyanın başında ne yaptığı ve neden;
    dışa açık fonksiyonda kısa açıklama. Yeni kodda adlar ve yorumlar Türkçe.
14. **Görev kapanışı:** görev bitince `docs/gorevler.md`'de durum "bitti", kanıt dolu; kapanış notu üç satır:
    Neydi · Ne yaptık · Sonuç.
15. **Arayüzde sunucuya tek kapı:** bütün istekler `arayuz/src/api/istemci.ts` üzerinden; doğrudan `fetch` yazılmaz.
    Sunucunun her hata kodunun sözlükte karşılığı var (`arayuz/src/api/hataMesaji.ts`, `testler/sozluk.test.ts`).
16. **Görünen her yazı sözlükten:** `arayuz/src/i18n/tr.ts` (ana) ve `en.ts`. Gömülü yazıyı `testler/gomuluMetin.test.ts`
    yakalar; iki dilin anahtarlarını derleyici ve test eşit tutar. Dil modelinin ürettiği metinde dil prompt'a parametre.
17. **Kapılar:** ekran 5190, arka uç 8190, veritabanı 5490. 🔴 8000 bu makinede başka projenin, 8180/5180/5480 Parity'nin.
18. **Arka uçta tek hata biçimi:** her hata `{kod, mesaj}` (`uygulama/hatalar.py`); beklenmeyen hatada ayrıntı dışarı
    sızmaz, günlüğe yazılır.
19. **Veritabanı göçleri:** `arka-uc/gocler/NNNN_ad.sql`; yeni değişiklik = yeni numara. Uygulanmış dosya değişir ya da
    silinirse uygulama açılmaz (`goc.py`, fail-closed). Göç yalnız ekler, veri taşımaz. Kuruma ait veri tutan her yeni
    tablo satır bazlı yalıtım politikasıyla gelir (büro → mükellef). Testler gerçek PostgreSQL ile (Docker ya da
    `TEST_VERITABANI_URL`); Docker yoksa açık hata.
20. **Her yazma denetim kaydına** (ilk yazan uçla birlikte gelir; Parity `denetim.py` deseni). Durum değiştiren istek
    `X-Istek-Kaynagi: constat-arayuz` başlığı ister.
21. **Ajan ve workflow Mehmet'in onayı olmadan açılmaz** (token). Önce kendin yap; gerekirse kapsam ve maliyetle sor.
22. **Ölçülebilirlik:** yeni bir karar yolu eklendiyse kaç kez devreye girdiği ölçülebilir olmalı; "log'a yazıyoruz" yetmez.

## 2 · Hafıza sistemi

| Dosya | Ne | Ne zaman |
|---|---|---|
| `DURUM.md` | Şu an ne var, ne yok, sıradaki iş, bekleyen sorular | Her oturum buradan başlar, sonunda güncellenir |
| `docs/gunluk/YYYY-AA-GG.md` | Satır: `SS:DD · KİM · ne yapıldı · dosyalar · kanıt` | Her iş sonrası |
| `docs/kararlar.md` | Karar günlüğü: tarih, karar, neden | Her karar |
| `docs/gorevler.md` | T numaralı görevler + kanıt + kapanış notları | Görev başı ve bitişi |
| `docs/vizyon/` | Mehmet'in notları ve analiz (kuzey yıldızı) | Değişmez; yorum ayrı dosyada |
| `docs/arastirma/` | Sektör taraması, veri notları | Yeni bilgi geldikçe |
| `docs/rakipler/` | Rakip dosyaları | Yeni bulgu geldikçe |

KİM: `Claude` · `Mehmet` · `Tuğçe`; model adı yazılır (ör. `Claude Fable 5.1`).

## 3 · Klasör haritası (T-1 sonrası; kod geldikçe güncellenir)

```
constat/
├── AGENTS.md · CLAUDE.md · DURUM.md · README.md (Tuğçe için tek komut ve deneme adımları) · .env.example · .gitignore
├── LICENSE            # T-31 (3) telif notu (TR + EN): tüm hakları saklıdır, FSEK; sahibin adı arayuz/package.json "author" ile aynı
│                      # (testler/Telif.test.tsx denetler; ad değişince ikisi birlikte değişir). T-42 (K-76 e): LGPL istisnası iki dilde —
│                      # LGPL bileşenlerini (psycopg) değiştirmek ve bunun hatasını ayıklamak için tersine mühendislik yasak değil (aynı test;
│                      # 🔴 LGPL-3.0 md. 4 istiyor: cümle yalnız Mehmet'in kararıyla değişir)
├── compose.yaml · .dockerignore  # T-12 a tek komut paketi (ad constat-uygulama, kapı 127.0.0.1:5290); veri/gercek, .env ve yedekler yapım bağlamına girmez.
│                      # T-12 b hizmetler: sirlar → db → kurulum (tek seferlik; başarısızsa arka uç açılmaz) → arka-uc → kapi; yedek (elle: profil
│                      # "araclar"). 🔴 İki sır birimi: "sirlar" (veritabanının süper şifresi) arka uca BAĞLANMAZ; arka uç yalnız "uygulama-sirri"ni görür
│                      # T-43 (K-74): arka uç imajının bütün hizmetleri ve ekran kutusu salt okunur (read_only; yazılan yerler birimler ve tmpfs);
│                      # veritabanı hariç
├── yedekler/          # git dışı; paketin yedekleri buraya yazılır (kutuların dışında: `down -v` silmez)
├── araclar/lisans/    # TARIF.md (K-77: Geliştirici için adım adım — gerçek gizli anahtar, deneme paketinin izi, USB kopyası, müşteriye 7 günlük
│                      # anahtar, yenileme; komutlar 23.11'de geçici klasörde baştan sona denendi)
│                      # T-31 (2): lisans_araci.py — YALNIZ Geliştirici'de (hiçbir imaja girmez, .dockerignore): anahtar-olustur (Ed25519 gizli
│                      # anahtar, parolayla şifreli PEM, depo DIŞINDA; açık anahtarı yazar) · acik · uret (kurulum numarası + büro + bitiş →
│                      # lisans anahtarı; açık anahtarla geri çözülerek doğrulanır) · yenile (K-54 aylık yenileme: kurulum numarası, büro,
│                      # iz eski anahtardan; eski anahtarın imzası denetlenir) · incele (T-41: numaradaki paket izi de); parola LISANS_PAROLASI ya da sorulur
│                      # T-41 (K-72) gizli paket izi: paket_izleri.py (defter gizli anahtarın yanında, paket-izleri.json — depo DIŞINDA; her büroya
│                      # bir iz, aynı büroya hep aynı iz [Türkçe harf / boşluk farkı sayılmaz]; bozuk defter açık hata, üstüne yazılmaz) · paket-izi
│                      # (büronun izi; teslim paketi --build-arg PAKET_IZI=… ile; T-44 --dagitim: deneme dağıtımı — tek paket herkese, anahtar
│                      # müşterinin adıyla, araç bu izde "başka büro" diye durmaz; işaret yalnız iz açılırken) · numara (numaradaki iz kimin paketi) · 🔴 uret / yenile anahtar
│                      # üretmeden ÖNCE (parola sorulmadan) numaranın izini deftere sorar: başka büronun paketi ya da defterde olmayan iz → durur
│                      # (--yine-de ile bilerek, uyarıyla), izsiz numara → durur (--izsiz: geliştirme anahtarı); anahtardaki `iz` alanı serbest not
├── teslim/            # T-42 (K-73, K-76) korumalı teslim paketi — YALNIZ Geliştirici'de (hiçbir imaja girmez, .dockerignore): paketle.py
│                      # (ağaç temiz mi [--deneme: kirli ağaç, sürümün adında "-deneme", teslim edilmez] · müşteri rehberinde "KARAR BEKLİYOR"
│                      # varsa teslim paketi yok · sözleşme ekranı hep açık [K-77: açan seçenek yok; --sozlesmesiz yalnız --deneme ile; metin
│                      # taslakken teslim paketi yok] · imajlar sürümlü adlarla, arka uç açık anahtar + gizli izle · imajın İÇİNDE ikinci denetim
│                      # [derlenmiş, PAKET, anahtar, iz, mühür 5 klasör ve tutuyor, .py yok; iz imajın geçmişinde ve ayarında yok] · paket dosyası
│                      # · lisanslar · docker save [tar'daki imaj adları denetlenir] · zip [geri okunur; iz metinlerde yok]; gizli anahtar istenmez)
│                      # · paket_dosyasi.py (geliştirme compose.yaml'ından: yapım blokları yok, imajlar <sürüm>, ad constat-paket; bayraklar iki
│                      # yoldan) · lisans_toplama.py + imaj_icinden.py (imajların içinden: Python kitaplıkları, Debian / Alpine paketleri, nginx,
│                      # Nuitka; ekran kitaplıkları kilit dosyasından, node_modules sürümü kilitle aynı olmalı) · lisans_metinleri.py
│                      # (UCUNCU-TARAF-LISANSLARI.txt; aynı metin bir kez; 🔴 GPL'li Python / ekran kitaplığı → paket yok; LGPL bölümü;
│                      # 5. bölümde iki dilde yazılı teklif — K-76 e: kaynak kodu en az üç yıl, isteyen herkese, ücretsiz; T-52: 1. bölüm
│                      # "LGPL bileşenler" — psycopg + kitaplığın içine gömülü LGPL bileşen [lxml 6.1.3'teki GNU libiconv 1.18: sürüm, telif,
│                      # değiştirme hakkı, kaynak], LGPL-2.1 metni yoksa paket yok) · lisans_incelemesi.py (T-52, K-85: 🔴 lisans METNİNDE
│                      # GPL / LGPL / AGPL / MPL izi olan her Python ve ekran kitaplığı ad + SÜRÜMüyle incelenmiş olmalı [INCELENDI, nedeniyle],
│                      # yoksa paket yok — ifade her şeyi söylemez: lxml "BSD-3-Clause" ama içinde LGPL'li libiconv; LGPL'li Python kitaplığı
│                      # mühür dışı olmalı [MUHUR_DISI ↔ uygulama/lisans/muhur.py HARIC, test tutturur]; gömülü bileşen GOMULU_LGPL'de) ·
│                      # metinler/ (PostgreSQL COPYRIGHT) · calistir/ (korumalı deponun dosyaları: kur.cmd → kur.ps1 [BOM'lu; Docker'a bakar / açar,
│                      # docker load, %USERPROFILE%\Constat'a kopyalar — .env ve yedekler kalır —, up --pull never, sağlık, "Constat hazır" kutusu,
│                      # eski sürüm imajları silinir, "yerel" etiketlere dokunulmaz] · README.md [Tuğçe: müşteriye verme, kurulum, lisans, yedek,
│                      # güncelleme]) · cikti/ git dışı (zip + yapım günlüğü)
├── docs/              # vizyon/, arastirma/, rakipler/, tasarim/ (yön kararı: yon-2026-11-04.md), gunluk/, kararlar.md, gorevler.md
├── veri/referans/     # herkese açık referans (Sektör–Meslek–NACE listesi)     veri/gercek/ → git dışı
├── kutu/compose.yaml  # geliştirme veritabanı (postgres:16-alpine, 127.0.0.1:5490; ad constat)
├── kutu/              # T-12 a paketin parçaları: arka-uc.Dockerfile (Python 3.12, kök olmayan kullanıcı; beş aşama — T-43 muhur [teslim
│                      # paketinde calisma ile AYNI dosyalar AYNI yerlerde özetlenir: /kutu, /uygulama/gocler, /veri/referans,
│                      # /usr/local/lib/python3.12, /usr/local/bin; liste derlemeden önce lisans/muhur_listesi.py'ye; geliştirmede boş liste —
│                      # önbellek bozulmaz; 🔴 calisma'ya bu yerlere dosya ekleyen adım konursa teslim paketi açılmaz] ve: sistem [görüntü okuma
│                      # motoru Tesseract 5.3.0 + tur / eng / osd modelleri, apt sürümleri sabit; kaynak kod yok] · derleme [T-40 (K-71): uygulama
│                      # Nuitka ile tek makine kodu modülüne (--mode=package, belge metinleri çıkarılır); gcc ve Nuitka yalnız burada, sürümler
│                      # sabit; T-31 (2) + T-41: yapım argümanları LISANS_ACIK_ANAHTAR ve PAKET_IZI verilirse lisans/paket.py derlemeden ÖNCE
│                      # yeniden yazılır — o pakette lisans HER ZAMAN zorunlu, kurulum numarası izi taşır; biri eksikse yapım durur; ardından
│                      # derleme_denetimi.py] · deneme [derlenmiş modül + testler + DejaVu yazı tipi, deponun
│                      # düzeninde (/depo); --target deneme; kendiliğinden motor isteyen testler GORUNTU_MOTORU_ZORUNLU ile, bütün testler
│                      # TEST_VERITABANI_URL ile (§4); DERLENMIS_KOD] · calisma [paket; compose target; 🔴 uygulamanın .py dosyası YOK, yalnız
│                      # derlenmiş modül /uygulama/uygulama.cpython-312-…so]) · arayuz.Dockerfile (Node ile derle,
│                      # nginx ile sun) · nginx.conf (ekran + /api → arka uç; /api cevapları tarayıcıda saklanmaz; T-51: …/gib-gorunumu kendi
│                      # bloğunda, düzenli ifadeyle — /api/ önekinden önce seçilir) · nginx-basliklar.conf (T-12 b
│                      # güvenlik başlıkları: nosniff, çerçeve yasağı, içerik güvenlik kuralı; add_header yazan her blok yeniden include eder) ·
│                      # nginx-gib-basliklar.conf (T-51: GİB görünümü bloğunun başlıkları — çerçeve yalnız aynı kökenden [SAMEORIGIN], saklanmaz;
│                      # 🔴 CSP yazılmaz: kuralı arka uç verir, genel kural da eklenirse iki kural birden uygulanır ve sayfa bozulur) ·
│                      # sirlar.py (şifreler ilk açılışta rastgele, iki birimde; T-12 a düzenindeki ilk şifre aynı değerle taşınır) · adresler.py
│                      # (sırları okur; göç ve uygulama adresleri) · kurulum.py (kurulum hizmeti: güncellemede ÖNCE yedek + göç provası, sonra
│                      # göçler, büro, ilk yönetici, sınırlı hesap, NACE) · baslat.py (arka uç: sınırlı hesap zorunlu — ortamdan kapatılamaz;
│                      # süper adres ve ilk şifre sunucunun ortamına geçmez; giriş bilgisi + sunucu) · yedek.py (yedek aracının girişi) ·
│                      # giris_bilgisi.py ("Constat hazır" kutusu; ilk şifre yalnız hâlâ geçerliyse yazılır) · yedekci.py (T-12 c otomatik yedek hizmeti:
│                      # hep çalışır, süper şifreyi görür; ikinci yer CONSTAT_IKINCI_YER [.env] → /ikinci-yer) · calistir.py (T-40: uygulamanın
│                      # komutlarını çalıştırır — derlenmiş modül `python -m` ile çalışmaz; modülün [paketse __main__'inin] main()'i, sys.argv
│                      # modülün adıyla, çıkış kodu aynen) · derleme_denetimi.py (T-40, pakete girmez: her kaynak modül derlenmiş modülde ve
│                      # derlenmiş, çıktıda kaynak yok, lisans sabitleri ve gizli paket izi [T-41] derlenmiş modülde beklenen gibi, mühür [T-43]
│                      # teslim paketinde beş klasörüyle dolu, geliştirmede boş — tutmazsa yapım durur, paket çıkmaz)
├── arka-uc/           # Python 3.12 + FastAPI + psycopg (sürümler sabit, requirements*.txt; requirements-derleme.txt: Nuitka, yalnız kutunun
│                      # derleme aşamasında, T-40)
│   ├── uygulama/      # ana.py (fabrika, fail-closed açılış; T-12 b: SINIRLI_HESAP_ZORUNLU açıkken sınırsız veritabanı hesabıyla açılmaz,
│   │                  # kapalıyken uyarır) · ayarlar.py (bayraklar) · ortam.py (.env) · hatalar.py ({kod,mesaj})
│   │                  # goc.py (numaralı SQL göçleri; uygula hedef_surum ile bir sürüme kadar, bekleyenler) · kurulum.py (python -m
│   │                  # uygulama.kurulum; uygulama hesabını da kurar) · uygulama_hesabi.py (T-12 b sınırlı veritabanı hesabı: süper değil,
│   │                  # yalıtımı atlayamaz, tablo sahibi değil; yetkiler her kurulumda baştan yazılır; TRUNCATE yok; denetim kaydına yalnız
│   │                  # ekler, göç kayıtlarını yalnız okur; sinirsiz_nedeni) · veritabani.py (havuz; 🔴 yönlendirici
│   │                  # bağlantıyı yalnız BAGLANTI ile alır: işlem cevaptan ÖNCE kaydedilir, scope="function"; yalıtımlısı YALITIMLI_BAGLANTI) ·
│   │                  # saglik.py (GET /api/saglik) · gizlilik.py (şifre ayıklama) · istek_korumasi.py (yazan isteklerde kaynak başlığı)
│   │                  # T-46 dosya_adi.py (yuklenen_dosya_adi: X-Dosya-Adi başlığının yüzde kodlaması çözülür, en çok 200 harf; bütün
│   │                  # yükleme uçları adı buradan okur — 🔴 tarayıcı başlıkta ı, İ, ş, ğ taşımaz, ekran adı kodlayarak gönderir)
│   │                  # para.py (tutar: Decimal, TR/EN biçim; float'ın girmediği tek kapı) · iban.py (desen, mod 97, banka kodu)
│   │                  # yalitim.py (büro oturumdan → istek başına tek işlem + satır bazlı yalıtım) · denetim.py (yalnız eklenen
│   │                  # denetim kaydı; kim = oturumdaki kullanıcı) · kimlik.py (VKN/TCKN sağlaması)
│   │                  # T-13: sifre.py (bcrypt özeti, zayıflık nedenleri) · kullanicilar.py (roller yonetici/personel, ilk yönetici) ·
│   │                  # giris_denemesi.py (ardışık hatalı giriş kilidi) · oturum.py (POST /api/oturum/giris|cikis, GET /api/oturum; çerez
│   │                  # HttpOnly, veritabanında yalnız özet, kayan süre; gecerli_kullanici, rol_gerekli) · yonetim.py (GET/POST /api/kullanicilar,
│   │                  # POST …/{id}/pasif, POST …/{id}/sifre; yalnız yönetici) · T-14: hesap.py (POST /api/hesap/sifre: kendi şifresi, mevcut
│   │                  # şifre doğrulanır, yanlışı kilide sayılır, öteki oturumlar kapanır) · T-31 (K-52; bayrak SOZLESME): sozlesme_metni.py (TEK kaynak:
│   │                  # SURUM, METIN — sürüm 1 kesin [K-78: hukukçu görüşü paralel; metin değişirse SURUM değişir]; 🔴 3. maddedeki LGPL
│   │                  # istisnası LICENSE ile aynı [LGPL-3.0 md. 4]; ozet) · sozlesme.py (GET /api/sozlesme, POST …/kabul
│   │                  # {surum, okudum}: oturuma yazılır, denetimde sürüm + metin özeti) · oturum.gecerli_kullanici: bu oturum güncel sürümü kabul
│   │                  # etmediyse 403 sozlesme_kabul_edilmedi (bütün veri uçları); kapısız yalnız GET /api/oturum ve sözleşme uçları
│   │                  # (gecerli_kullanici_kapisiz; test_uc_guvenligi listeyi denetler); kabul oturum başına, her girişte yeniden
│   ├── uygulama/lisans/ # T-31 (2) süreli, kuruluma bağlı lisans (K-52; teslim paketinde hep zorunlu, geliştirmede LISANS_ZORUNLU):
│   │                  # imza.py (anahtar "CONSTAT-LISANS-1.<içerik>.<imza>", Ed25519; yalnız açık anahtarla doğrular; alfabe sıkı) ·
│   │                  # kontrol.py (saf: lisans_yok → gecersiz → baska_kurulum → saat_geri_alinmis [bir gün pay] → henuz_baslamadi →
│   │                  # suresi_doldu; Türkiye günü, bitiş günü dahil; kurulum numarası 20 harf, numara_duzelt; uyari_gunu: bitiş uyarısının
│   │                  # eşiği sürenin dörtte biri, en az 3, en çok 30 gün — aylıkta 7, yıllıkta 30 [K-54]; Sonuc.uyari; sayac_zamani: saat
│   │                  # sayacı [K-57], program açıkken geçen gerçek süre eklenir, geri gitmez) · durum.py (lisans_durumu tek satır: ilk okumada
│   │                  # açılır, görülen en ileri zaman geri gitmez, oku(sayac) saat sayacının zamanını da sayar ve saklar, anahtar kaydı
│   │                  # sıfırlar; satir / aktar geri yükleme için) · kapi.py (zorunlu = paket.PAKET ya da ayar; pakette açık anahtar gömülü;
│   │                  # acilis_denetimi; sonuç 60 sn saklanır; saat sayacı: monoton [ayarlanamayan saat] okuması + program zamanı
│   │                  # uyg.state.lisans_saati, unut sıfırlar; sonuç değişince denetim lisans_durumu; kapi → 403 lisans_gecersiz {neden}; ozet
│   │                  # oturum gövdesine) · api.py (GET
│   │                  # /api/lisans, POST {anahtar} yalnız yönetici, reddedilen 400 lisans_reddedildi {neden}; denetim lisans_kaydet; kapısız) ·
│   │                  # paket.py (PAKET, ACIK_ANAHTAR, IZ; geliştirmede False / boş) · paket_yaz.py (yapımda paket.py'yi yazar, bozuk anahtarda
│   │                  # ya da izsiz / bozuk izde yapım durur) · 🔴 oturum.gecerli_kullanici: lisans kapısı sözleşmeden ÖNCE; yedekci ve yedek aracı kapıdan geçmez
│   │                  # T-41 (K-72) iz.py gizli paket izi: büroya özel 5 harf (numara alfabesi), kurulum numarasında örtülü — ilk 13 harf kurulum
│   │                  # kimliğinden, son 7 harf iz + 2 harf sağlama, kimlikten türeyen örtüyle (her kurulumda farklı görünür); numaradaki_iz
│   │                  # (izsiz / yanlış yazılmış → None; rastgele numarada yanlış iz ~1/1024); izsizde T-31'in numarası; veritabanına bir şey
│   │                  # yazılmaz (numara her seferinde kimlik + izden) · kapi.paket_izi (pakette paket.IZ, geliştirmede LISANS_PAKET_IZI) · 🔴
│   │                  # açılış: teslim paketinde iz yoksa / geçersizse, geliştirmede ayardaki iz geçersizse açılmaz · anahtar numaraya bağlı:
│   │                  # aynı veritabanı başka izli pakette açılınca numara değişir, anahtar "başka kurulum" olur (yeni neden yok)
│   │                  # T-43 (K-74) muhur.py değişiklik kilidi: ozetler (göreli yol → sha256 / bağlantı hedefi; T-42 HARIC: LGPL psycopg klasörlerinin içi yok, K-76 b; T-52: lxml'in de — ikili paketinde GNU libiconv [LGPL-2.1] gömülü, K-85), farklar (değişmiş / eklenmiş /
│   │                  # silinmiş / klasör yok), acilis_denetimi (teslim paketinde mühür yoksa ya da tutmuyorsa MuhurHatasi — ilk 10 fark + sayı;
│   │                  # geliştirmede denetlenmez), yaz (mühür aşamasında betik olarak: `python muhur.py yaz <çıkış> <klasör>...`; boş klasörde
│   │                  # yapım durur) · muhur_listesi.py (KLASORLER; yapımda yazılır, geliştirmede boş) · 🔴 kapi.acilis_denetimi ve kurulum.main
│   │                  # önce mühürü denetler (kurulum hiçbir adıma dokunmadan çıkış 1); yedekci ve yedek aracı denetlemez (veri güvenliği önce)
│   ├── uygulama/nace/   # T-3: yukleyici.py (Sektör–Meslek–NACE Excel'i → tablolar; python -m uygulama.nace.yukleyici) · etiket.py
│   │                  # (kod → meslek, sektör) · api.py (GET /api/nace?ara=; meslek adıyla da arar)
│   ├── uygulama/mukellef/  # T-3: depo.py (SQL; her sorguda açık buro_id süzgeci, K-13) · api.py (POST/GET /api/mukellefler, hesaplar, araçlar) · mizan_kaydi.py
│   │                  # (POST …/{id}/mizan → T-2 çözümlemesi + hesap planı kartta; GET …/duzen; T-33: yevmiye defteri reddedilir —
│   │                  # 400 mizan_yevmiye_defteri, hiçbir şey yazılmaz, ret denetimde mizan_defter_reddi; mizan/defter_reddi.py)
│   │                  # T-24 (K-34): mizan_kaydi gövdede yalniz_bakiyeli, yenilenen_oneri (onay bekleyen öneriler yeni planla yeniden üretilir:
│   │                  # oneri/yenile.py), bayrak HESAP_PLANI_DEFTERDEN açıksa defterden (eklenen hesap) · plan_tamamlama.py (🔴 mizan yalnız
│   │                  # bakiyeli olabilir: geçmiş defterde görülüp planda olmayan hesaplar plana kaynak 'defter' ile eklenir, tutarları 0;
│   │                  # her çağrıda baştan kurulur; düzen birleşik plandan yeniden çıkar; mizan yoksa plan kurulmaz) · depo hesaplari_kaydet
│   │                  # (kaynak), cozum_guncelle · api hesaplar ucunda kaynak yalnız bayrak açıkken
│   │                  # T-28: api POST …/faaliyet (ana + yan NACE kodları, her biri listede, en çok 10; değişince bekleyen öneriler yeniden
│   │                  # üretilir, denetim mukellef_faaliyet; yalnız SEKTOR_SINIFLANDIRMA açıkken — kapalıyken 404, kartta yan kod alanı yok,
│   │                  # oluşturmada alan işlenmez) · depo faaliyet_guncelle
│   ├── uygulama/efatura/  # T-4: model.py (Fatura…, T-16 Kur; Decimal → JSON metin) · kodlar.py (profil, tür, vergi, tevkifat, birim, ödeme adları; oran tutulmaz; T-37: vergi türleri GİB'in resmî listesiyle, 29 kod + 0059, 9015) ·
│   │                  # okuyucu.py (UBL-TR XML ya da SBDH zarfı → Fatura; DOCTYPE reddi; yon_belirle; 🔴 vergi toplamı alt toplamlardan, başlık tutarından değil) ·
│   │                  # dogrulama.py (belge toplamları zinciri "hata": tutmayan belge işaretlenir, reddedilmez; kalem toplamı ve satır KDV "uyarı",
│   │                  # kalem başına 1 kuruş tolerans; kimlik; K-19) · paket.py (ZIP; boyut/sayı/şifre sınırları) · depo.py (belgeler; ETTN mükerrer) ·
│   │                  # api.py (POST/GET /api/mukellefler/{id}/belgeler, …/{belge_id}, …/ozet; EFATURA_OKUMA kapalıyken 404; ilgisiz belge eklenmez;
│   │                  # yüklemede öneri otomatik — KAYIT_ONERISI açıksa; öneri hatası yüklemeyi bozmaz, günlüğe düşer)
│   │                  # T-51 (K-84; bayrak ISLEME_MERKEZI) GİB görünümü: asil.py (faturanın aslı: tek fatura ya da SBDH zarfındaki her fatura
│   │                  # ayrı; gömülü görünüm şablonu [belge türü XSLT ya da .xslt / .xsl adı, base64, en çok 2 MB, XSL ad alanı şart] ayrılır,
│   │                  # XML'de yalnız o base64 metin boşaltılır [\r\n'li yazım da]; DOCTYPE'lı dosyaya dokunulmaz) · gorunum.py (şablon sunucuda,
│   │                  # lxml / libxslt — 🔴 tarayıcı XSLT çalıştırmıyor [Chrome 156'da XSLTProcessor yok]; şablon güvenilmez: dosya / ağ erişimi
│   │                  # kapalı [XSLTAccessControl.DENY_ALL], DOCTYPE / ENTITY reddi, varlık genişletme yok; çıktı temizlenir: betik, çerçeve, form,
│   │                  # link / meta / base, svg, on… öznitelikleri, dış adresler [yalnız data:image kalır], biçimde url() / @import / expression(),
│   │                  # yorumlar; BASLIKLAR: sayfanın kendi içerik güvenlik kuralı — betik yok, ağ yok, frame-ancestors 'self') · depo asil_yaz
│   │                  # (asıl gzip'li belgede, şablon belge_sablonlari'nda büro başına bir kez; yalnız aslı olmayan belgeye: aynı dosya yeniden
│   │                  # yüklenince eski belge tamamlanır), gib_kaynagi, gib_var_mi · api: yüklemede "asil" sayısı (gövde + denetim), tek belgede
│   │                  # "gib_gorunumu", GET …/belgeler/{belge_id}/gib-gorunumu (HTML; yoksa 404 gib_gorunumu_yok, şablon uygulanamazsa 422
│   │                  # gib_gorunumu_uretilemedi — ayrıntı günlükte); bayrak kapalıyken uç 404, alan yok, asıl saklanmaz
│   ├── uygulama/ekstre/  # T-5: model.py (Hareket, Ekstre, Uyari, OkumaHatasi) · tablo.py (Parity'den: xlsx ham sayı yazımı — float'ın girdiği tek kapı,
│   │                  # HESAPLANMAMIS, sade SpreadsheetML, CSV ayracı/kodlaması, tutar yazımı oylaması, tarih yazımları) · hareket_tablosu.py (genel
│   │                  # Excel/CSV "hesap hareketleri" okuyucusu: BASLIK_ESLERI, üst bilgi IBAN/para birimi/dönem, Devir, yön kuralları, ters sıra, zincir;
│   │                  # sürüm 2: ikinci açıklama sütunu Hareket.detay — açıklama ve parmak izi değişmez; depo detay_tamamla mükerrer yüklemede) ·
│   │                  # mt940.py (Parity'den) · okuyucu.py (biçim içerikten; xls açık hata; pdf yalnız EKSTRE_PDF açıksa, kapalıyken açık hata;
│   │                  # oku → doğrulanmış ekstreler) · dogrulama.py (açılış +
│   │                  # hareketler = kapanış, tarih sırası, dönem dışı) · eslesme.py (IBAN → 102: birebir, maskeli desen, bankanın tek hesabı) ·
│   │                  # depo.py (içerik parmak izi, hareket parmak izi; sayılar) · api.py (POST/GET …/ekstreler, …/{id}, …/ozet, POST …/{id}/hesap;
│   │                  # EKSTRE_OKUMA kapalıyken 404)
│   │                  # T-5 b pdf/: metin.py (Parity'den: pypdf, iki kip — düz akış ve yerleşim, Satir.girinti / ham, duz_yazi; sahip şifreli PDF
│   │                  # boş şifreyle açılır, açılış şifreli PDF açık hata) · kapi.py (okuyucu listesi, tanıyan ilk okuyucu; pdf_metinsiz / pdf_taninmadi) ·
│   │                  # yapikredi_satirlari.py (Yapı Kredi "Hesap Hareketleri": yerleşimden sütunlar sayfa başlığından, sayfa altlığı atlanır, düz
│   │                  # akıştan bağımsız gruplama, karsilastir: iki okuma çelişirse OKUNAMADI) · yapikredi_hesap_hareketleri.py (etiketler IBAN ve dönem,
│   │                  # bekleyen işlem özeti, sıra zincirden, açılış ilk hareketten, zincir uyarısı)
│   │                  # T-5 c (K-29): pdf/banka_tahmini.py (tanınmayan PDF'in bankası YALNIZ SAYIM için: ilk sayfadaki bankası bilinen
│   │                  # IBAN → ilk sayfanın üst 15 satırında banka adı → bilinmiyor; hareket açıklamasındaki karşı banka sayılmaz) · kapi hatada
│   │                  # banka (OkumaHatasi.banka) · api _taninmayani_say (🔴 yükleme isteği hata döndürüp geri alındığı için sayım ve denetim
│   │                  # AYRI bağlantıda, büro bağlamıyla) · depo taninmayan_pdf_yaz (aynı dosya bir kez, yeniden yükleme deneme; göç 0019)
│   ├── uygulama/onay/   # T-53: kuyruk satırında belgenin KDV toplamı (kdv) ve faturanın vadesi (vade; ödeme bilgisinden, yoksa null) —
│   │                  # PANO kapalıyken api atar (_pano_suz: kuyruk ve erteleme cevabı)
│   │                  # T-56 benzer.py: GET /api/onay/{id}/benzer (PANO + ONAY_KUYRUGU; K-86 g) — aynı mükellefin aynı karşı taraftan aynı yöndeki
│   │                  # öteki e-fatura / e-arşiv belgeleri, yeniden eskiye, en çok 5; durum kayitli [hesap: kaydın ana satırı, karar.ana_hesap —
│   │                  # öğrenmeyle aynı tanım] / bekliyor / yok [geçerli kaydı yok: ters çevrilmiş, uygulanamaz]; fatura olmayan belgede boş
│   │                  # T-7: depo.py (kuyruk: ertelenmemişler önce, güven yüksekten; karar_yaz yalnız bekleyen; kayit_yaz belge başına bir kayıt, upsert;
│   │                  # kayitlar; sayilar: bekleyen, bugünkü/toplam karar, kalibrasyon — "bugün" Türkiye saati) · karar.py (satirlari_dogrula fail-closed:
│   │                  # borç = alacak yoksa 400 kayit_dengesiz; ana_hesap = cari/KDV/tevkifat/iskonto dışındaki en büyük satır; karar_ver: öneri kapanır,
│   │                  # kayıt yazılır, uygulanan ve gölgedeki kurala geri bildirim, kural adayı gölgede, köklü kural korunur, cari eşlemesi son karar) ·
│   │                  # api.py (GET /api/onay/kuyruk, /sayilar, /kayitlar; POST /api/onay/{id}/onayla|duzelt|ertele; ONAY_KUYRUGU kapalıyken 404)
│   │                  # T-32: /sayilar?mukellef_id= yalnız o mükellefin önerileri (mükellef sayfasının bekleyen işleri; kuyruk listesi 500'de kesilir)
│   │                  # T-34: depo.bekleyen_sayilari (mükellef başına onay bekleyen; sayilar'ın bekleyen tanımı, ertelenen dahil) — Bugün sayfası
│   │                  # T-17: ters_kayit.py (ters kayıt: satırlar ters, aslına bağlı, asıl "ters_cevrildi"; aslın KDV dönemi kapanmışsa dönem boş +
│   │                  # kdv_duzeltmesi) · depo: 🔴 belge başına tek GEÇERLİ olağan kayıt (yerine koyma yok → 409 kayit_var), fiş tarihi + KDV dönemi ·
│   │                  # api: onayla / duzelt gövdesinde fis_tarihi, kdv_donemi; POST /api/onay/kayitlar/{id}/ters (KAYIT_DONEMI kapalıyken 404)
│   │                  # T-17 b (K-39, K-47; bayrak GEC_FATURA): gec_fatura.py (saf: fiş yılı > belge yılı → gider ve mal 689'a, KDV 191'de;
│   │                  # KDV dönemi belge yılını izleyen yılın aralığından sonra → KDV de 689'a [KDVK 29/3]; demirbaş satırına dokunulmaz, not;
│   │                  # 689 alt hesabı: müşavirin seçtiği → adında amacı geçen → genel "diğer olağandışı" → özel olmayan tek yaprak → 689 yeni;
│   │                  # özel amaçlı [ÖİV, finansman gider kısıtlaması, KKEG] kendiliğinden seçilmez; hatirlanacak yer eşlemesiyle; sure_gecmis_kdv) ·
│   │                  # gec_api.py (POST /api/onay/{id}/gec-fatura: önizleme, KAYDETMEZ) · api _gec_fatura_sonrasi (seçim mukellefler.
│   │                  # gec_fatura_hesaplari'na [göç 0020]; 191'de kalan süresi geçmiş KDV → uyarı sure_gecmis_kdv, denetimde) · 🔴 karar._ogret
│   │                  # kural_ogren: geç gelen alıştan kural öğrenilmez (bayraksız; 689 zamanlamadan gelir, niteliğinden değil), cari öğrenilir
│   │                  # T-26 b / T-27 b: api _ogrenme_sonrasi (TEVKIFAT_TABLOSU + TEVKIFAT_OGRENME: cevapta ve denetimde "tevkifat"; VERGI_OGRENME:
│   │                  # "vergi" — bu kayıttan okunan izler; düzeltmeyle bir şey öğrenildiyse onay bekleyen ilgili öneriler TEK yenilemede:
│   │                  # "yenilenen_oneri"; oneri/yenile.py yalniz_tevkifatli / yalniz_vergili [ikisi birlikte: biri olan]; ilgisiz belgede alan yok)
│   ├── uygulama/oneri/  # T-6: motor.py (oneri_uret: satırlar kuruşa tam dağıtılır, kodlu nedenler + güvene etkisi ETKI, kontroller; _gelen/_giden) ·
│   │                  # plan_secici.py (Plan [yuklendi: mizanın yüklendiği gün]; cari_sec eşleşti/benzer/yeni — yeni kod cari_kodu.py'den;
│   │                  # kdv/satis/gider/tevkifat hesabı; STANDART; T-36: satış orana uyan yoksa oran yazmayan 600 yaprağı [birden çoksa en çok
│   │                  # kullanılan; başka oranın hesabı seçilmez], o da yoksa üst hesap; satis_nedeni: fatura ve Z raporu ortak neden kodu) · metin.py (kucult, buyut, kelimeler, benzerlik Jaccard, kategori, ilk_harf) · kurallar.py
│   │                  # (Kural; kural_sec etkin/gölge, geri_bildir, kural_kapat) · depo.py (öneri belge başına upsert) · servis.py (belge_icin_oneri) ·
│   │                  # api.py (POST/GET …/belgeler/{id}/oneri, GET …/oneriler, …/oneriler/ozet, GET/POST …/kurallar, …/kurallar/{id}/geri-bildirim,
│   │                  # …/kurallar/{id}/kapat; KAYIT_ONERISI kapalıyken 404) · cari_bulucu.py (T-7 + T-20: onay eşlemesi → geçmiş defter [en iyi
│   │                  # puan ≥ 0,50 ve tek cari; eşitlikte seçmez] → plandaki ad → yeni; motor neden kodlarını ETKI'den yazar) · metin.py aciklama_temizle
│   │                  # T-22: model.py (Satir, Neden, Kontrol, Oneri, seviye, dagit — motor.py'den ayrıldı) · hesap_gecmisi.py (baskın hesap: ≥ 2 fiş
│   │                  # ve ≥ %60; güçlü ≥ 3 fiş ve ≥ %80) · motor _gelen sırası: etkin kural → satıcının geçmiş alış hesabı [cari yeni değilse;
│   │                  # hesap_gecmis / hesap_gecmis_zayif, kaynak "gecmis"] → kalem kelimesi → varsayılan; servis yalnız ALIS_HESAP_GECMISI açıkken
│   │                  # T-16: doviz.py (faturanın kuruyla TL'ye: cari = ödenecek × kur, KDV / vergi / tevkifat × kur, matrah farktan; doğrudan çevrilen
│   │                  # matrahla fark doviz_yuvarlama; kur yok / geçersiz / ödenecekte yuvarlama → doviz_kur_yok) · motor yalnız DOVIZLI_ONERI açıkken
│   │                  # çevirir, kapalıyken doviz_v1_yok · efatura okuyucu _kur (okunamayan oran 0, belge düşmez), doğrulama kur_yok / kur_gecersiz
│   │                  # T-16 b (K-37): tek KDV oranlı faturada TL tutarlar ödenecekten GERİYE (matrah = cari ÷ (1 + oran × (1 − tevkifat oranı)),
│   │                  # KDV = matrah × oran, tevkifat = KDV × oran, kalan kuruş matraha: doviz_geriye / doviz_kalan); çok oran, KDV dışı vergi,
│   │                  # iskonto, ek ücret, kısmi ya da çok oranlı tevkifat → eski yol + doviz_tutar_tutar {engel}; eski yolda tevkifat satırları da
│   │                  # TL · doviz.oneri_icin (motorun dövizli adımı buraya taşındı) · T-16 c (K-41): belgeler.elle_kur (göç 0017) · servis
│   │                  # elle_kurla (kur yoksa müşavirin kuru, "elle" işaretiyle → doviz_kur_elle) · oneri/api POST …/belgeler/{id}/kur
│   │                  # T-23 (K-30 a; bayrak IADE_ONERISI): iade.py (IADE türü; satıştan iade = gelen: borç 610'un oran kırılımı ["%20"; "%1"
│   │                  # "%10"a düşmez] + 191'in "iade" kırılımı, alacak müşterinin carisi 120 [faturada satıcı]; alıştan iade = giden: borç
│   │                  # satıcının carisi 320 [yoksa alıcı olarak izlenen 120], alacak 153'ün "iade" kırılımı + 391'in "ilave" kırılımı; hesaplar
│   │                  # planın adlarından, yoksa yakın hesap + iade_hesap_yok; güven tavanı 0,80; iade edilen fatura iade_referans) · motor
│   │                  # TEVKIFATIADE hâlâ iade_v1_yok · efatura model Referans, okuyucu iade_referanslari (UBL BillingReference)
│   │                  # T-25 (K-35) yeni cari kodu: cari_kodu.py (plan_secici'den ayrıldı; harf grubu + genişlik, eksik grup alfabe konumuyla ALFABE;
│   │                  # 🔴 kod carilerin DURDUĞU üst hesabın altında açılır [düz düzende en kalabalık ara grup: 120.01.004; eskiden kökün altına
│   │                  # 120.004 çıkıyordu]; sıradaki numara plan + bilinen kodlardan [`dolu`], boşluk yeniden kullanılmaz; aynı harfin önerilmiş
│   │                  # yeni grubu yeniden kullanılır; kod_belirsizligi: mizan eksik [toplam yolları tutmuyor] ya da MIZAN_ESKI_GUN'den eski →
│   │                  # neden cari_kodu_belirsiz) · cari_bulucu CariBilgisi.dolu (onaylanmış eşlemeler + onay BEKLEYEN öneriler + geçmiş defter;
│   │                  # aynı karşı taraf bekleyen önerideki kodunu korur — kod o arada dolmadıysa: _hala_bos [planda değil, defterde değil,
│   │                  # başkasına onaylanmamış]; T-9 c (2): + banka kararlarındaki kodlar [CariBilgisi.banka, depo banka_carileri]; bankada ELLE
│   │                  # açılmış, planda ve defterde olmayan cari adı unvana ≥ 0,85 benziyorsa o kod — neden cari_bankada) · depo bekleyen_yeni_cariler, cari_kodu_sahibi · yeni carinin adı
│   │                  # metin.buyut ile (Türkçe büyük harf) · 🔴 onay kapısı onay/karar.py _cari_kodu_kapisi: planda OLMAYAN cari kodu başka
│   │                  # karşı tarafa verilmişse kayıt yazılmaz (409 cari_kodu_baskasinda); plandaki cariyi iki karşı taraf paylaşabilir; ret
│   │                  # sayılır: onay/api.py _reddi_say denetim kaydına AYRI bağlantıyla yazar (onay_cari_kodu_reddi; isteğin işlemi geri alınır) ·
│   │                  # aktarim/depo plan_disi_hesaplar: hazır dosyadaki planda olmayan hesaplar (gövdede yeni_hesaplar; plan yoksa null)
│   │                  # T-45 (K-80) mizan yokken yeni cari kodu: cari_kodu.mizansiz_cari_kodu (mizan ya da plandaki kök yokken bilinen kodların
│   │                  # [dolu] en kalabalık üst hesabının altında sıradaki, hiç yoksa 120.01.001 / 320.01.001; kökün kendisi sayılmaz) ←
│   │                  # plan_secici.cari_sec (🔴 eskiden kökün kendisi 120 / 320: ikinci firma onayda 409) · kod_belirsizligi mizan yokken
│   │                  # {neden: mizan_yok} (öneride uyarı) · servis.siradaki_cari_kodu (onay kapısının 409'unda `siradaki`; firmanın kendi
│   │                  # bekleyen kodu dolu sayılmaz) · onay/karar.py _cari_kodu_kapisi 409 gövdesi: hesap_kodu, hesap_adi (kimde), siradaki
│   │                  # T-26 (K-36, K-46; bayrak TEVKIFAT_TABLOSU): tevkifat.py (tevkifat tablosu planın hesap ADLARINDAN — 360 "N/10" ve
│   │                  # "tevkif", 191 "sorumlu" [kendi ya da üst adı], matrah adında 6xx kodu, 600 / 391 "N/10 tevkifatlı", 136 / 392
│   │                  # izleme; "tevkifatsız" sayılmaz; aynı anahtarda iki hesap → en çok kullanılan + ikili) · tevkifat_oneri.py (saf karar:
│   │                  # alış — kesinti oran başına, sorumlu KDV oranından, matrah kod başına, kalem düzeyinde tevkifat; satış — tek oran,
│   │                  # satış / hesaplanan kırılımı, izleme; eksik parça → tevkifat_tablo_yok) · motor: kural → tablo matrahı → geçmiş →
│   │                  # kelime; KDV iki satır; satışta tevkifatlı kırılım + 136 / 392 · kontroller.py (motor.py'den ayrıldı, davranış
│   │                  # aynı) · plan_secici tevkifata_ayrilmis (olağan KDV / satış seçiminde "sorumlu" ve tevkifatlı hesap dışarıda; bayraksız)
│   │                  # T-26 b (K-61; bayrak TEVKIFAT_OGRENME, TEVKIFAT_TABLOSU ile): tevkifat_izi.py (saf: onaylanan kayıttan iz — 360 alacakta
│   │                  # oranın tevkifatı → kesinti; borçtaki 191 KODLARINDAN toplamı tevkif edilen KDV'ye eşit olan → sorumlu [en az iki kod;
│   │                  # 🔴 5/10'da iki satır eşit: önce zaten bilinen sorumlu, sonra tevkifatsız alışlarda ≥ KANIT_ESIGI (3) kez tek KDV hesabı
│   │                  # olan kodun ötekisi, yoksa öğrenilmez — yanlış sorumlu olağan alışların KDV'sini iterdi]; tevkifatlı kalemlerin tutarı
│   │                  # kadar borç → matrah [geç gelen faturada değil]; satış: 136 / 392 izleme, 391 = konu − tevkifat, 600; sorumlu_sec defterle
│   │                  # ortak) · tevkifat_ogrenme.py (yukle → Bellek: defter izleri çoğunluk [eşitlikte hiçbiri], üstüne onaylı tevkifatlı
│   │                  # kayıtlar [kayitlar: geçerli olağan, onay sırasıyla, son karar kazanır; ters çevrilen düşer; ayrı tablo yok]; kullanım
│   │                  # kanıtı SQL'le tevkifatsız onaylı alışlardan; tl_fatura motorla aynı çeviri) · tevkifat.py Kayit.kaynak (ad · defter ·
│   │                  # onay), Ogrenilen, ogrenilenle, tablo_kur, ayrilmis_plan (öğrenilen sorumlu olağan KDV seçiminde dışarıda: Plan.
│   │                  # tevkifat_ayrilmis, ayrilmis_ile) · tevkifat_oneri nedenler tevkifat_onaydan / tevkifat_defterden (ETKI 0) · servis
│   │                  # tevkifat_ogrenme_acik (tevkifatsız belgede de okunur) · doviz.elle_kurla (servis.py'den taşındı; servis yeniden verir)
│   │                  # T-27 (K-38; bayraksız düzeltme): vergiler.py (özel iletişim vergisi 4080 / 4081 gider değil — ayrı satır, 689'un adında
│   │                  # "özel iletişim" geçen yaprağı; yoksa 689 üst hesabı yeni hesap + oiv_hesap_yok; öteki KDV dışı vergiler ana satıra) ·
│   │                  # efatura/kodlar.py 4081 "Özel iletişim vergisi (5035 sayılı Kanun)" (eskiden yanlışlıkla "Telsiz ücreti")
│   │                  # T-27 b (K-62; bayrak VERGI_OGRENME): vergi_ogrenme.py (onaylı kayıtlardan TÜR BAŞINA "vergi türü → hesap" — kayitlar,
│   │                  # son karar kazanır, ters çevrilen düşer, geç gelen faturadan öğrenilmez, ayrı tablo yok; vergi_izi: türün tutarı kadar
│   │                  # borç yazılmış tek hesap → o hesap, türlerin toplamı tek hesapta → hepsi, matrah + vergiler tek hesapta → "ana" [🔴 ÖİV
│   │                  # için öğrenilmez: kanun]; belirsizde hiçbiri) · vergiler.vergi_turleri, ayri_satirlar (öğrenilen tür ayrı satırda, neden
│   │                  # vergi_onaydan; öğrenilmemiş ÖİV adlardan; öteki vergiler ana satıra; bir türün hesabı öteki türe önerilmez) · motor
│   │                  # vergi_ogrenilen · servis vergi_ogrenme_acik (yalnız KDV dışı vergili belgede okunur)
│   │                  # T-28 (K-48; bayrak SEKTOR_SINIFLANDIRMA): sektor.py (sektör tipi NACE bölümünden: ticaret 45–47, imalat 10–33, hizmet
│   │                  # 49–53 / 58–99; faaliyet kelimeleri ana + yan NACE tanımları ve meslek adlarından, ekleri atılmış gövdeler; örtüşme: eşit
│   │                  # ya da kısası ≥ 5 harf ve uzunun başı) · motor _sektor_mali: kalem faaliyet konusundaysa kelime kategorisinden önce mal
│   │                  # (ticaret 153, imalat 150, hizmet 740); kategoriye düşmüş kalemde örtüşen kelime kategoriyi tetikleyen kelime olmalı;
│   │                  # demirbaş / taşıt / makine yalnız ticarette (K-49 b) · tanınmayan kalemde sektörün varsayılanı (imalat 150, hizmet 740;
│   │                  # ticaret bugünkü 153) · öneri kaynağı "sektor" / "sektor_varsayilan" (ölçüm panosunda ayrı) · etki.py (ETKI tablosu
│   │                  # motor.py'den ayrıldı, değerler aynı) · servis _sektor (kart + nace/etiket) · yenile: faaliyet değişince de
│   │                  # T-29 (K-49; bayrak SABIT_KIYMET, sınır tablosu SABIT_KIYMET_SINIRLARI "2026:12000" — yıl → VUK 313 haddi, her yıl
│   │                  # güncellenir, yılın sınırı yoksa uydurulmaz): sabit_kiymet.py (demirbaş / taşıt / makine kalemi: demirbaşta kalemin KDV
│   │                  # hariç payı sınırın altındaysa gider — 770 / 794 altında "küçük demirbaş" / "gider yazılabilen" yaprağı, yoksa üst hesap
│   │                  # yeni; birim altında toplam üstündeyse sabit kıymet + "takım mı?"; makine / taşıtta alt sınır yok; ayrıntıda sorular ve
│   │                  # alternatifler [sabit, gider, bakım, yatırım 258]; resmî faydalı ömür listesinden yaygın kalemler) · motor: sabit kıymet
│   │                  # önerisinde güven tavanı 0,80 (hiçbir zaman yüksek değil) · ayarlar.sabit_kiymet_tablosu (bayrak kapalıyken None)
│   ├── uygulama/eslestirme/  # T-9: motor.py (saf, dil modeli yok: eslestir(hareketler, belgeler) → hareket başına Eslesme; sınıflar POS [🔴 v6:
│   │                  # yalnız GİRİŞ hareketinde — çıkıştaki POS / kredi kartı kelimesi kredi kartı borcu ya da POS gideri] /
│   │                  # banka gideri / transfer açıklamadan; fatura: yön, tarih penceresi ONCESI_GUN / SONRASI_GUN, tutar kuruşuna ya da TOLERANS,
│   │                  # ad_gecer / kimlik_gecer; _toplu 2–4 belge; _yok ipuçları tarih_disi / kismi_odeme_olabilir / aday_yok; paylaşılan belge insana;
│   │                  # kodlu nedenler + ETKI; v3 _numarayla [T-9 c ikinci kısım, K-28 b; eslestir(fatura_numarasi), bayrak BANKA_FATURA_NUMARASI]:
│   │                  # açıklama + detayda TAM fatura numarası + yön + karşı taraf [ad / VKN] → o fatura, tutar farklıysa orta; numarayla alınan
│   │                  # fatura başka hareketin tutar adayı olmaz; api cevabında ve denetimde "numarayla" sayısı) · depo.py (açık hareketler ve belgeler; kilitli_belgeler [haric_hareket]; öneri upsert; karar_yaz;
│   │                  # elle_bagla; sayilar: kalibrasyon oneri_seviye / oneri_karari'ndan) · api.py (POST …/eslestir, GET …/eslesmeler?durum=&tur=,
│   │                  # POST …/eslesmeler/{id}/onayla|reddet, POST …/hareketler/{id}/esle; _oneri_hukmu: elle bağlama önerinin hükmünü yazar;
│   │                  # BANKA_ESLESTIRME kapalıyken 404) · T-9 b cari.py (faturasız harekette açıklama + detayda adın bütün anlamlı kelimeleri:
│   │                  # tek aday, eşitlikte yöne uyan kök, yine eşitse insana; belge bağlanmaz) · motor v2 "cari" türü (cari_adi_gecer /
│   │                  # cari_adi_kisa); api adaylar mizandaki 120 / 320 + defter cari adları, yalnız BANKA_CARI_ESLESTIRME açıkken
│   │                  # T-9 c ikinci kısım (2) (K-28 a, K-59; bayrak BANKA_ELLE_CARI — öğrenme BANKA_KARSI_HESAP'ta): model.py (Hareket, Belge, Neden,
│   │                  # Eslesme, seviye, MOTOR_SURUMU — motor.py'den ayrıldı, motor yeniden dışa verir) · ogrenme.py (saf: bellek_satiri [temizlenmiş
│   │                  # açıklama + detay], ogrenilen_hesap: en iyi benzerlik OGRENME_ESIGI 0,80 ve üstü VE tek hesap; eşitlikte öneri yok) ·
│   │                  # cariler.py (bilinen_cariler: plan → defter → onayli [cari_eslesmeleri] → bekleyen [onay bekleyen faturanın yeni carisi] →
│   │                  # banka [banka kararları + onaylı banka fişleri]; GET …/banka-carileri, POST …/banka-carileri/yeni-kod {ad, kok} — kayıt
│   │                  # YAZMAZ, kod bilinen BÜTÜN kodların üstünden, benzer adlı bilinenler; dogrula: listeden seçilen bilinen olmalı [ad sunucudan],
│   │                  # yeni kod 120 / 320 deseni, planla ve bilinenle çakışırsa 409 cari_kodu_baskasinda, mizan yoksa 409 duzen_yok) · api elle_esle
│   │                  # "cari" yalnız bayrakla {cari_kodu, cari_adi, yeni}, _oneri_hukmu cariye de bakar, denetimde cari_kodu / yeni_cari; eslestir
│   │                  # cevabında ve denetimde "ogrenilen"; ad yolu adayları bayrakla onayli + banka carilerini de içerir
│   │                  # T-9 c ikinci kısım (3) (K-43, K-59; bayrak BANKA_KARSI_HESAP; motor "v5"): karsi_hesap.py (dogrula: elle karşı hesap planın
│   │                  # YAPRAĞI olmalı, 102 / 120 / 320 değil, ad plandan; mizan yoksa 409 duzen_yok) · ogrenme CARI_KOKLERI, KENDILIGINDEN_YAZILMAZ
│   │                  # (100, 131, 231, 331, 431 — K-43 e) · motor _cari_yolu: önce adı geçen cari, yoksa bellekten öğrenilen hesap — kökü 120 / 320
│   │                  # ise "cari" ("cari_ogrenildi"), değilse "hesap" ("hesap_ogrenildi" + ortak / kasada "ortak_kasa"); hepsi orta güven ·
│   │                  # depo.ogrenme_bellegi(defter_acik): YALNIZ karar verilmiş (onaylanan / elle bağlanan) "cari" ve "hesap"ın kodu, faturalının
│   │                  # faturadaki carisi [fis.faturanin_carisi]; üst hesap (noktasız) girmez; geçmiş defter açıksa defterin banka izleri — 🔴 bellek
│   │                  # BÜTÜN hesapları taşır: en iyi eşleşmeyi cari ile cari olmayan paylaşırsa öneri yok (yalnız carili bellek gerçek veride 14 ortak /
│   │                  # kasa hareketine cari önerdi) · api elle "hesap" {hesap_kodu} (karşı hesap cari_kodu / cari_adi sütunlarında), cevapta "hesap"
│   │                  # sayısı, "ogrenilen" cari + hesap · fis.py / oneri/banka.py "hesap" türü karşı hesabı yazar
│   │                  # T-9 c ilk kısım (K-27; bayrak BANKA_FISI): fis.py (onaylanan / elle bağlanan eşleşmeler — fatura, cari, POS, banka gideri,
│   │                  # transfer; "yok" girmez — 102 hesabı ve gün başına; faturalı hareketin carisi faturanın onaylı kaydından ya da önerisinden;
│   │                  # her gün bir belge, belgeler.tur 'banka', ETTN "BANKA:<hesap>:<gün>"; 🔴 onaylı fişi olan güne dokunulmaz) · api POST
│   │                  # …/banka-fisleri (gün, hareket, öneri, kilitli gün, 102'siz hareket sayıları; denetim banka_fisleri) · oneri/banka.py
│   │                  # (giriş: borç 102 / alacak karşı, çıkış tersi; POS 108 "pos", gider 780 "banka/komisyon/masraf", transfer 102 üst + neden,
│   │                  # carisiz 120 / 320 üst + neden; güven tavanı 0,80) · aktarim/luca banka açıklaması (belge türü kodu Tuğçe'ye soruldu: L4)
│   │                  # T-49 (K-82; bayrak BANKA_KESINTI_HESABI; motor "v7"): kesinti.py (saf: para çıkışında kesinti türü açıklamadan — bsmv,
│   │                  # faiz [KKDF dahil], pos [POS'la ilgili her ücret; açıklama ya da detayda], hizmet, kart_borcu [ücret kelimesi yoksa]; hesap
│   │                  # sırası: açıklama öğrenmesi [K-59] → tür belleği [müşavirin son kararı, yoksa geçmiş defterin çoğunluğu; türe uymayan hesap
│   │                  # elenir: giderde gider hesabı [gider_hesabi_mi], kartta 300 / 309; BSMV geçmişsizse hizmetinki] → Tuğçe'nin tablosu [7/A; 7/B 794 / 793 / 797, S9;
│   │                  # POS'ta komisyon 653 / 760, bakım ücreti hizmet gibi] → eski kural 780 [7/B 797, kartta 309]; gider hesabındaysa
│   │                  # "banka_gideri", değilse "hesap"; bsmv_bagla: tablodan hesap alan BSMV aynı günün önceki masrafını izler; sayim) ·
│   │                  # kelimeler.py (motorun sınıf kelimeleri tek yerde; motor.py'den taşındı) · motor eslestir(kesinti=Baglam) · depo
│   │                  # kesinti_kararlari, defter_izleri, ogrenme_bellegi banka giderinin hesabını da · api _kesinti_baglami (plan, maliyet, tür
│   │                  # belleği, açıklama belleği), cevapta ve denetimde "kesinti" {kaynak: sayı}; elle banka giderine hesap_kodu (gider hesabı) · fis.py
│   │                  # ve oneri/banka.py: banka giderinin hesabı eşleşmeden (planda yoksa yeni hesap + hesap_ust)
│   ├── uygulama/defter/  # T-20: okuyucu.py (yevmiye defteri Excel'i → fişler; Luca düzeni, sütunlar başlıktan; iki yoldan doğrulama: yaprak
│   │                  # toplamı = ana hesap, ana hesaplar = TOPLAM, borç = alacak; tutmayan fiş işaretli; 🔴 TOPLAM'daki kayan nokta artığı yalnız
│   │                  # o satırda yuvarlanır) · ogrenme.py (tutarlı fişlerden 120 / 320 carisi başına temizlenmiş açıklamalar; fiş açıklaması
│   │                  # yalnız tek carili fişte) · depo.py (yükleme özeti, içerik parmak izi; iz upsert, tarihler genişler) · api.py
│   │                  # (POST …/defter, GET …/defter/ozet; DEFTER_ICE_AKTARMA kapalıyken 404) · T-22 alis_ogrenme.py (alış fişi: tutarlı, tek
│   │                  # satıcı, cari alacakta → satıcı carisi başına borçtaki en büyük ana satır; iade, masraflı ödeme, kasa-banka borçta, toplu
│   │                  # fiş alış değil) · depo alis_izlerini_yaz / alis_gecmisi; 🔴 mükerrer yüklemede de eksik alış izleri yazılır; gövdede
│   │                  # ve özette "alis" yalnız ALIS_HESAP_GECMISI açıkken
│   │                  # T-9 c (3) (K-43 b): banka_ogrenme.py (tutarlı BANKA fişlerinin [içinde 102 satırı olan] 102 dışı satırları → hesap + temizlenmiş
│   │                  # açıklama [satırınki, yoksa fişinki], ilk / son tarih) · depo banka_izlerini_yaz (tekrarlanabilir; mükerrer yüklemede de) /
│   │                  # banka_izleri · api gövdede "banka_izi" {iz, yeni} yalnız BANKA_KARSI_HESAP açıkken (izler bayraktan bağımsız yazılır)
│   │                  # T-24: hesaplar.py (tutarlı fişlerde görülen bütün hesaplar — ana, ara, yaprak — kod, son ad, ilk / son tarih; okuyucu
│   │                  # Fis.hesaplar) · depo hesaplari_yaz (tekrarlanabilir; mükerrer yüklemede de) / defter_hesaplari · api: plan
│   │                  # (HESAP_PLANI_DEFTERDEN açıkken plan_tamamlama), yenilenen_oneri (yeni açıklama, alış izi ya da plan değişince)
│   │                  # T-26 b (K-36 a): tevkifat_ogrenme.py (tutarlı tevkifatlı fişler; ada bakmaz: alış kalıbı alacakta TEK 360, borçta ≥ 2
│   │                  # farklı 191 kodu, alacakta 320, oran satır satır N/10 [kalem kalem bölünmüş fiş dahil], KDV oranı fişin matrahından;
│   │                  # 191'siz fiş [stopaj] girmez · satış kalıbı 120, 136 = 392, 391, 600) · depo tevkifat_izlerini_yaz (aynı fiş bir kez) /
│   │                  # tevkifat_izleri · api gövdede "tevkifat_izi" {fis, iz, yeni} ve yeni izle yenileme yalnız TEVKIFAT_TABLOSU +
│   │                  # TEVKIFAT_OGRENME açıkken (izler bayraktan bağımsız, mükerrerde de yazılır)
│   ├── uygulama/donem/  # T-17 (K-20): kurallar.py (saf: fiş tarihi ve KDV dönemi varsayılanı belgeden, kapanmış ayda yok; fiş tarihi belgeden,
│   │                  # KDV dönemi belge ayından önce olamaz; kapanmış aya kayıt yok; önceki yıl uyarısı; ters kaydın tarihi ve KDV'si; ay kapatma) ·
│   │                  # servis.py (kayit_tarihleri: kapanmış ay FOR SHARE ile okunur) · depo.py (kapanmış ay, olaylar, bekleyen sayısı) · api.py
│   │                  # (GET …/donem, POST …/donem/kapat [bekleyen varsa 409 donemde_bekleyen_var], POST …/donem/ac [yalnız yönetici, gerekçe])
│   ├── uygulama/aktarim/  # T-8: luca.py (Luca "Fiş Aktarım Şablon": sayfa, 15 sütun, şablon biçimleri; Fiş No boş, belge türü EF / EA,
│   │                  # kimlik metin; 🔴 dogrula: dosya geri okunur, satır satır kuruş + kayıt dengesi, tutmazsa dosya yok) · depo.py (bekleyen: aktarım
│   │                  # bekliyor + fiş tarihi + etkin aktarımda değil; tarihsiz sayılır; aktarım + kayıt bağları; karar yalnız "hazir"dan) · api.py
│   │                  # (GET / POST …/aktarim, GET …/aktarim/{id}/dosya, POST …/onayla | …/iptal; LUCA_AKTARIM kapalıyken 404)
│   │                  # T-34: depo _BEKLEYEN_KOSULU ("bekleyen" tanımı tek yerde: mükellefin listesi ve büronun sayımı), bekleyen_sayilari
│   ├── uygulama/goruntu/  # T-18 a (Parity'nin görüntü kolundan; henüz uç ve bayrak yok, okuyucular üstüne kurulur): motor.py (Tesseract alt
│   │                  # süreç; GORUNTU_MOTORU → PATH → Program Files; motor_yok / motor_calismadi / motor_hata_verdi, motorun İngilizce çıktısı
│   │                  # yalnız günlükte; eksik_modeller: tur, eng, osd) · sayfa.py (PDF → 300 dpi gri [pypdfium2; 🔴 bütün PDFium çağrıları
│   │                  # PDFIUM_KILIDI altında, sayfa ve belge kilitte kapanır]; fotoğraf → EXIF yönü, gri, 72 dpi atılır; SAYFA_SINIRI,
│   │                  # PIKSEL_SINIRI → cok_buyuk; bicim / dosya) · satirlar.py (TSV → Sozcuk / Satir; oku → SayfaOkumasi: görüntü, satırlar, açı,
│   │                  # güven, uyarılar) · yon.py (güven < 50 → yön tespiti, döndür, daha güvenliyse kalır; yon_tespiti_calismadi /
│   │                  # yon_duzelmedi) · hucre.py (beyaz listeli tek satır yeniden okuma [eng], rakamlastir, sağa hizalı sütun)
│   ├── uygulama/zraporu/  # T-21 a Z raporu (fotoğraftan): model.py (ZRaporu, KdvSatiri; sozlukten: ekrandan gelen alan biçimi, ZAlanHatasi) ·
│   │                  # tutar.py (OCR tutar yazımı: son ayraçtan sonra tam iki rakam; sağ yarıdaki rakamlı sözcük öbekleri, üst üste binen ikinci
│   │                  # okunuş atılır, öbek rakam beyaz listesiyle yeniden okunur → aday tutarlar) · okuyucu.py (etiket fişin SOL yarısından,
│   │                  # bozuk okunuşa bir harf payı; her etiket dikeyde en yakın sağ öbeğe [ESLEME_PAYI satır boyu]; etiketsiz öbekler KDV
│   │                  # dağılımı adayı; tarih, saat, Z no, fiş no, ÖKC sicil no, VKN sağlamalı) · cozucu.py (adaylardan toplamları tutturan
│   │                  # seçim: ödemeler = TOPLAM; KDV oranı "%"tan değil matematikten, dağılım ancak brütler = TOPLAM ve KDV'ler = TOPKDV ise)
│   │                  # · dogrulama.py (zorunlu alanlar, oran başına KDV [1,00 TL pay], üç toplam, VKN = mükellef, tarih, kümülatif zincir ve
│   │                  # atlanan Z; durum eksik / tutmuyor / tutarli) · depo.py (z_raporlari; tutarlı Z belge olur: belgeler.tur 'z_raporu',
│   │                  # ETTN yerine "Z:cihaz:Zno" — aynı Z ikinci belge olmaz; tutarsızlaşınca bekleyen öneri çekilir) · api.py (POST / GET
│   │                  # …/zraporlari, …/{id}, …/{id}/gorsel, POST …/{id}/duzelt [onaylı kaydı varsa 409 kayit_var], …/{id}/sil [belge olmamışsa];
│   │                  # motor yoksa fotoğraf yine saklanır, alanlar elle; okuma iş parçacığında; Z_RAPORU_OKUMA kapalıyken 404)
│   │                  # oneri/z_raporu.py: borç 100 nakit / 108 kart (yemek kartı da 108, ayrı nedenle), alacak 600 satış = KDV dahil − KDV ve
│   │                  # 391 KDV oran oran (mizan düzeninden); servis.py belge türüne göre seçer. Luca'da ZR, açıklama "Z raporu 42"
│   │                  # T-21 c (K-40 a): sayfalar.py (🔴 dosyanın HER sayfası ayrı Z raporu — eskiden PDF'in yalnız ilk sayfası okunuyordu;
│   │                  # sayfalar PARALEL_SAYFA iş parçacığında yan yana okunur; motor bir sayfada çalışmazsa o sayfa boş + okuma.hata, ötekiler
│   │                  # düşmez; fotoğraf olduğu gibi, PDF sayfası JPEG olarak saklanır [goruntu/sayfa.py jpeg] — okuma başarılıysa yönü
│   │                  # düzeltilmiş hâli; okuma.sayfa / sayfa_sayisi / surum z2) · depo sayfa_izi (ilk sayfanın izi dosyanınki: eski sürümde
│   │                  # yüklenmiş PDF yeniden yüklenince atlanan sayfalar eklenir), ekle(… iz), listede sayfa sırası, gövdede sayfa /
│   │                  # sayfa_sayisi · api z_yukle: sayfalar Z no sırasıyla yerleştirilir (_z_sirasi: zincir ters taranmış PDF'te de
│   │                  # denetlenir), yüklü sayfa atlanır ("mukerrer"), eklenecek sayfa yoksa 409 z_mukerrer; gövde ilk eklenen sayfanın
│   │                  # ayrıntısı + çok sayfada `sayfalar` [{sayfa, sonuc, id, durum}]; denetimde yükleme başına tek kayıt, sayılarla
│   │                  # T-21 c (2)(3) (K-40; bayraksız): okuyucu.birden_cok_rapor ("Z NO" iki satırda → sayfalar okumaya yazar, api kontrolüne
│   │                  # "tek_rapor" uyarısı; durum değişmez, düzeltmede okuma satırdan geçer) · oneri/servis _ayni_gun_z_fatura (aynı gün Z ↔ giden
│   │                  # satış faturası: yeni önerinin nedenine + karşıtların bekleyen önerisine depo.neden_ekle; tutar düşülmez)
│   ├── uygulama/rapor/  # T-19 defter görünümleri (K-23, Tuğçe'nin fikri): kaynak.py (onaylanan kayıtlar fiş tarihiyle — olağan ve ters, ters
│   │                  # çevrilen asıl da; tarihsiz sayılır; ikinci yol: dönem toplamı veritabanında jsonb satırlardan) · yevmiye.py (madde no
│   │                  # dönemin içinde 1'den) · mizan.py (satır yazılan hesap + üstleri, üst = altların toplamı, adlar plandan / standarttan; yüklenen
│   │                  # mizan DEĞİL: açılış bakiyesi yok) · muavin.py (devir, yürüyen bakiye, madde no yevmiyeyle aynı) · api.py (GET …/raporlar/
│   │                  # yevmiye | mizan | muavin?hesap=, ?bas=&bit=; 🔴 toplam iki yoldan tutmazsa 500 rapor_dogrulanamadi; DEFTER_RAPORLARI
│   │                  # kapalıyken 404)
│   ├── uygulama/kdv/    # T-30 ilk kısım ay sonu KDV durumu (K-50, K-69; bayrak KDV_DURUMU; sayfası T-38: arayuz sayfalar/KdvDurumu.tsx): hesap.py (saf: hesaplanan 391,
│   │                  # indirilecek 191 [sorumlu sıfatıyla hariç], sorumlu sıfatıyla indirilecek [farka girmez] ve ödenecek 360 KDV tevkifatı;
│   │                  # fark = hesaplanan − indirilecek − devreden; zincir: ilk ayda mizandaki 190, yalnız mizan o ayın hemen öncesinde bitiyorsa,
│   │                  # yoksa bilinmiyor [kesin değil, uydurulmaz]) · depo.py (onaylı kayıtlar KDV dönemine göre; ikinci yol SQL jsonb; bekleyen
│   │                  # belge; 190 bakiyesi + mizan bitişi) · api.py (GET /api/kdv-durumu?ay=&mukellef_id=; kapsam "yalniz_constat"; 🔴 iki
│   │                  # yoldan tutmazsa 500 rapor_dogrulanamadi; KAYIT_DONEMI ve ONAY_KUYRUGU da ister) · T-26 b: öğrenilen sorumlu ve 360 hesapları
│   │                  # da sayılır (TEVKIFAT_TABLOSU + TEVKIFAT_OGRENME; adında yazmasa da)
│   ├── uygulama/olcum/  # T-11 ölçüm panosu (K-8): hesap.py (saf: oran üç hane, karar yoksa None — sıfır gösterilmez; kalibrasyon hatası seviye
│   │                  # başına |ortalama güven − değişmeden onay oranı|, karar sayısıyla ağırlıklı; hedefler %70 değişmeden onay, yüksek güvende
│   │                  # düzeltme %5 altı) · depo.py (yalnız okur: öneri kararları seviye ve kaynak başına, süre ortancası yüklemeden karara,
│   │                  # bekleyen ve uygulanamaz "şu an", sonradan ters çevrilen olağan kayıt [ters kaydın kendisi değil], banka önerilerinin hükmü,
│   │                  # mükellef tablosu; dönem karar tarihine göre, Türkiye saati) · api.py (GET /api/olcum?mukellef_id=&bas=&bit=; oranlar metin;
│   │                  # OLCUM_PANOSU kapalıyken 404)
│   ├── uygulama/yedek/  # T-12 b yedek ve geri yükleme: arsiv.py (tek zip: tablolar/<tablo>.copy [PostgreSQL COPY metni] + bilgi.json; dosya özeti
│   │                  # ve içerik özeti; şema arşivde yok, göçlerden kurulur) · icerik.py (iki tarafta AYNI sorgular: tablolar, sütunlar, içerik
│   │                  # özeti [sunucuda, satır sırasından bağımsız], diziler; oturum ayarları sabit; 🔴 yalıtımı atlayamayan hesapla yedek alınmaz)
│   │                  # · al.py (tek anlık görüntü, REPEATABLE READ; önce ".yarim", bitince asıl ad; ad Türkiye saatiyle) · yukle.py (hep YENİ
│   │                  # veritabanına: arşiv denetimi → sürüm ve soy denetimi → şema yedeğin sürümüne → doldur → içerik özetleri → ileri göç;
│   │                  # tutmazsa veritabanı silinir; prova = aynısı geçici veritabanında; IleriGocHatasi: yedek sağlam, göç veride çalışmıyor)
│   │                  # · degistir.py (canlı ↔ yüklenen ad değişimi tek işlem; eski SİLİNMEZ, bağlantıya kapanır; oturumlar silinir; hesap
│   │                  # yetkileri yeniden; denetim kaydı; tutmazsa canlı geri açılır; T-31: canlının lisans satırı yeni veritabanına aktarılır —
│   │                  # 🔴 lisans_durumu yedeğe GİRMEZ [icerik.YEDEGE_GIRMEZ]: başka bilgisayara yüklenen yedek lisans getirmez) · __main__.py (python -m uygulama.yedek al | liste |
│   │                  # dogrula DOSYA | geri-yukle DOSYA --onayla; prova tutmazsa dosya ".dogrulanamadi" adını alır)
│   │                  # T-12 c (K-24, K-25, K-31; bayrak YEDEKLER): sifreleme.py (X25519 + HKDF + AES-256-GCM, 1 MiB parçalar; ek veride başlık
│   │                  # özeti + sıra + son parça: kesilemez, eklenemez; gizli anahtar parolayla VE kurtarma koduyla [scrypt] sarılı, başlıkta da;
│   │                  # açık anahtar açıkta: günlük yedek parola sormadan şifrelenir; parola değişince aynı anahtar yeniden sarılır) · anahtar.py
│   │                  # (yedek_anahtari tek satır; tablo yoksa yok sayılır) · sifreli.py (prova tuttuktan sonra şifrele + geri açarak doğrula + açık
│   │                  # arşivi sil; dogrula / geri-yukle geçici açık arşivle, YEDEK_PAROLASI / YEDEK_KURTARMA_KODU ya da sorulur) · islem.py
│   │                  # (🔴 yedeğin TEK yolu: elle, güncelleme öncesi, otomatik) · durum.py (yedek_kayitlari, yedek_istekleri, yedek_calisma) ·
│   │                  # otomatik.py (yedekci turu: bugün doğrulanmış yedek yoksa ya da istek varsa al; ikinci yere YALNIZ şifreliyse, kopya özetle
│   │                  # denetlenir; saklama 14 gün + 12 ay aylık, adı uymayan dosyaya dokunulmaz; hata döngüyü durdurmaz) · api.py (GET /api/yedekler,
│   │                  # POST …/simdi [istek bırakır, yedeği almaz], …/parola [kurtarma kodu bir kez], …/parola/yenile; yalnız yönetici)
│   ├── uygulama/bugun/  # T-34 Bugün sayfası (bayrak BUGUN_YAPILACAKLAR): yapilacaklar.py (saf: mükellef başına onay / banka / Luca sayısı ve
│   │                  # mizan durumu — yok · eski [yüklendiğinden bu yana MIZAN_ESKI_GUN (35) günden fazla, Türkiye günü] · guncel; en çok işi olan
│   │                  # önce, eşitlikte mükellef listesinin sırası; işi olmayan sayılır; kapalı türün alanı yok) · api.py (GET /api/bugun; sayılar
│   │                  # kendi modüllerinde: onay/depo.bekleyen_sayilari, eslestirme/depo.bekleyen_hareket_sayilari, aktarim/depo.bekleyen_sayilari;
│   │                  # kapalı türün sorgusu çalışmaz)
│   ├── uygulama/pano/  # T-54 Bugün panosu (bayrak PANO; K-86): hesap.py (saf: dönem son 7 / 30 / 90 gün, bugün dahil, Türkiye günü —
│   │                  # ölçüm sayfasının "son 30 gün"üyle aynı; önceki dönem hemen öncesi; değişim tam sayı yüzde, yarım sıfırdan uzağa, önceki
│   │                  # dönemde yoksa None — uydurulmaz) · depo.py (işlenen fatura = yüklenen e-fatura / e-arşiv, onaylanan fiş = olağan kayıt [ters
│   │                  # sayılmaz]; sıradaki = onay/depo.kuyruk'un ilk öğesi) · son_islemler.py (son 30 günün en yeni 8 işi: kayıt onay / düzeltme / ters,
│   │                  # fatura yükleme [aynı mükellefe 5 dakikadan kısa aralıkla yüklenenler bir öbek; öbekler bir gün geriden hesaplanır], ekstre, Z,
│   │                  # banka fişi, Luca hazırlandı / alındı / iptal, mizan, defter; 🔴 kaynak denetim kaydı DEĞİL — uygulamanın hesabı onu okuyamaz;
│   │                  # işlerin kendi zaman damgaları; yapanı tutulmayan işte kim boş; kullanıcı adı ad soyada çevrilir; kapalı türün sorgusu
│   │                  # çalışmaz) · api.py (GET /api/pano?gun=: kartlar [kendi özelliği açıkken], sonraki [ONAY_KUYRUGU], son_islemler, simdi
│   │                  # [sunucunun saati: ekran "… önce"yi buna göre yazar]; dönem 7 / 30 / 90 dışı 400; kapalıyken 404)
│   ├── uygulama/arama/  # T-55 genel arama (bayrak PANO; K-86): metin.py (saf katlama: Türkçe harflerde büyük-küçük ve noktalı-noktasız fark
│   │                  # etmez — 🔴 veritabanının lower()'ı I / İ'yi bilmez; Python katla ile SQL katlama_sql aynı tablo [TURKCE → ASCII], test ikisini
│   │                  # veritabanında karşılaştırır; LIKE işaretleri kaçırılır) · depo.py (grup başına en çok 5: mükellef unvan / VKN başı; fatura
│   │                  # [yalnız e-fatura / e-arşiv] numara, karşı taraf, karşı tarafın VKN başı, yeniden eskiye, önerisinin kimliği ve durumu; hesap
│   │                  # kod başı / ad) · api.py (GET /api/ara?q=: en az 2 harf [400], en çok 60 [kırpılır]; faturalar EFATURA_OKUMA, hesaplar
│   │                  # MIZAN_ICE_AKTARMA açıkken; yalnız okur)
│   ├── uygulama/bildirim/  # T-55 bildirim zili (bayrak PANO; K-86): api.py (GET /api/bildirimler: onay_bekleyen {sayi} · mizan_eski / mizan_yok
│   │                  # {sayi} [bugun/yapilacaklar.mizan_durumu: Bugün'le aynı eşik] · lisans_bitiyor {kalan_gun} [lisans/kapi.ozet: kabuktaki uyarıyla
│   │                  # aynı] · yedek {uyarilar} [yalnız yöneticiye, YEDEKLER; yedek/api.durum_govdesi: Yedekler sayfasıyla aynı kodlar]; saklanmaz,
│   │                  # "okundu" yok — durum düzelince düşer; sıfır yazılmaz; kapalı türün sorgusu çalışmaz)
│   ├── uygulama/ogrenilen/  # T-35 Öğrenilenler ekranı (bayrak OGRENILENLER; K-36 f, K-66): derle.py (saf: öğrenme modüllerinin yapıları ekranın
│   │                  # satırlarına — tevkifat tablosu sabit sırayla [kesinti, sorumlu, matrah, satış, hesaplanan, izleme] ve kaynağıyla [ad · defter ·
│   │                  # onay]; vergi türü → hesap ["ana": ana satıra katılır; türün adı faturadan, yoksa resmî listeden — 🔴 resmî listede her kod yok,
│   │                  # tarayıcıda "4071 4071" göründü]; banka kalıbı + hesap bir kez, sınırla) · depo.py (cari eşlemeleri, karşı tarafın adı en son
│   │                  # belgesinden; vergi türünün adı en son faturadan; açık buro_id) · api.py (GET /api/mukellefler/{id}/ogrenilenler; yalnız okur;
│   │                  # bölüm kendi özelliği açıkken — cariler ONAY_KUYRUGU, tevkifat TEVKIFAT_TABLOSU [motorun tablosu: tablo_kur, TEVKIFAT_OGRENME
│   │                  # açıksa öğrenilenle — kapalıyken motor da ekran da yalnız adlar], vergi VERGI_OGRENME, banka BANKA_KARSI_HESAP [müşavirin
│   │                  # kararlarından ilk 100 kalıp + sayı; defterin kalıp sayısı DEFTER_ICE_AKTARMA ile]; kapalıyken 404)
│   ├── uygulama/yukleme/  # T-32 tek yükleme kutusu (bayrak TEK_YUKLEME): tanima.py (dosyanın türü İÇİNDEN, KAYDETMEZ: biçim içerikten [xlsx /
│   │                  # zip / xml / csv / mt940 / pdf / jpeg / png]; Excel'de defter → mizan → ekstre — 🔴 mizan okuyucusu yevmiye defterini de okur, defter
│   │                  # okuyucusu bayrağı kapalıyken de denenir, defter okunduysa mizan sayılmaz; XML / ZIP'te e-fatura [yönleriyle, ilgisiz sayılır], CSV / MT940'ta
│   │                  # ekstre, PDF'te tanınan banka dökümü; tek tür → tanindi + özet, iki tür ya da fotoğraf / tanınmayan PDF → sor [adaylar], hiçbiri → taninmadi
│   │                  # [neden]; kapalı tür aday olmaz; görüntüden okuma burada çalışmaz; okuyucuların yalnız kendi hataları yakalanır) · api.py (POST
│   │                  # /api/mukellefler/{id}/dosya-tani, ham bayt; denetim dosya_tani; kapalıyken 404). Asıl yükleme türün kendi ucuna gider.
│   ├── uygulama/mizan/  # T-2: excel_okuyucu.py (biçim → satırlar) · hesap_plani.py (kademeler, üst-alt, toplamlar iki yoldan) ·
│   │                  # duzen.py (numaralandırma, cari harf grubu, KDV alt kodu, satış düzeni, 7/A-7/B, giderler) ·
│   │                  # bankalar.py (102 hesapları, IBAN, POS) · bulgular.py (kodlu tutarsızlıklar) · cozumle.py (tek JSON) ·
│   │                  # api.py (POST /api/mizan/cozumle, ham bayt gövde; MIZAN_ICE_AKTARMA kapalıyken 404)
│   │                  # T-33 defter_reddi.py (🔴 mizan okuyucusu yevmiye defterinin sütun başlığını da kabul ediyor: defter okuyucusu
│   │                  # dosyayı okursa iki mizan ucu da 400 mizan_yevmiye_defteri; ret AYRI bağlantıyla denetime: mizan_defter_reddi)
│   │                  # T-24: excel_okuyucu ikinci düzen (müşavirin programı: etiketsiz işletme adı, "Tarih Aralığı :" tek hücrede iki tarih
│   │                  # → bitiş aralığın sonu, "GENEL TOPLAM :") · hesap_plani alt_toplam_denetimi (üst = altların toplamı; hareket ve net
│   │                  # bakiye ayrı) → toplamlar.yalniz_bakiyeli (hareketi tutmayan üst var, net bakiye tutuyor, sıfır bakiyeli yaprak yok) ·
│   │                  # bulgular yalniz_bakiyeli_mizan ("toplamlar tutarsız"ın yerine, çaresiyle), alt_hesaplar_tutmuyor (eksik / fazla hesap) ·
│   │                  # cozumle duzen_cikar, birlesik_duzen (yapı bulguları dosyanın, düzen ve düzen bulguları birleşik plandan)
│   ├── gocler/        # 0001_kurulum.sql · 0002_buro_mukellef.sql (büro, mükellef, düzen, hesap planı, araç, NACE, denetim; RLS) ·
│   │                  # 0003_kullanici_oturum.sql (kullanıcılar, oturumlar, giriş denemeleri; yalıtım DIŞINDA, K-13) · 0004_belgeler.sql (RLS) ·
│   │                  # 0005_kayit_onerisi.sql (kayit_kurallari, kayit_onerileri; RLS) ·
│   │                  # 0006_onay_kuyrugu.sql (kayitlar, cari_eslesmeleri, kayit_onerileri.ertelendi; RLS) ·
│   │                  # 0007_banka_ekstreleri.sql (ekstreler, ekstre_hareketleri; RLS) ·
│   │                  # 0008_banka_eslestirme.sql (banka_eslesmeleri: hareket başına tek satır, oneri_seviye / oneri_karari; RLS) ·
│   │                  # 0009_defter_cari_gecmisi.sql (defter_yuklemeleri, cari_gecmisi: hesap + metin başına ilk / son tarih; RLS) ·
│   │                  # 0010_donem_ve_ters_kayit.sql (kayitlar: fiş tarihi, KDV dönemi, tür, asıl, durum; "tek kayıt" → "tek geçerli kayıt"
│   │                  # dizini; mukellefler.kapanmis_ay; donem_olaylari; RLS) ·
│   │                  # 0011_luca_aktarim.sql (aktarimlar: durum hazır / aktarıldı / iptal, dosya; aktarim_kayitlari: bir kayıt tek etkin aktarımda; RLS) ·
│   │                  # 0012_z_raporu.sql (z_raporlari: fotoğraf, alanlar, okuma, kontroller, durum, belge bağı; belgeler.tur kısıtına 'z_raporu' eklendi; RLS) ·
│   │                  # 0013_alis_izleri.sql (alis_izleri: satıcı carisi, hesap, fiş tarihi, tutar; aynı fiş bir kez; RLS) ·
│   │                  # 0014_banka_cari.sql (ekstre_hareketleri.detay; banka_eslesmeleri.cari_kodu / cari_adi; tür kısıtına 'cari') ·
│   │                  # 0015_hesap_plani_defterden.sql (mukellef_hesaplari.kaynak 'mizan' / 'defter'; defter_hesaplari; RLS) ·
│   │                  # 0016_yan_nace_kodlari.sql (mukellefler.yan_nace_kodlari, en çok 10) · 0017_elle_kur.sql (belgeler.elle_kur: müşavirin kuru) ·
│   │                  # 0018_banka_fisi.sql (belgeler.tur kısıtına 'banka') · 0019_taninmayan_pdf.sql (ekstre_pdf_taninmayan: mükellef + içerik
│   │                  # parmak izi başına tek satır, neden, banka, deneme; RLS) · 0020_gec_fatura.sql (mukellefler.gec_fatura_hesaplari: müşavirin
│   │                  # geç gelen faturada seçtiği 689 hesapları {gider, kdv}) · 0021_yedek_anahtari.sql · 0022_yedek_durumu.sql (yedek_kayitlari,
│   │                  # yedek_istekleri, yedek_calisma; yalıtım DIŞINDA [K-13]; uygulama hesabı kayıt ve çalışma tablolarını yalnız okur, isteğe yalnız ekler)
│   │                  # · 0023_sozlesme.sql (oturumlar.sozlesme_surumu, sozlesme_zamani) · 0024_lisans.sql (lisans_durumu: tek satır — kurulum
│   │                  # kimliği, anahtar, görülen en ileri zaman, son sonuç; yalıtım DIŞINDA [K-13], yedeğe girmez) · 0025_banka_karsi_hesap.sql
│   │                  # (defter_banka_izleri: mükellef + hesap + metin başına bir satır; RLS · banka_eslesmeleri tür kısıtına 'hesap')
│   │                  # · 0026_tevkifat_ogrenme.sql (defter_tevkifat_izleri: tevkifatlı fiş başına iz — rol, anahtar, hesap, fiş tarihi, tevkifat
│   │                  # tutarı; RLS; onaydan öğrenme için tablo yok) · 0027_fatura_asli.sql (T-51: belgeler.asil [faturanın aslı, gzip; içindeki
│   │                  # şablon boşaltılmış], belgeler.sablon_ozeti; belge_sablonlari: büro + şablon özeti başına bir satır; RLS)
│   └── testler/       # pytest; conftest.py gerçek PostgreSQL (Docker geçici ya da TEST_VERITABANI_URL; T-40: DERLENMIS_KOD verilmişse
│                      # içe aktarılan uygulama derlenmiş değilse koşu hiç başlamaz); yardimci.py (🔴 T-12 b: çalışan uygulama
│                      # SINIRLI hesapla bağlanır — bütün uç testleri satır bazlı yalıtım gerçekten açıkken koşar; test doğrudan veritabanına
│                      # bakarken süper adresi kullanır); test_uc_guvenligi.py (bütün uçlar taranır: oturum ve kaynak başlığı; yeni uç
│                      # kendiliğinden kapsamda, açık liste büyürse kırılır); kutu_yardimci.py (kutu/ betiklerini dosyadan yükler; test_kutu.py ve
│                      # test_kutu_derleme.py [T-40: çalıştırıcı, derleme denetimi, derlenmiş kod kontrolü]); yedek_fikstur.py; mizan_fikstur.py,
│                      # nace_fikstur.py, defter_fikstur.py (T-20: Luca yevmiye düzeninde sahte defter), mizan_fikstur.mizan_ikinci_duzen (T-24: müşavirin
│                      # programının bakiyeli / açık mizan düzeni), efatura_fikstur.py (gerçek biçimli sahte UBL-TR üretici: fatura_xml, zarf_xml, zip_paketi),
│                      # pdf_yazici.py (Parity'den: kütüphanesiz en küçük PDF, parça parça konumlu; sifrele), ykb_pdf_fikstur.py (Yapı Kredi
│                      # "Hesap Hareketleri" düzeni, sahte değerler: altlık önce çizilir, açıklama ana satırın üstüne sarar), goruntu_fikstur.py
│                      # (T-18: eş aralıklı yazıyla A4 görüntü; JPEG'li ve kayıpsız görüntü PDF, telefon fotoğrafı gibi JPEG + EXIF yönü);
│                      # test_goruntu_motoru.py gerçek motorla (işaret goruntu_motoru: motor ya da model yoksa atlanır, kutuda zorunlu; conftest.py);
│                      # zraporu_fikstur.py (T-21: uydurma Z raporu — motorsuz sahte sözcükler ve çizilmiş görüntü), test_zraporu_motoru.py (kutuda)
└── arayuz/            # React 19 + Vite 8 + TypeScript 7 + Tailwind 4 + framer-motion; vitest + testing-library (sürümler sabit)
    ├── vite.config.ts # define __SURUM__ (package.json sürümü), __SAHIP__ (package.json "author"; T-31 (3)); 🔴 telif notu derlenmiş her
    │                  # betiğin başına build.rolldownOptions.output.postBanner ile — banner ile verilince sıkıştırıcı siliyordu
    ├── package.json   # private, license UNLICENSED (açık kaynak değil), author = yazılımın sahibi (telif satırı ve LICENSE ile aynı)
    ├── src/stil.css   # tasarım dili ("sakin lüks", docs/tasarim/): Inter + Instrument Serif, renk/gölge/köşe değişkenleri; @utility ile kart, kart-ust,
    │                  # dugme-{ana,ikincil,yumusak,basari,tehlike}, alan, etiket, rozet, kod, giris-zemin; T-39 (K-70): siyah yok — ana renk mavi
    │                  # (#2459D6: düğmeler, seçili etiketler), ray beyaz, giriş paneli mavi + hafif turkuaz ışık
    ├── src/api/       # istemci.ts (TEK kapı; JSON ve ham bayt; 401 oturum_yok → oturum düşer; T-46: dosya adı `dosyaAdi` ile, yüzde kodlu) · hataMesaji.ts (kod → sözlük; T-45 kararHataMetni: 409 cari_kodu_baskasinda → kimde + sıradaki boş kod) · saglik.ts ·
    │                  # mukellefler.ts · nace.ts · oturum.ts (giriş, çıkış, oturum; `ozellikler` = açık bayraklar) · kullanicilar.ts (yönetici; şifre
    │                  # sıfırlama) · hesap.ts (kendi şifresi) · belgeler.ts (T-4: yükleme XML/ZIP, liste, tek belge, sayılar; tutarlar metin; T-51: gib_gorunumu, gibGorunumuAdresi — çerçevenin adresi) ·
    │                  # oneriler.ts (T-6: öneri getir/üret, liste, sayılar; kural liste/ekle/kapat) ·
    │                  # onay.ts (T-7: kuyruk, sayılar, onayla, düzelt, ertele; cevapta öğrenilen kural ve cari; T-17: tarihler, kayıtlar, ters kayıt) ·
    │                  # ekstreler.ts (T-5: yükleme xlsx/csv/MT940 [+ hesap kodu], liste, tek ekstre + hareketler, sayılar, hesap atama) ·
    │                  # eslesmeler.ts (T-9: eşleştir, liste + sayılar, onayla, reddet, elle bağla; güven ve tutarlar metin; T-9 c (2): elle cari
    │                  # gövdesi, bankaCarileri, yeniCariKodu; T-9 c (3): "hesap" türü, hesap_kodu, sonuçta hesap / ogrenilen) ·
    │                  # defter.ts (T-20: geçmiş defter yükle, özet) · donem.ts (T-17: dönem getir, ay kapat, son ayı aç) · aktarim.ts (T-8: durum,
    │                  # hazırla, onayla, iptal, dosya — istemci.ts dosyaIndir: dosya indirme de tek kapıdan) · zraporlari.ts (T-21: yükle, liste,
    │                  # getir, düzelt, sil, fotoğraf Blob) · raporlar.ts (T-19: yevmiye, mizan, muavin; dönem bas / bit) · olcum.ts (T-11: ölçüm;
    │                  # oranlar metin, karar yoksa null) · yukleme.ts (T-32: dosya tanıma, kaydetmez; Tanima türleri) · onay.ts onaySayilari(mukellefId?) · bugun.ts (T-34: yapılacaklar) · ogrenilenler.ts (T-35: öğrenilenler; bölümler isteğe bağlı) · kdvDurumu.ts (T-38: KDV durumu; tutarlar metin) · pano.ts (T-54: Bugün panosu; dönem 7 / 30 / 90, simdi sunucudan) · arama.ts (T-55: genel arama) · bildirimler.ts (T-55: zil) · benzerFaturalar.ts (T-56: onay ekranında benzer faturalar)
    ├── src/i18n/      # tr.ts (ana sözlük; hata.* ve bulgu.* sunucu kodlarıyla aynı ad) · en.ts · ceviri.ts · DilSaglayici.tsx
    ├── src/zraporu/   # form.ts (T-21 saf: sunucu alanları ↔ form; Türkçe ekranda "1.301,00"; anlaşılmayan tutar sunucuya gitmez, alanı söylenir) ·
    │                  # sayfalar.ts (T-21 c saf: çok sayfalı PDF yüklemesinin özeti — tutarlı / eksik / tutmuyor / daha önce yüklenmiş; bildirimin tonu)
    ├── src/oturum/    # OturumSaglayici.tsx (bakılıyor/yok/var; giriş, çıkış, düşme nedeni) · Korumali.tsx (oturumsuz → /giris; YoneticiGerekli)
    │                  # T-31: oturumda sozlesme.gerekli → Korumali alan yerine sayfalar/SozlesmeKapisi.tsx (metin sunucudan, "Okudum, anladım, kabul
    │                  # ediyorum" kutusu, 409'da güncel metin, "Kabul etmiyorum, çık"); istemci.ts 403 sozlesme_kabul_edilmedi → kapı (sozlesmeGerekincDinle)
    │                  # T-31 (2): oturumda lisans.gecerli false → ÖNCE sayfalar/LisansKapisi.tsx (neden, kurulum numarası + kopyala, yöneticiye
    │                  # anahtar kutusu, personele "yöneticinize"); istemci.ts 403 lisans_gecersiz → kapı (lisansGecersizseDinle); kayıttan sonra
    │                  # oturumuTazele · api/lisans.ts (LISANS_NEDENLERI, nedenAnahtari) · bilesenler/lisans/ (KurulumNumarasi, AnahtarFormu,
    │                  # LisansUyarisi: bitiş yaklaşınca kabukta, eşik sunucudan — aylıkta 7, yıllıkta 30 gün) · sayfalar/Lisans.tsx (Yönetim → Lisans: durum, yenileme; menü yalnız lisans zorunluyken)
    ├── src/bicim/     # tutar.ts (metin üzerinden tutar/yüzde/tarih; float yok; T-16 paraYaz: ₺ yalnız TL'de, değilse para birimi kodu; kurYaz) · ad.ts (baş harfler) · takvim.ts (selam dilimi, uzun tarih, ay adı; saat dışarıdan)
    ├── src/onay/      # kuyruk.ts (saf kurallar: karar sonrası seçim, sona atma, tutar metni TR/EN → API, kayıt hazırlama ve sorunları, kuruş toplamı;
    │                  # kurus(): kuruş tam sayısının tek kaynağı, eşleştirme de kullanır) · donem.ts (T-17 saf: varsayılan tarihler, tarih sorunu
    │                  # [sunucuyla aynı sıra], önceki yıl, sonraki ay) · T-53 (K-86): yakinlik.ts (saf: belge büyütme oranı tam sayı yüzde,
    │                  # %50–%200, %10 adım) · yazdir.ts (yalnız belge bölmesi basılır: yazdırma süresince gövdeye sınıf, stil.css @media print
    │                  # yalnız data-yazdir alanını gösterir; başka sayfalar etkilenmez; "indir" yok) · sayilarOlayi.ts (onay sayıları değişti
    │                  # duyurusu: OnayKuyrugu karardan sonra yayınlar, Kabuk dinler)
    ├── src/onay/sabitKiymet.ts  # T-29 saf kurallar: üç cevaptan hesap türü (sabit / gider / bakım / yatırım), kalemin satırını taşıma
    ├── src/yedek/bicim.ts  # T-12 c saf: zaman Türkiye saatiyle, boyut, Bugün'de öne çıkan yedek uyarısı
    ├── src/onay/gecFatura.ts  # T-17 b saf: önizleme ne zaman istenir, KDV süresi geçti mi, satırlarda indirilecek KDV borcu (iki yazımda)
    ├── src/olcum/     # donem.ts (T-11 saf: tüm zamanlar / son 30 gün [bugün dahil] / bu ay; bugün dışarıdan)
    ├── src/kdv/ay.ts  # T-38 saf: ay metni ve kaydırma (yıl sınırı), sonuç (ödenecek / devreden / fark yok), artiMi (metinle; float yok)
    ├── src/ust/aramaOgeleri.ts  # T-55 saf: arama sonuçları tek listede (mükellef → fatura → hesap; ok tuşları bu sırayla) ve gidecekleri yer —
    │                  # mükellef sayfası; fatura onay bekliyorsa /onay?oneri=, değilse Belgeler sekmesi; hesap Defterler ?hesap= (defter görünümleri
    │                  # kapalıysa Ayarlar)
    ├── src/pano/      # T-54 saf: kurallar.ts (eğilim: artış / azalış / değişmedi / önceki dönemde yok; ne zaman — sunucunun saatine göre, bir
    │                  # haftadan eskisi Türkiye günüyle tarih) · donem.ts (son 7 / 30 / 90 gün, varsayılan 30; tarayıcıda hatırlanır: constat.panoDonemi)
    ├── src/yukleme/kurallar.ts  # T-32 saf: açık türler (alanı yoksa kapalı), türün sekmesi, "başka tür" seçenekleri (defter diye tanınana
    │                  # mizan sunulmaz: sonucu belli, mizan ucu reddeder — T-33), yüklenebilir (e-faturaların hiçbiri bu mükellefin değilse "Yükle" yok)
    ├── src/yukleme/toplu.ts  # T-50 (K-83) saf + sıralı çalıştırıcılar: faturalariYukle (dosyalar sırayla faturanın ucuna; 400 / 413 özete,
    │                  # sıradakine; oturum / lisans / ağ / sunucu hatası durdurur, kalanlar adlarıyla), faturalariTani (üst kutu: her dosyaya
    │                  # bakılır, faturalar ve ötekiler), özet (bu mükellefin olmayan ile okunamayan ayrı; paketin içindeki dosya "paket.zip › ad")
    ├── src/eslestirme/  # kurallar.ts (T-9 saf kurallar: sekme [öneri / eşleşmeyen / karar], ilk dolu sekme, hareketin yönü, kilitli belgeler
    │                  # [hareketin kendi bağı hariç], aday süzgeci ve sırası, seçim toplamı; T-9 c (2): cariKoku [giriş 120, çıkış 320], cariAdaylari;
    │                  # T-9 c (3): karsiHesapAdaylari [102 / 120 / 320 dışı, arama]; T-49: giderHesabiMi [63 / 65 / 66 / 68, 710 … 780, 790 … 797; satış, maliyet, yansıtma değil — sunucuyla aynı])
    ├── src/bilesenler/  # Kabuk.tsx (gruplu ray — T-39: beyaz, seçili öğe açık mavi —, büro altta, üst çubukta tarih + sunucu + dil + kullanıcı çipi; Ölçüm yalnız ozellikler.olcum_panosu; KDV durumu yalnız ozellikler.kdv_durumu [T-38; sunucu üç bayrak açıkken true]; Yönetim grubu yalnız yöneticiye; T-55 ozellikler.pano: üst çubukta tarihin yanında ust/GenelArama [en az 2 harf, 250 ms bekleyip sorar; gruplu sonuç, onay bekleyen fatura işaretli; ok / Enter / Esc;
    │                  # eski cevap yenisini ezmez], sağda ust/BildirimZili [sayı rozeti, liste, her bildirim işin yerine; lisans personelde bağlantısız; sayfa değişince,
    │                  # dakikada bir ve onay kararından sonra yenilenir; alınamazsa sayı yok]; T-53 ozellikler.pano: "Onay kuyruğu"nun yanında bekleyen sayısı — 99'dan çoksa 99+, sayfa değişince / dakikada bir / onay sayfasının duyurusuyla yenilenir, alınamazsa yok) ·
    │                  # Sayfa.tsx (sayfa sarıcı + giriş hareketi) · Logo.tsx (işaret; gradyan kimliği useId) · durum.tsx (BosDurum, Iskelet,
    │                  # IskeletListe, Istatistik) · DilSecici.tsx · KullaniciCipi.tsx · SunucuDurumu.tsx · ortak.tsx (Rozet, Bildirim, başlıklar) ·
    │                  # mukellef/ (NaceSecici [kimlik / etiket: sayfada iki seçici], FaaliyetKodlari [T-28: ana + yan NACE; ozellikler.sektor_siniflandirma], YeniMukellefFormu, DuzenOzeti, BulguListesi: seviyeye göre gruplu, 5'ten uzun grup katlanır,
    │                  # MizanYukleme, AracKarti; T-32: Sekmeler [6 sekme (T-35: + Öğrenilenler, Defterler ile Ayarlar arasında), adres /mukellefler/:id/:sekme; alt çizgi iç gölge — kenarlık + -mb-px dikey
    │                  # kaydırma çubuğu çıkarıyordu], BekleyenIsler [Özet: onay sunucunun mükellef sayımından, banka bekleyen_hareket — öneri ile "eşleşme yok"
    │                  # toplanmaz —, Luca bekleyen; alınamayan "—"], TekYukleme [sekmelerin üstünde; ozellikler.tek_yukleme; tanır → "Yükle" / "Başka tür seç"
    │                  # / "Vazgeç", türün kendi isteğiyle yükler, sonucu türün cümlesiyle söyler, türün sekmesine geçer; bir seferde bir dosya — T-50: toplu_yukleme açıkken birden çok dosyada TopluTanima [faturalar birlikte, öteki dosyalar adlarıyla] → TopluSonuc]) · kullanici/ (YeniKullaniciFormu, KullaniciSatiri: satır içi şifre sıfırlama ve kapatma) ·
    │                  # hesap/ (SifreFormu) · onay/ (T-7: KuyrukListesi [T-47: durum rozeti ve iki renkli çizgi]; OlcumSeridi [T-47: kalibrasyon satırı yok];
    │                  # T-51 (ozellikler.isleme_merkezi): BelgePaneli [işleme merkezinin belge bölmesi: seçili belge hep açık; faturada iki düğme
    │                  # "Standart görünüm" (belge/FaturaKagidi) / "GİB görünümü" (belge/GibGorunumu), seçim tarayıcıda hatırlanır
    │                  # (localStorage constat.belgeGorunumu), GİB görünümü olmayan faturada düğme kapalı + nedeni, o fatura standartla açılır;
    │                  # Z raporunda ZRaporuOzeti, banka fişinde BankaFisiOzeti; T-53 ozellikler.pano: BelgeAraclari — küçült / gerçek boyut / büyüt
    │                  # (yalnız faturada; oran belge başına, GİB çerçevesinde sığdırma ölçeğiyle çarpılır), tam ekran (bölmenin kendisi), yazdır], IslemeParcalari [SayiKartlari: onay bekleyen / kontrol gerekli /
    │                  # hazır / bugün onaylanan · Gezinme: Önceki · sıra / toplam · Sonraki, süzgeç sağda · DengeSatiri: borç = alacak, kuruşla];
    │                  # KararPaneli belgeAyri: "Belgeyi göster" yok, fişin altında DengeSatiri, karar düğmeleri bölmenin altına yapışık;
    │                  # KararPaneli: T-56 ozellikler.pano: özetin altında HizliSorular ["Bu hesap neden?" nedenlere, "KDV kontrolü" kontrollere kaydırır ve
    │                  # kısa süre çerçeveler — bilgi zaten panelde, yeni hesap yok; "Benzer faturalar" yalnız e-fatura / e-arşivde, her açılışta sunucudan,
    │                  # ikinci basış kapatır, hatada söyler]; belge özeti, istenince BelgeAyrinti,
    │                  # önerilen satırlar ya da KayitDuzenleyici, nedenler, kontroller, T-29 SabitKiymetSorulari (üç soru → hesap → "Bu hesapla düzelt"), Onayla [kontrol hatasında kapalı] / Düzelt → Kaydet / Sonra; OlcumSeridi;
    │                  # T-17 DonemSecici: fiş tarihi + KDV dönemi, kapanmış ayda boş ve uyarılı, sorun varken Onayla kapalı;
    │                  # T-17 b GecFaturaNotu: tarih önceki yılın faturasını sonraki yıla taşıyınca satırlar sunucunun kuralıyla düzeltme
    │                  # tablosuna, nedenler; elle düzeltmenin üstüne yazılmaz ["Kurala göre yeniden kur"]; süresi geçmiş KDV 191'de → uyarı) ·
    │                  # donem/ (T-17: DonemBolumu: kapanmış ay, ay kapat [bekleyen sorusu], son ayı aç [yönetici]; KayitListesi + TersKayitFormu) ·
    │                  # aktarim/ (T-8: AktarimBolumu: bekleyen, çift kayıt ve tarihsiz uyarıları, hazırla, İndir / Luca'ya aldım / gerekçeli iptal;
    │                  # T-25: hazır dosyada hesap planında olmayan hesapların listesi — "Yeni cari" / "Yeni hesap") ·
    │                  # zraporu/ (T-21: ZRaporuBolumu: çoklu fotoğraf yükleme, liste [tarih, Z no, TOPLAM, durum, onayda / kayıtta; T-21 c: çok
    │                  # sayfalı PDF'in sonucu sayfa sayılarıyla, satırda "dosya · sayfa n / N", ayrıntı kendiliğinden açılmaz]; ZRaporuAyrinti:
    │                  # fotoğraf + ZRaporuFormu + ZKontrolleri, Kaydet ve kontrol et, iki adımlı Sil, onaylı kayıtta kilitli; ZRaporuOzeti: onay
    │                  # kuyruğunun dar panelinde salt okunur liste — KararPaneli Z raporunda "Belgeyi göster" ile bunu açar) ·
    │                  # rapor/ (T-19: DefterRaporlari: dönem [yıl başı – bugün] + Yevmiye / Mizan / Muavin sekmeleri [T-55: adreste ?hesap= → o hesabın muavini açık], mizanda hesaba basınca
    │                  # muavin; YevmiyeTablosu, MizanTablosu, MuavinTablosu; fisAciklamasi.ts: açıklama sözlükten [alış / satış faturası, Z, ters]; T-54: FisOzeti — Bugün panosu da kullanır)
    │                  # onay/BankaFisiOzeti (T-9 c: banka fişinin "Belgeyi göster"i — fişe giren hareketler) ·
    │                  # eslestirme/ (T-9: EslestirmeBolumu: [T-9 c: "Banka fişi önerilerini hazırla", ozellikler.banka_fisi] Eşleştir, özet [T-47: kalibrasyon yok], sekmeler;
    │                  # T-48: sekmelerin üstünde akış satırı [banka fişi açıkken fişin onay kuyruğuna gittiği de], karar mesajında hareketin taşındığı
    │                  # sekmeye düğme [sekme ekrandaysa yok], banka fişi mesajında /onay bağlantısı; EslesmeSatiri: tür + güven / karar, faturalar,
    │                  # nedenler, Onayla / Reddet / Elle bağla / Değiştir; ElleBaglama: tür seçimi, aday faturalar, arama, canlı toplam;
    │                  # T-9 c (2) ozellikler.banka_elle_cari: "Cari" türü → CariSecimi [Listeden seç: kaynak rozeti, yöndeki kök önce · Yeni cari
    │                  # aç: ad + tür, "Kod öner", kod değiştirilebilir, benzer adlı cari "Bunu seç"]; 409 cari_kodu_baskasinda kimin olduğuyla;
    │                  # T-9 c (3) ozellikler.banka_karsi_hesap: "Hesap" türü → HesapSecimi [planın yaprakları, 102 / 120 / 320 dışı, arama; listeyi
    │                  # GET …/hesaplar?yaprak=true verir]; satırda karşı hesap kodu ve adı; sonuç cümlesinde öğrenilen öneri sayısı;
    │                  # nedenMetni.ts: kod → eslesmeNeden.* cümlesi; "elle" cari / yeni cari; T-49: kesinti türü sözlükten [eslesme.kesintiTuru],
    │                  # "elle" banka gideri hesabıyla; ozellikler.banka_kesinti_hesabi: satırda banka giderinin hesabı, ElleBaglama "Banka gideri"nde
    │                  # HesapSecimi [suzgec giderHesabiMi, kendi ipucu; önerilen hesap seçili, seçim zorunlu değil]) ·
    │                  # oneri/OneriParcalari (T-6 ve T-7'nin ortak parçaları: durum rozeti — T-47 [K-81]: güven yüzdesi ve üç seviye adı yok, kararDurumu:
    │                  # yüksek "Hazır", orta + düşük "Kontrol gerekli"; satırlar, nedenler, kontroller) · ekstre/ (T-5: EkstreYukleme
    │                  # [PDF yalnız ozellikler.ekstre_pdf açıkken seçilir ve metinlerde geçer];
    │                  # EkstreListesi: dönem, banka ve IBAN, 102 hesabı ya da seçim kutusu [bankadan varsayılan değiştirilebilir], hareketler ve
    │                  # ekstreUyari.* sözlüğünden uyarılar) · belge/ (T-4: BelgeYukleme [T-50: toplu_yukleme açıkken çoklu seçim, sırayla, TopluSonuc özeti], BelgeListesi yön süzgeci + satır içi ayrıntı,
    │                  # T-51 FaturaKagidi [standart görünüm: okunan bilgilerle kâğıt düzeni — satıcı, Sayın, no / tarih / ETTN, kalemler, toplamlar,
    │                  # ödeme, notlar] ve GibGorunumu [sunucunun çizdiği sayfa çerçevede, 820 px, bölmeye sığacak kadar küçültülür; 🔴 çerçeve
    │                  # sandbox="allow-same-origin": betik çalışmaz, ekran sunucunun hata cevabını [JSON] okuyup sözlükten söyleyebilir],
    │                  # BelgeAyrinti: taraflar, kalemler, vergiler, tevkifat, toplamlar, ödeme, uyarılar belgeUyari.* sözlüğünden) ·
    │                  # defter/ (T-20: DefterBolumu: yükleme, sonuç, tutmayan fişler satırıyla, özet [öğrenilen cari, açıklama, dönem, son yükleme];
    │                  # T-22: "Alış hesabı belli", öğrenilen alış fişi, mükerrerde tamamlanan alış izleri — sunucu "alis" gönderirse;
    │                  # T-26 b: tevkifatlı fişlerden öğrenilen tevkifat hesapları — sunucu "tevkifat_izi" gönderirse) ·
    │                  # oneri/KurGirisi (T-16 c: faturada kur yoksa önerinin altında kur ve tarih → öneri o kurla) ·
    │                  # oneri/ (T-6: OnerilenKayit belge ayrıntısının altında — güven ve kaynak rozeti, satırlar, nedenler oneri.neden.* ve etkileri, kontroller,
    │                  # gölge notu, üret / yeniden üret; tutar ve tarih ekran dilinde; KuralListesi + YeniKuralFormu) ·
    │                  # yedek/ (T-12 c: YedekParolasi [ilk parola iki kez, kurtarma kodu bir kez + "kâğıda yazdım"; unuttum → kodla yeni parola],
    │                  # SonYedekSatiri [Bugün'de yöneticiye son yedek + öne çıkan uyarı]) ·
    │                  # olcum/OlcumParcalari (T-11: özet kutular hedef cümlesiyle, seviye / kaynak / mükellef tabloları; oran yoksa tire;
    │                  # T-5 c PdfTablosu: okunamayan PDF ekstreler bankaya göre, sunucu alanı gönderirse)
    ├── src/sayfalar/  # Giris (kabuk dışında; serif slogan paneli; altta telif satırı genel.telif, T-31 (3), ve açık kaynak satırı genel.acikKaynak — T-42, K-76 b; T-52: GNU libiconv'un telif notu da, K-85) · Bugun (saate göre selam; onay kuyruğu açıksa gerçek sayılar, kapalıysa tire; gerçek mükellef özeti; T-34: ozellikler.bugun_yapilacaklar açıkken özetin yerinde bilesenler/bugun/Yapilacaklar.tsx — mükellef başına etiketler, etiket işin yerine götürür: onay → /onay?mukellef=, banka → Banka, Luca → Kayıtlar, mizan → Ayarlar sekmesi; T-54 ozellikler.pano: dört kutu ve "Sıradaki adım" yerine bilesenler/bugun/BugunPanosu.tsx — dönem seçimi başlığın sağında [PanoKartlari.DonemSecici], PanoKartlari [işlenen fatura ve onaylanan fiş eğilimle: artış yeşil, azalış gri, önceki dönemde yoksa yüzde yok; onay bekleyen ve kontrol gerekli "şu an"], SiradakiBelge [onaylanmaz: "Onay kuyruğunda aç" → /onay?oneri=], SonIslemler; Yapılacaklar / mükellef özeti altta tam genişlikte) · OnayKuyrugu (T-54: ?oneri= ile o öneri seçili açılır, kuyrukta yoksa ilki; T-34: ?mukellef= ile yalnız o mükellefin önerileri, "Yalnız …" şeridi ve "Bütün mükellefler", seviye sayıları listeden; T-7 gerçek kuyruk: ölçüm şeridi, güven süzgeci, liste, karar paneli; özellik kapalıysa kapalı durumu; T-26 b: öğrenilen tevkifat hesapları bildirimde, sunucu bekleyen önerileri yenilediyse [yenilenen_oneri] liste sunucudan tazelenir; T-51 ozellikler.isleme_merkezi açıkken işleme merkezi: üstte sayı kartları, gezinme çubuğu, iki sütun — solda BelgePaneli, sağda KararPaneli [belgeAyri]; 🔴 iki bölmenin key'leri farklı [`belge-${id}`]: aynı key'de "Sonraki"den sonra eski belge bölmesi kalıyordu) ·
    │                  # Mukellefler (arama, iskelet, boş durum) · MukellefKarti (T-32: bölümler 6 sekmede — Özet: kart + bekleyen işler · Belgeler: faturalar, Z raporları · Banka: ekstreler, eşleştirme ·
    │                  # Kayıtlar: dönem, onaylanan kayıtlar, Luca · Defterler · Ayarlar: mizan, geçmiş defter, araçlar, kurallar · T-35 Öğrenilenler
    │                  # [ozellikler.ogrenilenler: en üstte açıklama, kurallar Ayarlar'dan buraya taşınır, bilesenler/ogrenilen/Ogrenilenler.tsx — cari
    │                  # eşlemeleri, tevkifat, KDV dışı vergi, banka kalıpları kaynak rozetiyle; gelmeyen bölüm çizilmez, boşu "Henüz öğrenilen yok"]; bölümü olmayan sekme çizilmez,
    │                  # bilinmeyen ya da kapalı sekme Özet'e düşer; tek kutudan yüklenince türün sekmesi açılır ve bölüm tazelenir; + Belgeler bölümü yalnız ozellikler.efatura_okuma, Banka ekstreleri yalnız ozellikler.ekstre_okuma, Banka eşleştirme yalnız ozellikler.banka_eslestirme, Kurallar yalnız ozellikler.kayit_onerisi, Geçmiş yevmiye defteri yalnız ozellikler.defter_ice_aktarma, Dönem ve Onaylanan kayıtlar yalnız ozellikler.kayit_donemi [+ onay_kuyrugu], Luca'ya aktarım yalnız ozellikler.luca_aktarim, Z raporları yalnız ozellikler.z_raporu_okuma, Defterler yalnız ozellikler.defter_raporlari açıkken) ·
    │                  # Olcum (T-11: dönem düğmeleri + kapsam [büro ya da mükellef], içerik key ile yeniden kurulur; özellik kapalıysa kapalı durumu) ·
    │                  # KdvDurumu (T-38, K-69: ay seçimi — varsayılan geçen ay, bu aydan ileri yok —, tablo key ile yeniden kurulur; mükellef başına
    │                  # satır; "Bilinmiyor" / "devreden bilinmeden" + dipnot / "rakam eksik olabilir"; onay etiketi → /onay?mukellef=; kapsam notu) ·
    │                  # Hesabim · Kullanicilar (yönetici)
    ├── src/Uygulama.tsx  # dil + oturum sağlayıcıları, yönlendirme (/giris; Korumali altında /, /onay, /mukellefler, /mukellefler/:id/:sekme?, /olcum, /kdv, /hesap, /kullanicilar, /yedekler, /lisans)
    └── testler/       # yardimci.tsx (sayfaCiz, oturumluCiz, sahteFetch — T-46: başlıkları tarayıcı gibi denetler) + sayfa, oturum, kuyruk, biçim, istemci, sözlük, gömülü metin testleri
```

## 4 · Komutlar

Arka uç — **`arka-uc/` içinden**:
```bash
.venv/Scripts/python -m uygulama.kurulum        # göçler + varsayılan büro + (tablo boşsa) .env'deki ilk yönetici + sınırlı uygulama hesabı (önce docker compose -f ../kutu/compose.yaml up -d)
.venv/Scripts/python -m uvicorn uygulama.ana:uygulama_olustur --factory --port 8190
.venv/Scripts/python -m pytest                   # gerçek PostgreSQL; kırmızı varsa iş bitmemiştir
```
Ekran — **`arayuz/` içinden**: `npm run dev` (5190, /api → 8190; başka arka uç için `ARKA_UC_ADRESI`) · `npm run tip` · `npm test` · `npm run build`.
Gönderim öncesi üçü de sıfır hata: pytest, `npm run tip`, `npm test`, `npm run build`.

Tek komut paketi (Tuğçe'nin ve denemelerin yolu) — **depo kökünden**: `docker compose up --build` → http://localhost:5290; ilk giriş
bilgisi açılış kaydındaki "Constat hazır" kutusunda; `docker compose down` durdurur (veri kalır), `down -v` her şeyi siler. Geliştirme
veritabanı kutusundan ayrıdır (ad `constat-uygulama`, birimleri ayrı); bütün özellik bayrakları açık gelir (banka ikinci kısmın üç bayrağı
22.11 kapanış ölçümüyle eklendi: `BANKA_FATURA_NUMARASI`, `BANKA_ELLE_CARI`, `BANKA_KARSI_HESAP`; T-26 b ölçümüyle `TEVKIFAT_OGRENME`;
T-27 b ile `VERGI_OGRENME`; T-49 ile `BANKA_KESINTI_HESABI`; T-50 ile `TOPLU_YUKLEME`; T-51 ile `ISLEME_MERKEZI`; sözleşme kapalı).

GitHub (K-73): `origin` = `github.com/parity-finance-platform/constat` (özel; açık sürüm — bütün kaynak kodu, Tuğçe kurcalar).
Korumalı hazır paket ayrı depoda: `parity-finance-platform/constat-calistir` (kaynak kodsuz; müşteri denemeleri; 23.11'de açıldı, ilk
sürüm v0.1.0-20261123.0245; son sürüm v0.1.0-20261125.2022, 25.11). Göndermeden önce geçmiş taranır (gizli bilgi, gerçek müşteri verisi); gönderim yalnız Mehmet
"gönder" deyince. Yeni sürüm: ağaç temizken `teslim/paketle.py --acik-anahtar t9m1Q9DHIaLulqJArSnnUMofX1uUDwYabSi2meUIGys --iz <…>`
(açık anahtar Mehmet'in gerçek anahtarının, gizli değildir; iz Mehmet'in bilgisayarında `lisans_araci.py paket-izi
"$HOME\constat-lisans\gizli.pem" --buro "Tuğçe müşteri denemeleri" --dagitim` — parola istemez; 🔴 iz depoya ve sohbete yazılmaz) →
`gh release create v<sürüm> teslim/cikti/constat-<sürüm>.zip --repo parity-finance-platform/constat-calistir`. `teslim/calistir/`,
LICENSE ya da lisans dosyası değiştiyse korumalı deponun dosyaları da güncellenir (🔴 zip'teki beş dosya korumalı deponunkilerle bayt bayt
karşılaştırılır — `UCUNCU-TARAF-LISANSLARI.txt` kitaplık değişince değişir; 25.11'de bir sürüm atlanmıştı) (depoda `.gitattributes` `* -text`: kur.ps1 BOM ve
CRLF, kur.cmd CRLF olduğu gibi kalır). Müşteri anahtarı: `araclar/lisans/TARIF.md` (parolayı yalnız Mehmet yazar; çıktı dosyaya).

Teslim paketi (T-42) — **depo kökünden**, ağaç temizken: `arka-uc/.venv/Scripts/python teslim/paketle.py --acik-anahtar <lisans
aracı: acik> --iz <lisans aracı: paket-izi>` → `teslim/cikti/constat-<sürüm>.zip` (korumalı deponun Releases'ine; gizli anahtar
istenmez). `--deneme`: kaydedilmemiş değişiklikle deneme (teslim edilmez). Kullanım sözleşmesi ekranı müşteri paketinde hep açık
(K-77): sözleşme metni taslakken teslim paketi yapılmaz; `--deneme --sozlesmesiz` sözleşmesiz deneme. Müşteri denemesinin anahtarı
7 günlük (K-77): `lisans_araci.py uret <gizli.pem> --kurulum <numara> --buro "<müşteri>" --gun 7`. Müşteride: zip → Engellemeyi kaldır → Tümünü ayıkla →
`kur.cmd` (ayrıntı `teslim/calistir/README.md`). Pakete giren bir şey değiştiyse (bağımlılık, kutu, compose) teslimden önce deneme
paketi geçici anahtarla kurulup denenir (kur.ps1 ayrı kurulum klasörüyle, iş bitince `down -v`).

Yedek ve geri yükleme (T-12 b) — pakette, **depo kökünden** (Constat çalışırken): `docker compose run --rm yedek al` (yedek + geri
yükleme provası; dosya `./yedekler`e) · `… yedek liste` · `… yedek dogrula DOSYA` · geri yükleme: `docker compose stop arka-uc` →
`docker compose run --rm yedek geri-yukle DOSYA --onayla` → `docker compose up -d`. Geliştirmede **`arka-uc/` içinden**:
`.venv/Scripts/python -m uygulama.yedek al` (adres `VERITABANI_GOC_URL`; klasör depo kökü `yedekler/`).
Kutulara (`kutu/`), `compose.yaml`'a ya da `uygulama/yedek/`e dokunulduysa paket gerçekten kurulup denenir: ayrı adla
(`docker compose -p constat-deneme up --build -d`), iş bitince `docker compose -p constat-deneme down -v`. 🔴 Denemede geçici göç dosyası
kullanıldıysa silinir ve imaj temiz ağaçtan yeniden yapılır (imajda kalan göç, sonraki açılışta "dosyası olmayan göç" diye kilitler).

Kutuda test (T-18; T-40 derlenmiş kod) — **depo kökünden**. Kutudaki testler paketin derlenmiş modülüyle koşar: paket neyse o sınanır.
Görüntü okuma motoru da orada; bu bilgisayarda hazır sayılmaz (Program Files'taki Parity motorunda Türkçe model yok): pytest motor
isteyen testleri burada gerekçesiyle atlar.
```bash
docker build -f kutu/arka-uc.Dockerfile --target deneme -t constat-deneme:yerel .   # derleme (~2 dk) ve derleme denetimi dahil
docker run --rm --network none constat-deneme:yerel   # motor isteyen testler; motor ya da model yoksa kırmızı
```
Bütün testler derlenmiş kodla: kutunun içinde Docker yok — test kutusu geçici bir `postgres:16-alpine` kutusuyla aynı Docker ağında,
`-e TEST_VERITABANI_URL=postgresql://postgres:<şifre>@<veritabanı kutusunun adı>:5432/postgres` ile `python -m pytest -p no:cacheprovider`.
Görüntü katmanına (`uygulama/goruntu/`) ya da `kutu/arka-uc.Dockerfile`'a dokunulduysa gönderim öncesi görüntü testleri sıfır hata;
derlemeye, kutuya ya da Python / Nuitka sürümüne dokunulduysa bütün testler de derlenmiş kodla sıfır hata.
🔴 Pakette uygulama `python -m uygulama.…` ile çalışmaz (derlenmiş modül, K-71): kutu betikleri `python /kutu/calistir.py uygulama.…
[argümanlar]` kullanır. Geliştirmede (kaynak kodla) `python -m` aynen çalışır.

## 5 · Adlar burada karışıyor

- **"mizan"**: muhasebedeki cetvel (hesap kodu, borç, alacak, bakiye) — projenin eski adı da Mizan'dı, artık **Constat**.
- **"kayıt"**: muhasebe kaydı (fiş; borç/alacak satırları) ile veritabanı satırı aynı kelime. Belgede "fiş" muhasebe
  kaydıdır, "kâğıt fiş" perakende satış fişidir.
- **"okuyucu"** belge okur (ekstre, XML, mizan); **"sürücü"** programa yazar (aktarım). Karıştırma.
- **"bayrak"** = ayar anahtarı (`ayarlar.py`); **"kapı"** hem ağ portu hem fail-closed kontrol noktası.
- **"göç"** veritabanı şema değişikliği (`gocler/`), "aktarım" kaydın programa gönderilmesi.
- **"motor"**: görüntü okuma motoru (Tesseract, `goruntu/motor.py`); öneri motoru (`oneri/motor.py`) ve eşleştirme motoru
  (`eslestirme/motor.py`) başka şeyler. "Görüntüden okuma" = OCR.
- **"derleme"**: arka ucun makine koduna derlenmesi (T-40; kutunun derleme aşaması, Nuitka; "derlenmiş modül" =
  `uygulama.cpython-312-…so`) ile ekranın derlenmesi (`npm run build`: sıkıştırma) başka şeyler.
- **"iz"**: öğrenme izleri (geçmiş defterden çıkarılan kalıplar: `alis_izleri`, `defter_banka_izleri`, `defter_tevkifat_izleri`,
  `oneri/tevkifat_izi.py`) ile T-41'in **gizli paket izi** (teslim paketine gömülen büroya özel 5 harf; kurulum numarasında örtülü,
  `lisans/iz.py`) başka şeyler; lisans anahtarındaki `iz` alanı da başka: serbest not (T-31 (2)).
- **"mühür"**: değişiklik kilidi (T-43; paketin dosyalarının yapımdaki özetleri, `lisans/muhur.py`); **"kilit"** ise giriş kilidi
  (ardışık hatalı giriş, `giris_denemesi.py`) ya da dönem kilidi (kapanmış ay, T-17) olabilir.

- **"kurulum"**: kurulum adımı (`python -m uygulama.kurulum`, pakette "kurulum" hizmeti: göçler, büro, hesaplar) ile T-31'in
  **kurulum numarası** (lisansın bağlandığı kurulum kimliği, `lisans_durumu`) başka şeyler. **"lisans"** = programın kullanım hakkı
  (anahtar, `uygulama/lisans/`); **"anahtar"** lisans anahtarı da olabilir, yedeğin şifreleme anahtarı da (`yedek/sifreleme.py`).

- **"hesap"** eşleşme türü (T-9 c (3)): banka hareketinin cari olmayan karşı hesabı (maaş, ortaklar, kasa …); kodu ve adı
  `banka_eslesmeleri.cari_kodu` / `cari_adi` sütunlarında (sütun adı tarihsel — "cari" türünde cariyi, "hesap" türünde karşı hesabı tutar).
- **"hesap"**: muhasebe hesabı (hesap planı; 102, 320), kullanıcının hesabı (Hesabım; `hesap.py`) ve veritabanı hesabı
  (`uygulama_hesabi.py`: uygulamanın sınırlı hesabı; "göç hesabı" = şema sahibi, süper). **"yedek"** ürünün yedeğidir
  (`uygulama/yedek/`); **"prova"** = geri yükleme provası (yedek geçici veritabanına yüklenip doğrulanır, silinir).

## 6 · Semptom → nereye bakılır

| Görülen | Muhtemel sebep | Bakılacak yer |
|---|---|---|
| Uygulama açılmıyor: "şema kurulmamış" / "uygulanmamış göç" | Kurulum adımı çalışmamış | `python -m uygulama.kurulum`, `goc.py` |
| "uygulandıktan sonra değiştirilmiş" | Uygulanmış göç dosyası elle düzenlenmiş | Yeni numaralı göç yaz; dosyayı geri al |
| Ekranda "Sunucuya ulaşılamadı" | Arka uç kapalı ya da yanlış kapı | 8190 çalışıyor mu; `vite.config.ts` proxy |
| Bir dosya yüklenirken "Sunucuya ulaşılamadı", öteki dosyalar yükleniyor | Dosyanın adında ı, İ, ş, ğ var ve ad başlıkta ham gidiyor: tarayıcı isteği hiç göndermez (T-46) | Yükleme isteği adı `dosyaAdi` ile mi veriyor (`api/istemci.ts`)? |
| Denetim kaydında ya da listede dosya adı "M%C4%B0ZAN…" gibi | Uç adı başlıktan ham okuyor (T-46) | `uygulama/dosya_adi.py` `yuklenen_dosya_adi` |
| Paket açılmıyor, arka uç kaydında "kutu açılmadı: …" | Kurulum, NACE listesi ya da sırlar adımı başarısız (bilerek açılmaz) | `docker compose logs arka-uc`; `kutu/baslat.py` |
| Paket: 5290 kapısı dolu | Bu bilgisayarda başka program aynı kapıda | `compose.yaml` `127.0.0.1:5290:80` satırını değiştir |
| Paket: "Constat hazır" kutusunda şifre yok | İlk şifre değiştirilmiş (kutu yalnız geçerli ilk şifreyi yazar) | Kendi şifrenle gir; unutulduysa `docker compose down -v` (veriler silinir, yeni şifre üretilir) |
| Ekranda "Veritabanına ulaşılamıyor" | Docker kutusu kapalı | `docker compose -f kutu/compose.yaml up -d` |
| İngilizce ekranda Türkçe yazı | Sözlük dışı yazı | `testler/gomuluMetin.test.ts`, `en.ts` |
| Testler "Docker gerekli" diyor | Docker kapalı | Docker Desktop'ı aç ya da `TEST_VERITABANI_URL` ver |
| Mizan yüklenince "mizan_okunamadi" | Başlık adları farklı (HESAP KODU / HESAP ADI / BORÇ / ALACAK yok) ya da dosya Excel değil | `mizan/excel_okuyucu.py` `_BASLIKLAR`; yeni biçim = yeni okuyucu |
| Mizan 404 veriyor | `MIZAN_ICE_AKTARMA` kapalı | `.env`'de true yap |
| Mizan yüklenince "yalnız bakiyesi olan hesaplar var" uyarısı | Programdan bakiyeli mizan alınmış: bakiyesi sıfırlanan hesaplar listede yok (üstlerin hareketi altlarını tutmuyor, net bakiye tutuyor) | Açık mizanı yükle ya da geçmiş defteri yükle (HESAP_PLANI_DEFTERDEN açıkken plan defterle tamamlanır); `mizan/hesap_plani.py` `alt_toplam_denetimi` |
| Bulgu "üst hesaplar alt hesaplarının toplamını tutmuyor" | Dökümde bakiyesi olan bir hesap eksik ya da fazla (süzülmüş / bozuk döküm) | Mizanı yeniden al; bulgudaki örnek üst hesaplar (`ornekler`) |
| Defter yüklendi ama plana hesap eklenmedi | Bayrak `HESAP_PLANI_DEFTERDEN` kapalı ya da mükellefin mizanı yok ("mizan yüklenince eklenecek") | `.env`'de true yap (göç 0015); mizanı yükle — defterin hesapları saklıdır; `mukellef/plan_tamamlama.py` |
| T-24'ten önce yüklenmiş defterin hesapları planda yok | O yüklemede defter hesapları yazılmadı | Aynı defteri yeniden yükle: mükerrer yükleme hesapları tamamlar (`defter/api.py`) |
| Onay kuyruğundaki öneri kendiliğinden değişti | Mizan ya da defter yüklendi: plan / öğrenilen değişti, bekleyen öneriler yeniden üretildi (ertelenen ertelenmiş kalır; onaylıya dokunulmaz) | Yükleme cevabında `yenilenen_oneri`; `oneri/yenile.py` |
| Mizanın dönem sonu 31.12 görünüyor ama mizan 30.09'a kadar | T-24'ten önce yüklenmiş: ikinci düzende "Tarih Aralığı" okunmuyordu | Mizanı yeniden yükle (`mizan/excel_okuyucu.py` `_ust_bilgi`) |
| Yazan istek 403 "kaynak_yok" | `X-Istek-Kaynagi` başlığı yok | İstek `istemci.ts` üzerinden mi? (`istek_korumasi.py`) |
| Bankanın adı bulgu listesinde "tanımsız" | Ad ve IBAN'dan banka çıkmıyor | `mizan/bankalar.py` anahtar kelimeler, `iban.py` banka kodları |
| Mükellef uçları 503 "buro_yok" | Kurulum adımı varsayılan büroyu açmamış | `python -m uygulama.kurulum` (`kurulum.varsayilan_buro_olustur`) |
| Liste boş geliyor, hata yok (mükellef) | Büro bağlamı kurulmamış, yalıtım her satırı gizliyor | Uç `yalitimli_baglanti` kullanıyor mu? (`yalitim.py`) |
| NACE araması `yuklu: false` | Liste yüklenmemiş | `python -m uygulama.nace.yukleyici veri/referans/…xlsx --surum 2026.03` |
| "kimlik_gecersiz" | VKN/TCKN sağlaması tutmuyor | `kimlik.py`; numara gerçekten yanlıştır, gevşetme |
| Hiç giriş yapılamıyor, kullanıcı yok | Kurulum ilk yöneticiyi açmamış (`.env`'de `ILK_YONETICI_*` yoktu) | `.env`'e yaz, `python -m uygulama.kurulum` (yalnız tablo boşken açar) |
| Girişte "hesap_kilitli" (429) | Ardışık başarısız deneme | `giris_denemesi.py`; `GIRIS_KILIT_ESIGI` / `GIRIS_KILIT_DAKIKA`; süre dolunca kendiliğinden açılır, elle açma yok |
| Ekran giriş sayfasına düşüyor, "Oturumunuz sona erdi" | Oturum süresi dolmuş ya da hesap kapatılmış (401 `oturum_yok`) | `oturum.py` `oturumdan_kullanici`, `OTURUM_SURESI_DAKIKA`; ekranda `istemci.ts` dinleyicisi → `OturumSaglayici` |
| Kullanıcılar menüsü yok / 403 "yetki_yok" | Rol personel | `rol_gerekli("yonetici")` (`yonetim.py`), `Korumali.YoneticiGerekli` |
| curl ile veri uçları 401 "oturum_yok" | Çerez yok | Önce `POST /api/oturum/giris`, `constat_oturum` çerezini taşı (`-c`/`-b`) |
| Yazan istekten hemen sonraki istek yazılanı görmüyor (ara sıra "oturum yok", eksik liste, eski şifre geçiyor) | Yönlendirici `Depends(baglanti)` yazmış: işlem cevaptan SONRA kaydediliyor | `veritabani.BAGLANTI` / `yalitim.YALITIMLI_BAGLANTI` kullan; `testler/test_bagimlilik_kapsami.py` |
| "sifre_yanlis" / "hesap_kilitli" şifre değiştirirken | Mevcut şifre yanlış; yanlışlar giriş kilidine sayılır | `hesap.py`; kilit süresi dolunca açılır |
| Mükellef kartında Belgeler bölümü yok / belge uçları 404 | `EFATURA_OKUMA` kapalı (oturum gövdesinde `ozellikler.efatura_okuma: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0004) |
| Yükleme "ilgisiz_belge" | Faturada ne satıcı ne alıcı bu mükellefin VKN'si | Doğru mükellefin kartından yükle; VKN'yi karşılaştır (`efatura/okuyucu.py` `yon_belirle`) |
| Yükleme "belge_okunamadi" | UBL Invoice değil, bozuk XML, DOCTYPE'lı XML ya da ETTN/numara/tarih yok | `efatura/okuyucu.py`; dosya gerçekten e-fatura XML'i mi? |
| Belge listede "Tutmuyor" | Belge toplamları birbirini tutmuyor (sunucu belgeyi reddetmez, işaretler) | Ayrıntıdaki uyarılar; `efatura/dogrulama.py` |
| Tevkifatlı ya da KDV dışı vergili fatura "Tutmuyor" | Vergi toplamı başlık tutarından okunmuş (başlık tevkifat düşülmüş ya da eksik olabilir) | `efatura/okuyucu.py` `_fatura`: `vergi` alt toplamlardan; `testler/test_efatura_okuyucu.py` |
| Belgede "kalemlerin toplamı tutmuyor" uyarısı var ama onaylanabiliyor | Belge matrahında kalemlerde görünmeyen tutar var; belge toplamları kendi içinde tutarlı (K-19) | `efatura/dogrulama.py`; kayıt belge toplamından (`oneri/motor.py` `dagit`) |
| Tevkifatlı faturada KDV tek satır, 360 orana bakmıyor | Bayrak `TEVKIFAT_TABLOSU` kapalı (eski davranış) | `.env`'de true yap; `oneri/tevkifat.py`, `tevkifat_oneri.py` |
| Öneride "tevkifat … için planda bulunamadı: 360 kırılımı" | Planda adında o oran ("5/10") ve "tevkif" geçen 360 hesabı yok (aynısı sorumlu KDV, tevkifatlı satış / hesaplanan, 136 / 392 için) | Hesabı programda açıp mizanı yenile ya da geçmiş defteri yükle (T-24); o parça eski yolla yazılır, güven −0,30 |
| Öneride "Tevkifat hesapları onayınızdan öğrenildi" / "geçmiş defterden öğrenildi" | Beklenen (K-61): tevkifat tablosunun o hesapları müşavirin onayladığı tevkifatlı kayıttan (son karar) ya da geçmiş defterin tevkifatlı fişlerinden (çoğunluk) öğrenildi; öncelik onay → defter → ad | Yanlışsa düzelt: düzeltme tabloyu günceller (son karar kazanır); `oneri/tevkifat_ogrenme.py` |
| Öneride "… ayrı satırda, onayınızdan öğrenilen hesaba" (KDV dışı vergi) | Beklenen (K-62): müşavir bu vergi türünü daha önce bu hesaba taşımış; tür başına, son karar kazanır | Yanlışsa düzelt (gidere katmak da öğrenilir; ÖİV hariç); `oneri/vergi_ogrenme.py` |
| Elektrik tüketim vergisini (ya da başka bir KDV dışı vergiyi) ayrı hesaba taşıdım, sonraki faturada yine ana satırda | `VERGI_OGRENME` kapalı; düzeltmede vergi tutarı kadar TEK hesap yok (vergi başka bir tutarla birleşmiş ya da bölünmüş); geç gelen faturanın kaydı (öğretmez); başka vergi türü (tür başına: bir türün hesabı öteki türe önerilmez, K-62 b) | Onay cevabındaki "vergi"; `oneri/vergi_ogrenme.py` `vergi_izi` |
| Özel iletişim vergisini gidere kattım ama program hâlâ ayrı satır öneriyor | Beklenen (K-62 d): kanun gider yazılmasını yasaklar; "gidere kat" ÖİV için öğrenilmez | Gerekirse her seferinde düzelt; `oneri/vergi_ogrenme.py` |
| Tevkifatlı faturayı düzelttim, bekleyen öteki tevkifatlı öneri değişmedi | `TEVKIFAT_OGRENME` ya da `TEVKIFAT_TABLOSU` kapalı; 5/10'da sorumlu hesap ayırt edilemedi (iki KDV satırı eşit; zaten bilinen sorumlu yok, tevkifatsız onaylı alışlarda tek KDV hesabı 3'ten az kullanılmış: yalnız 360 öğrenilir); ya da değişmeden onaylandı (yenileme yalnız düzeltmede) | Onay cevabındaki "tevkifat" ve "yenilenen_oneri"; `oneri/tevkifat_izi.py` `sorumlu_sec`, `KANIT_ESIGI` |
| Olağan (tevkifatsız) alışların KDV'si "sorumlu sıfatıyla" hesabına gidiyor | Planın adında "sorumlu" yazmıyor ve iki hesabın tutarı eşit (defterden gelen hesaplar, T-24): seçim kod sırasına kalıyor | `TEVKIFAT_OGRENME`'yi aç; geçmiş defteri yükle ya da bir tevkifatlı faturayı düzelt (öğrenilen sorumlu olağan seçimde dışarıda: `tevkifat.ayrilmis_plan`) |
| KDV durumunda sorumlu sıfatıyla KDV indirilecekle toplanmış | Hesabın adında "sorumlu" yok ve öğrenme kapalı (ya da henüz öğrenilmedi) | `TEVKIFAT_OGRENME` açık mı; `kdv/api.py` `_satir` |
| Defter yüklendi ama tevkifat hesapları öğrenilmedi ("tevkifat_izi" fis 0) | Fiş kalıba uymuyor (alacakta tek 360, borçta en az iki 191 kodu, alacakta 320, tevkifat ÷ KDV = N/10); KDV oranı fişin matrahından çıkmıyorsa yalnız 360; T-26 b'den önce yüklenmiş defterin izi yok | Aynı defteri yeniden yükle (mükerrer yükleme izleri tamamlar); `defter/tevkifat_ogrenme.py` `_alis` |
| Tevkifatlı alışta matrah tevkifat hesabına gitmedi | Planda adında tevkifat kodu (ör. "627") geçen 6xx / 7xx hesap yok; ya da müşavirin etkin kuralı var (önce gelir) | `oneri/tevkifat.py` matrah; K-36 hesap sırası |
| Bilgisayar satan firmanın bilgisayar alışı demirbaş öneriliyor / kartta "Yan faaliyet" yok | Bayrak `SEKTOR_SINIFLANDIRMA` kapalı, mükellefin NACE kodu yok ya da tanımı kalemle örtüşmüyor | `.env`'de true yap (göç 0016); kartta faaliyet kodlarını gir; `oneri/sektor.py` `kendi_faaliyeti` |
| Hizmet firmasında tanınmayan alış 740'a, imalatçıda 150'ye gidiyor | Beklenen (K-42, K-48 c): sektörün varsayılanı; genel gider kelimeleri 770'te kalır | `oneri/motor.py` `_kalem_hesabi` |
| Faaliyet konusundaki makine / bilgisayar imalatçıda ya da hizmet firmasında mal sayılmadı | Beklenen: demirbaş / taşıt / makine yalnız o malı satan (ticaret) firmada mal; ötekinde sabit kıymet adayı (K-49 b) | `oneri/motor.py` `_sektor_mali` |
| Akaryakıtçıda "taşıt bakım hizmeti" faaliyet konusu sayılmadı | Beklenen: kalem gider kategorisinde ("bakım"); örtüşen kelime ("taşıt") kategoriyi tetikleyen kelime değil | `oneri/sektor.py` `kendi_faaliyeti` |
| 300 TL'lik sandalye 255'e (demirbaş) önerildi | Bayrak `SABIT_KIYMET` kapalı (eski davranış) | `.env`'de true yap; `oneri/sabit_kiymet.py` |
| Öneride "{yıl} yılının doğrudan gider yazma sınırı ayarlarda yok" | Yeni yılın VUK 313 tutarı ayara girilmemiş (sınır uydurulmaz) | `.env` / compose: `SABIT_KIYMET_SINIRLARI=2026:12000,2027:…` (Resmî Gazete'deki tutar); sunucuyu yeniden başlat |
| Uygulama açılmıyor: "SABIT_KIYMET_SINIRLARI geçersiz" | Ayar YIL:TUTAR biçiminde değil ya da bir yıl iki kez yazılmış | `ayarlar.py` `_sinir_tablosu` (fail-closed) |
| Sınırın altındaki demirbaş 770 üst hesabına "yeni hesap" | Planda adında "küçük demirbaş" / "gider yazılabilen" geçen 770 (7/B'de 794) yaprağı yok | Hesabı programda açıp mizanı yenile; `oneri/sabit_kiymet.py` `kucuk_demirbas_hesabi` |
| Sabit kıymet önerisi hep "orta" güvende | Beklenen (K-49 e): üç şart faturadan bilinemez, güven tavanı 0,80 | Onay ekranındaki üç soru; `oneri/sabit_kiymet.py` `GUVEN_TAVANI` |
| Özel iletişim vergisi 689 üst hesabına "yeni hesap" | Planda adında "özel iletişim" geçen 689 yaprağı yok | Hesabı programda açıp mizanı yenile; `oneri/vergiler.py` `oiv_hesabi` |
| Öneri "Uygulanamaz": dövizli fatura | Bayrak `DOVIZLI_ONERI` kapalı (`doviz_v1_yok`) ya da faturada kullanılabilir kur yok / ödenecek tutarda yuvarlama var (`doviz_kur_yok`) | `.env`'de DOVIZLI_ONERI=true; kur yoksa belgenin önerisinin altındaki kutuya kuru yaz (T-16 c; fatura tarihinden bir gün önceki TCMB alış kuru) |
| Belgede "kur_yok" / "kur_gecersiz" uyarısı | Dövizli faturada kur alanı yok ya da kaynak para ≠ belge para birimi, hedef ≠ TRY, oran ≤ 0 | Entegratörden kurlu fatura; `efatura/dogrulama.py`, `okuyucu.py` `_kur` |
| Dövizli öneride "matrah … TL farklı" nedeni | Fatura kendi içinde döviz yuvarlaması taşıyor ya da kuruş yuvarlaması: cari ödenecek × kur tutulur, fark matraha | Beklenen; fark büyükse belgeye bak (`oneri/doviz.py`) |
| Dövizli kayıtta KDV / tevkifat büronun hesabından birkaç kuruş farklı | Fatura çok oranlı / KDV dışı vergili / iskontolu / kısmi tevkifatlı: K-37'nin geriye hesabı uymuyor, eski yol (nedeninde engel yazar) | Beklenen; düzelt. Tek oranlı faturada fark olmamalı: `oneri/doviz.py` `_geriye_engeli`, `_geriye` |
| Kur girerken "kur_var" (409) | Faturada kullanılabilir kur var; müşavirin kuru kullanılmaz | Beklenen (`oneri/api.py` `kur_gir`) |
| Kur kutusu yok ama öneri "Uygulanamaz" | Neden kur değil (iade, bayrak kapalı) ya da `DOVIZLI_ONERI` kapalı | Nedenler listesi; `.env` |
| Belge tutuyor ama öneride borç ≠ alacak | Belgede motorun bilmediği bir kalem var (ek ücret, ödenecek tutarda vergi dışı tutar) | Nedenler ve satırlar; `oneri/motor.py` `_gelen` / `_giden` |
| Aynı fatura iki kez görünüyor | Farklı ETTN ile iki kez yüklenmiş (entegratör yeniden düzenlemiş olabilir) | İkincisinde `numara_tekrar` uyarısı; öneride `mukerrer_suphesi` nedeni ve mükerrer kontrolü uyarı |
| Belge ayrıntısında Önerilen kayıt bölümü yok / öneri uçları 404 | `KAYIT_ONERISI` kapalı (oturum gövdesinde `ozellikler.kayit_onerisi: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0005) |
| Öneri "Uygulanamaz": iade faturası | Bayrak `IADE_ONERISI` kapalı ya da tevkifatlı iade (TEVKIFATIADE: v1'de öneri yok) | `.env`'de true yap; tevkifatlı iadeyi müşavir elle kaydeder (`oneri/motor.py`, `oneri/iade.py`) |
| İade önerisinde "planda iade kırılımı yok" | Planda adında "iade" geçen 191 / 153 yaprağı ya da "ilave" geçen 391 yaprağı yok | Hesabı programda açıp mizanı yenile ya da geçmiş defteri yükle (T-24); `oneri/iade.py` |
| İade önerisi hep "orta" güvende | Beklenen (K-30 a): iade kaydı onaysız geçmez, güven tavanı 0,80 | `oneri/iade.py` `GUVEN_TAVANI` |
| Güven düşük, "kayıt insana düşer" | Belge tutmuyor ya da borç ≠ alacak; ya da yeni cari + varsayılan hesap etkileri birikmiş | Nedenler listesindeki etkiler; `oneri/motor.py` `ETKI` |
| Kural ekledim, öneri uygulamıyor | Kural gölgede (öğrenilen kural öyle başlar) ya da yön / kelime tutmuyor | Kurallar listesinde durum; `oneri/kurallar.py` `kural_sec`; eşik `KURAL_ETKINLESME_ESIGI` |
| Yeni cari kodu düzene uymuyor (ör. 120.100.001) | Harf grubu yok ve grup numarası düzenden çıkarılamadı | `oneri/cari_kodu.py` `_yeni_grup_numarasi`, `ALFABE` |
| Yeni cari kodu yanlış basamakta (120.004; cariler 120.01.… altında) ya da iki ayrı firmaya aynı yeni kod | Olmamalı (T-25): kod carilerin durduğu üst hesabın altında açılır, bilinen bütün kodlar dolu sayılır | `oneri/cari_kodu.py` `yeni_cari_kodu`, `cari_bulucu.py` `CariBilgisi.dolu`, `oneri/depo.py` `bekleyen_yeni_cariler`; `testler/test_yeni_cari_kodu*.py` |
| Öneride "yeni cari kodu dolu olabilir" nedeni | Mizan eksik (toplamları iki yoldan tutmuyor: bütün hesaplar yok) ya da 35 günden eski; kod programda başkasına verilmiş olabilir | Bütün hesaplı güncel mizan yükle; `oneri/cari_kodu.py` `kod_belirsizligi`, `MIZAN_ESKI_GUN` |
| Onayda / düzeltmede 409 "cari_kodu_baskasinda" | Cari satırındaki kod hesap planında yok ve başka bir karşı tarafa verilmiş | Mesajdaki sıradaki boş kodu yaz (T-45: ekran kodun kimde olduğunu ve sıradaki boş kodu söyler); gerçekten aynı cariyse hesabı programda açıp mizanı yenile (plandaki cari paylaşılabilir); `onay/karar.py` `_cari_kodu_kapisi`, `oneri/servis.py` `siradaki_cari_kodu` |
| Mizan yokken yeni cari önerisinde "… hesap planıyla karşılaştırılamadı; muhasebe programında dolu olabilir" | Beklenen (T-45, K-80): mizan yok, kod bilinen kodların üstünden sıralı bir tahmin (120.01.001 …) | Mizanı yükle (onay bekleyen öneriler mükellefin düzeniyle yeniden üretilir) ya da kodu programda kontrol et; `oneri/cari_kodu.py` `mizansiz_cari_kodu` |
| Eski bir onayda carinin kodu 120 / 320 (kökün kendisi) | T-45'ten önce mizansız onaylanmış kayıt: o firmanın eşlemesi de kök; sonraki faturaları da köke önerilir | Firmanın bir sonraki faturasında cariyi doğru koda düzelt (son karar kazanır); onaylanmış kayıt yerinde kalır (gerekirse ters kayıt) |
| Yeni carinin adında "ÇIMENTO", "TICARET" (noktasız I) | T-25'ten önce üretilmiş öneri ya da kayıt (ad ASCII büyütülüyordu) | Bekleyen öneriyi yeniden üret; `oneri/metin.py` `buyut` |
| Neden metninde tutar "1286.00" gibi ham | Ayrıntı ekranda biçimlenmemiş | `OneriParcalari.tsx` `yerTutucular` |
| Rayda "Onay kuyruğu" yok / sayfa "kapalı" diyor / `/api/onay/*` 404 | `ONAY_KUYRUGU` kapalı (`ozellikler.onay_kuyrugu: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0006) |
| Kuyrukta "Onayla" düğmesi kapalı | Belge tutmuyor ya da borç ≠ alacak (kontrol hata); olduğu gibi onaylanamaz | Düzelt; `onay/karar.py` `satirlari_dogrula` |
| Düzeltme kaydedilmiyor: "kayit_dengesiz" | Borç ve alacak toplamı eşit değil | Tablodaki fark; `onay/karar.py` |
| "karar_verilmis" (409) | Öneri zaten karara bağlı (çift tık ya da başka pencere) | `onay/depo.py` `karar_yaz` yalnız bekleyeni günceller; sayfayı yenile |
| Kural adayı beklenmedik hesaba açıldı | Ana hesap = cari, KDV, tevkifat, iskonto dışındaki en büyük satır | `onay/karar.py` `ana_hesap`, `ANA_DISI_KOKLER` |
| Düzeltmeye rağmen eski kural duruyor | Köklü kural (doğru − yanlış ≥ eşik) bir istisnayla yeniden yazılmaz; gölgeye düşer | `onay/karar.py` `_ogret`; `KURAL_ETKINLESME_ESIGI` |
| Bugün sayıları tire | Onay kuyruğu kapalı ya da `/api/onay/sayilar` hata verdi | `Bugun.tsx`; sunucu günlüğü |
| Mükellef kartında Banka ekstreleri yok / ekstre uçları 404 | `EKSTRE_OKUMA` kapalı (`ozellikler.ekstre_okuma: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0007) |
| Ekstre "ekstre_okunamadi", neden `baslik` | Tablonun başlığı tanınmadı (Tarih ve Tutar ya da Borç/Alacak sütunu bulunamadı); bankanın başlık adı listede yok | `ekstre/hareket_tablosu.py` `BASLIK_ESLERI`; yeni ad ekle, testine fikstür yaz |
| Ekstre "ekstre_okunamadi", "hareketlerin yönü anlaşılamıyor" | İşaretsiz tutar, tür sütunu yok, bakiye yok: yön tahmin edilmez | Bankadan Borç/Alacak ya da bakiyeli döküm iste; `_yonleri_coz` |
| "bicim_desteklenmiyor" | .xls ya da (EKSTRE_PDF kapalıyken) PDF | Excel'de "Farklı kaydet → .xlsx"; PDF için `.env`'de `EKSTRE_PDF=true`, sunucuyu yeniden başlat |
| Ekstre "ekstre_okunamadi", neden `pdf_taninmadi` | PDF'in düzeni tanınan bir banka dökümü değil (bugün yalnız Yapı Kredi "Hesap Hareketleri") | Bankanın Excel/CSV dökümü; yeni düzen = yeni okuyucu, `ekstre/pdf/kapi.py` `okuyucular()` |
| Ölçümde "Okunamayan PDF ekstreler" bölümü yok | `EKSTRE_OKUMA` ya da `EKSTRE_PDF` kapalı (gövdede `pdf_taninmayan` yok) | `.env`'de true yap (göç 0019); `olcum/api.py` |
| Okunamayan PDF sayımında banka "anlaşılamadı" | PDF'in ilk sayfasında bankası bilinen IBAN yok, üst 15 satırında banka adı geçmiyor | Beklenen: tahmin yalnız sayım için, uydurulmaz (`ekstre/pdf/banka_tahmini.py`) |
| Okunamayan PDF yüklendi ama sayıma girmedi | Sayım ayrı bağlantıyla yazılamadı (günlükte "tanınmayan PDF sayılamadı"); yükleme yine açık hata döner | Sunucu günlüğü; `ekstre/api.py` `_taninmayani_say` |
| Ekstre "ekstre_okunamadi", neden `pdf_metinsiz` | Taranmış (görüntü) PDF: metin katmanı yok; görüntüden okuma (OCR) bu sürümde yok | Bankadan metinli PDF ya da Excel/CSV iste |
| Yapı Kredi PDF'i "iki okuması … çelişiyor" ya da "… tanınmadı" | Sayfa düzeni beklenenden farklı: yerleşim ve düz akış farklı hareket verdi ya da tablo bölgesinde bilinmeyen satır var | `ekstre/pdf/yapikredi_satirlari.py` (`karsilastir`, `ALTLIK`); belge bilerek okunmaz, Excel dökümü yüklenir |
| Ekstre "dosya", "PDF şifreli" | PDF açılış şifresi istiyor (yalnız düzenleme kısıtlı olan PDF okunur) | Bankadan şifresiz kopya |
| Ekstre listede "Hesap seç" bekliyor | IBAN mizandaki 102 hesaplarıyla eşleşmedi (planda yok ya da IBAN belgede yok) | Satırdaki kutudan seç (`POST …/{id}/hesap`); `ekstre/eslesme.py` |
| Ekstre "Tutmuyor" | Bakiye zinciri ya da açılış + hareketler = kapanış tutmuyor (döküm eksik satırlı ya da sıra bozuk) | Hareketler'deki uyarı satırı (hangi satır); `ekstre/dogrulama.py` |
| Aynı ekstre yeniden yüklenince "zaten vardı" | İçerik parmak izi aynı (aynı dökümün ikinci indirilişi) | `ekstre/depo.py` `icerik_parmak_izi`; hareket düzeyinde mükerrer ayrı sayılır |
| Mükellef kartında Banka eşleştirme yok / eşleştirme uçları 404 | `BANKA_ESLESTIRME` kapalı (`ozellikler.banka_eslestirme: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0008) |
| "Eşleştir" dedim, hareket "Eşleşme yok"a düştü ama fatura var | Tutar kuruşuna tutmuyor, tarih penceresinin dışında, aynı tutarda birden çok fatura ya da fatura başka harekete kilitli | Satırdaki neden (`eslesmeNeden.*`); `eslestirme/motor.py` `_adaylar`, `_tek_aday`, `_yok`; elle bağla |
| İki hareket de "paylaşılan" diye insana düştü | Aynı fatura ikisinin de tek adayı; program seçmez | `eslestirme/motor.py` `eslestir` son döngü; birini elle bağla, ötekini yeniden eşleştir |
| Onaylanan / elle bağlanan fatura başka harekette aday çıkmıyor | Kilitli (kararlı eşleşmedeki belge yeniden aday olmaz) | `eslestirme/depo.py` `kilitli_belgeler`; kararı "Değiştir" ile aç |
| Elle bağlamada 409 "cakisma" | Seçilen fatura başka hareketin kararlı eşleşmesinde | `eslestirme/api.py` `elle_esle`; önce öteki kararı değiştir |
| Kalibrasyon satırı beklenenden düşük | Reddedilen ya da elle değiştirilen öneri "red" sayılır (satır sonradan "elle" olsa da) | `eslestirme/api.py` `_oneri_hukmu`, `depo.py` `sayilar`; K-18 |
| Banka hareketini onayladım (ya da elle bağladım), listeden kayboldu | Beklenen: karar verilen hareket "Kararlar" sekmesine geçer, reddedilen "Eşleşmeyenler"e (T-48; mesajdaki düğme o sekmeyi açar); banka fişi önerileri onay kuyruğunda onaylanır (fiş mesajındaki "Onay kuyruğunda gör") | `EslestirmeBolumu.tsx`; "Kararlar" sekmesinde "Değiştir" kararı açar |
| Onay kuyruğunda ya da banka eşleştirmede güven yüzdesi yok, "Hazır" / "Kontrol gerekli" yazıyor; kalibrasyon satırı yok | Beklenen (T-47, K-81; Tuğçe 23.11): yüzde müşaviri incelemeden onaylamaya itebilir; yüksek güven "Hazır", öbürleri "Kontrol gerekli" | Güven ve kalibrasyon Ölçüm sayfasında; `OneriParcalari.tsx` `kararDurumu` |
| Eşleştirme bölümünde "Banka fişi önerilerini hazırla" yok / uç 404 | `BANKA_FISI` ya da `KAYIT_ONERISI` kapalı | `.env`'de true yap (göç 0018); sunucuyu yeniden başlat |
| Fiş hazırlanınca "N günün fişi zaten onaylı" | O günün banka fişi onaylanmış; sonradan karar verilen hareket o fişe eklenmez (K-20) | Değiştirmek için fişin kaydını ters çevir, yeniden hazırla; `eslestirme/fis.py` `gun_belgesi_yaz` |
| "N hareketin ekstresinde 102 hesabı seçilmemiş" | Ekstre bir banka hesabına bağlanmamış (IBAN mizanla eşleşmedi) | Ekstre listesinde hesabı seç (`POST …/ekstreler/{id}/hesap`), yeniden hazırla |
| Banka fişinde cari 120 / 320 üst hesabında, "carisi bulunamadı" | Faturanın ne onaylı kaydında ne önerisinde cari satırı var | Faturanın önerisini üret / onayla; düzeltmede cariyi seç; `eslestirme/fis.py` `faturanin_carisi` |
| Banka fişinde transfer 102 üst hesabında | Kendi hesapları arası transferin öteki hesabı bilinmiyor | Düzeltmede öteki 102 hesabını seç (`oneri/banka.py`) |
| Eşleştirmede "Cari" önerisi hiç çıkmıyor | `BANKA_CARI_ESLESTIRME` kapalı; ya da cari mizanda / defterde yok, adının bir kelimesi açıklamada geçmiyor, iki cari eşit tutuyor | `.env`'de true yap (göç 0014); `eslestirme/cari.py` kuralı |
| Cari önerisi yanlış cariye | Açıklamada başka bir carinin adının bütün kelimeleri de geçiyor (ölçümde yüksek güvende 125'te 4) | Reddet ve elle bağla; `eslestirme/cari.py` |
| Açıklamada fatura numarası var ama hareket o faturaya bağlanmadı | `BANKA_FATURA_NUMARASI` kapalı; karşı tarafın adı / VKN'si açıklamada yok (numara tek başına yetmez: küçük firmalar aynı ön ekle fatura keser); numara bitişik değil ya da başka kelimenin içinde; yön uymuyor; fatura hareketten bir yıldan eski / bir aydan yeni ya da başka harekete kilitli; aynı faturayı iki hareket numarayla istiyor (ikisi de insana) | `.env`'de true yap; `eslestirme/motor.py` `_numarayla` |
| Numaralı faturayla aynı tutardaki başka hareket artık "aday yok" diyor | Beklenen (K-28 b): numarayla alınan fatura başka hareketin tutar adayı olmaz | Hareketin kendi faturasını elle bağla; `eslestirme/motor.py` `eslestir` |
| Elle bağlama panelinde "Cari" yok / `…/banka-carileri` 404 | `BANKA_ELLE_CARI` kapalı (`ozellikler.banka_elle_cari: false`) | `.env`'de true yap; sunucuyu yeniden başlat |
| "Kod öner" ya da yeni cari bağlama "henüz mizan yüklenmedi" (409 duzen_yok) | Mizan yok: yeni carinin kodu mükellefin düzeninden çıkar, mizansız doğrulanamaz | Mizanı yükle; `eslestirme/cariler.py` `yeni_kod`, `dogrula` |
| Yeni cari bağlarken "Bu kod … zaten … carisine ait" (409 cari_kodu_baskasinda) | Kod planda ya da Constat'ın bildiği bir caride (onay bekleyen fatura, banka kararı, onaylı eşleme): iki firma tek cariye yazılmaz | "Kod öner"e yeniden bas ya da başka kod yaz; aynı firmaysa "Listeden seç"ten o cariyi seç (`cariler.py` `bilinen_cariler`) |
| Listeden seçerken "Cari listede yok" (400, alan cari_kodu) | Gönderilen kod bilinen carilerde yok (elle yazılmış ya da liste eskimiş) | Paneli kapatıp aç; yeni firmaysa "Yeni cari aç" |
| Benzer açıklamalı hareket cariye ya da hesaba önerilmiyor | `BANKA_KARSI_HESAP` kapalı (öğrenme onunla); öğrenme yalnız karar verilmiş (onaylanan / elle bağlanan) hareketlerden ve geçmiş defterin banka fişlerinden; temizlenmiş açıklama ≥ 0,80 benzemeli ve tek hesap çıkmalı (iki hesap eşitse — ör. aynı kalıp hem cariye hem ortağa yazılmış — öneri yok, K-59); rakam ve işlem kelimesi (EFT, HAVALE …) sayılmaz | `eslestirme/ogrenme.py` `ogrenilen_hesap`, `depo.py` `ogrenme_bellegi`; "Eşleştir"e yeniden bas |
| Kredi kartı borcu ödemesi (para çıkışı) "POS" önerilmiyor, öneri yok ya da hesap önerisi | Beklenen (motor v6): POS tahsilatı yalnız girişte; eskiden çıkıştaki "kredi kartı / KK tahsilat / POS" yüksek güvenle POS deniyor, banka fişi 108'e yazıyordu (gerçek pakette 26 hareket; defterde 309 ve 760). Çıkış banka gideri kelimesine ya da karşı hesap öğrenmesine kalır | `eslestirme/motor.py` `_sinif`; müşavir bir kez 309'a bağlayınca öğrenilir |
| Banka kesintisinin satırında hesap yok, yalnız "Banka gideri" | `BANKA_KESINTI_HESABI` kapalı (`ozellikler.banka_kesinti_hesabi: false`) ya da eşleştirme bayrak açılmadan önce yapıldı | `.env`'de true yap; "Eşleştir"e yeniden bas (bekleyen öneriler yenilenir); `eslestirme/kesinti.py` |
| Kesintiye önerilen hesap büronunkinden farklı | Programın o türde geçmişi yok: Tuğçe'nin tablosu önerildi ("Tekdüzen önerisi"; ör. hizmet ücretine 653 komisyon) | Bir kez elle doğru gider hesabını seç: aynı türdeki sonraki kesintiler o hesaba gider (son karar kazanır, K-82); geçmiş defteri yükle; `kesinti.py` `karsilik` |
| Kesintide "hesap planında uygun hesap yok … önerildi" | Planda türün yaprağı yok (ör. 780'in yaprağı yok): üst hesap yeni hesap olarak önerildi | Hesabı programda açıp mizanı yenile ya da elle başka gider hesabı seç |
| Elle banka giderinde hesap listesi kısa ya da boş | Liste yalnız gider hesapları: 63 / 65 / 66 / 68 grupları, 710 … 780, 790 … 797 (satış 600, maliyet 621, yansıtma 761 yok; kasa, kredi kartı, cari "Hesap" ya da "Cari" türüyle seçilir); mizan yoksa liste yok | Mizan yükle; gider olmayan hesap için "Hesap" türü; `eslestirme/api.py` `elle_esle` |
| Kredi kartı ödemesi "Hesap" diye 309'a önerildi | Beklenen (T-49): kart borcu ödemesi gider değil, kart borcu kapanır; ücret ya da aidat kelimesi geçen kart hareketi banka gideri | `kesinti.py` `turu` |
| Mevduat faizi (para girişi) öneri almıyor | Beklenen (K-82): stopajla bölünmesi gerekir (642 / 193), örnek yok | Müşavir elle bağlar; Tuğçe'den örnek istendi (S9) |
| Elle bağlama panelinde "Hesap" yok | `BANKA_KARSI_HESAP` kapalı (`ozellikler.banka_karsi_hesap: false`) | `.env`'de true yap (göç 0025); sunucuyu yeniden başlat |
| Hesap listesinde banka (102) ve cariler (120 / 320) yok | Beklenen: cariler "Cari"den seçilir, banka hesabı karşı hesap olamaz (transfer ayrı iş) | `eslestirme/karsi_hesap.py` `DISARIDA` |
| Hesap bağlarken 400 (alan hesap_kodu) | Kod planda yaprak değil (grup hesabı ya da planda yok) ya da banka / cari kökü | Hesap programda yoksa açıp mizanı yenile; `karsi_hesap.py` `dogrula` |
| Kasa ya da ortaklar önerisinde "program önerir, hiçbir zaman kendiliğinden yazmaz" | Beklenen (K-43 e): ortaklar ve kasa her zaman müşavirin onayıyla | `eslestirme/ogrenme.py` `KENDILIGINDEN_YAZILMAZ` |
| Geçmiş defter yüklü ama banka hareketine defterden öneri gelmiyor | Büronun defter açıklaması çoğunlukla bankanınkinden farklı (ölçüm: ilk ay tanınmayan 210 hareketin 11'i); `DEFTER_ICE_AKTARMA` kapalıysa izler belleğe girmez; T-9 c (3)'ten önce yüklenmiş defterin izleri yok | Aynı defteri yeniden yükle (mükerrer yükleme izleri tamamlar); asıl öğrenme müşavirin seçimlerinden (`defter/banka_ogrenme.py`) |
| Öğrenilen cari önerisi yanlış cariye | Aynı açıklama kalıbı geçmişte başka cariye bağlanmış (ölçümde 32'de 1) | Elle doğru cariye bağla: hüküm "red" sayılır, bundan sonra bellek iki cariyi görür (eşitlikte öneri yok) |
| Faturanın carisi bir banka hareketinde açılan cari oldu ("banka hareketinde açılan cariyle aynı") | Beklenen (T-9 c): bankada elle açılan cari, adı unvana güçlü benziyorsa (≥ 0,85) faturada yeniden kullanılır — firma ikinci cari açmaz | Farklı firmaysa düzelt; `oneri/cari_bulucu.py` `_bankada_acilan` |
| Ekstre hareketinde ikinci satırda açıklama (detay) | Banka dökümünde iki açıklama sütunu var (ör. İŞLEM + AÇIKLAMA); ikincisi detay, eşleştirme ikisini okur | Beklenen; `ekstre/hareket_tablosu.py` sürüm 2 |
| Önceden yüklenmiş dökümde detay yok | Okuyucu sürüm 1 ikinci sütunu atıyordu | Aynı dökümü yeniden yükle: mükerrer yükleme eksik detayı tamamlar (`ekstre/depo.py` `detay_tamamla`) |
| "N hareket henüz taranmadı" | Son eşleştirmeden sonra ekstre yüklendi; eşleştirme kendiliğinden çalışmaz | "Eşleştir"e bas (`EslestirmeBolumu.tsx` `Ozet`) |
| Mükellef kartında Geçmiş yevmiye defteri yok / defter uçları 404 | `DEFTER_ICE_AKTARMA` kapalı (`ozellikler.defter_ice_aktarma: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0009) |
| Defter "defter_okunamadi", neden `baslik` | Fiş başlığı (MADDE-FİŞ-TÜR-gg/aa/yyyy) ya da HESAP KODU · HESAP ADI · AÇIKLAMA · DETAY · BORÇ · ALACAK başlığı yok: başka programın ya da başka raporun dökümü | Programdan "yevmiye defteri" Excel'i; yeni düzen = yeni okuyucu (`defter/okuyucu.py`) |
| Defter "defter_okunamadi", neden `tutar` | Hiçbir fiş tutmadı (düzen farklı) ya da tutar hücresinde kuruştan küçük gerçek hane | `defter/okuyucu.py` (`grubu_kapat`, `fisi_kapat`, `toplam`), `ekstre/tablo.py` |
| Defter yüklendi, "N fiş tutmadı" | O fişlerde yaprak toplamı, TOPLAM ya da borç = alacak tutmuyor; öğrenmeye alınmadı | Uyarıdaki fiş ve satır; `defter/okuyucu.py` |
| Defter yüklü ama öneri cariyi yine "yeni" diyor | Unvan geçmiş açıklamalarla ≥ 0,50 benzeşmiyor ya da iki cari eşit puan aldı (aynı karşı taraf iki caride: program seçmez) | `oneri/cari_bulucu.py` `_gecmisten`; müşavirin onayı eşlemeyi öğretir (T-7) |
| Defter yükleyince "değişen bir şey yok" | Aynı defter (içerik parmak izi) daha önce yüklenmiş | `defter/depo.py` `icerik_parmak_izi` |
| Kartta Dönem bölümü yok / dönem uçları 404 / onay panelinde tarih alanı yok | `KAYIT_DONEMI` kapalı (`ozellikler.kayit_donemi: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0010) |
| Onay panelinde tarihler boş, "Belge tarihi kapanmış aya düşüyor", Onayla kapalı | Belgenin ayı kapanmış (KDV'si beyan edilmiş): program tarihi kendiliğinden kaydırmaz | Fiş tarihini ve KDV dönemini açık bir aydan seç; `donem/kurallar.py` `varsayilanlar` |
| Onayda 409 "donem_kapali" | Seçilen ay kapanmış ya da ekran açıkken ay kapatıldı | Sayfayı yenile, açık ay seç; `donem/servis.py` `kayit_tarihleri` |
| "Öneriyi yeniden üret" 409 "kayit_var" | Belgenin onaylanmış kaydı var; onaylı kayıt yerinde değişmez (K-20) | Önce ters kayıt (yeniden onaya gönder); `oneri/api.py`, `onay/depo.py` `kayit_yaz` |
| Ters kayıt 409 "ters_cevrilemez" | Kayıt zaten ters çevrilmiş ya da kendisi bir ters kayıt | `onay/ters_kayit.py`; kayıtlar listesindeki durum |
| Ay kapatırken "N belge onay bekliyor" sorusu | Kapanacak aylara düşen bekleyen belge var; "Yine de kapat" ile kapanır, onaylarken tarih seçilir | `donem/api.py` `kapat` (`bekleyenle`) |
| "Son kapanan ayı aç" düğmesi yok / 403 | Rol personel; açma yalnız yöneticinin | `donem/api.py` `ac` (`rol_gerekli("yonetici")`) |
| Önceki yıl faturasında satırlar yeniden kurulmuyor | `GEC_FATURA` (ya da `KAYIT_DONEMI`) kapalı; belge alış değil (satış, iade, Z, banka fişi); ya da müşavir elle düzeltiyordu ("Kurala göre yeniden kur" düğmesi çıkar) | `.env`'de true yap (göç 0020); `onay/gec_api.py`, `KararPaneli.tsx` |
| Geç gelen faturada gider 689 üst hesabına "yeni hesap" | Planda uygun 689 yaprağı yok; özel amaçlı yapraklar (özel iletişim vergisi, finansman gider kısıtlaması, KKEG) kendiliğinden seçilmez | Düzeltmede yaprağı seç (seçim hatırlanır) ya da hesabı programda açıp mizanı yenile; `onay/gec_fatura.py` `hesap_sec` |
| Kayıt cevabında "Süresi geçmiş KDV indirilecek hesapta kaydedildi" | KDV dönemi belge yılını izleyen yılın aralığından sonra ama 191 borcu kayıtta duruyor (KDVK 29/3: indirilemez) | Ters kayıt + yeniden onay, KDV'yi 689'a al; `onay/gec_fatura.py` `sure_gecmis_kdv` |
| Önceki yıl faturasını onayladım / düzelttim, kural öğrenilmedi | Beklenen (T-17 b, bayraksız): geç gelen alıştan kural öğrenilmez (689 zamanlamadan gelir); cari eşlemesi yine öğrenilir | `onay/karar.py` `_ogret` |
| Ters kayıtta "KDV düzeltmesi" işareti | Asıl kaydın KDV dönemi kapanmış: ters kayıt beyan edilmiş dönemin KDV'sini kendiliğinden değiştirmez | Düzeltme beyannamesi müşavirin kararı; `donem/kurallar.py` `ters_kdv` |
| Kartta Luca'ya aktarım yok / aktarım uçları 404 | `LUCA_AKTARIM` kapalı (`ozellikler.luca_aktarim: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0011) |
| "N kaydın fiş tarihi yok … aktarılmaz" | T-17 öncesi onaylanmış kayıt: fiş tarihi yok, dosyaya girmez (fail-closed) | `aktarim/depo.py` `bekleyenler`; gerekirse ters kayıt + yeniden onay |
| Hazırla 409 "aktarilacak_kayit_yok" | Bekleyen kayıt yok ya da hepsi hazır bir dosyada | Listedeki hazır dosyayı "Luca'ya aldım" ya da iptal et |
| Hazırla 500 "aktarim_dogrulanamadi" | Yazılan dosya geri okununca kaynakla kuruşu kuruşuna tutmadı; dosya üretilmedi | Sunucu günlüğü; `aktarim/luca.py` `dogrula` |
| "Luca'ya aldım" / iptal 409 "aktarim_kapandi" | Dosya zaten aktarıldı ya da iptal edildi | Listede durum rozeti; yeni dosya hazırla |
| Luca'da aynı fatura iki kez | Luca'nın kendi e-fatura aktarımı da açık | İkisinden yalnız biri (süreç kararı: Mehmet + Tuğçe) |
| Luca bölümünde "hesap planında olmayan N hesap var" | Hazır dosyada mizanda olmayan hesap var (çoğu yeni cari); Luca'nın açılmamış hesapta ne yaptığı henüz bilinmiyor (Tuğçe'ye sorulacak, soru L2) | Dosyayı almadan önce hesabı Luca'da aç; `aktarim/depo.py` `plan_disi_hesaplar` |
| Hazır dosyada yeni hesap listesi hiç çıkmıyor | Mizan yüklenmemiş (`yeni_hesaplar` null: hangi hesabın yeni olduğu bilinmez, liste uydurulmaz) ya da dosyadaki bütün hesaplar planda | Mizan yükle; `aktarim/api.py` `_durum` |
| pytest'te "görüntü okuma motoru … yok" ya da "model eksik: tur" diye atlanan testler | Bu bilgisayarda motor ya da Türkçe modeli yok (beklenen; motor pakette) | Kutuda koş (§4); kutuda atlanmaz, kırmızı olur |
| Paket yapımı "Version '5.3.0-2' for 'tesseract-ocr' was not found" | Debian motorun sürümünü değiştirmiş (sürümler sabit: sessizce başka sürüm gelmez) | `kutu/arka-uc.Dockerfile`'da sürümü bilerek yükselt, kutuda testle |
| Paket yapımı "DERLEME DOĞRULANAMADI, paket yapılmadı" | Derlenmiş modülde bir modül eksik ya da kaynaktan geliyor, çıktıda kaynak kod var, ya da lisans sabitleri beklenen gibi değil (anahtar verildi ama derlenmiş modüle gömülmedi) | Satırdaki modül ya da neden; `kutu/derleme_denetimi.py`, `kutu/arka-uc.Dockerfile` derleme aşaması |
| Paket yapımı "Version '…' for 'gcc' was not found" ya da Nuitka kurulamıyor | Debian derleyicinin sürümünü değiştirmiş ya da Nuitka sürümü kaldırılmış (sürümler sabit) | Sürümü bilerek yükselt (`kutu/arka-uc.Dockerfile`, `arka-uc/requirements-derleme.txt`); bütün testleri derlenmiş kodla koş (§4) |
| Kutuda "nuitka_module_loader has no attribute get_code" | Derlenmiş uygulama `python -m` ile çalıştırılmış (T-40) | `python /kutu/calistir.py <modül> …`; `kutu/calistir.py` |
| Paket yapımı "PAKET YAPILAMADI: gizli paket izi yok ya da geçersiz" | Teslim paketi (LISANS_ACIK_ANAHTAR verildi) PAKET_IZI'siz ya da bozuk izle yapılıyor; ya da iz verildi, açık anahtar verilmedi | Lisans aracı `paket-izi <gizli.pem> --buro "…"`; `--build-arg PAKET_IZI=…` (T-41; `lisans/paket_yaz.py`) |
| Uygulama açılmıyor: "teslim paketinde gizli paket izi yok ya da geçersiz" | paket.py elle değiştirilmiş ya da iz gömülmeden yapılmış | Paketi `PAKET_IZI` ile yeniden yap; `lisans/kapi.py` `acilis_denetimi` |
| Uygulama açılmıyor: "LISANS_PAKET_IZI geçersiz" | Geliştirmede ayardaki iz 5 harf değil ya da I / L / O / U içeriyor | `.env`; `lisans/iz.py` `gecerli` |
| Araç: "kurulum numarası gizli iz taşımıyor" | Numara geliştirme paketinden, eski sürümden ya da yanlış yazılmış (sağlama tutmadı) | Numarayı büroya yeniden sordur (lisans ekranındaki kopyala düğmesi); geliştirme anahtarı için `--izsiz` |
| Araç: "… için yapılan paketten geliyor … adına istendi" | Numara başka büroya verilen paketten: paket kopyalanmış olabilir (ya da büronun adı defterdekinden başka yazıldı) | Büroyla konuş; `numara` kimin olduğunu gösterir; bilerek üretmek için `--yine-de` (T-41, K-72) |
| Araç: "paket izi … defterde yok" | Defter yok / başka bilgisayarda (gizli anahtarın yanındaki paket-izleri.json) ya da numara bilinmeyen bir paketten | Defteri yedeğinden geri getir; bilerek üretmek için `--yine-de` |
| Güncellemeden sonra lisans "başka bir kuruluma ait" | Güncelleme paketi başka izle yapılmış: kurulum numarası değişti (T-41) | Aynı izle yeniden yap (`paket-izi` aynı büroya hep aynı izi verir) ya da yeni numaraya anahtar üret |
| Teslim paketi açılmıyor ya da kurulum duruyor: "mühür tutmuyor (N fark): /kutu/… değişmiş" | Paketin dosyaları değiştirilmiş (betik, göç, kitaplık; kitaplık klasörüne eklenen .pth dahil) — ya da calisma aşamasına mühürlenen yerlere dosya ekleyen / değiştiren bir adım konmuş | Değiştirilmemiş paketi yeniden kur; yapımda mühür aşamasının dosyaları calisma ile aynı mı (`kutu/arka-uc.Dockerfile`, `lisans/muhur.py` T-43) |
| Teslim paketi açılmıyor: "teslim paketinde mühür yok" | Mühür aşaması koşmadan (ya da boş listeyle) teslim paketi yapılmış | Paketi `LISANS_ACIK_ANAHTAR` ve `PAKET_IZI` ile yeniden yap; derleme denetiminin satırı |
| Paket yapımı "PAKET YAPILAMADI: mühür yazılamadı: boş ya da olmayan klasör" | Mühürlenen klasörlerden biri imajda yok ya da boş | `lisans/muhur.py` `KLASORLER`, Dockerfile mühür aşaması |
| Kutuda "Read-only file system" | Kutular salt okunur (T-43): çalışırken dosya yazılamaz; yazılabilen yerler birimler (sırlar, yedekler) ve /tmp | Yeni bir yazma gerekiyorsa birim ya da tmpfs ekle (`compose.yaml`); mühürlenen yerlere asla |
| Kutuda testler başlamıyor: "DERLENMIS_KOD verildi ama … derlenmiş değil" | Test kutusunda kaynak kod içe aktarıldı (kaynak kutuya sızmış ya da yol karışmış): yeşil sonuç paketi kanıtlamazdı | `kutu/arka-uc.Dockerfile` deneme aşaması; `testler/conftest.py` `pytest_sessionstart` |
| Görüntüden okuma "motor_hata_verdi", günlükte "Failed loading language 'tur'" | Motorda Türkçe model yok (elle kurulmuş motor) | Kurulum paketi; ya da TESSDATA_PREFIX (`goruntu/motor.py` `eksik_modeller`) |
| Görüntüden okunan yazıda "%" başka işaret ("“20", "X20") | Motorun bilinen zaafı (kutuda ölçüldü, T-18) | Okuyucu KDV oranını işaretten bağımsız arar |
| Görüntü belgesi "bicim" / "dosya" / "cok_buyuk" | HEIC gibi desteklenmeyen tür; bozuk ya da yarım dosya; 60 MP'yi ya da 40 sayfayı aşan belge | JPEG / PNG / PDF; `goruntu/sayfa.py` sınırları |
| Kartta Z raporları yok / Z uçları 404 | `Z_RAPORU_OKUMA` kapalı (`ozellikler.z_raporu_okuma: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0012) |
| Z raporu "Eksik" kaldı | Alan okunamadı ya da KDV dağılımı toplamları tutturamadı (gerçek fotoğrafta sık; "%" okunmuyor) | Fotoğrafa bakıp doldur, "Kaydet ve kontrol et"; `zraporu/okuyucu.py` `ESLEME_PAYI`, `cozucu.py` |
| Z raporu "Tutmuyor" | Kontrol hatası: ödemeler ≠ TOPLAM, oran KDV'si, başka mükellefin VKN'si, gelecek tarih, kümülatif zincir, aynı cihazın aynı Z'si | Ayrıntıdaki kontrol satırı; `zraporu/dogrulama.py` |
| Çok sayfalı Z PDF'inden tek Z raporu çıktı | T-21 c'den önce yüklenmiş (yalnız ilk sayfa okunurdu) | Aynı PDF'i yeniden yükle: ilk sayfa "zaten yüklü" sayılır, atlanan sayfalar eklenir (`zraporu/depo.py` `sayfa_izi`) |
| Z PDF'i yükleyince "N sayfa daha önce yüklenmişti" | O sayfalar aynı dosyadan zaten kayıtlı (sayfa başına parmak izi) | Beklenen; eklenecek sayfa hiç yoksa 409 `z_mukerrer` |
| Çok sayfalı Z PDF'inde bazı satırlar "Tarih yok / Eksik" | O sayfa okunamadı (motor o sayfada çalışmadı ya da alanlar çözülemedi); öteki sayfalar etkilenmez | Satırı aç: sayfanın görüntüsüne bakıp doldur; `zraporu/sayfalar.py` `_coz` |
| Z PDF'i "z_okunamadi", neden `cok_buyuk` | PDF 40 sayfadan uzun ya da sayfa çok büyük | PDF'i böl; `goruntu/sayfa.py` `SAYFA_SINIRI` |
| Z raporunda "Fotoğrafta tek rapor" uyarısı | Fotoğrafta "Z NO" iki kez okundu: birden çok rapor tek fotoğrafta | Raporları tek tek çek, yeniden yükle (`zraporu/okuyucu.py` `birden_cok_rapor`) |
| Öneride "Aynı gün hem Z raporu hem satış faturası var" | Aynı gün mükellefin Z raporu da giden satış faturası da var; tutar düşülmez (müşavirin cevabı), mükerrer risk mükellefte | Kontrol et; gerekirse birini düzelt (`oneri/servis.py` `_ayni_gun_z_fatura`) |
| Z yükleyince "Fotoğraf okunamadı (motor_…)" | Görüntü okuma motoru ya da Türkçe modeli yok; fotoğraf yine saklandı | Alanları elle doldur; kalıcı çözüm kurulum paketi (motor içinde) |
| Z düzeltmede 409 "kayit_var" / silmede "z_belgede" | Z'nin onaylanmış kaydı var / Z belge olmuş | Önce kayıtlar listesinden ters kayıt (K-20); belge olmuş Z silinmez |
| Kartta Defterler yok / rapor uçları 404 | `DEFTER_RAPORLARI` kapalı (`ozellikler.defter_raporlari: false`) | `.env`'de true yap; sunucuyu yeniden başlat |
| Defterde "toplamlar iki yoldan tutmadı" (500 rapor_dogrulanamadi) | Görünümün toplamı veritabanının ayrıca topladığıyla tutmadı (olmamalı: kayıt satırı bozuk) | Sunucu günlüğü ("iki yoldan tutmadı"); `rapor/kaynak.py` `sql_toplamlari` |
| Defterdeki mizan yüklenen mizandan farklı | Bu mizan yalnız Constat'ta onaylanan kayıtlardan; açılış bakiyesi ve programa doğrudan girilenler yok | Beklenen; yüklenen mizan mükellef kartının Mizan bölümünde |
| "N kaydın fiş tarihi yok; deftere girmedi" | T-17 öncesi onaylanmış kayıt | Ters kayıt + yeniden onay (fiş tarihiyle) |
| Defter bölümünde alış sayıları yok / öneride "Geçmiş defterden" hiç çıkmıyor | `ALIS_HESAP_GECMISI` kapalı (`ozellikler.alis_hesap_gecmisi: false`) | `.env`'de true yap; sunucuyu yeniden başlat; `python -m uygulama.kurulum` (göç 0013) |
| Defter yüklü ama satıcının alışı geçmiş hesabına önerilmiyor | Cari yeni açılacak, satıcının tek alış fişi var ya da alışları dağınık (en az 2 fiş ve %60 aynı hesap); ya da müşavirden öğrenilmiş etkin kural var (önce gelir) | `oneri/hesap_gecmisi.py` eşikleri; defter özetindeki "Alış hesabı belli" |
| T-22'den önce yüklenmiş defterin alış hesapları öğrenilmemiş | O yüklemede alış izi yazılmadı | Aynı defteri yeniden yükle: mükerrer yükleme eksik alış izlerini tamamlar (`defter/api.py`) |
| Öneri satıcının alışını geçmişteki hesaba yazdı ama bu fatura farklı (ör. demirbaş ya da karışık fatura) | Geçmiş yolu bütün tutarı satıcının baskın hesabına yazar | Düzelt: düzeltme kural adayı olur, etkinleşince geçmişten önce gelir (`onay/karar.py`) |
| Z önerisinde KDV satırı 391 üst hesabına "yeni hesap" | Mizanda o oranın hesaplanan KDV alt hesabı yok (KDV düzeni) | Düzelt ya da mizanı güncelle; `oneri/plan_secici.py` `kdv_hesabi` |
| Menüde "KDV durumu" yok / `/api/kdv-durumu` 404 | `KDV_DURUMU`, `KAYIT_DONEMI` ya da `ONAY_KUYRUGU` kapalı (oturumda `ozellikler.kdv_durumu` yalnız üçü açıkken true) | `.env`'de true yap; `oturum.py` |
| KDV durumunda "Bilinmiyor" ve sonuçta "devreden bilinmeden" (uçta devreden null, kesin değil) | Zincirin ilk ayında mizan o ayın hemen öncesinde bitmiyor (ya da mizan yok): 190 bakiyesi o ayın devredeni sayılamaz, uydurulmaz | Önceki ay sonu tarihli mizanı yükle; `kdv/api.py` `_satir` |
| KDV durumunda "rakam eksik olabilir" ve "N belge onay bekliyor" | O mükellefte ay sonuna kadar onay bekleyen belge var (`bekleyen`) | Etikete bas: onay kuyruğu o mükellefe süzülür; onayla (`KdvDurumu.tsx`) |
| KDV durumu rakamı beyannameyle tutmuyor | Yalnız Constat'ta onaylanan kayıtlar sayılır (kapsam "yalniz_constat"); programa doğrudan girilenler yok; onay bekleyen belge varsa `bekleyen` > 0 | Beklenen (K-50 b); bekleyenleri onayla |
| KDV durumu 500 "rapor_dogrulanamadi" | Ayın toplamı iki yoldan (Python satırlardan, veritabanı jsonb'den) tutmadı — olmamalı | Sunucu günlüğü ("KDV durumu iki yoldan tutmadı"); `kdv/depo.py` `sql_toplamlari` |
| Girişten sonra "Kullanım sözleşmesi" ekranı çıkıyor, her girişte | Beklenen (T-31, K-52): bayrak `SOZLESME` açık; kabul oturum başına | Okuyup kabul et; metin `uygulama/sozlesme_metni.py` (sürüm 1, K-78) |
| Veri uçları 403 "sozlesme_kabul_edilmedi" | Bu oturumda güncel sözleşme sürümü kabul edilmedi (ya da metin değişti, SURUM yeni) | `POST /api/sozlesme/kabul`; `oturum.py` `gecerli_kullanici` |
| `test_uc_guvenligi` kırmızı: "lisans ve sözleşme kapısından geçmeyen uçlar …" | Yeni uç `gecerli_kullanici_kapisiz` kullanıyor | Veri ucuysa `gecerli_kullanici` / `YALITIMLI_BAGLANTI` kullan; gerçekten kapısız olmalıysa `KAPISIZ_UCLAR`'a bilerek ekle |
| Girişten sonra "Lisans" ekranı çıkıyor | Lisans zorunlu (teslim paketi ya da `LISANS_ZORUNLU`) ve geçerli anahtar yok; nedeni ekranda | Kurulum numarasını Geliştirici'ye gönder; anahtarı yönetici girer (`uygulama/lisans/`) |
| Veri uçları 403 "lisans_gecersiz" | Lisans yok, süresi doldu, başka kurulumun, saat geri alınmış (gövdede `neden`) | `lisans/kapi.py`; `GET /api/lisans` |
| Anahtar kaydedilmiyor: 400 "lisans_reddedildi" | `neden`: baska_kurulum (başka numaraya üretilmiş), suresi_doldu, henuz_baslamadi, gecersiz (bir harfi değişmiş ya da başka anahtarla imzalı) | Doğru kurulum numarasıyla yeniden üret (`araclar/lisans/lisans_araci.py uret`) |
| Lisans ekranında "saat geri alınmış" | Bilgisayarın saati, programın bildiği en ileri zamandan bir günden fazla geride — bir kerede ya da program açıkken azar azar (K-57 saat sayacı: programın zamanı ayarlanamayan saatle ilerler) | Saati düzelt; saat yanlışlıkla ileri gidip geldiyse yeni anahtar kaydı saklanan zamanı ve sayacı sıfırlar (`lisans/durum.py`, `lisans/kapi.py` `unut`) |
| Lisans bitiş uyarısı beklenenden geç / erken çıkıyor | Eşik anahtarın süresine göre (K-54): sürenin son dörtte biri, en az 3, en çok 30 gün — aylık anahtarda son 7, yıllıkta son 30 gün | Beklenen; `lisans/kontrol.py` `uyari_gunu` |
| Araçta `yenile`: "eski anahtar bu gizli anahtarla üretilmemiş ya da bozuk" | Eski anahtar eksik kopyalanmış, elle değiştirilmiş ya da başka gizli anahtarla imzalanmış | Anahtarın tamamını yapıştır; olmuyorsa kurulum numarasıyla `uret` (`araclar/lisans/lisans_araci.py`) |
| Yedekten başka bilgisayara kurulunca lisans istiyor | Beklenen (K-55, Mehmet onayladı): lisans yedeğe girmez (kopyalanan yedek lisans getirmez); yeni kurulumun numarası başka | Yeni numarayla yeni anahtar; aynı bilgisayarda geri yükleme lisansı korur (`yedek/degistir.py`) |
| Uygulama açılmıyor: "lisans zorunlu ama lisans açık anahtarı yok ya da geçersiz" | `LISANS_ZORUNLU` açık ama `LISANS_ACIK_ANAHTAR` boş / bozuk (pakette: gömülü anahtar bozuk) | Lisans aracının `acik` komutunun yazdığı anahtar; `lisans/kapi.py` `acilis_denetimi` |
| Paket yapımı "PAKET YAPILAMADI: lisans açık anahtarı geçersiz" | `--build-arg LISANS_ACIK_ANAHTAR` değeri 43 harflik açık anahtar değil | `lisans_araci.py acik <gizli.pem>`; `lisans/paket_yaz.py` |
| `Telif.test.tsx` kırmızı: "LICENSE … Telif hakkı © 2026 …" | Sahibin adı `arayuz/package.json` "author"da değişti ama LICENSE'ta değişmedi (ya da tersi) | İkisini birlikte değiştir (T-31 (3)); ekrandaki satır ve derlenmiş betiğin başındaki not adı package.json'dan alır |
| `Telif.test.tsx` kırmızı: "LGPL istisnası" | LICENSE'taki LGPL cümlesi silinmiş ya da değişmiş: telif notu veritabanı sürücüsünün (psycopg) değiştirilmesini yasaklamış olur, paket LGPL'e aykırı dağıtılır | Cümleyi geri koy (K-76 e); değiştirmek Mehmet'in kararıyla, testteki metinle birlikte |
| Derlenmiş betiğin başında telif notu yok | Not `banner` ile verilmiş: sıkıştırıcı siler | `arayuz/vite.config.ts` `postBanner`; `npm run build` sonrası `dist/assets/*.js` ilk satırı |
| Rayda "Yedekler" yok / `/api/yedekler` 404 | `YEDEKLER` kapalı ya da kullanıcı personel (sayfa yalnız yöneticinin) | `.env`'de true yap (göç 0021, 0022) |
| Yedekler sayfasında "Otomatik yedek çalışmıyor" | Yedekci hizmeti durmuş (son bakış 30 dakikadan eski) ya da geliştirmede hiç çalışmıyor | Pakette `docker compose ps` / `logs yedekci`; geliştirmede `python -m uygulama.yedek otomatik --bir-tur` |
| "Yedek parolası belirlenmedi: yedekler şifresiz ve ikinci yere kopyalanmıyor" | Parola hiç belirlenmedi: yedek açık alınır, dışarı kopyalanmaz (K-24) | Yedekler sayfasında parolayı belirle; kurtarma kodunu kâğıda yaz |
| "İkinci yer gösterilmedi" | `CONSTAT_IKINCI_YER` yok: yedekler yalnız bu bilgisayarda | Depo kökündeki `.env`'e `CONSTAT_IKINCI_YER=D:\...` satırı, `docker compose up -d` |
| `yedek dogrula` / `geri-yukle` "parola ya da kurtarma kodu yanlış" | Şifreli yedek başka parolayla alınmış; parola sonradan değiştiyse eski yedek bu bilgisayarda yeni parolayla, her yerde kurtarma koduyla açılır | Kurtarma kodu (`YEDEK_KURTARMA_KODU`); ikisi birden kaybolduysa yedek açılamaz (bilerek) |
| "YEDEK ALINDI AMA ŞİFRELENEMEDİ" / "açık yedek yerinde kaldı" | Şifreleme ya da şifreli dosyanın geri açılarak doğrulanması tutmadı (disk?); yedek kaybolmadı ama açık | Disk ve klasör; yeniden al; `uygulama/yedek/sifreli.py` |
| Rayda "Ölçüm" yok / `/api/olcum` 404 | `OLCUM_PANOSU` kapalı (`ozellikler.olcum_panosu: false`) | `.env`'de true yap; sunucuyu yeniden başlat |
| Ölçümde oranlar tire | Seçilen dönemde ya da mükellefte karar verilmiş öneri yok (karar yoksa oran yok; sıfır gösterilmez) | Dönemi "Tüm zamanlar" yap; `olcum/hesap.py` `oran` |
| Ölçümde belge başına süre uzun | Süre belgenin yüklenmesinden karara: kuyrukta bekleme dahil, müşavirin ekranda geçirdiği süre değil | Beklenen; `olcum/depo.py` `oneri` |
| Yeniden onaya gönderilen belgenin eski kararı ölçümde yok | Öneri belge başına tek satır: yeniden üretilince eski karar üstüne yazılır; ters çevrilen kayıt ayrıca "Sonradan ters çevrilen"de sayılır | `olcum/depo.py` `ters`; karar geçmişi tutulmuyor |
| Uygulama açılmıyor: "veritabanı hesabı sınırlı değil (süper kullanıcı)" | `SINIRLI_HESAP_ZORUNLU` açık ama `VERITABANI_URL` süper hesabı gösteriyor | `VERITABANI_URL`'e sınırlı hesabın adresini ver (`.env.example`), `python -m uygulama.kurulum` hesabı açar; `uygulama_hesabi.py` |
| Açılış günlüğünde "veritabanı hesabı sınırlı değil" uyarısı | Geliştirmede tek hesap (iki adres aynı): satır bazlı yalıtım bu hesapta atlanır | Beklenen (eski `.env`); iki adresli düzen `.env.example`'da |
| Uç 500, günlükte "permission denied for table …" | Yeni göçten sonra kurulum adımı çalışmadı (yetkiler kurulumda verilir) ya da tablo yalnız okunur / yalnız eklenir listesinde | `python -m uygulama.kurulum`; `uygulama_hesabi.py` `YALNIZ_OKUNUR`, `YALNIZ_EKLENIR` |
| Uç 500, günlükte "new row violates row-level security policy" | Büro bağlamı kurulmadan yazma: uç yalıtımlı bağlantıyı kullanmıyor (testler artık sınırlı hesapla koştuğu için yakalar) | `yalitim.YALITIMLI_BAGLANTI`; `yalitim.py` |
| `test_uc_guvenligi` kırmızı: "oturum istemeyen uçlar …" | Yeni uç oturum istemiyor (`gecerli_kullanici` / `YALITIMLI_BAGLANTI` yok) | Uca oturum ekle; gerçekten açık olmalıysa `ACIK_UCLAR`'a bilerek ekle |
| Paket: kurulum kaydında "GÖÇ PROVASI TUTMADI", Constat açılmıyor | Güncellemenin göçü gerçek veride çalışmıyor; verinin kopyasında denendi, canlı veri DEĞİŞMEDİ, yedek alındı | Önceki sürüme dön (`git checkout` + `docker compose up --build`); göçü düzelt; `kutu/kurulum.py`, `yedek/yukle.py` |
| Paket: "kurulum tamamlanmadı: güncelleme öncesi yedek …" | Yedek alınamadı (ör. `yedekler` klasörüne yazılamıyor, disk dolu): yedeksiz göç uygulanmaz | Mesajdaki neden; klasör ve disk; `docker compose logs kurulum` |
| Yedek "YEDEK DOĞRULANAMADI", dosya adı ".dogrulanamadi" | Geri yükleme provası tutmadı: dosya geçerli yedek değil | Yeniden al; yinelenirse sunucu günlüğü; `yedek/yukle.py` `_dogrula` |
| Yedek: "yedek hesabı satır bazlı yalıtımı atlayamıyor" | Yedek sınırlı hesapla alınmak istendi (satırlar eksik kalırdı) | `VERITABANI_GOC_URL` (şema sahibi); pakette `docker compose run --rm yedek al` |
| Geri yükleme: "daha yeni bir sürümde alınmış" / "… göçü bu kurulumun göç dosyasıyla aynı değil" | Yedek bu kurulumdan yeni bir sürümden ya da başka bir sürüm soyundan | Constat'ı güncelle; yedek eskiyse sorun olmaz (ileri göç eder) |
| Geri yüklemeden sonra herkes giriş sayfasına düştü | Geri yükleme oturumları siler (yedekten sonra kapatılmış oturum geri gelmesin) | Beklenen; `yedek/degistir.py` |
| Veritabanı listesinde `constat_eski_…` | Geri yüklemeden önceki veri: silinmez, bağlantıya kapalı durur (dönüş yolu) | Emin olunca `DROP DATABASE`; geri dönmek için adları elle değiştir |
| Mükellef sayfasında tek yükleme kutusu yok | `TEK_YUKLEME` kapalı ya da hiçbir belge türünün özelliği açık değil | `.env`'de true yap; `MukellefKarti.tsx` `tekYuklemeAcik` |
| Birden çok fatura bıraktım, kutu yalnız ilkini aldı ("Bir seferde bir dosya") | `TOPLU_YUKLEME` kapalı | `.env`'de true yap, sunucuyu yeniden başlat (oturum gövdesinde `ozellikler.toplu_yukleme`) |
| Birden çok dosya bıraktım, kutu "Birden çok dosya yalnız faturalarda birlikte yüklenir" diyor | Beklenen (K-83): dosyalar arasında fatura yok; ilk dosyayla devam edilir, öteki dosyalar tek tek yüklenir | `bilesenler/mukellef/TekYukleme.tsx` `topluTani` |
| Toplu yüklemede "Yükleme durdu: …" ve yüklenmeyen dosyalar | Oturum düştü, lisans, ağ ya da sunucu hatası (dosyaya özgü olmayan hata): sonraki dosyalar gönderilmez | Nedeni gider, yüklenmeyen dosyaları yeniden seç (yüklenenler "zaten vardı" sayılır); `yukleme/toplu.ts` `dosyayaOzgu` |
| Toplu yüklemede aynı fatura iki kez eklendi | Olmamalı: dosyalar sırayla gider, aynı ETTN ikinci kez "zaten vardı"; ETTN'si farklı aynı numara mükerrer sayılmaz (numara_tekrar uyarısı) | `efatura/depo.py`; `testler/test_toplu_yukleme.py` |
| Onay kuyruğu eski düzende (liste + panel, "Belgeyi göster"), sayı kartları yok | `ISLEME_MERKEZI` kapalı | `.env`'de true yap (göç 0027), sunucuyu yeniden başlat (oturum gövdesinde `ozellikler.isleme_merkezi`) |
| Menüde "Onay kuyruğu"nun yanında sayı yok, onay özetinde KDV / vade yok, belgede büyütme / tam ekran / yazdır düğmeleri yok | `PANO` kapalı (oturumda `ozellikler.pano` false; kuyruk gövdesinde `kdv` / `vade` yok) | `.env`'de true yap, sunucuyu yeniden başlat; `onay/api.py` `_pano_suz`, `Kabuk.tsx`, `BelgePaneli.tsx` |
| Menüdeki sayı onay sayfasındakinden bir süre farklı | Menü sayfa değişince, dakikada bir ve bu pencerede karar verilince yenilenir; başka pencerede verilen karar en geç bir dakikada yansır | Beklenen; `onay/sayilarOlayi.ts`, `Kabuk.tsx` |
| "Yazdır" bütün sayfayı ya da boş sayfa basıyor | Yazdırma kuralı yüklenmemiş ya da belge alanında `data-yazdir` işareti yok | `stil.css` `@media print` (`body.yazdir-belge`), `onay/yazdir.ts`, `BelgePaneli.tsx` |
| Onay özetinde vade "Yok" ama faturada vade var | Vade faturanın ödeme bilgisinden (PaymentMeans / PaymentDueDate) okunur; fatura vadeyi başka yerde (not satırında) yazıyorsa okunmaz | Beklenen; `efatura/okuyucu.py` ödeme, `onay/depo.py` `_BELGE` |
| Bugün sayfası eski düzende (dört kutu, "Sıradaki adım"), dönem seçimi yok | `PANO` kapalı (oturumda `ozellikler.pano` false) | `.env`'de true yap, sunucuyu yeniden başlat; `Bugun.tsx` `panoAcik` |
| Kartta yüzde yok, "Önceki 30 günde yok" yazıyor | Beklenen (K-86 d): önceki dönemde hiç yok; yüzde uydurulmaz | `pano/hesap.py` `degisim` |
| "Onay bekleyen" ve "Kontrol gerekli" kartlarında eğilim yok, "şu an" yazıyor | Beklenen (K-86 d): anlık sayı, geçmişi tutulmuyor | — |
| Sıradaki belgede Onayla / Düzelt yok | Beklenen (K-86 f): fiş tarihi, KDV dönemi ve kontroller onay ekranında; "Onay kuyruğunda aç" o öneriyi seçili açar | `bugun/SiradakiBelge.tsx`, `OnayKuyrugu.tsx` `istenen` |
| Son işlemlerde fatura (ekstre, banka fişi, mizan, defter) yüklemesinde kim yok | Beklenen (K-86 f): o tablolarda yükleyen tutulmuyor; denetim kaydı uygulamanın hesabına kapalı (yalnız ekler) | `pano/son_islemler.py` |
| Son işlemlerde art arda yüklenen faturalar iki satır | Aralarında 5 dakikadan uzun ara var (öbek kuralı); aynı mükellefe 5 dakikadan kısa aralıkla yüklenenler tek satır | `pano/son_islemler.py` `TOPLU_ARALIK` |
| Son işlemlerde bir mükellefin eski mizan yüklemesi görünmüyor | Mizan mükellef başına tek satır (her yüklemede üstüne yazılır): yalnız son yüklemesi görünür | `mukellef_duzenleri.yuklendi` |
| Son işlemlerde "… önce" yanlış görünüyor | Ekran zamanı sunucunun saatine göre yazar (`simdi`); sunucunun saati yanlışsa o da yanlış | `pano/api.py` `simdi`, `pano/kurallar.ts` `goreliZaman` |
| Üst çubukta arama kutusu ve bildirim zili yok | `PANO` kapalı | `.env`'de true yap, sunucuyu yeniden başlat; `Kabuk.tsx` `pano` |
| Aramada tek harf yazınca bir şey olmuyor | Beklenen: en az 2 harf (sunucu da 400 verir) | `api/arama.ts` `ARAMA_EN_AZ`, `arama/api.py` `EN_AZ` |
| Aramada fatura çıkmıyor ama var | Yalnız e-fatura / e-arşiv aranır (Z raporu, banka fişi değil); numara, karşı tarafın adı ya da VKN'sinin başı; grup başına en çok 5 (daha uzun yaz) | `arama/depo.py` `faturalar`, `SINIR` |
| Aramada hesap grubu yok ya da boş | `MIZAN_ICE_AKTARMA` kapalı (grup gelmez) ya da mükellefin mizanı yok (hesap planı mizandan) | `arama/api.py`, `mukellef_hesaplari` |
| "gıda" yazınca "GIDA" bulunmuyor | Olmamalı: katlama Python ve SQL'de aynı (I / İ / ı farkı yok); test veritabanında denetler | `arama/metin.py`; `test_arama_bildirim.py` `test_katlama_python_ve_sql_ayni` |
| Zilde yedek uyarısı yok | Kullanıcı personel (yedek uyarısı yalnız yöneticiye) ya da `YEDEKLER` kapalı | `bildirim/api.py` |
| Zildeki bildirim düzeldiği hâlde duruyor | Zil sayfa değişince, dakikada bir ve onay kararından sonra yenilenir; en geç bir dakikada düşer | `ust/BildirimZili.tsx` |
| Zilde "Bildirimler alınamadı", rozet yok | Sunucu cevap vermedi: eski sayı gösterilmez (uydurulmaz) | Sunucu günlüğü; `bildirim/api.py` |
| Onay ekranında "Bu hesap neden?", "KDV kontrolü", "Benzer faturalar" yok | `PANO` kapalı | `.env`'de true yap; `KararPaneli.tsx` `pano` |
| "Benzer faturalar" düğmesi yok, öteki ikisi var | Belge fatura değil (Z raporu, banka fişi): karşı tarafı yok | `onay/HizliSorular.tsx` `fatura` |
| Benzer faturada "Kaydı yok" | O faturanın geçerli kaydı yok: ters çevrilmiş (yeniden onaya gönderilmemiş) ya da önerisi uygulanamaz | `onay/benzer.py` `_govde` |
| Benzer faturada görünen hesap fişin tamamı değil | Beklenen: kaydın ana satırı (cari, KDV, tevkifat, iskonto dışındaki en büyük satır — öğrenmeyle aynı tanım) | `onay/karar.py` `ana_hesap` |
| "GİB görünümü" düğmesi kapalı, "Bu faturanın GİB görünümü yok" | Faturada görünüm şablonu yok ya da fatura T-51'den (ya da bayrak açılmadan) önce yüklendi: aslı saklanmadı | Aynı dosyayı yeniden yükle: fatura ikinci kez eklenmez, aslı ve şablonu tamamlanır (yükleme cevabında "asil"); `efatura/depo.py` `asil_yaz` |
| GİB görünümünde "Faturanın şablonu uygulanamadı" (422 gib_gorunumu_uretilemedi) | Şablon bozuk, desteklenmeyen XSLT özelliği istiyor ya da dosya / ağ erişimi istiyor (kapalı) | Standart görünümü kullan; ayrıntı sunucu günlüğünde ("GİB görünümü üretilemedi"); `efatura/gorunum.py` |
| GİB görünümünde QR kod (ya da başka bir parça) yok | Beklenen (K-84 c): şablonda betikle çizilen parçalar çalıştırılmaz; dış adresten gelen resimler de yüklenmez (yalnız gömülü resim) | Görünümün altındaki not; `efatura/gorunum.py` `temizle` |
| Yalnız pakette GİB görünümü boş ya da tarayıcı konsolunda "Refused to frame" | Kapıda (nginx) GİB bloğu seçilmiyor ya da genel başlıklar (çerçeve yasağı, genel içerik güvenlik kuralı) o adrese de ekleniyor | `kutu/nginx.conf` düzenli ifade bloğu ve `nginx-gib-basliklar.conf` (CSP yazılmaz); cevap başlıklarında X-Frame-Options SAMEORIGIN ve arka ucun kuralı olmalı |
| Kutu "Bu tür dosya için özellik açık değil" diyor, başka tür sunmuyor | Dosyanın türü belli ama özelliği kapalı (defter kapalıyken yevmiye defteri de buraya düşer, mizan sayılmaz) | `.env`; `yukleme/tanima.py` |
| Kutu PDF'te "Z raporu mu, banka ekstresi mi?" diye soruyor | Beklenen: taranmış (yazısız) ya da tanınmayan PDF; tanınan banka dökümü (Yapı Kredi) doğrudan ekstre olarak tanınır | `yukleme/tanima.py` `_pdf` |
| Kutu yevmiye defterine "Mizan olarak yükle" sunmuyor | Beklenen: sonucu belli bir seçenek; mizan ucu yevmiye defterini reddeder (T-33) | `yukleme/kurallar.ts` `SUNULMAZ` |
| Mizan yüklerken "Bu dosya bir yevmiye defteri, mizan değil" (400 mizan_yevmiye_defteri) | Dosya yevmiye defteri (fiş başlıkları, AÇIKLAMA ve DETAY sütunları); mizan okuyucusu onu da okuyordu, defter mizan diye kaydediliyordu (T-32 bulgusu) | Programdan mizan raporunu al; defter "Geçmiş yevmiye defteri"nden yüklenir; `mizan/defter_reddi.py` |
| Kutu dosyayı tanıdı ama "Yükle" yok | E-fatura dosyasındaki faturaların hiçbiri bu mükellefin değil (yüklemede de eklenmezdi) | Doğru mükellefin sayfasında dene; `yukleme/kurallar.ts` `yuklenebilir` |
| Özet'teki onay sayısı Onay kuyruğundakinden az | Özet yalnız bu mükellefin önerilerini sayar; kuyruk bütün büronun | Beklenen; `BekleyenIsler.tsx`, `/api/onay/sayilar?mukellef_id=` |
| Bugün sayfasında "Yapılacaklar" yok, eski mükellef özeti duruyor | `BUGUN_YAPILACAKLAR` kapalı | `.env`'de true yap; `Bugun.tsx` `yapilacakAcik` |
| Yapılacaklar'da "Mizan eski: yenisini yükleyin" | Mizan 35 günden önce yüklenmiş (yeni cari kodu uyarısıyla aynı eşik, `MIZAN_ESKI_GUN`) | Güncel mizanı yükle; `bugun/yapilacaklar.py` `mizan_durumu` |
| Yapılacaklar'da bir iş türü (banka, Luca, onay, mizan) hiç görünmüyor | O türün özelliği kapalı (alan gövdede yok) | `.env`; `bugun/api.py` `Acik` |
| Mükellef sayfasında "Öğrenilenler" sekmesi yok, kurallar Ayarlar'da | `OGRENILENLER` kapalı (kapalıyken eski düzen) | `.env`'de true yap; `MukellefKarti.tsx` `ogrenilenlerAcik` |
| Öğrenilenler'de bir bölüm (cari, tevkifat, vergi, banka) hiç yok | O bölümün özelliği kapalı (alan gövdede yok): cariler `ONAY_KUYRUGU`, tevkifat `TEVKIFAT_TABLOSU`, vergi `VERGI_OGRENME`, banka `BANKA_KARSI_HESAP` | `.env`; `ogrenilen/api.py` |
| Tevkifatlı faturayı düzelttim, Öğrenilenler'de satır yok ya da "Hesap adından" diyor | `TEVKIFAT_OGRENME` kapalı: motor öğrenileni kullanmaz, ekran da göstermez (ekran motorun tablosunu gösterir); ya da düzeltmeden bir şey öğrenilmedi (onay cevabındaki "tevkifat") | `.env`; `ogrenilen/api.py`, `oneri/tevkifat_izi.py` |
| Belgede ya da Öğrenilenler'de vergi türünün yerinde yalnız kod | Faturada vergi adı yok ve kod resmî listede de yok (T-37'de liste GİB'in listesiyle eşitlendi; GİB yeni kod eklerse buraya da eklenir) | `efatura/kodlar.py` `VERGI_TURLERI` (kaynak yorumda) |
| Eski bir belgede vergi adı yanlış (ör. 1048 "elektrik" diyor) | T-37'den önce yüklenmiş, faturada vergi adı yazmayan belge: ad yükleme anında belgeye yazılır, eski liste yanlıştı | Bilgi amaçlı; kayıt etkilenmez (ad yalnız görünür); `efatura/okuyucu.py` |
| Öğrenilenler'de yanlış bir şey var, düzeltme düğmesi yok | Beklenen (K-66): ekran yalnız gösterir; o türden bir öneriyi onay kuyruğunda düzelt (son karar kazanır); kuralı "Kapat" ile kapat | Elle düzeltme (K-36 f'nin ikinci yarısı) sonraki iş |
| Satış önerisinde "oranlı hesap yok; oran yazmayan satış hesabı seçildi" | Beklenen (T-36, K-67): planda bu oranın satış hesabı yok; oran yazmayan 600 yaprağı seçildi (birden çoksa en çok kullanılan, güven daha düşük) | Yanlışsa düzelt (düzeltme kural adayı olur); `oneri/plan_secici.py` `satis_hesabi` |
| Satış önerisinde 600 üst hesabı, "alt hesap seçilmeli" | Planda bu oranın satış hesabı da oran yazmayan 600 yaprağı da yok (başka oranın hesabı seçilmez; T-36) | Hesabı programda açıp mizanı yenile ya da düzelt; `oneri/plan_secici.py` `satis_hesabi`, `satis_nedeni` |
| Onay kuyruğunun üstünde "Yalnız …" şeridi, liste kısa | Beklenen: adreste `?mukellef=` (Bugün'deki onay etiketinden gelindi) | "Bütün mükellefler"e bas; `OnayKuyrugu.tsx` |
| Paketleme "ağaçta kaydedilmemiş değişiklik var" | Teslim paketi kaydedilmiş koddan yapılır | Commit et; deneme için `--deneme` (teslim edilmez) |
| Paketleme "müşteri rehberinde karar bekleyen yer var" | `teslim/calistir/README.md`'de KARAR BEKLİYOR işareti | Kararı Mehmet'le kesinleştir, işareti kaldır |
| Paketleme "sözleşme metni taslak (taslak-…): kesinleşmeden pakette açılmaz" | Müşteri paketinde sözleşme ekranı hep açık (K-77) ama metin henüz kesinleşmedi | Metni Mehmet'le kesinleştir: `uygulama/sozlesme_metni.py` SURUM taslak olmayan sürüm (yeni metin = yeni sürüm); deneme için `--deneme --sozlesmesiz` |
| Paketleme "müşteri paketinde kullanım sözleşmesi ekranı açık olmalı" | `--sozlesmesiz` deneme olmadan verildi | Teslim paketinde sözleşme hep açık (K-77); sözleşmesiz yalnız `--deneme` ile |
| Biri paketteki açık kaynak bileşenlerin kaynak kodunu istedi | Beklenen: lisans dosyasının 5. bölümündeki yazılı teklif (K-76 e; en az üç yıl, isteyen herkese, ücretsiz; istek Tuğçe aracılığıyla Geliştirici'ye) | Paketin sürümünü sor (`surum.txt`); o sürümün lisans dosyasındaki Debian kaynak paketlerini snapshot.debian.org'dan, Alpine paketlerini aports ve dağıtım arşivinden, Python / ekran kitaplıklarını PyPI / npm'den indir, gönder |
| Paketleme "GPL lisanslı kitaplık kapalı üründe" | Yeni bir Python / ekran bağımlılığı GPL ya da AGPL (LGPL değil) | Bağımlılığı değiştir ya da Mehmet'e sor (K-76 c); `teslim/lisans_metinleri.py` |
| Paketleme "lisans incelemesi tutmadı: incelenmemiş: <kitaplık>==<sürüm> (…)" | Yeni ya da güncellenen bir kitaplığın lisans METNİNDE GPL / LGPL / AGPL / MPL izi var (ifadesi başka şey dese de) ya da incelenmiş bir kitaplığın sürümü değişti | İzin geçtiği metni oku: kitaplığın içine kopyleft kod gömülü mü (T-52'de lxml'in GNU libiconv'u böyle bulundu)? Değilse nedeniyle `teslim/lisans_incelemesi.py` INCELENDI'ye ad==sürüm; gömülüyse karar Mehmet'in (mühür dışı + GOMULU_LGPL + 1. bölüm metni, K-85) |
| Paketleme "… LGPL ama mühür dışı değil" ya da "mühür dışı ama bu sürümün LGPL bilgisi yok" | LGPL'li bir Python kitaplığı mühür dışı listesinde değil (kullanıcı değiştiremezdi: LGPL'e aykırı); ya da lxml güncellendi, gömülü bileşen bilgisi eski sürümün | `teslim/lisans_incelemesi.py` MUHUR_DISI ve GOMULU_LGPL (yeni lxml'deki libiconv sürümü: etree ikilisinin dışa açık `_libiconv_version` değişkeni), `uygulama/lisans/muhur.py` HARIC — test ikisini tutturur |
| Paketleme "node_modules'ta …, kilit dosyasında …" ya da "lisans dosyası yok" | Ekran kitaplıkları kilit dosyasıyla uyumsuz (lisans metni başka sürümün olurdu) | `arayuz/` içinde `npm ci`; `teslim/lisans_toplama.py` |
| Paketleme "apk satırı okunamadı" | Alpine imajının paket listesinde yeni bir satır biçimi | `teslim/lisans_toplama.py` `APK_SATIRI`; satırı tanıt (atlama) |
| Paketleme "imaj denetimi tutmadı" | Gömülü anahtar / iz verilenden farklı, mühür tutmuyor, kaynak kod imajda ya da iz imajın geçmişinde | Satırdaki neden; `teslim/paketle.py` `DENETIM`, `kutu/arka-uc.Dockerfile` |
| Müşteride "KURULUM DURDU: 5290 kapısını başka bir program kullanıyor" | Constat'ın açık sürümü (constat-uygulama) aynı bilgisayarda çalışıyor | `docker compose -p constat-uygulama stop`, sonra `kur.cmd` |
| Müşteride "KURULUM DURDU: Constat başlatılamadı" | Kurulum adımı başarısız (ör. göç provası tutmadı, yedek alınamadı); veri değişmedi | Pencerede kurulum kaydının son satırları; önceki sürümün zip'iyle `kur.cmd` geri döner |
| Yalnız pakette: tarayıcı konsolunda "Refused to … Content Security Policy" | Ekrana dış kaynak, satır içi betik ya da satır içi biçim girdi | Kaynağı pakete al; gerçekten gerekliyse `kutu/nginx-basliklar.conf` |
