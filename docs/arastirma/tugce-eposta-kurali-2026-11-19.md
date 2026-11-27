# Tuğçe'nin e-postası: alış faturası, sabit kıymet ve KDV raporu (kaynak metin)

> Kaynak: Tuğçe'nin 19.11.2026 09:59 tarihli e-postası; Mehmet 19.11.2026 13:0x'te iletti ("çok önemli muhasebe kuralı").
> Metin olduğu gibi kaydedildi; yalnız e-posta başlığı (gönderen ve alıcı adresleri) yazılmadı. Yorum ve karşılaştırma ayrı dosyada:
> `tugce-eposta-kurali-analiz-2026-11-19.md`. Bu dosya değiştirilmez.

**Alış Faturalarının Otomatik Muhasebeleştirilmesi, Sabit Kıymet Değerlendirmesi ve KDV Raporlama Mekanizması**

## 1. Alış faturasının firma ve NACE koduna göre değerlendirilmesi

Bir alış faturası sisteme geldiğinde, faturanın nasıl muhasebeleştirileceğine karar verebilen bir mekanizma oluşturulması gerekiyor.

Buradaki temel ihtiyaç, aynı tür alışın bir firma için mal alışı niteliğinde olabilirken başka bir firma için gider niteliğinde
olabilmesidir.

Bu nedenle sistemin yalnızca faturadaki mal veya hizmet açıklamasına göre değil, aynı zamanda firmanın bağlı bulunduğu NACE kodu
veya kodlarını dikkate alarak değerlendirme yapması gerekiyor.

Örneğin sistem aşağıdaki mantıkla çalışabilmeli:

Alış faturası + fatura içeriği + firmanın NACE kodu/kodları → işlemin niteliğinin belirlenmesi → mal alışı / gider / sabit kıymet
vb. muhasebe sınıflandırmasının yapılması

Dolayısıyla firmanın faaliyet alanının sistem tarafından anlaşılması ve aynı alışın farklı mükelleflerde farklı muhasebe sonuçları
yaratabileceğinin dikkate alınması gerekiyor.

## 2. Sabit kıymet olup olmadığının otomatik değerlendirilmesi

Bir alış faturası geldiğinde sistemin, ilgili alışın sabit kıymet olup olmadığını da otomatik olarak değerlendirmesi gerekiyor.

Bu değerlendirmede temel olarak aşağıdaki bilgiler birlikte kullanılmalı:

1. Firmanın bağlı bulunduğu NACE kodu veya kodları
2. GİB tarafından yayımlanan amortisman oranları ve faydalı ömür listesi
3. VUK kapsamında sabit kıymet kriterleri
4. Faturanın ait olduğu yıl için geçerli amortismana tabi iktisadi kıymet tutar sınırı

