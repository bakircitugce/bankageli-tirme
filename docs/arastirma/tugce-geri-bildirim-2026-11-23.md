# Tuğçe'nin kabul denemesi geri bildirimi (23.11.2026)

Kaynak: Tuğçe'nin 23.11.2026 tarihli e-postası ("geliştirme önerileri"; korumalı paketi kendi bilgisayarına kurup gerçek bir
mükellefle denedi) ve önerdiği bir ekran taslağı (görsel). Mehmet 25.11'de iletti. Mükellefin adı ve e-posta adresi buraya yazılmaz
(kural 6). Değerlendirme Claude'un (25.11), kodla doğrulandı; iş sırası Mehmet'in (25.11: "Evet, bu sırayla").

## 1. Banka kesintileri: Tekdüzen hesap ayrımı

**Tuğçe:** bütün kesintiler yalnız "Banka gideri" diye öneriliyor, hesabı görünmüyor. Kesinti türüne göre ayrılmalı, önerilen hesap
ekranda görünmeli (7/A):

| Hareket türü | Önerilen hesap |
|---|---|
| POS bakım / yazılım ücreti, hesap işletim ücreti, EFT / havale masrafı | 770 Genel Yönetim Giderleri (ya da 653 Komisyon Giderleri) |
| POS satış komisyonu | 653 Komisyon Giderleri ya da 760 Pazarlama Satış Dağıtım Giderleri |
| BSMV | bağlı olduğu masrafla aynı gider hesabı |
| Kredi faizi | 780 Finansman Giderleri |
| Mevduat faizi | 642 Faiz Gelirleri; kesilen stopaj 193 Peşin Ödenen Vergi ve Fonlar |
| Kredi kartı borç ödemesi | gider değil: 300 / 309 kapama |

Mükellef 7/B kullanıyorsa öneriler 7/B hesaplarına göre. Hesap bürodan büroya değişebilir: kullanıcı bir hareketi bir hesaba bağlayınca
program aynı açıklamalı sonraki hareketlerde öğrenmeli. Eşleştirmeler mali müşavirle birlikte teyit edilmeli.

**Değerlendirme (kodla):** haklı. Bugün kesinti hep 780'in "banka / komisyon / masraf" adlı yaprağına yazılıyor (`oneri/banka.py`), hesap
eşleştirme ekranında görünmüyor. Daha önemlisi: eşleştirme motoru kesinti kelimesini (`_sinif`) öğrenilen hesaptan (`_cari_yolu`) ÖNCE
uyguluyor; müşavir bir kesintiyi elle başka hesaba bağlasa da program sonraki benzer harekette öğrendiğine bakmıyor. Görev: T-49.

## 2. "Bu yeni cari kodu başka bir firmaya verilmiş" hatası

**Tuğçe:** mizan yüklenmemişken program kodun başka firmaya verildiğini söyleyip kaydı yazmadı. Tahmini: mizan olmadığı için iki firmaya
da aynı üst kod (120) öneriliyor; kontrol Constat'ın kendi kayıtlarına göre. İstenen: yeni cariye otomatik, benzersiz alt kod
(120.01.001, 120.01.002 …); hata mesajı kodun hangi firmada olduğunu ve sıradaki boş kodu göstersin.

**Değerlendirme (kodla):** tahmin birebir doğru; hata bizde. Mizan yokken `plan_secici.cari_sec` her yeni cariye kökün kendisini
(120 / 320) veriyordu; ikinci firma onay kapısında (`onay/karar.py` `_cari_kodu_kapisi`) 409 alıyordu. Görev: T-45 (K-80).

## 3. Güven yüzdeleri gösterilmesin

**Tuğçe:** "%85 Orta", "%35 Düşük" gibi yüzdeler müşavirin kararını etkileyebilir; yüksek yüzde görünce kayıt incelenmeden
onaylanabilir. Öneri: yüzde kalksın, yerine "Kontrol gerekli" işareti ve nedenler listesi; "Neden bu kayıt?" bölümü kalsın; yüzde
isteğe bağlı olarak ayarlardan ya da yönetici görünümünden açılabilsin.

**Değerlendirme:** katılıyoruz (otomasyona aşırı güven). Ölçme sürer (K-8), yüzde yalnız Ölçüm sayfasında. Görev: T-47.

## 4. Toplu fatura yükleme

