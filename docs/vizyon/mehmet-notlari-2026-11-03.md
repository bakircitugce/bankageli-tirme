# Mehmet'in ürün notları

> Mehmet Işık, 3 Kasım 2026, 23:20. Olduğu gibi aktarıldı; düzeltme yapılmadı.
> Analizi: `analiz-2026-11-03.md`.

Bir mali müşavir bürosunu düşün. Bu büroda onlarca, belki yüzlerce firmanın (mükellefin) muhasebesi tutuluyor. Her ay bu firmalardan yüzlerce kâğıt geliyor: market fişleri, faturalar, banka dökümleri, yazar kasanın gün sonu raporları. Bugün bu kâğıtları ön muhasebeci denen kişiler tek tek eline alıyor, okuyor ve bilgisayara "şu para şuradan çıktı, buraya girdi" diye işliyor. Çok zaman alan, yorucu ve hataya açık bir iş.

Bizim yapacağımız program, bu ön muhasebecinin işini yapan akıllı bir yardımcı.

## Belgeyi okuyan göz

Firma sahibi bir fişin fotoğrafını çekip gönderiyor, ya da bir PDF fatura yüklüyor. Program, insanın okuduğu gibi o belgeyi okuyor: kimden alınmış, ne alınmış, ne kadar tutmuş, KDV'si ne kadar, nakit mi ödenmiş kartla mı. Eğri çekilmiş, buruşuk bir fotoğraf bile olsa düzeltip okumaya çalışıyor. Elektronik faturalarda işi daha kolay, çünkü onlar zaten bilgisayarın anladığı dilde geliyor ve okumaya gerek kalmıyor.

## Kaydı yapan el

Muhasebede her paranın bir "çekmecesi" var. Türkiye'de bu çekmecelerin numaraları herkes için aynı; buna Tek Düzen Hesap Planı deniyor. Kasadaki nakit 100 numaralı çekmecede, bankadaki para 102'de, kredi kartıyla yapılan ama henüz bankaya geçmemiş satışlar 108'de duruyor. Program her belgeyi okuduktan sonra parayı doğru çekmecelere yerleştiriyor.

Muhasebenin altın kuralı şu: bir çekmeceden çıkan para mutlaka başka bir çekmeceye girmeli, kayıp ya da fazlalık olmamalı. Program her kaydı yaptıktan sonra bu dengeyi kontrol ediyor; tutmuyorsa kaydı yapmıyor.

## Gün sonu raporu (Z raporu) örneği

Bir kafe akşam kasayı kapatınca yazar kasa bir rapor çıkarıyor: "Bugün 12.000 lira satış yaptın; 4.800'ü nakit, 7.200'ü kredi kartı." Program bu raporu okuyor ve nakiti kasaya, kredi kartıyla gelen kısmı "bankadan gelecek para" bölümüne yazıyor. Ertesi gün banka bu parayı hesaba yatırınca (komisyonunu kesip) program banka dökümünü görüyor ve parayı "gelecek para" bölümünden "bankadaki para" bölümüne taşıyor. Kesilen komisyonu da masraf olarak yazıyor.

## İşletmeyi tanıyan akıl

Aynı fatura iki farklı firma için farklı anlam taşıyabilir. Bir kırtasiyeci 100 kutu kalem aldığında bu satmak için aldığı maldır. Bir avukatlık bürosu aynı kalemleri aldığında bu bir masraftır. Program bunu ayırt etmek için firmanın ne iş yaptığına bakıyor. Devletin her meslek için verdiği bir kod var (NACE kodu). Program bu koda bakarak "bu firma kalem satıcısı, demek ki bu mal alışı" diye karar veriyor. Emin olamazsa mali müşavire soruyor, verilen cevabı da hatırlayıp bir dahaki sefere kendisi yapıyor.

## Yasal kuralları bilen dikkat

Şirket adına kullanılan özel otomobilin benzin masrafının tamamı vergiden düşülemiyor. Kanun %70'ini masraf saymana izin veriyor, %30'unu saymıyor. Program aracın plakasından bunun binek otomobil olduğunu anlıyor ve faturayı otomatik olarak bu oranda bölüyor.

## Yeni müşteri ya da satıcıyla karşılaşınca

Firmanın ilk defa alışveriş yaptığı biri varsa, program onun için kendiliğinden yeni bir hesap açıyor. Mevcut numaralandırma düzenini bozmadan, sıradaki numarayı veriyor.

## Belgeler kendiliğinden geliyor

Bugün çoğu fatura elektronik kesiliyor ve aracı şirketler (entegratörler) üzerinden geçiyor. Program bu şirketlere bağlanıp faturaları kendisi çekiyor; kimsenin bir şey yüklemesine gerek kalmıyor. Mali müşavir isterse firma adına fatura da kesebiliyor.

## Vergi beyannamelerini hazırlıyor

Her ay ve her üç ayda bir devlete "bu kadar KDV ödeyeceğim, bu kadar vergi ödeyeceğim" diye beyanname veriliyor. Program elindeki kayıtlardan bu beyannameleri hazırlıyor. Son kontrolü ve gönderme kararını yine mali müşavir veriyor.

## Firma sahibiyle konuşan asistan

Firma sahibi WhatsApp'tan "Bu ay ne kadar KDV ödeyeceğim?" diye yazıyor. Program kayıtlara bakıp hemen cevap veriyor; mali müşaviri aramasına gerek kalmıyor. Herkes yalnızca kendi firmasının bilgisini görebiliyor.

## Diğer işler

Program bunların dışında şunları da yapıyor:

* Firmanın sağlığını ölçmek: Bilançoya bakıp "kısa vadeli borçlarını ödeyecek gücü var mı, nakdi yetiyor mu" sorularını yanıtlıyor. Bir doktorun tahlil sonuçlarını yorumlaması gibi.
* Kim kime ne borçlu, takip etmek: Hem firmanın müşterilerinden alacakları hem de mali müşavirin firmalardan alacağı hizmet ücretleri izleniyor.
* Kanun değişikliklerini haber vermek: Vergi idaresi (GİB) ya da mali müşavirler birliği (TÜRMOB) yeni bir şey yayınladığında program bunu yakalıyor ve özetleyip haber veriyor.
* Başka programlara aktarmak: Bürolar Luca, Zirve, SAP gibi muhasebe programları kullanıyor. Bizim program yaptığı kayıtları bu programlara otomatik gönderiyor.

## En önemli ilke

Program önerir, mali müşavir onaylar. Sistem ne kadar akıllı olursa olsun, vergi konusunda yasal sorumluluk mali müşavirde. Bu yüzden program emin olmadığı her kaydı bir "onay bekleyenler" listesine koyuyor ve son sözü insana bırakıyor.

Kısacası, mali müşavirin yanına hiç yorulmayan, her kuralı bilen, gece gündüz çalışan bir ön muhasebeci ve asistan koyuyoruz.
