# Tuğçe'nin e-postasındaki kural: çözümleme

> 19.11.2026 · Claude Fable 5.2 · Kaynak metin: `tugce-eposta-kurali-2026-11-19.md` (olduğu gibi). Bu dosya yorumdur: yasal iddiaların
> resmî metinle karşılaştırılması, bugünkü programın durumu (koddan), gerçek veride ölçüm ve öneriler. Ölçüm betikleri ve resmî
> metinlerin PDF'leri depo dışında: `veri/gercek/tugce-2026-11-19/olcum/` (`sabit_kiymet_olc.py`, `gib_liste_bak.py`, `kanun_oku.py`,
> `resmi_metin/`). Kişi, firma adı ve tutar yazılmadı.

## 0 · Özet

E-posta üç şey istiyor:

1. **Sektöre göre sınıflandırma:** aynı alış bir firmada mal, başkasında gider olabilir; program mükellefin faaliyet konusuna (NACE)
   bakarak mal alışı / gider / sabit kıymet ayrımı yapsın.
2. **Sabit kıymet değerlendirmesi:** yıllık tutar sınırı, kanundaki şartlar ve resmî faydalı ömür listesi birlikte kullanılsın; tutar
   tek başına belirleyici olmasın; yedek parça / bakım ile değer artırıcı harcama ayrılsın.
3. **Ay sonu KDV durumu:** her mükellefin o ayki KDV durumu çıkarılsın, raporlansın, mali müşavire iletilecek e-posta hazırlansın.

Yasal çerçevesi doğru (§1). Program bugün birincisini kısmen yapıyor, ikincisini çok kaba yapıyor, üçüncüsünü hiç yapmıyor (§2).
Gerçek veride sabit kıymet örneği yok; mal / gider ayrımında geçmişi olmayan mükellefte doğruluk %70 (§3).

## 1 · Yasal iddiaların doğrulanması

| E-postadaki iddia | Kaynak | Sonuç |
|---|---|---|
| Amortismana tabi olma şartı: işletmede bir yıldan fazla kullanılma; yıpranma, aşınma ya da kıymetten düşme | 213 sayılı Kanun md. 313, birinci fıkra (resmî metin) | Doğru |
| Küçük tutarlı alet, edevat, mefruşat ve demirbaş doğrudan gider yazılabilir; sınır 2026'da 12.000 TL | Md. 313, son fıkra (resmî metin; güncel tutar madde içinde parantezle yazıyor) | Doğru |
| Sınır 2025'te 9.900, 2024'te 6.900, 2023'te 4.400 TL | İkincil kaynaklar (birbiriyle tutarlı); 2026 tutarını belirleyen 588 sıra no.lu Genel Tebliğ 31.12.2025'te yayımlanmış | Tutarlı; resmî tebliğ metni ayrıca okunmadı |
| Sınır 2022'de 2.000 TL | E-postadaki değer | Ayrıca doğrulanmadı (eski yıl; kullanım için gerekmiyor) |
| Maliyet bedeli: edinme ödemeleri ve bunlara bağlı giderler | Md. 262 (resmî metin) | Doğru |
| Tesisat, makine, taşıt, gayrimaddi haklar gayrimenkul gibi değerlenir | Md. 269 (resmî metin) | Doğru |
| Normal bakım ve onarım gider; değeri sürekli artıran harcama maliyete eklenir; kiracının harcaması özel maliyet | Md. 272 (resmî metin) | Doğru |
| Parasal sınır tek başına belirleyici değildir | Md. 313'ün iki fıkrası birlikte | Doğru (ölçüm de destekliyor, §3) |

E-postada olmayan üç ayrıntı (resmî metinden):

- **Takım hâlindeki eşyada sınır toplam tutara bakar:** "İktisadi ve teknik bakımdan bütünlük arz edenlerde bu had topluca dikkate
  alınır." Tek kalemin birim fiyatına bakmak yetmez (ör. masa ve sandalye takımı).
- **Doğrudan gider yazmak seçimliktir** ("yazılabilir"): sınırın altındaki demirbaşı aktifleştirmek de mümkün; karar müşavirin.
- **Sınır yalnız alet, edevat, mefruşat ve demirbaş için.** Makine, taşıt, bina için böyle bir alt sınır yok.

Resmî faydalı ömür listesi (Gelir İdaresi; e-postadaki bağlantı): 39 sayfa; sütunlar no, iktisadi kıymet, faydalı ömür (yıl), normal
amortisman oranı, ilgili tebliğ. Yaklaşık 950 numaralı satır, bunların yaklaşık 650'sinde ömür ve oran var. İlk bölümler genel
(binalar, tesisler, demirbaşlar, bilgisayarlar), sonrası sektör sektör (imalat türleri). Örnek: kişisel bilgisayar 4 yıl %25;
bilgisayar yazılımı 3 yıl %33,33; cep telefonu 3 yıl %33,33.

## 2 · Bugünkü program (koddan)

