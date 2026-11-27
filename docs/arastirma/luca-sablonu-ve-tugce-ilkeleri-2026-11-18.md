# Tuğçe'nin cevapları: Luca, fiş aktarım şablonu, dört muhasebe ilkesi — 18.11.2026

Kaynak: Tuğçe'nin WhatsApp mesajları (Mehmet ekran görüntüsüyle aktardı). Mehmet'in 15.11 22:11–22:12 soruları: yevmiye defteri
hangi programdan, o programın fiş alma şablonu, SAP hangisi ve kimde. Tuğçe: "Luca mali müşavir programı" + şablon dosyası
(09:38; dosyanın Excel'deki kayıt saati 16.11 09:37 ile uyumlu) + dört ilke mesajı (18:25). **SAP sorusu cevapsız.**
İnceleyen: Claude Opus 5.5 (dosya salt okundu, çalıştırılmadı).

## 1 · Şablon dosyası

- Yeri: `veri/gercek/luca-sablon/fis_aktarim_sablon.xlsx` (ana klasörde, git dışı; Downloads'tan taşındı, sha256 aynı).
- İçerik: tek sayfa "Fiş Aktarım Şablon", **yalnız başlık satırı, veri yok** (mükellef verisi içermiyor). Makro, dış bağlantı,
  gömülü nesne, formül, veri doğrulama listesi yok. Microsoft Excel 16 ile kaydedilmiş; belge özelliklerinde yazar adı dolu
  (bu yüzden dosya depoya konmadı; gerekirse özelliksiz bir kopya hazırlanır).
- 15 sütun (sırasıyla; köşeli parantezde hücre biçimi):

| # | Sütun | Biçim | Constat'ta karşılığı |
|---|---|---|---|
| A | Fiş No | metin | Yok — numarayı kim veriyor? (soru) |
| B | Fiş Tarihi | gg/aa/yyyy | **Yok** (bugün kayıt, belge tarihine bağlı) — "muhasebeleştirme tarihi" |
| C | Fiş Açıklama | metin | Üretilebilir (ör. "Alış faturası <no> <karşı taraf>") |
| D | Hesap Kodu | metin | Var: satırların hesap kodu (mükellefin kendi alt hesapları) |
| E | Evrak No | metin | Var: fatura numarası |
| F | Evrak Tarihi | gg/aa/yyyy | Var: fatura tarihi ("belge tarihi") |
| G | Detay Açıklama | metin | Üretilebilir (satır açıklaması, ör. "KDV %20") |
| H / I | Borç / Alacak | #,##0.00 | Var: satır tutarları |
| J | Miktar | #,##0.00000 | Kalemlerde var; v1'de boş bırakılabilir |
| K | Belge Türü | metin | Yok — Luca'nın kabul ettiği değerler? (soru) |
| L / M / N | Para Birimi / Kur / Döviz Tutar | metin / 8 ondalık / #,##0.00 | Dövizli fatura (T-16) için gerekli |
| O | TC/Vergi No | **sayı** (#,##0.00) | Var: karşı tarafın VKN/TCKN'si; sayı biçimi öndeki sıfırı silebilir (denenmeli) |

- Dikkat: şablonda **fiş türü (mahsup / tahsil / tediye) sütunu yok** (örnek yevmiye defterindeki 995 fişin hepsi mahsup).
- Excel'e tutar yazmak kaçınılmaz olarak sayıyı kayan noktalıya çevirir: aktarım dosyası yazıldıktan sonra geri okunup
  kuruşu kuruşuna kayıtla karşılaştırılmalı (AGENTS §1.5: iki bağımsız yol).

## 2 · Dört ilke ve Constat'ın bugünkü durumu

| İlke (Tuğçe) | Constat'ta bugün | Gereken |
|---|---|---|
| **Dönemsellik:** gelir / gider girildiği tarihe göre değil ait olduğu döneme göre | Kayıt yalnız belge tarihini bilir; dönem kavramı yok | Kaydın hangi aya işleneceği ayrı tutulmalı (varsayılan belge ayı) |
| **Üç tarih:** belge tarihi, muhasebeleştirme (fiş) tarihi, sisteme giriş tarihi | Belge tarihi var (faturadan); giriş zamanı var (kayıt oluşturma zamanı + denetim kaydı); **fiş tarihi yok** | `kayitlar`'a fiş tarihi (yeni göç); onay ekranında görünür ve değiştirilebilir |
| **KDV dönemi:** önceki aya ait fatura sonraki ay girilirse gider dönemi ile KDV indirim dönemi farklı olabilir | Yok | Kayıtta ayrı "KDV dönemi" (yıl-ay); mükellef başına "KDV'si beyan edilmiş son ay" bilgisi; kapanmış aya düşen fatura insana sorulur |
| **Ters kayıt:** onaylanmış fiş silinmez; borç / alacak ters çevrilmiş yeni fiş, aslına bağlı, kim / ne zaman saklanır | Onaylanan kayıt zaten silinemez, ama **düzeltme yolu da yok** (karar kesin; "geri alma T-8 ile" diye ertelenmiş) | Ters kayıt + yeni kayıt; ikisi aslına bağlı; programa aktarılmışsa ters fiş de aktarılır |

Değerlendirme: dört ilke doğru ve Constat için geçerli (dönemsellik muhasebenin temel kavramlarından biri; ters kayıt yasal
defterlerde düzeltmenin olağan yolu). Constat programın önünde durduğu için resmi defter, dönem kapanışı ve beyanname Luca'da
kalır; ama Constat'ın Luca'ya göndereceği her fişte **doğru fiş tarihi** ve **doğru KDV dönemi** olmalı, aktarılmış bir kayıt
asla silinmemeli. Bunlar aktarım sürücüsü (T-8) yazılmadan önce kayıt yapısına girmeli; sonradan eklemek, aktarılmış kayıtları
geriye dönük düzeltmeyi gerektirir. Tuğçe'nin kendi uygulamasındaki tasarım belgesi (`docs/tasarim/part3-…`) aynı ilkeleri
tasarlamış ama uygulamamıştı (bkz. `tugce-kodu-inceleme-2026-11-17.md`). Yasal süreler (VUK 219 kayıt süresi, KDVK 29/3 indirim
süresi) resmi metinden ya da Tuğçe'den doğrulanmadan koda sabitlenmemeli.

## 3 · Tuğçe'ye sorulacaklar (aktarım için)

1. Fiş türü şablonda yok: Luca içeri alırken mi seçiliyor? Faturalar hep mahsup fişi mi gidiyor?
2. "Belge Türü" sütununa hangi yazılar giriliyor (Luca'nın kabul ettiği liste)?
3. Fiş No: her fatura ayrı fiş mi olmalı? Numarayı Luca mı veriyor, dosyada biz mi yazmalıyız?
4. Gider Aralık'a, KDV indirimi Ocak'a düşecekse Luca'ya nasıl giriliyor (iki ayrı tarihli fiş mi)?
5. Hesap kodu Luca'da yoksa içeri alma ne yapıyor (hata mı, hesabı açıyor mu)? Sahte bir mükellefte deneme aktarımı yapılabilir mi?
6. SAP derken hangisi, büroda mı mükellefte mi? (cevapsız)

## 4 · Tuğçe'nin cevapları (WhatsApp 18.11 10:49–11:19; Mehmet 13:44'te aktardı)

**Önce bir not (en önemlisi):** Büro faturaları bu Excel şablonuyla aktarmıyor; Luca'nın kendi e-fatura / e-arşiv sorgulamasıyla
çekiyor (GİB ya da entegratör fark etmeksizin bütün alış ve satışlar). Luca'nın "Muhasebeleşme İşlemleri" ekranında hesaplar
**tek tip** tanımlanıyor (Tuğçe'nin ekran görüntüsünden, değerler yazılmadan):
- satılan mal / hizmet ve satış KDV'si için KDV oranı başına (%0, %1, %8, %10, %18, %20) **birer** hesap;
- cari hesap VKN / TCKN'den bulunur; bulunamazsa "muhtelif alıcılar" hesabı, ya da "son açılan 120 hesabını bir artırarak"
  yeni cari açılır (hesap şablonu 120.##.###);
- "mal / hizmet satırlarını KDV oranlarına göre birleştir" seçeneği; tevkifatlı satış, alış iadesi, özel matrah için ayrı hesap
  seçenekleri (görüntüde kapalı); ÖTV, konaklama vergisi, diğer vergiler, ihraç kayıtlı, HKS komisyoncu, Z raporu (nakit, kredi
  kartı, çek / senet) hesapları;
- fiş yöntemi "aylık 10 günlük grup (1–10, 11–20, 21–31)"; "girilen hesaplar taslak fiş üzerinde tekrar düzenlenebilir".
Bu yüzden Luca'da "hesap kodu bulunamadı" durumu olmuyor: bulunamayan yedek hesaba düşüyor.

1. **Fiş türü:** hepsi mahsup olabilir.
2. **Belge türü:** Luca'nın kısa kodları giriliyor. Constat'ın belgeleri için: e-Fatura **EF**, e-Arşiv **EA**, kâğıt fatura **FT**,
   banka dekontu **DK**, Z raporu **ZR**, perakende satış fişi **PS**, serbest meslek makbuzu **SM**, müstahsil makbuzu **MÜ**,
   gider pusulası **GP**, e-Arşiv icmali **EI**. Listenin tamamı (Luca ekranından): ÇK çek, FT fatura, MK makbuz, MS müşteri
   siparişi, NV navlun, SS satıcı siparişi, SN senet, DY dipkoçanlı yolcu taşıma bileti, DE döner sermaye alındı belgesi, EA
   e-Arşiv, EB e-Bilet, EF e-Fatura, IF irsaliyeli fatura, KM kıymetli maden satım belgesi, NM noter makbuzu, OF özel fatura, ÇB
   çek bordrosu, DK dekont, DA / MI / DS / SI döviz ve kıymetli maden alım / satım belgesi ve icmalleri, EI e-Arşiv fatura icmali,
   FŞ (okunuşu belirsiz), GP gider pusulası, MA masraf formu, MF muhasebe fişi, MÜ müstahsil makbuzu, PS perakende satış fişi, PO
   poliçe, SB senet bordrosu, SM serbest meslek makbuzu, TM teminat mektubu, ÜB ücret bordrosu icmali, ZR Z raporu. (Üçüncü
   sütunda EA, EF, IF, OF → FT görünüyor: e-defterdeki belge türü olabilir; deneme aktarımında bakılacak.)
3. **Fiş no:** Luca veriyor, kaldığı numaradan devam ediyor; büro numara yazmıyor. Her fatura için ayrı fiş gerekmiyor, tek fişte
   olabilir; e-defter gönderirken Luca'nın "Toplu Fiş Böl" düğmesiyle bölüyorlar (fiş listesinde tip "Mahsup", 5 haneli sıra no,
   "Dengeli" / "Aktif" sütunları, "Fiş Birleştir" de var).
4. **Geç gelen fatura:** aynı yıl içindeyse normal fatura gibi, KDV indirilir. Yıl atlıyorsa fatura tarihine göre 2 yıla kadar
   maliyet **689**'a, KDV yine indirilebilir; 2 yıldan sonra maliyet de KDV de **689**. (Bizim notumuz: KDVK 29/3'teki "vergiyi
   doğuran olayın olduğu yılı izleyen takvim yılı sonuna kadar" indirim süresiyle uyumlu görünüyor; koda girmeden resmi metinden
   doğrulanacak. Tekdüzen planda önceki döneme ait gider için 681 "Önceki Dönem Gider ve Zararları" da var; 689 tercihinin nedeni
   Tuğçe'ye sorulacak.)
5. **Hesap kodu:** boş kalmıyor; boş kalırsa Luca boş getiriyor ve doldurulmadan fiş kestirmiyor. Deneme mükellefi ileride açılıp
   denenebilir.
6. **SAP:** yanlış anlaşılma — büro Luca kullanıyor, mükellefler çeşitli e-fatura entegratörleri kullanıyor. Aktarım hedefi Luca.

## 5 · Constat için sonuçlar (Claude'un değerlendirmesi, 18.11)

- **Asıl karşılaştırma Luca'nın kendisiyle:** Luca faturaları zaten çekip tek tip kuralla fişe çeviriyor. Constat'ın değeri Luca'nın
  tek tip kuralının yapamadığında: faturaya ve karşı tarafa göre doğru hesap (müşavirin düzeltmesinden öğrenen kural, mükellefin
  mizan düzenine göre alt hesap), tevkifat, iade, mal / gider ayrımı, banka hareketleri, "neden" ve güven. Bu ölçülebilir (K-8):
  aynı yevmiye defterinde "Luca tek tip kural koysaydı kaç satır doğru olurdu" ile Constat'ın doğruluğu yan yana konur.
- **Çift kayıt riski:** Constat Luca'ya fatura fişi gönderirse aynı faturalar Luca'nın kendi e-fatura aktarımıyla da çekilmemeli.
  Süreç kararı gerekiyor (Mehmet + Tuğçe): Constat kullanılan mükellefte Luca'nın fatura aktarımı kullanılmayacak mı, yoksa
  Constat yalnız Luca'nın yapamadıklarını mı gönderecek (ör. banka fişleri)?
- **T-8 sadeleşti:** fiş türü mahsup, belge türü kısa kod, fiş no Luca'da. Öneri: Constat her belge için ayrı fiş göndersin (ters
  kayıt ve "bu fiş hangi faturadan" izi kolay; K-20); Luca isterse birleştirir ya da böler. Şablondaki "Fiş No" sütunu boş
  bırakılınca satırları fişlere nasıl ayırdığı ve yeni cari hesap kodunu kendiliğinden açıp açmadığı deneme mükellefinde görülecek.
- **T-17:** geç gelen fatura kuralı (yıl atlama, KDV indirim süresi) T-17'ye girer: program önerir, müşavir onaylar; süreler
  doğrulanmadan sabitlenmez.
