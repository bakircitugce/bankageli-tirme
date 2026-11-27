# Veri notları: Mehmet'in verdiği iki Excel

> Claude, 4 Kasım 2026. Dosyalar `veri/referans/` ve `veri/gercek/` altında.
> Gerçek mükellef dosyası depo dışıdır (`.gitignore`); bu belgede mükellef
> adı ve kesin rakamlar yoktur. Ayrıntılı sayısal döküm dosyanın yanında,
> `*.analiz-2026-11-04.txt` adıyla, yine depo dışında durur.

---

## 1 · Sektör – Meslek – NACE listesi (sürüm 2026.03)

**Dosya:** `veri/referans/Sektör Meslek Nace Kodları_2026.03 (1).xlsx`,
tek sayfa, 2.141 satır, 8 sütun. Kaynağı dosyada yazmıyor; sütun adları
esnaf ve sanatkâr sicilinin "sektör / meslek" sınıflamasını andırıyor
(TESK düzeni). Resmî GİB ya da TÜİK listesi değil; referans olarak
kullanılır, otorite olarak değil.

**Yapı: yan yana iki tablo.**

| Tablo | Sütunlar | Satır | İçerik |
|---|---|---|---|
| Sol | A–F: Sektör kodu, sektör tanımı, meslek kodu, meslek tanımı, NACE Rev. 2.1 kodu, NACE tanımı | 1.534 | Her NACE kodu tam olarak **bir** mesleğe bağlı (çakışma yok) |
| Sağ | G–H: "GÜNCEL" başlığı altında NACE kodu ve tanımı | 2.140 | NACE Rev. 2.1'in 6 haneli (xx.xx.xx) güncel listesi; sol tablonun kodlarının %99,9'u burada var |

- **11 sektör:** A Ağaç işleri · B Eğlence, dinlenme, organizasyon · C Elektrik, elektronik, bilgisayar · D Gıda, tarım · E Giyim, deri, ev tekstili · F Hediyelik eşya, eğitim, basım, fotoğraf · G Kuaför, berber, temizlik, spor, kozmetik, sağlık · H Metal, otomotiv, makine · I Pazar, seyyar · J Ulaştırma · K Yapı sanatları.
- **184 meslek**, örnek: D.17 Lokantacılık, D.23 Tavukçuluk, G.09 Kadın kuaförlüğü, A.03 Marangozluk.
- NACE Rev. 2.1: Türkiye 2025'te Rev. 2'den 2.1'e geçti; "GÜNCEL" sütunu bu yüzden var. Kod biçimi GİB'deki ile aynı (xx.xx.xx).

**Constat'ta kullanımı**
1. **Mükellef profili:** GİB'den gelen NACE kodu → meslek → sektör. Üç kademeli bu etiket, kayıt önerisinin "soğuk başlangıç" ön bilgisidir: tavukçuluk için satışlar büyük ölçüde %1 KDV ve 153 ticari mal; avukatlık bürosu için kırtasiye 770'e gider.
2. **Arama tablosu:** 2.140 kodlu güncel liste, kullanıcıya NACE seçtirirken ya da e-faturadaki satıcı faaliyetini yorumlarken.
3. **Sınır:** liste esnaf meslekleri ağırlıklı; yazılım, finans, holding gibi kurumsal faaliyetler meslek tablosunda yok (güncel listede kod olarak var). Kurumsal mükellefte sektör etiketi NACE'nin ilk iki hanesinden türetilir.

**Yapılacak:** GİB'in resmî NACE Rev. 2.1 listesiyle sayı ve tanımlar karşılaştırılacak; fark varsa resmî olan esas alınacak.

---

## 2 · Gerçek bir mükellefin 2026 mizanı

