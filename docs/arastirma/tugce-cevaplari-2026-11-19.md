# Tuğçe'nin 19.11.2026 cevapları ve gerçek veriyle karşılaştırma

> 19.11.2026 · Claude Fable 5.2 · Kaynak: Mehmet'in ilettiği WhatsApp ekran görüntüleri (09:09–10:04) ve aynı gün gelen mizan.
> Cevaplar üç kişiden: Tuğçe, bir şirket muhasebecisi ve bir mali müşavir (aşağıda "muhasebeci" ve "müşavir"). Kişi, firma adı,
> IBAN ve tutar yazılmadı (kural 6). Sayılar örnek paketin defterinden (995 fiş, 01.07–30.09.2026) ve faturalarından (192 tekil
> fatura: 73 gelen, 119 giden). Her sayının betiği ve çıktısı gerçek verinin yanında, depo dışında:
> `veri/gercek/tugce-2026-11-19/olcum/` (betikler yalnız hesap kodu ve sayı yazdırır; ad, açıklama, tutar yazdırmaz).
> "Çok önemli muhasebe kuralı" e-postayla gelecek; bu notta YOK. Uygulama sırası o geldikten sonra kesinleşir.

## 1 · Sorular, cevaplar, bugünkü durum

| # | Soru | Cevap | Constat bugün | Sonuç |
|---|---|---|---|---|
| 1 | Z raporunda nakit, kart, yemek kartı hesapları | Önerimiz doğru (nakit 100, kart 108, yemek kartı 108); müşavir "doğru" dedi | Aynı | Değişiklik yok |
| 2 | Z'deki faturalı satışlar toplamın içinde mi (çift satış) | Risk gerçek. Müşavir: mükellefleri "sınırın altında fiş, üstünde fatura" diye uyarıyorlar ama uymayan çok; tek tek ayıracak zaman yok | Uyarı yok | **Yeni iş:** aynı gün Z raporu ve satış faturası varsa çift satış uyarısı |
| 3 | Alış fişinde gider hesabı; kartla ödenen fişin karşı hesabı | Giderin niteliğine ve işletmenin yapısına göre. Mal / üretim firmalarında giderler 770; hizmet sektöründe işle ilgili giderler 740, genel giderler 770. "NACE'den akıllı kurgu güzel olur." Firmanın kendi kartıyla ödeme: 309 | Tanınmayan kalemde varsayılan: ticaret NACE'sinde 153, ötekilerde 770 (7/B'de 794); hizmet sektörü için 740 ayrımı yok | Alış fişi işinde (T-21 b) kullanılacak; e-faturada hizmet sektörü için 740 ayrımı iyileştirme adayı |
| 4 | Fotoğraflar nasıl gelecek | İki türlü de olur; genelde o ayın Z raporları toplu gelir. Her güne ayrı Z çıktığı için ayrı ayrı işleniyor; toplu işlense de sorun olmaz | Çoklu fotoğraf yüklenir; çok sayfalı PDF'in yalnız ilk sayfası okunur (`zraporu/api.py`) | **Yeni iş:** çok sayfalı PDF'te her sayfa ayrı Z |
| 5 | Dövizli faturada KDV ve tevkifat | "Faturadaki kur zaten TL matrahı verir"; genelde faturada TL karşılığı da olur | Fatura tutarı × kur (cari sabit, fark matraha) | **Düzeltme:** büronun fişini kuruşu kuruşuna veren yol bulundu (§3) |
| 6 | Faturada kur yoksa; dövizli cari | Fatura tarihinden bir gün önceki TCMB döviz alış kuru (genel uygulama). Mali müşavirlerde dövizli cari takibi olmaz; firmalarda olur | Kur yoksa öneri "uygulanamaz" | **Yeni iş + karar:** kur girişi (elle; TCMB'den getirme internet ister) |
| 7 | Önceki yıla ait geç gelen fatura | Tuğçe (18.11) ve müşavir aynı: aynı yıl → normal; izleyen yıl → gider 689, KDV indirilir (191); izleyen yıldan sonra → gider de KDV de 689. Muhasebeci önce "KDV indirilmez" dedi, sonra bir yapay zekâ çıktısına dayanarak "beş yıl" diye düzeltti | Yalnız uyarı (`onceki_yil_faturasi`) | **Yeni iş:** kural programa işlenir. "Beş yıl" resmî metne göre YANLIŞ (§2) |
| 8 | Luca denemesi | Sorulmadı (Mehmet: en son) | — | — |
| 9 | Örnek dosyalar | Örnek paketteki firmanın 30.09.2026 mizanı geldi (pakette mizan yoktu: bu firmanın ilk mizanı). "Hesap planı" adıyla paylaşılan dosya aynı gün 11:52'de geldi: aynı firmanın **bütün hesapları taşıyan mizanı** çıktı. Taranmış ekstre gelmedi | — | İlk mizanda yalnız bakiyeli hesaplar var, plan eksik; ikinci dosya eksiksiz ve bugünkü okuyucuyla okunuyor (§5) |
| ek | Tevkifat hesabı | "391 değil; 360 ve kırılımı. Her tevkifat kodu için ayrı kırılım — Luca'dan çekerken oraya da tanımlamak için." Luca'nın KDV-2 tablosunda her tevkifat kodu kendi matrah hesabına ve kendi 360 kırılımına bağlı | 360'ta adı "tevkif / kdv" geçen en çok kullanılan kırılım; KDV tek satır | **Düzeltme** (§4; defterle ve ölçümle doğrulandı) |
| ek | Başka program | "Netsis'i de ekleyebilir miyiz" (Mehmet "Zirve, Mikro, Logo, ETA da olacak" deyince) | Yalnız Luca | K-32'yi etkiler: Mehmet'in kararı |

## 2 · Geç gelen faturada KDV süresi: resmî metin

Çelişki: müşavir ve Tuğçe "izleyen yılın sonuna kadar" diyor; muhasebecinin paylaştığı ekran görüntüsü "takip eden beşinci takvim
yılı" diyor. Resmî metin (3065 sayılı Kanun, mevzuat.gov.tr'nin birleştirilmiş PDF'i, 19.11.2026'da indirilip okundu) madde 29/3:
"İndirim hakkı vergiyi doğuran olayın vuku bulduğu takvim yılını takip eden takvim yılı aşılmamak şartıyla, ilgili vesikaların
kanuni defterlere kaydedildiği vergilendirme döneminde kullanılabilir." ("takvim yılını takip eden" ibaresi 7104 sayılı Kanunla,
1.1.2019'dan beri.) "Beş takvim yılı" başka bir hükümdür: 7524 sayılı Kanunla (2024) gelen, indirim yoluyla giderilemeyen KDV'ye
beş yıl sınırı (yürürlük 1.1.2030; ikincil kaynaklara göre madde 30). Sonuç: müşavir ve Tuğçe haklı.

Programa işlenecek kural (öneri; karar müşavirin, altın kural): fiş yılı = belge yılı → normal; fiş yılı = belge yılı + 1 → gider
satırı 689'a, KDV 191'e; fiş yılı ≥ belge yılı + 2 → gider de KDV de 689'a. Açık nokta: mal (150 / 153) ve demirbaş (255) alışında
gider satırı yok — kural yalnız gider satırına mı uygulanır? Tuğçe'ye sorulacak.

## 3 · Dövizli faturada büronun yöntemi (ölçüldü, tek örnek)

Örnek paketteki tek dövizli fatura (tevkifatlı alış, KDV %20, tevkifat 5/10) için altı hesap yolu büronun defterdeki fişiyle
satır satır karşılaştırıldı (`doviz_yontem_1119.py`; yalnız farklar yazdırılır):

| Yol | Cari | KDV | Tevkifat | Matrah |
|---|---|---|---|---|
| A — bugünkü Constat (her tutar × kur, fark matraha) | 0 | +4 | −22 | −26 kuruş |
| B — TL matrah = matrah × kur; KDV ve tevkifat oranla | +24 | +4 | +2 | +22 |
| **D — cari = ödenecek × kur; matrah = cari ÷ (1 + oran × (1 − tevkifat oranı)); KDV = matrah × oran; tevkifat = KDV × tevkifat oranı** | **0** | **0** | **0** | **0** |

Büronun fişinde KDV = matrah × oran ve tevkifat = KDV × oran kuruşu kuruşuna tutuyor; yani büro ödenecek tutarın TL karşılığından
geriye, kendi içinde tutarlı bir TL seti kuruyor. 🔴 Tek örnek: kanıt, ispat değil. Çok oranlı faturada bu formül doğrudan
uygulanamaz (oran başına ayrıştırma gerekir); o durumda bugünkü yol kalır ve nedeni yazılır.

## 4 · Tevkifat: defter ne gösteriyor

Tevkifatlı alış fişi 19 (hepsinin kalıbı aynı):
- borç: matrah hesabı (tevkifat türüne göre farklı gider / maliyet alt hesabı),
- borç: indirilecek KDV'nin **tevkif edilmeyen** kısmı → "yurtiçi tevkifatsız alımlar" grubundaki oran hesabı (191.108.20),
- borç: indirilecek KDV'nin **tevkif edilen** kısmı → "sorumlu sıfatıyla alımlar" grubundaki oran hesabı (191.109.20),
- alacak: satıcının carisi (320),
- alacak: 360'ın **tevkifat oranına göre** kırılımı: 5/10 → 360.01.008 (16 fiş), 3/10 → 360.01.010 (3 fiş). Luca'nın KDV-2 ekran
  görüntüsünde 7/10 için de ayrı kırılım görünüyor (360.01.011; ekran görüntüsünden okundu, defterde ve bu firmanın tam mizanında
  yok — ekran başka bir mükellefin olabilir).

**Matrah hesabı da tevkifat koduna bağlı** (tam mizandaki hesap adlarından, §5): büro matrah hesabının adına tevkifat kodunu yazmış
— kod 627'nin (5/10) hesabı 740.01.001, kod 625'in (3/10) hesabı 770.01.027; defterdeki 19 fişte de öyle (16 + 3). Aşağıdaki
ölçümde ana hesabı tutmayan üç faturanın ikisi bu yüzden: program ana hesabı kalem yazısından ya da varsayılandan seçti, büro
tevkifat kodunun hesabına yazdı. Üçüncüsünde büro tutarı iki hesaba böldü (tevkifata giren kısım tevkifat hesabına, kalanı mal
hesabına; defterde böyle 6 fiş var). Yani büronun tablosu "tevkifat kodu → matrah hesabı + 360 kırılımı"; Luca'nın KDV-2 tablosu
da tam bu. Tevkifat faturada kalem kalem uygulanır: bölme için kalem düzeyindeki tevkifat bilgisine bakmak gerekir.

191'in grup numaraları (108, 109) KDV beyannamesindeki indirim satırlarının kodlarıyla aynı görünüyor (108 yurtiçi alımlar, 109
sorumlu sıfatıyla ödenen; hesap adları da öyle — çıkarım, Tuğçe'ye teyit ettirilecek); 360 kırılımları KDV-2'nin tevkifat kodlarına
bağlı (müşavirin sözü ve Luca ekranı). Büro kırılımı beyanname tabloları programdan kendiliğinden dolsun diye kuruyor; yanlış
kırılıma yazılan kayıt beyannameye yanlış satırdan girer.

Constat bugün (kod: `oneri/motor.py` `_gelen`, `plan_secici.tevkifat_hesabi`): KDV'yi tek satırda, oranına göre en çok kullanılan
191 alt hesabına yazıyor; 360'ta adı "tevkif / kdv" geçen en çok kullanılan kırılımı seçiyor (orana bakmıyor).

Ölçüm (`tugce_1119_dogrula.py`): paketteki 7 tevkifatlı gelen fatura (e-fatura tevkifat kodu 627 [5/10]: 5, 625 [3/10]: 2) bugünkü
motorla önerildi, büronun aynı faturaya yazdığı fişle karşılaştırıldı. Plan defterdeki hesaplardan kuruldu (motor için en iyi durum),
cari ve alış geçmişi bütün defterden:

| Ölçü | Sonuç |
|---|---|
| KDV iki satıra bölünmüş (191.108 + 191.109) | 0 / 7 — tamamı tek satırda 191.108.20'ye |
| 360 kırılımı doğru | 5 / 7 — 3/10'luk iki faturada da 5/10'un kırılımı seçildi |
| KDV ve tevkifat tutarı doğru | 6 / 7 — tutmayan, dövizli fatura (§3) |
| Cari doğru | 7 / 7 |
| Ana hesap doğru | 4 / 7 (tevkifatla ilgisiz: biri başka gider alt hesabı, biri iki hesaba bölünmüş alış, biri varsayılan hesap) |
| Fiş bütünüyle büronunkiyle aynı | 0 / 7 |

Plan olarak yalnız yeni mizan verilince (§5) durum ağırlaşıyor: o mizanda 191 hiç yok (KDV "191" üst hesabına, "yeni hesap" diye
düşüyor) ve 3/10'un kırılımı (360.01.010) da yok — orana bakan bir seçim bile onu bulamazdı.

Satış tarafı: mizanda tevkifat oranına göre ayrı satış hesapları (600.01.009 7/10 ve 600.01.011 4/10 tevkifatlı yurtiçi
satışlar), aynı oranlara ayrı hesaplanan KDV kırılımları (391.01.009 ve 391.01.011; tam mizanda görüldü), "tevkifatlı KDV
alacağı" (136) ve "tevkifatlardan doğan diğer KDV" (392) var; ama defterin bu üç ayında tevkifatlı satış fişi YOK (pakette
tevkifatlı satış faturası da yok). Kalıp bilinmiyor: Tuğçe'ye sorulacak ya da yılın ilk altı ayının defteri istenecek. Constat
bugün (kod: `_giden`) tevkifatlı satışta alıcıyı ödenecek tutarla borçlandırıyor, satışı KDV oranının en çok kullanılan 600 alt
hesabına yazıyor (tevkifatlı satış hesabını ayırmıyor) ve hesaplanan KDV'den tevkifatı düşüyor; gerçek belgeyle hiç sınanmadı.