GİB kaynağı: [Amortisman Oranları ve Faydalı Ömür Listesi](https://cdn.gib.gov.tr/api/gibportal-file/file/getFileResources?objectKey=arsiv/yedek/fileadmin/user_upload/Yararli_Bilgiler/amortisman_oranlari.pdf)

Sistem, faturadaki mal veya hizmeti yorumlayarak ve bunu firmanın faaliyet alanı ile birlikte değerlendirerek, gerekli koşullar
sağlanıyorsa sabit kıymet kaydı oluşturulmasını sağlayabilmeli.

Ancak bir alışın sabit kıymet olarak değerlendirilmesi yalnızca ürünün adına, tutarına veya amortisman listesinde bulunmasına bağlı
olmamalıdır.

## 3. VUK açısından sabit kıymet değerlendirmesi

Bir alışın sabit kıymet olması için belirli şartlar bulunmaktadır.

VUK açısından bir alışın sabit kıymet olarak değerlendirilmesinde temel referans 213 sayılı Vergi Usul Kanunu'nun özellikle 262,
269, 272 ve 313. maddeleridir.

Güncel kanun metnine [Mevzuat Bilgi Sistemi](https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=213&MevzuatTur=1&MevzuatTertip=4)
üzerinden ulaşılabilir.

Mevzuat Bilgi Sistemi'nde Resmî Gazete'de yayımlanan kanunlar, Cumhurbaşkanlığı kararnameleri, yönetmelikler, tebliğler ve diğer
düzenleyici idari işlemler tek metin haline getirilerek güncel olarak yayımlanmaktadır.

Pratikte Fixed Asset / capitalization kontrollerinde kullanılabilecek yaklaşım aşağıdaki şekilde kurgulanabilir.

**VUK'a göre temel şartlar**

| Kriter | VUK açısından değerlendirme |
|---|---|
| 1. İşletmede kullanılmalı | Kıymet işletmenin faaliyetlerinde kullanılmak üzere edinilmiş olmalıdır. |
| 2. Kullanım süresi 1 yıldan fazla olmalı | VUK 313'ün en temel kriterlerinden biridir. Bir yıldan fazla kullanılması beklenmeyen kıymet normalde amortismana tabi sabit kıymet niteliğinde değildir. |
| 3. Yıpranma, aşınma veya kıymetten düşmeye maruz olmalı | Makine, ekipman, demirbaş, taşıt vb. kıymetlerin amortismana tabi olmasının temel koşullarındandır. |
| 4. İşletmenin envanterine dahil olmalı | İşletmeye ait ve envantere dahil edilmiş olması gerekir. |
| 5. Sabit kıymet niteliğinde olmalı | Gayrimenkul, makine, tesisat, taşıt, gayrimaddi haklar, alet, edevat, mefruşat ve demirbaş gibi VUK 313 kapsamındaki kıymetlerden olması gerekir. |
| 6. Kullanıma hazır hale gelmiş olmalı | Tamamlanmamış yatırım ile kullanıma hazır hale gelmiş sabit kıymeti ayırmak gerekir. Devam eden yatırım henüz amortismana başlanacak aşamada değildir. |
| 7. Maliyet bedeli doğru belirlenmeli | Aktifleştirilecek değer yalnızca faturadaki çıplak satın alma bedeli olmayabilir. VUK 262 çerçevesinde kıymetin edinilmesi veya değerinin artırılmasıyla doğrudan bağlantılı bazı giderler maliyet bedeline dahil edilir. |

İlgili kaynaklar:

- [Amortisman ve Sabit Kıymet Kayıtları](https://hanifiyazar.com.tr/amortisman-ve-sabit-kiymet-kayitlari)
- [VUK 313 kapsamında amortisman ve aktifleştirme](https://hukukcularevi.com/amortisman-kabul-edilmeyen-giderler-aktiflestirme-ortulu-sermaye-vuk-313/)
- [Mevzuat Dergisi](https://www.mevzuatdergisi.com/2006/08a/01.htm)

## 4. Amortismana tabi iktisadi kıymet tutar sınırı

Amortismana tabi iktisadi kıymetler için uygulanan tutar sınırı her yıl değişmektedir.

Bu nedenle sistemin sabit bir parasal tutara göre değil, faturanın ait olduğu yıl için geçerli VUK tutar sınırını dikkate alarak
değerlendirme yapması gerekir.

Önceki yıllara ilişkin tutarlar:

- 2026: 12.000 TL, KDV hariç
- 2025: 9.900 TL
- 2024: 6.900 TL
- 2023: 4.400 TL
- 2022: 2.000 TL

Dolayısıyla 2026 yılı için 12.000 TL KDV hariç tutarı, sabit kıymet değerlendirmesinde dikkate alınması gereken parasal sınırdır.

Sistem açısından bu tutar sabit bir parametre olarak tanımlanmamalı, her yıl güncellenebilecek bir VUK parametresi olarak
tutulmalıdır.

Bu sayede sistem fatura tarihini okuyarak otomatik olarak ilgili yıl için geçerli tutar sınırını belirleyebilir.

Önerilen kontrol:

Fatura tarihi → İlgili yılın VUK tutar sınırı → KDV hariç alış bedeli ile karşılaştırma → Diğer VUK sabit kıymet kriterlerinin
kontrolü → Gider / Sabit Kıymet değerlendirmesi

## 5. En kritik nokta: Parasal sınır tek başına belirleyici değildir

Burada uygulamada sık yapılan bir hataya özellikle dikkat edilmesi gerekir.

Bir ürünün bedelinin VUK'taki amortisman sınırının üzerinde olması tek başına onu sabit kıymet yapmaz.

**Örnek 1** — 100.000 TL değerinde ve 6 ay kullanılacak özel bir aparat. Tutar 2026 yılı için geçerli 12.000 TL sınırının üzerinde
olmasına rağmen, "bir yıldan fazla kullanılma" şartı sağlanmıyorsa VUK 313 açısından amortismana tabi iktisadi kıymet
değerlendirmesi sorunlu olur.

**Örnek 2** — Uzun yıllar kullanılan ancak VUK'un ilgili yıl için belirlediği doğrudan gider yazma haddinin altında kalan küçük bir
demirbaş. Ekonomik olarak sabit kıymet karakterinde olabilir. Ancak VUK 313 küçük tutarlı alet, edevat, mefruşat ve demirbaşlar için
doğrudan gider yazma imkânı tanır.

Dolayısıyla sistem "Tutar > 12.000 TL → Sabit kıymettir" şeklinde basit bir karar vermemelidir.

Bunun yerine tutar kontrolü, diğer VUK şartlarıyla birlikte değerlendirilmelidir.

## 6. Sistemde kullanılabilecek sabit kıymet karar ağacı

Bir fatura incelenirken sistem sırasıyla aşağıdaki soruları değerlendirebilir:

1. Somut bir iktisadi kıymet veya hak elde edilmiş mi? ↓ Evet
2. İşletmenin faaliyetinde kullanılacak mı? ↓ Evet
3. Kullanım ömrü 1 yıldan fazla mı? ↓ Evet
4. Yıpranma, aşınma veya değer kaybına tabi mi? ↓ Evet
5. Tek başına veya fonksiyonel bir bütünün parçası olarak kullanılabilir bir sabit kıymet niteliğinde mi? ↓ Evet
6. Kullanıma hazır hale gelmiş mi? ↓ Evet
7. Fatura tarihinin ait olduğu yıl için geçerli VUK parasal sınırı nedir? Örneğin 2026 yılı için: 12.000 TL, KDV hariç ↓ KDV hariç
   tutar ilgili yıl sınırıyla karşılaştırılır. ↓

➡️ Tüm kriterler birlikte değerlendirilerek sabit kıymet olarak aktifleştirme veya giderleştirme yönünde karar verilir.

Ardından VUK 262 kapsamında hangi maliyetlerin asset değerine dahil edileceği ve VUK amortisman listesine göre faydalı ömür /
amortisman oranı belirlenir.

VUK 269 kapsamında tesisat, makineler, gemiler, taşıtlar ve gayrimaddi haklar da gayrimenkuller gibi değerlenen iktisadi kıymetler
arasındadır.

## 7. Özellikle mühendislik alımlarında yapılması gereken kontrol

Özellikle fabrikada alınan load cell, scanner, pompa, kontrol paneli, motor, sensör, RF ünitesi gibi ürünlerde sadece "1 yıldan uzun
kullanılacak + tutarı yüksek" diyerek otomatik capitalization yapılmamalıdır.

Önce şu kritik soru sorulmalıdır:

Bu parça bağımsız bir varlık mı, mevcut makinenin normal bakım / yedek parçası mı, yoksa mevcut makinenin değerini veya faydalı
ömrünü artıran bir yatırım mı?

Çünkü mevcut bir makinenin normal bakım-onarım / yedek parça gideri ile mevcut kıymetin değerini artıran veya ömrünü uzatan bir
harcamanın muhasebeleştirilmesi aynı değildir.

Kiralanan gayrimenkullerde yapılan değer artırıcı harcamalarda ise VUK 272 kapsamında özel maliyet değerlendirmesi ayrıca gündeme
gelir.

## 8. Sabit kıymet değerlendirmesinde kullanılabilecek temel formül

Capitalization kontrolleri açısından en pratik VUK formülü şu şekilde özetlenebilir:

İlgili yılın parasal sınırı + 1 yıldan fazla kullanım + işletmede kullanım + envantere dahil olma + yıpranma / değer kaybı +
iktisadi kıymet niteliği + doğru maliyet bedeli + mevcut varlığa ilişkin gider / iyileştirme ayrımı = VUK sabit kıymet
değerlendirmesi

Özellikle yedek parça, bakım gideri, proje gideri ve mevcut asset'e yapılan iyileştirmelerde, mevcut varlığa ilişkin gider /
iyileştirme ayrımı genellikle kararın en kritik kısmıdır.

## 9. NACE kodu ile muhasebe karar mekanizması

Sistemin sabit kıymet kontrolünün yanında, firmanın faaliyet alanını da dikkate alan bir muhasebe karar mekanizmasına sahip olması
gerekiyor.

Çünkü: bir alış faturası bir firma için mal alışı iken başka bir firma için gider olabilir.

Bu nedenle sistemin firmanın bağlı bulunduğu NACE kodu veya kodlarını algılaması ve alışın niteliğini bu faaliyet alanıyla
ilişkilendirerek karar vermesi gerekiyor.

Önerilen karar yapısı:

Fatura içeriği ↓ Firma / Mükellef bilgisi ↓ Firmanın NACE kodu veya kodları ↓ Alışın firmanın faaliyet konusu içerisindeki niteliği
↓ Mal alışı / gider / yatırım / sabit kıymet ayrımı ↓ Sabit kıymet ihtimali varsa VUK 262, 269, 272 ve 313 kontrolleri ↓ Fatura
tarihine göre ilgili yılın parasal sınırının kontrol edilmesi ↓ GİB amortisman listesinden uygun faydalı ömür ve amortisman oranının
belirlenmesi ↓ Uygun muhasebe kaydının oluşturulması

Bu sayede sistem faturadaki ürünün yalnızca ne olduğuna değil, hangi mükellef tarafından, hangi faaliyet kapsamında ve hangi yılda
satın alındığına da bakarak karar verebilir.

## 10. Ay sonu KDV durumunun otomatik raporlanması

Sistemde ayrıca ay sonu KDV raporlama mekanizması bulunması gerekiyor.

İlgili ay sonuna gelindiğinde sistem:

1. Her bir mükellefin ilgili aya ait güncel KDV durumunu belirlemeli,
2. Mükellef bazında durumu raporlamalı,
3. Her bir mükellef için ilgili raporu mali müşavire iletmek üzere mail veya mailler hazırlamalıdır.

Dolayısıyla bu süreç yalnızca fatura muhasebeleştirmesi ile sınırlı olmamalı, dönem sonunda ortaya çıkan güncel KDV durumunun
mükellef bazında takip ve raporlanmasını da kapsamalıdır.

## 11. Genel olarak kurulması beklenen yapı

Sistem üç temel karar ve kontrol mekanizmasını bir araya getirmelidir:

**1. Fatura muhasebeleştirme** — Fatura + Firma + NACE kodu/kodları → Mal alışı / gider / diğer muhasebe sınıflandırması

**2. Sabit kıymet değerlendirmesi** — Fatura + NACE kodu + fatura tarihi + ilgili yılın VUK parasal sınırı + VUK kriterleri + GİB
amortisman listesi → Expense / Fixed Asset / mevcut asset'e iyileştirme-bakım ayrımı → Faydalı ömür ve amortisman oranı → Sabit
kıymet kaydı

**3. Ay sonu KDV raporlaması** — Mükellef + ilgili dönem işlemleri + güncel KDV durumu → Mükellef bazında rapor → Mali müşavire
gönderilecek mail / mail taslakları

**Nihai hedef**

Böylece kurulacak yapı yalnızca faturayı okuyup muhasebe hesabı öneren bir sistem değil;

- mükellefin faaliyet alanını NACE kodu üzerinden dikkate alan,
- aynı alışın farklı firmalarda mal alışı veya gider olabileceğini ayırt edebilen,
- fatura tarihine göre ilgili yılın VUK parasal sınırını otomatik belirleyen,
- 2026 yılı için 12.000 TL KDV hariç sınırını dikkate alan,
- parasal sınırı tek başına sabit kıymet kriteri olarak kullanmayan,
- VUK 262, 269, 272 ve 313 kapsamındaki şartları değerlendiren,
- GİB amortisman listesinden faydalı ömür ve amortisman oranını belirleyen,
- bakım / yedek parça ile değer artırıcı yatırımı ayırabilen,
- uygun olduğunda sabit kıymet kaydını oluşturabilen,
- ve ay sonunda her mükellefin güncel KDV durumunu mali müşavire raporlayan

bütünleşik bir muhasebe ve vergi karar mekanizması haline gelmelidir.