**Dosya:** `veri/gercek/` altındaki gerçek mizan (depo dışı; dosya adı mükellefi tanıttığı için yazılmaz). Tek sayfa
"mizan", 755 satır. Bir muhasebe programının Excel dışa aktarımı; hangi
program olduğu dosyada yazmıyor (Tuğçe'ye sorulacak).

### 2.1 Biçim (içe aktarıcı bunu okuyacak)
- Satır 2 "MİZAN", satır 3–5 işletme adı, dönem ve tarih aralığı ("İşletme : … / Dönem : 01/01/2026 - 31/12/2026").
- Başlık **7. satırda** ve **B sütunundan** başlıyor: HESAP KODU (B), HESAP ADI (C), para birimi (yaprak hesaplarda "TL", D–H arasında bir sütunda), BORÇ (I), ALACAK (J), BORÇ BAKİYESİ (K), ALACAK BAKİYESİ (L).
- Tutarlar **metin** olarak ve Türkçe biçimde ("1.234.567,89 " gibi, sonunda boşlukla; takma örnek). Son satır "TOPLAM :" ise ham ondalık sayı (9876543210.4599991 gibi; takma örnek). Yani aynı dosyada iki sayı biçimi; içe aktarıcı ikisini de çözmeli.
- Boş bakiye hücreleri gerçekten boş (0 yazılmıyor); sütun konumu sabit olduğu için sıkıştırarak okumak yanlış hizalar (ilk denemede tam bu hata yapıldı).

### 2.2 Hesap planı yapısı
- Kademeler: 7 ana grup (1–7), 29 iki haneli, 55 üç haneli, 93 ikinci seviye (xxx.yy), 519 üçüncü seviye (xxx.yy.zzz). 523 yapraklı "TL" hesap; toplam 703 kayıt.
- **Mizan tutuyor:** borç toplamı = alacak toplamı (fark 0,00); bakiye sütunları da eşit. Tutar büyüklüğü milyar TL mertebesinde; mükellef "kafe" değil, orta boy bir toptancı (tavuk eti ticareti; NACE listesinde D.23 Tavukçuluk, güncel listede 46.32.01 kümes hayvanı eti toptan ticareti).
- **Cari hesaplar harfle gruplanmış:** 120.01 "A", 120.02 "B", 120.05 "D" … yani müşteriler adının ilk harfine göre ikinci seviyeye, sonra sıra numarasına konmuş. Satıcılar (320) da aynı. 239 müşteri, 99 satıcı yaprağı.
- **Numaralandırma düzeni kırık:** 120.01.0001 … 120.01.0009 dört haneli, onuncu müşteri 120.01.**00010** beş haneli. Mehmet'in notundaki "sıradaki numarayı düzeni bozmadan ver" tam bu: düzen "harf grubu + sabit genişlikte sıra" ve bir kere bozulmuş. Constat önce mevcut düzeni (genişlik, harf grubu) öğrenmeli, sonra devam etmeli; bozukluğu da raporlamalı.
- **KDV oranı alt kodda:** 191.01.001 (%1), 191.01.010 (%10), 191.01.020 (%20); 191.18 iade KDV. 391.01.001 hesaplanan, 391.01.002 alıştan iade, 391.01.003 araç satış KDV; 391.98 ilave edilecek; 391.99 hesaplanan. 190 devreden KDV'de bakiye var.
- **Satışlar iki ayrı düzende:** 600.01 "%1" ve 600.03 "%20" alt hesapları ile 600.99 altında yine "%1" ve "%20" yaprakları. Aynı anlamda iki hesap kümesi: büyük ihtimalle iki farklı giriş yolu (elle fiş ile e-fatura otomatik aktarımı) ya da program değişimi. Constat'ın yakalaması gereken "sessiz tutarsızlık" örneği.
- **7/A maliyet seçeneği:** 730/731, 760/761, 770/771, 780/781 yansıtma çiftleri. 770 altında 21 gider yaprağı (akaryakıt, elektrik, haberleşme, yemek, SGK, dışarıdan alınan fayda). **POS komisyonu 760.01.005 "POS GİDERLERİ"nde**, 780'de değil. Mehmet'in notu komisyonu "masraf" diyordu; hangi masraf hesabı olduğu büroya göre değişiyor, öğrenilecek.
- **Bankalar:** 102 altında 12 yaprak; Ziraat, Akbank (iki hesap), Vakıfbank, Halkbank (iki kayıt, biri "HALKBANK" ve kısa bir numarayla adlandırılmış), İş Bankası, Fibabanka, TEB (dört küçük bakiyeli hesap). Hesap adlarında IBAN var, birinde yıldızla maskelenmiş. Bu liste ekstre eşleştirmesinin anahtarıdır: ekstre hangi IBAN'a aitse o 102 hesabına gider.
- **108.01.001 POS:** yıl içinde büyük hacim ve kayda değer borç bakiyesi; yani bankaya henüz geçmemiş ya da banka ekstresinden eşleştirilmemiş POS tahsilatı. Notun Z raporu örneğindeki "bankadan gelecek para" hesabı canlı bir örnekle burada.
- Diğer: alınan/verilen çekler (101/103), alacak/borç senetleri (121/321), 20 yapraklı banka kredileri (300), finansal kiralama (301/302/401/402), 320 altında faktoring şirketleri, 15 taşıt (254), 27 demirbaş (255), amortisman (257), haklar (260), özel maliyet (264), ödenecek vergi (360, altı yaprak), SGK (361), personele borçlar (335).

### 2.3 Ne öğretiyor, Constat'ta nasıl kullanılır
1. **Mizan içe aktarma = büro katılımının ilk adımı.** Tek bir mizan dosyasından mükellefin hesap planı, numaralandırma düzeni, KDV alt kod düzeni, maliyet seçeneği (7/A), banka hesapları ve IBAN'ları, POS hesabı, müşteri ve satıcı listesi, gider kategorileri çıkıyor. Hiçbir ayar kurcalatmadan sistem mükellefi "tanımış" oluyor.
2. **Kural tohumları:** akaryakıt → 770.01.001, elektrik → 770.01.003, POS komisyonu → 760.01.005, %1 alış KDV → 191.01.001, %20 satış → 600.03 / 600.99.020. Bunlar büroya özgü; öğrenme buradan başlar, Mihsap'taki gibi elle "varsayılan tanım" yazdırılmaz.
3. **Tutarsızlık uyarıları:** aynı anlamda iki hesap kümesi (600.01 ile 600.99), bozuk numaralandırma (0001 / 00010), aynı bankaya iki ad, maskeli IBAN, uyuyan hesaplar (kuruşluk TEB bakiyeleri), 108'de biriken POS bakiyesi (eksik banka eşleşmesi işareti).
4. **Ölçek:** 559 yaprak hesap, 239 müşteri, 99 satıcı, 12 banka hesabı, yılda yüz binlerce hareket. Banka modülü ve cari eşleştirme bu hacme göre tasarlanacak; "kafe" ölçeği değil.
5. **Biçim çeşitliliği:** metin tutar, Türkçe ondalık, sabit sütun konumu, karışık sayı biçimi. Her programın mizan dışa aktarımı ayrı bir okuyucu ister; Parity'deki okuyucu mimarisi (banka başına okuyucu) burada program başına okuyucuya dönüşür.

### 2.4 Tuğçe'ye sorulacaklar
- Bu mizan hangi programdan alındı (Luca, Zirve, Mikro, Logo)?
- 600.01 ile 600.99 ikiliği nereden geliyor; e-fatura aktarımı mı?
- 120 altındaki harf grubu ve sıra genişliği büronun standardı mı, mükellefe mi özgü?
- POS komisyonunu her mükellefte 760'a mı yazıyorlar?
- Bu mükellef için ayda kaç belge ve kaç banka hareketi geliyor?