- **Mükellefin sektörü:** kartta tek NACE kodu var (e-posta "kod ya da kodlar" diyor). Öneri motoru sektöre yalnız bir yerde bakıyor:
  tanınmayan kalemde sektör ticaretse (NACE 45–47) mal (153), değilse gider (770). Hizmet için 740 kuralı K-42 ile kararlaştırıldı,
  henüz yazılmadı.
- **Kalem kelimeleri sektörden bağımsız** (`oneri/metin.py` `KATEGORILER`): "nakliye" her firmada gider, "bilgisayar" her firmada
  demirbaş. Bilgisayar satan firmada bilgisayar alışı da demirbaş diye önerilir — e-postanın anlattığı hata tam bu.
- **Sabit kıymet:** üç kelime grubu (demirbaş, taşıt, makine) → 255 / 254 / 253. Tutar sınırı yok, şart kontrolü yok, sektöre bakış
  yok, faydalı ömür yok. 300 TL'lik "sandalye" de 255'e önerilir; kelime listesinde olmayan pahalı bir cihaz gidere gider.
- **Öğrenme mükellefe özel** (bu kısım e-postanın istediğini karşılıyor): müşavirin onaylarından kural, geçmiş defterden satıcının
  alış hesabı. Aynı satıcının aynı malı iki mükellefte iki ayrı hesaba öğrenilir.
- **KDV durumu:** mükellef başına yevmiye, mizan, muavin görünümleri var (T-19); kayıtlar KDV dönemi taşıyor (T-17). Aylık KDV özeti
  ve büro geneli bir görünüm yok. Program e-posta göndermiyor, internete çıkmıyor (K-41).

## 3 · Ölçüm (örnek paketin firması; `sabit_kiymet_olc_cikti.txt`)

Plan 30.09 açık mizanından; karşılaştırma büronun defterdeki fişiyle; 67 gelen fatura (tek fişe bağlanan, önerilebilen).

- **Sabit kıymet örneği yok.** Defterin üç ayında sabit kıymet hesabına (253, 254, 255 …) yazılan fiş: 0. Kalemi "demirbaş / taşıt /
  makine" kelimelerine düşen gelen fatura: 0. Yani bu konuda bugünkü programın ne kadar tuttuğu gerçek veriyle ölçülemiyor.
- **Tutar tek başına belirleyici değil — ölçüldü.** Kalem birim fiyatı 12.000 TL'nin üstünde olan 12 fatura var; büro bunların 8'ini
  mal alışına, 4'ünü gidere yazmış; sabit kıymet olan yok. "Tutar > sınır → sabit kıymet" kuralı bu veride 12'de 12 yanlış olurdu.
- **Mal / gider ayrımı (ana hesabın kökü büronunkiyle aynı mı):**

  | Programın bildiği | Doğru |
  |---|---|
  | Geçmiş defterle (üst sınır: faturanın kendi fişi de geçmişte) | 60 / 67 (%90) |
  | Geçmiş defterle, yalnız önceki günlerden öğrenerek (T-22 ölçümü, 18.11) | 55 / 66 (%83) |
  | Geçmişsiz (yeni mükellef gibi; yalnız kelime ve sektör) | 47 / 67 (%70) |

  Geçmişsiz 20 yanlışın tamamı mal / gider / maliyet karışması: 5'inde program gider dedi büro mal yazdı, 4'ünde program mal dedi
  büro hizmet maliyetine (740) yazdı, 3'ünde program mal dedi büro gidere yazdı; kalan 8'i birden çok hesaba bölünmüş faturalar ve
  bir komisyon gideri. T-22 ölçümünde satıcının geçmişi olmayan 27 faturada ana hesap, sektör bilinmeyince 1'inde, sektör bilinince
  16'sında doğruydu: sektör bilgisi çok şey değiştiriyor ama tek başına yetmiyor.

## 4 · Üç istek için öneri (karar Mehmet'in)

### 4.1 Sektöre göre sınıflandırma

Dil modeli olmadan yapılabilecekler (açık kural, ölçülebilir):

1. Kartta birden çok NACE kodu (ana ve yan faaliyet).
2. Kelime kategorileri sektöre bakar: kalem mükellefin kendi faaliyet konusuna giriyorsa (NACE tanımındaki kelimelerle örtüşüyorsa)
   demirbaş ya da gider değil, mal alışıdır. Bilgisayar satan firmada bilgisayar → 153.
3. Sektör tipine göre varsayılan: ticaret → mal (153), hizmet → hizmet maliyeti (740; K-42), imalat → ilk madde ve malzeme (150);
   genel gider kelimeleri her sektörde 770.
4. Her kural kapalı başlar, gerçek veriyle ölçülür (K-8).

