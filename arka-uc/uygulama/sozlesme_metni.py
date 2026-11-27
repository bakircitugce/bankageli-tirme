"""
Açılış sözleşmesinin metni (T-31, K-52) — TEK kaynak: ekran metni sunucudan alır, kabul hangi sürüme verildiyse o sürüm ve metnin özeti
denetim kaydına yazılır (hukuki iz). Metin değişirse SURUM değişir: herkes yeniden kabul eder.
🔴 Sürüm 1 kesin (23.11, Mehmet "Evet, kesinleştir"; K-78): müşteri paketinde sözleşme ekranı hep açık (K-77). Hukukçu görüşü paralel
alınır; metin değişirse SURUM değişir, herkes bir sonraki girişte yeniden kabul eder. Hukukçuya sorulacak: yetki maddesi (10) bildiğimiz
kadarıyla yalnız iki taraf da tacirse bağlar (HMK md. 17; şahıs olarak çalışan mali müşavir genelde tacir sayılmaz — K-56), sorumluluk
sınırı (6; ağır kusurda geçersiz, TBK md. 115), cezai şart (9).
🔴 3. maddedeki açık kaynak istisnası telif notundaki (LICENSE) LGPL cümlesiyle aynı kalır: LGPL-3.0 md. 4 — koşullar kitaplığın
değiştirilmesini ve bunun hatasını ayıklamak için tersine mühendisliği kısıtlamamalı (test_sozlesme.py denetler).
"""

from __future__ import annotations

import hashlib

SURUM = "1"  # 1: kesin — "(TASLAK)" kalktı, 3. maddeye açık kaynak istisnası (K-78) · taslak-3: yetkili mahkeme Adana (K-56) ·
# taslak-2: Geliştirici, tek taraflı iptal, cezai şart (K-53)


def _duzle(ham: str) -> str:
    """Kaynakta okunsun diye satırlara bölünmüş paragrafları tek satıra getirir (ekranda cümle ortasında kırılmasın); boş satır paragraf ayırır."""
    return "\n\n".join(" ".join(p.split()) for p in ham.strip().split("\n\n"))


METIN = _duzle("""CONSTAT KULLANIM SÖZLEŞMESİ

1. Taraflar ve konu. Bu sözleşme, Constat yazılımının ("Yazılım") sahibi ve geliştiricisi ("Geliştirici") ile Yazılımı kullanan büro ve
çalışanları ("Kullanıcı") arasındadır. Yazılımı açıp "Okudum, anladım, kabul ediyorum" diyen herkes bu sözleşmeyi kabul etmiş sayılır.

2. Mülkiyet. Yazılımın kodu, tasarımı, adı ve bütün içeriği Geliştirici'ye aittir. Kullanıcıya yalnız kendi bürosunda ve lisans süresince
kullanma izni verilir; satış ya da devir yoktur.

3. Yasaklar. Kullanıcı Yazılımı kopyalayamaz, çoğaltamaz, başkasına veremez, kiralayamaz, satamaz. Kodunu açmaya, çözmeye, değiştirmeye,
tersine mühendislik yapmaya, lisans ve koruma önlemlerini aşmaya çalışamaz. Yazılımı benzerini geliştirmek için inceleyemez. Bu
yasaklar Yazılımın içindeki açık kaynak bileşenlere uygulanmaz; onlar kendi lisanslarına tabidir (LICENSE, UCUNCU-TARAF-LISANSLARI.txt).
LGPL lisanslı bileşenleri (ör. psycopg) değiştirmek ve bu değişikliklerin hatalarını ayıklamak için gereken ölçüde tersine mühendislik
de yasak değildir.

4. Gizlilik. Yazılımın işleyişi, ekranları, belgeleri ve fiyatı gizlidir; üçüncü kişilerle paylaşılamaz. Bu yükümlülük sözleşme bittikten
sonra da sürer.

5. Lisans ve süre. Yazılım yalnız Geliştirici'nin verdiği anahtarla ve tanımlı kurulumda çalışır. Süre bitince ya da bu sözleşmeye
aykırılıkta kullanım hakkı kendiliğinden sona erer. Geliştirici, dilediği zaman tek taraflı olarak lisansı iptal etme ve Yazılımı kapatma
hakkına sahiptir.

6. Sorumluluk. Yazılım muhasebe kaydı önerir; kayıtların doğruluğu, onayı ve yasal sonuçları Kullanıcıya aittir. Geliştirici, Yazılımın
kullanımından doğan doğrudan ya da dolaylı zararlardan sorumlu değildir.

7. Veriler. Mükellef verileri Kullanıcının bilgisayarında kalır; KVKK kapsamında veri sorumlusu Kullanıcıdır. Yedekleri saklamak ve
yedek parolasını korumak Kullanıcının sorumluluğundadır.

8. Kayıt. Yazılım bu sözleşmenin kabulünü ve önemli işlemleri kayıt altına alır; bu kayıtlar delil sayılır.

9. Aykırılık. Bu sözleşmeye aykırılıkta Kullanıcı doğan bütün zararı ve ayrıca 25.000.000 (yirmi beş milyon) Türk lirası cezai şartı
ödemeyi kabul eder; Geliştirici lisansı derhal sona erdirebilir.

10. Yetki. Uyuşmazlıklarda Adana mahkemeleri ve icra daireleri yetkilidir; Türk hukuku uygulanır.""")


def ozet() -> str:
    """Kabul edilen metnin sha256'sı (denetim kaydında: hangi metnin kabul edildiği sonradan ispatlanır)."""
    return hashlib.sha256(METIN.encode("utf-8")).hexdigest()