Düzeltmenin kuralı (öneri): tevkifatlı alışta 360 kırılımı tevkifat oranına göre (ad ya da geçmiş defter); KDV iki satıra bölünür
(tevkif edilen kısım "sorumlu sıfatıyla" hesabına); matrah hesabı o 360 kırılımıyla geçmiş defterde birlikte kullanılan hesap; o
oranın kırılımı planda yoksa üst hesaba "yeni hesap" uyarısıyla düşer. Aynı ölçüm tam mizanla yinelendi (`tam_dogrula_cikti.txt`):
sonuç aynı (0 / 7, 5 / 7) — eksik olan plan değil, kural.

## 5 · Yeni mizan (30.09.2026) ne gösteriyor

- Programın okuyucusu açtı: 297 hesap, 210 yaprak, borç = alacak tutuyor; 4 banka hesabı, 88 alıcı, 44 satıcı carisi.
- **Örnek paketin firması; o firmanın ilk mizanı** (pakette mizan yoktu, önceki ölçümlerde plan defterden kurulmuştu). Kanıt: defterle
  ortak 42 alıcı ve 9 satıcı kodunun hepsinde hesap adı aynı.
- 🔴 **Yalnız bakiyesi olan hesaplar listelenmiş.** Sınıf ve grup satırlarının toplamı listelenen hesapların toplamından büyük (üç
  haneli hesapların toplamı sınıf toplamının %74'ü): bakiyesi sıfırlanan hesaplar satır olarak yok. Program bunu "toplamlar
  tutarsız" diye işaretliyor ama nedenini söylemiyor.
- 🔴 **Eksikliğin ölçüsü** (`tugce_1119_dogrula.py`): defterin üç ayında satır yazılan 351 hesabın yalnız 72'si mizanda, 279'u yok —
  183 alıcı, 57 satıcı, 14 gider alt hesabı (770), 4 indirilecek KDV (191), 4 banka kredisi (300), 3 ticari mal (153), 2 hesaplanan
  KDV (391), 2 vergi kırılımı (360; biri 3/10 tevkifat), 2 verilen çek (103) ve birer tane 108, 131, 196, 309, 331, 740, 760, 780.
- **Cari önerisine etkisi** (`tugce_1119_dogrula_b.py`; büronun fişine bağlanan 184 fatura — 67 gelen, 117 giden; büronun kullandığı
  cari kodu ↔ önerilen). Geçmiş, faturanın kendi fişini de içeriyor (zaman ayrımı yok): defterli satırlar üst sınırdır.

  | Programın elinde ne var | Cari doğru | Var olan cariye "yeni" dedi | Yanlış cari |
  |---|---|---|---|
  | Yalnız bu mizan | 43 (%23) | 130 | 11 (10'u "benzer" uyarılı) |
  | Bu mizan + geçmiş yevmiye defteri | 178 (%97) | 5 | 1 |
  | Defterdeki hesaplardan kurulan plan + geçmiş defter | 182 (%99) | 0 | 2 |

  Bakiyeli mizanla tek başına çalışılmaz. Geçmiş defter yüklenince cari tarafı kurtuluyor (T-20), ama KDV, tevkifat ve gider
  hesapları eksik kalıyor (§4).
- 🔴 **Yeni cari kodu hatası** (bu mizanla ortaya çıktı; uydurma planla doğrulandı, `yeni_kod_dene.py`). Cariler tek bir ara grubun
  altındaysa (120.01.001, 120.01.002 …) program yeni cariye kodu yanlış basamakta öneriyor: 120.01.004 yerine 120.004
  (`plan_secici.yeni_cari_kodu`, "düz" düzen). İki basamaklı düzende (120.001) doğru; harf gruplu düzen ayrı yoldan gidiyor,
  etkilenmiyor. Bu düzen için test yoktu.
- 🔴 **İkinci hata: iki farklı yeni cariye aynı kod** (uydurma veriyle doğrulandı, aynı betik). Sıradaki numara yalnız plandan
  hesaplanıyor; programın az önce önerdiği ya da müşavirin onayladığı yeni kod sayılmıyor (onayda eşleme yazılıyor ama plan
  güncellenmiyor, `onay/karar.py` `_ogret`; onayda "bu kod başka cariye verilmiş" kontrolü de yok). Birinci yeni cari onaylandıktan
  sonra gelen farklı bir yeni cari yine aynı kodu alıyor; aynı anda yüklenen faturalardaki bütün yeni cariler de aynı kodu
  (gerçek ölçümde "yeni" denen bütün alıcılara tek kod önerildi).
- 🔴 **Yeni kodda çakışma riski.** Basamak düzelse de "en büyük numara + 1" bakiyeli mizanda güvenli değil: mizandaki en büyük alıcı
  numarasından büyük numaralı 58 alıcı defterde (yani muhasebe programında) zaten var. O aralıktan önerilen kod başka bir cariye
  denk gelebilir; müşavir onayda fark etmezse kayıt aktarımda yanlış cariye yazılır ve program bunu yakalayamaz (sessiz hata).
  Program sıradaki boş kodu ancak tam hesap planıyla bilir; bilmiyorsa numara uydurmamalı.
- Okuyucunun üç küçük eksiği: işletme adını okuyamadı (ikinci satırda, etiketsiz); bitiş tarihini mali yıl sonu aldı ("Tarih
  Aralığı" satırındaki 30.09 yerine); "GENEL TOPLAM :" satırını toplam satırı olarak tanımadı.
- Düzen bilgisi: satış hesapları KDV ve tevkifat oranına göre; satıştan iade için oranlı 610 kırılımı; çekler ay ay alt hesapta
  (101 / 103); 689'da kanunen kabul edilmeyen kalemler (özel iletişim vergisi, finansman gider kısıtlaması); cariler düz sıra.

### Tam mizan (aynı gün 11:52'de geldi; dosyanın adı "hesap planı")

Sohbette "hesap planı" diye paylaşılan dosya, aynı firmanın **bütün hesapları taşıyan mizanı** çıktı (`hesap_plani_bak.py`,
`mizan_bak_tam_cikti.txt`):

- Bugünkü mizan okuyucusu hiçbir değişiklik olmadan okudu: 929 hesap (787 yaprak), toplamlar iki yoldan tutuyor, işletme adı ve
  genel toplam satırı okundu, maliyet düzeni 7/A, 4 banka ve 1 POS hesabı, 466 alıcı, 163 satıcı. Tarih aralığı 01.01–31.12.2026
  (yıl başından bugüne).
- Defterde kullanılan 351 hesabın 351'i var ve adları birebir aynı; bakiyeli mizandaki 297 hesabın da hepsi var. Aynı firma, aynı
  plan, eksiksiz hâli.
- Yine de "bütün hesap planı" değil: yalnız dönemde hareket gören hesaplar (alıcı numaraları 1272'ye çıkıyor, listede 466 alıcı
  var). Sıradaki boş numara için bu yeter (en büyük numara belli); ama mizan yüklendikten sonra muhasebe programında açılan
  carileri program yine bilemez.
- Cari önerisi dört durumda (184 fatura; `tugce_1119_dogrula_b_cikti.txt`, `tam_dogrula_b_cikti.txt`):

  | Programın elinde ne var | Cari doğru | Var olan cariye "yeni" dedi | Yanlış cari |
  |---|---|---|---|
  | Yalnız bakiyeli mizan | 43 (%23) | 130 | 11 |
  | Bakiyeli mizan + geçmiş defter | 178 (%97) | 5 | 1 |
  | Yalnız tam mizan | 130 (%71) | 50 | 4 |
  | Tam mizan + geçmiş defter | 182 (%99) | 0 | 2 |

  Tam mizan tek başına da yetmiyor: 50 faturada faturadaki unvan plandaki hesap adına benzemiyor. İkisi birlikte %99.

Sonuç (K-34): (a) mizan bütün hesaplarla istenir — bugünkü okuyucu okuyor, ayrı bir hesap planı okuyucusu gerekmedi; (b) plan
geçmiş defterde görülen hesaplarla kendiliğinden tamamlanır — defterde kod ve ad zaten var, müşaviri uğraştırmaz (279 eksik hesabın
hepsi defterde); (c) bakiyeli mizan yüklenince açık uyarı: "bu mizanda yalnız bakiyesi olan hesaplar var; mizanı bütün hesaplarla
yeniden alın ya da geçmiş defteri de yükleyin".

## 6 · Defterden çıkan öteki bulgular

- **İade:** satıştan iade 3 fiş — borç 610 (oranlı kırılım) + ayrı "satış iadesi indirilecek KDV" hesabı (191.01.001), alacak
  alıcı. Alıştan iade 8 fiş — alacak mal hesabının ayrı kırılımı (153.01.006) + "ilave edilecek KDV" (391.01.006); borç 7'sinde
  satıcı (320), 1'inde alıcı carisi (120: karşı taraf alıcı olarak izleniyor). K-30 a'daki "Tuğçe'ye hesap sorusu" bu büro için
  cevaplandı: kalıp ve hesaplar geçmiş defterden öğrenilir. (Aynı KDV hesapları ay sonu KDV mahsup fişlerinde de geçer: 3 fiş.)
- **KDV dışı vergiler** (`tugce_1119_dogrula_b.py`): gelen 73 faturanın 3'ünde var. Büro özel iletişim vergisini 689'un kendi
  kırılımına ayrı satır yazıyor: fişe bağlanan faturada 689 tutarı tam olarak özel iletişim vergisi (e-fatura vergi kodu 4081);
  aynı faturadaki yıllık kullanım ücreti (8006) ve başka bir faturadaki elektrik tüketim vergisi (4071) gidere dahil. Defterde
  689.01.003 geçen 6 fişin 2'si paketteki bir e-faturaya bağlanıyor (ötekilerin belgesi pakette yok). Constat bugün KDV dışı
  verginin hepsini ana gider / mal satırına ekliyor (`diger_vergi_maliyete`): özel iletişim vergisi için düzeltme adayı.
  Dayanak: 6802 sayılı Gider Vergileri Kanunu, özel iletişim vergisi maddesi (md. 39) — resmî metinden okundu (mevzuat.gov.tr
  PDF'i, 19.11.2026): "Bu vergi, katma değer vergisi matrahına dahil edilmez, gelir ve kurumlar vergisi uygulamasında gider
  kaydedilmez ve hiçbir vergiden mahsup edilmez." Küçük not: `efatura/kodlar.py` 4081'e "Telsiz ücreti" diyor, faturanın kendisi
  "ÖİV"; resmî kod listesinden doğrulanıp düzeltilecek.
- **Kredi kartı:** firmanın kartı 309 (19 fiş: satıcıya kartla ödeme 320 borç / 309 alacak; kart borcunun bankadan ödenmesi 309 borç
  / 102 alacak). Müşteriden kartla tahsilat 108 (67 fiş).
- **Banka fişleri** (108 fiş, günlük toplu; 638 banka satırı — ekstrelerdeki hareket sayısıyla aynı): karşı satır 640 — alıcı 262,
  finansman gideri (780, tek alt hesap) 94, satıcı 55, personele borçlar (335) 35, ortaklar (131 / 331) 56, kasa 60, kredi kartı
  (309) 19, banka kredisi (300) 16, verilen çek (103) 11, personel avansı (196) 9, pazarlama gideri (760) 14, POS (108) 4, öteki 5.
  K-27'deki beş tür karşı satırların %65'ini kapsıyor (415 / 640; kendi hesapları arası transferin karşı satırı olmadığı için
  sayıya girmez). Banka masrafının hesabı bu büroda 780.

## 7 · Kararlara etkisi (öneri; karar Mehmet'in)

- **K-27 (banka hareketinden kayıt):** beş sabit tür yerine, karşı hesabı **geçmiş defterdeki banka fişlerinden öğren** (maaş → 335,
  kart borcu → 309, kredi → 300…); beş tür defteri olmayan mükellef için yedek kalır. Kapsam %65'ten yukarı çıkar; ne kadar
  çıkacağı işe başlarken ölçülür (açıklamadan hesabı tahmin etmek her satırda tutmaz).
- **K-30 a (iade):** Tuğçe'ye hesap sorusuna gerek kalmadı; kalıp defterden.
- **K-32 (Luca dışı programlar):** Netsis istendi; ertelemenin koşulu (gerçek büro + dosya örneği + deneme kurulumu) Netsis için
  sorulmalı.
- K-24, K-25, K-26, K-28, K-29, K-31, K-33: etkilenmedi.

## 8 · Çıkan işler (öneri sırası; e-postadaki kuraldan sonra kesinleşir)

Sınır: bulgular tek büronun tek mükellefinden, üç aylık defterden. Hesap kodları (360.01.008, 191.109.20, 689.01.003 …) bu büronun
düzeni; başka büroda başka olur. Bu yüzden düzeltmeler "sabit kod" olarak değil "mükellefin planından ve geçmiş defterinden öğren;
bulamazsan bugünkü davranış + açık neden" olarak yazılır.

Geçmişe dönük düzeltmeler (bugün yanlış ya da eksik kayıt önerenler):
1. Yeni cari kodu: yanlış basamak hatası; iki farklı yeni cariye aynı kod hatası; eksik ya da eski planda numara çakışması (§5).
   İlk ikisi hata — karar gerektirmez, yalnız düzeltilir.
2. Tevkifatlı alış: 360 kırılımı orana göre, KDV iki satır, matrah hesabı tevkifat koduna göre (§4).
3. Dövizli fatura: büronun yöntemi (§3).
4. Özel iletişim vergisi: 689 kırılımına ayrı satır (§6).
5. Geç gelen fatura kuralı (§2).

Yeni işler:
6. Hesap planı (K-34): bakiyeli mizan uyarısı, geçmiş defterden kendiliğinden tamamlama, bakiyeli mizan düzeninde okuyucunun üç
   eksiği (§5). Ayrı hesap planı okuyucusu gerekmedi: gelen dosya tam mizandı.
7. Z raporu: çok sayfalı PDF; çift satış uyarısı.
8. Kur yoksa kur girişi.
9. Hizmet sektöründe işle ilgili gider 740.

Sıra için öneri: 1 ve 6 önce (öteki bütün önerilerin dayandığı hesap planı sağlam olsun), sonra 2–5, sonra karar verilmiş işler
(K-27, K-28, K-30 a, K-29, K-24 / K-25 / K-31), 7–9 araya. E-postadaki kural gelince yeniden bakılır.

## 8 b · Aynı gün ikinci dalga (12:33'te iletilen mesajlar ve üçüncü mizan)

Mehmet 12:50 dolayında paylaştı: muhasebe programından bir fiş ekran görüntüsü (tevkifatlı satış), "açık mizan" adlı dosya ve geç gelen
fatura üzerine dört mesaj (müşavirden iletilmiş). Ölçümler: `acik_mizan_bak.py`, `acik_mizan_bak_cikti.txt`.

**Tevkifatlı satış fişi (§9'daki 1. sorunun cevabı).** Ekran görüntüsündeki kalıp, ölçeklenmiş örnekle (matrah 1.000, KDV %20,
tevkifat 4/10; gerçek tutar yazılmadı):

| Hesap | Borç | Alacak |
|---|---|---|
| Alıcının carisi (120) | 1.120 | |
| Tevkifat oranının satış kırılımı (600.01.011, 4/10) | | 1.000 |
| Tevkifat oranının hesaplanan KDV kırılımı (391.01.011, 4/10) — KDV'nin tahsil edilen kısmı | | 120 |
| Tevkifatlı KDV alacağı (136.01.001) — alıcının kestiği KDV | 80 | |
| Tevkifatlardan doğan diğer KDV (392.01) — aynı tutarın karşılığı | | 80 |

Tek fiş değil, yılın bütün tevkifatlı satışları bu kalıpta: iki mizanda da (30.09 ve yıl başından bugüne) 4/10 kırılımında
hesaplanan KDV ÷ satış = 0,1200 ve 7/10 kırılımında 0,0600 — kuruşu kuruşuna; 136'nın borç toplamı = 392'nin alacak toplamı =
satışlardan hesaplanan tevkifat (oran 1,0000). Constat bugün (`_giden`): alıcıyı doğru tutarla borçlandırıyor, hesaplanan KDV'den
tevkifatı düşüyor (tutar doğru) ama satışı ve KDV'yi tevkifatsız kırılıma yazıyor ve 136 / 392 çiftini hiç yazmıyor.

**Geç gelen fatura (2. sorunun cevabı).** Mal alışında "bir önceki konuştuğumuzla aynı mantık" (gider gibi); yine de birlikte
bakmakta fayda var denmiş. Demirbaş her durumda kayıtlara alınır (aktifleştirilir); yalnız geçmiş yıl için amortisman ayrılmaz,
içinde bulunulan yıl için ayrılır. 🔴 Sıklık: "artık hepsi e-arşiv / e-fatura olduğu için hiç öyle sorunlarla karşılaşmıyoruz;
çok ufak bir ihtimal e-arşivlerde olabilir." Yani geç gelen fatura bugün seyrek: K-39'un işi (T-17 b) acil değil.

**Açık mizan (4. sorunun cevabı).** Üçüncü dosya, bakiyeli mizanın aynı tarihli (30.09.2026) **bütün hesapları gösteren** hâli:
920 hesap (778 yaprak), toplamlar iki yoldan tutuyor. Bakiyeli mizandaki 297 hesabın hepsi içinde ve ortak 210 yaprağın borç /
alacak toplamı birebir aynı; defterde kullanılan 351 hesabın hepsi var; en büyük alıcı numarası defterdekiyle aynı (bakiyeli
mizanda 61 numara gerideydi). Yıl başından bugüne mizandan farkı 9 hesap (30.09'dan sonra açılan 7 alıcı, 1 satıcı, 1 gider
kırılımı). Müşavirin dosyaya verdiği ad "açık mizan": uyarı metninde bu ad kullanılabilir (terim Tuğçe'ye teyit ettirilecek).
🔴 Okuyucunun üç küçük eksiği bu dosyada da var (işletme adı, tarih aralığı — 30.09 yerine 31.12 alınıyor —, genel toplam satırı):
müşavirin yolladığı düzen bu, yani T-24'ün o kısmı gerekli.

**13:02'de iki mesaj daha (muhasebeci, iletilmiş).** "Bu konuda yapay zekânın verdiği bilgi hatalı; vergi departmanına sordum":
ilgili yılı izleyen yılda gelen faturada gider 689'a yazılıp kanunen kabul edilmeyen gider yapılır, KDV izleyen yıl indirilebilir —
689 borç, 191 borç, 320 alacak. Önceki yıla ait demirbaş izleyen yıl kayda alınırsa önceki yılın amortisman gideri indirim konusu
yapılamaz. İkisi de K-39 ve K-47 ile aynı; sabahki "beş yıl" bilgisinin yanlış olduğu soran kişi tarafından da teyit edildi.

**13:0x'te e-postadaki kural geldi** (alış faturasının sektöre göre sınıflandırılması, sabit kıymet değerlendirmesi, ay sonu KDV
raporu). Kaynak metin `tugce-eposta-kurali-2026-11-19.md`, çözümleme `tugce-eposta-kurali-analiz-2026-11-19.md`.

## 8 c · Dördüncü dalga (14:00–14:05'te iletilen mesajlar ve iki fiş görüntüsü)

Mehmet 14:35 dolayında paylaştı (T-25 bittikten sonra, uygulama sürerken): 13:22'de verilen soru listesine müşavirden gelen
cevaplar (iletilmiş mesajlar) ve muhasebe programından iki fiş ekran görüntüsü. Görüntüler sohbette görüldü, dosya olarak
saklanmadı; kişi adı ve gerçek tutarlar buraya yazılmadı. Hangi mesajın hangi soruya cevap olduğu mesajların sırasından
çıkarıldı (mesajlarda soru numarası yok).

| Soru | Cevap (özet) | Ne değiştiriyor |
|---|---|---|
| S1 · Aynı gün Z raporu + satış faturası | "Fatura kesiyorsa Z raporu (fiş) kesmesine gerek yok" diye mükellefler bilgilendiriliyor; tek tek sorgulama imkânı yok; **önlerine ne gelirse kayda alıyorlar, mükerrer olma riski mükellefte.** | K-40 (b) ile uyumlu: uyarı verilir, tutar düşülmez. "İleride düşülmüş hâli de önerilebilir" seçeneği gereksiz: büro düşmüyor. |
| S2 · Sınırın altındaki demirbaş | Gider hesabına; hesap, demirbaşın ne için alındığına göre değişir ama **genelde 770'in altında "gider yazılabilen küçük demirbaşlar" diye hesap açılıp oraya** yazılır. | K-49 / T-29: sınırın altındaki demirbaşın varsayılan hesabı — planda adıyla aranan "küçük demirbaş" gider hesabı (çoğunlukla 770 altında); yoksa üst hesap + "hesap açın" notu. |
| S4 · Ay sonu KDV raporu | **"KDV raporu diye bir şey yok, kimseye bir şey gitmiyor."** Beyanname gidiyor; mükellefe genelde o bile gönderilmiyor, yalnız tahakkuk fişi gönderiliyor. | K-50 / T-30: mükellef başına Excel / PDF ve "e-posta metni" kısmının karşılığı yok. Kapsam Mehmet'in kararını bekliyor (aşağıda). |
| T1 · Geç gelen faturada mal alışı (büyük olasılıkla; tek kelimelik cevap sırayla bu soruya denk geliyor) | "Evet." | K-47 değişmez. |
| T2 · "Açık mizan" | **Mizanda yalnız bakiyeli hesaplar görünür; açık mizan, bakiyesi olmasa da HAREKET GÖRMÜŞ hesabı gösterir.** | Ad doğrulandı. 🔴 Yeni ayrıntı: hiç hareket görmemiş hesap açık mizanda da yok (aşağıda). |
| T3 · 191'de 108 / 109 ayrımı | "Evet": indirilecek KDV'nin kırılımı beyannamede farklı yerde gösterildiği için ayrılıyor. | K-36 doğrulandı. |

Cevap gelmeyenler: S3 ("sabit kıymet kaydı oluşturma" ne demek), S5 (Netsis), örnek dosyalar D1–D7.

**Tevkifatlı alış fişi (örnek, ekran görüntüsü).** K-36'daki kalıbın aynısı; ölçeklenmiş örnekle (matrah 1.000, KDV %20, tevkifat
3/10; gerçek tutar yazılmadı):

| Hesap | Borç | Alacak |
|---|---|---|
| 770.01.021 "Tevkifatlı hizmet alımı 3/10" — matrah | 1.000 | |
| 191.108.20 "%20 indirilecek KDV — yurt içi" — KDV'nin satıcıya ödenen kısmı | 140 | |
| 191.109.20 "%20 indirilecek KDV — sorumlu sıfatıyla" — tevkif edilen kısım | 60 | |
| 360.01.008 "Ödenecek tevkifat KDV" — tevkif edilen kısım | | 60 |
| Satıcının carisi (320) | | 1.140 |

Müşavirin açıklaması: sorumlu sıfatıyla ödenecek tutar **2 No'lu KDV beyannamesiyle ödendiğinde** indirim konusu yapıldığı için,
toplam indirilecek KDV'ye karışmasın diye ayrı hesapta izleniyor. Not: bu fişte 3/10'un 360 kırılımı 360.01.008 ve matrah hesabı
tevkifat oranının adını taşıyor; örnek firmanın defterinde 3/10 başka kırılımdaydı (§4). Yani kırılımlar mükelleften mükellefe
değişiyor: K-36'nın "mükellef başına tevkifat tablosu, kodlar ezberlenmez" kararı doğru.

**Ay sonu KDV tahakkuk fişi (ikinci ekran görüntüsü; "ödenmediğinde yapılan kayıt").** Ayın KDV hesapları kapatılırken:

| Hesap | Yön |
|---|---|
| 391 kırılımları (hesaplanan KDV) | borç (kapanır) |
| 191.108.xx kırılımları ve satıştan iade indirilecek KDV | alacak (kapanır) |
| 190 Devreden KDV | alacak (önceki aydan devreden) ve borç (sonraki aya devreden) |
| **191.109.20 — sorumlu sıfatıyla indirilecek KDV** | **alacak** |
| **192.01 "Diğer KDV"** | **borç — 191.109.20 ile aynı tutar** |

Yani 2 No'lu beyannamenin vergisi ödenmemişse o ayın "sorumlu sıfatıyla" indirilecek KDV'si indirime katılmıyor; 192'ye alınıp
bekletiliyor. Bu büronun uygulaması; resmî metinden doğrulanmadı (KDV Genel Uygulama Tebliği'ne T-30 yapılırken bakılacak).
Constat için anlamı: alış kaydı değişmez (T-26); ay sonu KDV hesabı (T-30) 191.109'u öteki indirilecek KDV ile toplamamalı.

**🔴 Açık mizanda hiç hareket görmemiş hesap yok.** K-34 "bütün hesaplı mizan" derken açık mizanı kastediyordu; müşavirin
tarifine göre açık mizan yalnız hareket görmüş hesapları taşıyor. Sonuç: geçen yıl açılıp bu yıl hiç hareket görmemiş bir cari
açık mizanda görünmez; kodu doludur ama Constat bilmez. T-25'in "kod dolu olabilir" uyarısı bunu yakalamaz (mizanın toplamları
tutuyor, mizan yeni). Yeni kod her zaman en büyük numaradan sonra verildiği için çakışma ancak hareketsiz carinin numarası
hareketli bütün carilerden büyükse olur — seyrek ama mümkün. Azaltan şeyler: geçmiş defter (yüklenen dönemde hareket görmüş her
hesap bilinir), Luca dosyasındaki "önce Luca'da aç" listesi (hesabı elle açarken dolu kod görülür — Luca'nın davranışı soru L2).
Kesin çare: muhasebe programından hareketsiz hesapları da içeren hesap planı listesi; alınabiliyor mu, Tuğçe'ye sorulacak (S6).

**K-50 için öneri (karar Mehmet'in).** E-postadaki belge "KDV raporlama mekanizması" istiyordu; müşavir böyle bir raporun
olmadığını, mükellefe yalnız tahakkuk fişinin gittiğini söylüyor. Öneri: T-30'dan mükellef başına Excel / PDF ve e-posta metni
çıkarılsın; geriye büronun kendi kontrolü için "KDV durumu" kalsın (hangi mükellefin ayı tamam, hangisinde onay bekleyen belge
var, hesaplanan / indirilecek / devreden) — o da arayüz işinde, isteğe bağlı.

## 9 · Tuğçe'ye sorulacaklar — biriken liste

Mehmet (19.11): "Tuğçe'ye soracağımız soruları biriktir; yeni bilgiler de geldi, onları da vereceğim." Sorular tek tek gönderilmez;
burada birikir, Mehmet "gönder" deyince kısa hâli hazırlanır. Yeni bilgi geldikçe cevaplananlar düşülür.

**19.11 13:22:** Mehmet istedi; sorular, teyitler ve örnek dosya istekleri kısa hâliyle kendisine verildi (gönderecek). Luca
soruları (L1–L3) verilmedi: en sona bırakıldı.

**19.11 14:00–14:05:** S1, S2, S4 ve T1–T3 cevaplandı (§8 c). Açık kalanlar aşağıda; S6 yeni.

Sorular (açık):
- S3. "Sabit kıymet kaydı oluşturma" ile ne kastediliyor — alış fişinin sabit kıymet hesabına yazılması mı, yoksa demirbaş kartı ve
  amortisman tablosu da mı? (e-postadaki kural)
- S5. Netsis: içe alma dosyasının örneği ve deneme imkânı var mı; hangi büro ya da mükellef kullanıyor? (K-32, K-44)
- S6 (yeni, 19.11 14:37; henüz verilmedi). Açık mizanda hiç hareket görmemiş hesaplar yok. Muhasebe programından hareketsiz
  hesapları da içeren hesap planı listesi (Excel) alınabiliyor mu? (K-34, K-35: hareketsiz bir carinin kodu yeni cariye önerilmesin)
- S7 (yeni, 21.11; henüz verilmedi). Örnek paketteki firmanın NACE kodu (ana ve varsa yan faaliyet kodları) nedir? (T-28: sektöre göre
  sınıflandırma gerçek veride vekil kodlarla ölçüldü; doğru kodla yeniden ölçülecek.)
- S8 (yeni, 25.11; henüz verilmedi; 25.11'de değişti). ~~Kabul denemesinde mizan yüklenirken çıkan hatanın ekran görüntüsü~~ → neden
  büyük olasılıkla bulundu (T-46: adında "İ" olan dosya hiç gönderilmiyordu, ekran "Sunucuya ulaşılamadı" diyordu). Yeni soru: yeni
  paketle mizanı yeniden yükler misiniz? Yine olmazsa ekranın görüntüsü ve dosyanın adı (23.11 geri bildiriminin 5. maddesi).
- S9 (yeni, 25.11; henüz verilmedi). Banka kesintilerinin 7/B karşılıkları: 7/B kullanan mükellefte (a) EFT / havale ücreti, hesap işletim
  ücreti, POS bakım ücreti, (b) POS satış komisyonu, (c) kredi faizi hangi hesaplara yazılıyor? Program şimdilik 794 / 793, 653 ve 797
  öneriyor (T-49, K-82; geçmiş defter ya da müşavirin seçimi varsa onlar önce gelir). Ayrıca mevduat faizi ve stopajı (642 / 193) olan bir
  ekstre örneği: hareketin bankada nasıl göründüğü (brüt mü, net mi, stopaj ayrı satırda mı).

Cevaplanan sorular ve teyitler (§8 c):
- ~~S1. Aynı gün hem Z raporu hem satış faturası~~ → düşülmüyor; ne gelirse kayda alınıyor, mükerrer riski mükellefte.
- ~~S2. Sınırın altındaki demirbaş~~ → genelde 770 altında "gider yazılabilen küçük demirbaşlar" hesabı.
- ~~S4. Ay sonu KDV raporu~~ → böyle bir rapor yok; mükellefe yalnız tahakkuk fişi gidiyor.
- ~~T1. Geç gelen faturada mal alışı~~ → "evet" (sıraya göre bu soruya).
- ~~T2. "Açık mizan" adı~~ → doğru; hareket görmüş hesapları gösterir (hareketsizler yok).
- ~~T3. 191'de 108 / 109~~ → evet, beyannamede farklı yerde gösterildiği için.

İstenen örnek dosyalar:
- D1. Sabit kıymet alışı olan iki üç fatura ve muhasebe programındaki fişi (e-postadaki kural; örnek pakette hiç yok).
- D2. Bir hizmet firmasının açık mizanı ve yevmiye defteri (740 kuralını ve sektöre göre sınıflandırmayı ölçmek için; K-42).
- D3. Birden çok NACE kodu olan bir mükellef örneği (hangi alış hangi faaliyete yazılıyor).
- D4. İki üç dövizli fatura ve muhasebe programındaki fişi (K-37).
- D5. En çok kullanılan iki üç bankanın PDF ekstresi (K-29) ve bir taranmış ekstre (T-18 b).
- D6. Başka mükelleflerden iki üç açık mizan.
- D7. Yılın ilk altı ayının yevmiye defteri (başka kalıplar ve öğrenme için; tevkifatlı satış için artık gerekmiyor).

En sona bırakılanlar (Luca denemesiyle birlikte; Mehmet "sor" deyince):
- L1. Deneme mükellefinde Constat'ın dosyasını Luca'ya alma; Luca'nın kendi e-fatura aktarımıyla çift kayıt.
- L4 (yeni, 21.11). Luca fiş aktarım şablonunda banka fişinin belge türü kodu ne (e-Fatura EF, e-Arşiv EA, Z raporu ZR gibi)? (T-9 c:
  bugün boş bırakılıyor.)
- L2. Yeni cari muhasebe programında nasıl açılıyor — aktarım dosyasındaki yeni kodu program kendisi açıyor mu, önce elle mi açmak
  gerekiyor; numarayı kim veriyor? (K-35)
- L3. Dövizli kayıt Luca'ya döviz sütunlarıyla mı aktarılsın?

Cevaplananlar (19.11): tevkifatlı satış fişi (12:33, fiş ekran görüntüsü → K-46); geç gelen faturada mal ve demirbaş (12:33 ve
13:02 → K-47); bütün hesaplı mizan ("açık mizan" dosyası → K-34); 14:00–14:05'te S1, S2, S4, T1–T3 ve iki örnek fiş (tevkifatlı
alış, ay sonu KDV tahakkuku) → §8 c.

## Kaynaklar

§2:

- 3065 sayılı Katma Değer Vergisi Kanunu, birleştirilmiş metin: https://www.mevzuat.gov.tr/mevzuatmetin/1.5.3065.pdf
- KPMG Vergi, "KDV indiriminde iki yıllık hak ne zaman uygulanacak?": https://kpmgvergi.com/blog/kdv-indiriminde-iki-yillik-hak-ne-zaman-uygulanacak/62
- Yöntem YMM, "KDV'de indirim hakkı beş yıl süre ile sınırlandı" (2024/047): https://www.yontemymm.com.tr/mali-aciklamalar/2024-047-kdvde-indirim-hakki-bes-yil-sure-ile-sinirlandi
- Alomaliye, "Yeni değişikliklerle devreden KDV" (19.08.2024): https://www.alomaliye.com/2024/08/19/yeni-degisikliklerle-devreden-kdv/

§6 (özel iletişim vergisi):
- 6802 sayılı Gider Vergileri Kanunu, birleştirilmiş metin (resmî): https://www.mevzuat.gov.tr/mevzuatmetin/1.3.6802.pdf

İkincil kaynaklar (uygulamada, verginin mükellefi olmayan şirketler için gider yazılıp yazılamayacağı tartışılmış; kanun metni ve
büro "yazılamaz" diyor):
- Alomaliye, "Özel İletişim Vergisinin Gider Kaydı": https://www.alomaliye.com/2005/08/25/ozel-iletisim-vergisinin-gider-kaydi/
- KPMG Vergi, "Gider yazılabilecek ve yazılamayacak vergiler": https://kpmgvergi.com/blog/gider-yazilabilecek-ve-yazilamayacak-vergiler-ile-giderlestirilmesi-odeme-sartina-baglanan-vergiler/1214