Dil modeli (K-30 b ile ertelenmişti): e-postadaki "faturadaki malı yorumlayarak, faaliyet alanıyla birlikte değerlendirme" isteği
tam olarak dil modelinin işi. Erteleme koşulu "ölçüm, tanınmayan satıcıda isabeti gösterince" idi; rakam bu ölçümde çıktı: geçmişsiz
%70. Öneri: önce yukarıdaki dört adım (veri bilgisayardan çıkmaz), ölçüm yinelenir; hâlâ düşükse dil modeli K-30'daki yolla (Mehmet'in
açık onayı → maskeli veri → gölgede ölçüm) denenir.

### 4.2 Sabit kıymet değerlendirmesi

Programın karar verebileceği kısım küçük, soru sorabileceği kısım büyük:

1. **Yıllık sınır tablosu** (yıl → tutar): ayar olarak tutulur, her yıl güncellenir; fatura tarihinin yılına göre okunur.
2. **Aday tespiti:** kalem demirbaş / taşıt / makine türünde VE mükellefin faaliyet konusu o malı satmak değil.
3. **Tutar kontrolü yalnız alet, edevat, mefruşat, demirbaş için:** KDV hariç tutar sınırın altındaysa öneri gider ("doğrudan gider
   yazılabilir" notuyla), üstündeyse sabit kıymet hesabı. Takım hâlindeki kalemlerde toplam tutar. Makine ve taşıtta sınır yok.
4. **Programın bilemeyeceği şartlar müşavire sorulur** (onay ekranında kısa işaretler): bir yıldan fazla kullanılacak mı; bağımsız
   bir varlık mı, mevcut makinenin yedek parçası / bakımı mı, değerini artıran harcama mı; kullanıma hazır mı. Cevaba göre satır
   değişir. Sabit kıymet önerisi hiçbir zaman yüksek güvenle gelmez.
5. **Faydalı ömür ve oran:** yaygın kalemler için küçük tablo (resmî listeden); gerisini müşavir seçer. Amortisman kaydının kendisi
   muhasebe programında kalır (Constat programın önüne oturur).
6. Örnek yok: sahte veriyle yazılır, Tuğçe'den sabit kıymet faturası ve fişi istenir, gelince ölçülür.

### 4.3 Ay sonu KDV durumu

1. Büro geneli bir sayfa (ay seçilir): mükellef, hesaplanan KDV, indirilecek KDV, sorumlu sıfatıyla (tevkifat), fark, onay bekleyen
   belge sayısı, ay kapalı mı.
2. Rakam yalnız Constat'ta onaylanan kayıtlardan gelir; sayfa bunu açıkça yazar. Bekleyen belge varsa rakam eksiktir: uyarı.
3. Excel / PDF indirme ve "e-posta metni hazırla" (kopyalanır). Program e-postayı kendisi göndermez (internete çıkmama sözü, K-41);
   gönderme ileride ek özellik olabilir.
4. Yeni sayfa olduğu için arayüz elden geçirilirken yapılır.

## 5 · Kararlara etkisi ve açık sorular

- **K-42** (hizmet sektöründe 740) bu işin bir parçası olur: tek başına değil, "sektöre göre sınıflandırma"nın içinde.
- **K-30 b** (dil modeli): yeniden konuşma koşulu oluştu (rakam: geçmişsiz %70; isteyen: e-posta).
- **Yeni iş adayları:** sektöre göre sınıflandırma, sabit kıymet değerlendirmesi, ay sonu KDV durumu sayfası.
- **Tuğçe'ye sorulacaklar (listeye eklenecek):** sabit kıymet alışı fatura ve fişi örnekleri; sınırın altındaki demirbaşı büro
  nereye yazıyor ("gider yazılan demirbaşlar" gibi ayrı hesap var mı); ay sonu KDV raporunda hangi rakamlar isteniyor ve rapor kime
  gidiyor (müşavirin kendisine mi, mükellefe mi); birden çok NACE kodu olan mükellef örneği.
- **Açık nokta:** e-postadaki "sabit kıymet kaydı oluşturma" ne demek — yalnız alış fişinin sabit kıymet hesabına yazılması mı,
  yoksa demirbaş kartı ve amortisman tablosu mu? İkincisi muhasebe programının işi; sorulacak.

## Kaynaklar

- 213 sayılı Vergi Usul Kanunu, birleştirilmiş metin (resmî): https://www.mevzuat.gov.tr/mevzuatmetin/1.4.213.pdf
- Gelir İdaresi Başkanlığı, Amortismana Tabi İktisadi Kıymetler listesi (e-postadaki bağlantı):
  https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv/yedek/fileadmin/user_upload/Yararli_Bilgiler/amortisman_oranlari.pdf
- Alomaliye, "Vergi Usul Kanunu Genel Tebliği (Sıra No: 588)": https://www.alomaliye.com/2025/12/31/vergi-usul-kanunu-genel-tebligi-sira-no-588/
- Yöntem YMM, "VUK 2026 Yılı Hadleri ve Tutarları": https://www.yontemymm.com.tr/pratik-bilgiler/vuk-2026-yili-hadleri-ve-tutarlari
- Muhasebetr, "2026 Demirbaş ve Amortisman Sınırı": https://www.muhasebetr.com/demirbas-amortisman-siniri