**Tuğçe:** aynı anda birden çok fatura: çoklu dosya seçimi, sürükle-bırak, ZIP; mükerrer kontrolü toplu yüklemede de çalışsın, sonunda
özet ("48 yüklendi, 2 mükerrer atlandı").

**Değerlendirme:** kısmen var — ZIP yükleniyor (`efatura/paket.py`, ETTN mükerreri sayılıyor); aynı anda birden çok dosya seçmek ve
sürükle-bırak yok (belge yükleme ve tek yükleme kutusu bir seferde bir dosya). Görev: T-50.

## 5. Mizan yükleme sırasında sorun

**Tuğçe:** "Mizan yüklenirken bir sorunla karşılaşıldı."

**Değerlendirme:** bilgi yetersiz — bu cümle ekranımızın yazısı değil (sözlükte yok), Tuğçe'nin özeti. Hatanın ekran görüntüsü, mümkünse
dosyanın kendisi gerekiyor (soru S8). Muhtemelen 2. maddeyle bağlantılı (mizan yüklenemeyince yeni cari kodu sorunu çıktı). Görev: T-46.

**25.11:** neden büyük olasılıkla bulundu — adında ı, İ, ş, ğ olan dosya hiç gönderilmiyordu (tarayıcı başlıkta bu harfleri taşımaz;
ekran "Sunucuya ulaşılamadı" diyordu). Tuğçe'nin örnek paketinde bu harfli iki dosya var, ikisi de mizan ("İ"). Düzeltme T-46.

## 6. Onaylanan banka kayıtlarının nereye gittiği görünmüyor

**Tuğçe:** eşleştirme ekranında kayıtlar onaylanınca listeden kayboluyor; nereye gittikleri anlaşılmıyor.

**Değerlendirme:** kaybolmuyorlar, "Kararlar" sekmesine geçiyorlar; ekran bunu söylemiyor. Onaydan sonra kısa not ve sekme sayıları;
banka fişinin onay kuyruğuna gittiği de gösterilmeli. Görev: T-48.

## 7. Ekran taslağı ("işleme merkezi")

**Tuğçe'nin taslağı:** solda koyu menü; üstte sayı kartları (işlenen fatura, onaylanan fiş, onay bekleyen, kontrol gereken); ortada
faturanın görüntüsü, yanında okunan bilgiler, önerilen muhasebe fişi, borç = alacak kontrolü, Düzenle / Onayla; sağda yapay zekâ
asistanı (sohbet: "Bu fatura neden 770 hesabına atandı?", hızlı sorular).

**Değerlendirme:** en değerli yanı belge + önerilen fiş + kontrol + karar düğmelerinin tek ekranda olması: onay ekranı bu yöne taşınır
(e-faturanın kendi görüntüsü gösterilebilir). Sayı kartları Bugün sayfasına uygun. Dikkat: (a) taslaktaki "%98 Doğruluk" yazısı 3.
maddeyle çelişiyor, konmaz; (b) sohbet kutusu dil modeli ister (K-30: ertelendi) — önce dil modelsiz "Bu hesap neden?" bölümü (nedenler
zaten var); (c) renkler T-39'daki gibi kalır (beyaz menü, mavi). Arayüzün elden geçirilmesi için girdi; önce taslak gösterilir. Görev: T-51.

**Durum (25.11 15:57; Mehmet "atladığın var gibi" diye sordu):** T-51 taslağın yalnız ortasını (Fatura İşleme Merkezi, onay kuyruğunda)
yaptı; kalan parçalar o gün bir yere yazılmamıştı. Kalan: menüde bekleyen sayısı, genel arama, bildirim zili, "Son işlemler", kartlarda
eğilim ve dönem seçimi, belgeyi büyütme / tam ekran / indirme, özette KDV ve vade, Bugün sayfasını pano gibi toplamak. Bilerek farklı:
(a), (b) — sağ panel dil modelsiz olabilir: "Bu hesap neden?" nedenler listesinden, hızlı düğmeler mevcut kontrollerden — ve (c). Mehmet
(16:00): önce paket, sonra taslak (programın gerçek renkleriyle). Taslağın resmi depoda yok (e-postadan bir dakika sonra ayrı ek olarak
geldi; oturum kaydında).

## İş sırası (Mehmet, 25.11: "Evet, bu sırayla"; K-79)

2 (T-45) → 5 (T-46, bilgi bekleniyor) → 3 (T-47) → 6 (T-48) → 1 (T-49) → 4 (T-50) → ekran (T-51).
