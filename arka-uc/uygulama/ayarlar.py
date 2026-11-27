"""
Ayarlar — ortam değişkenlerinden okunur (geliştirmede depo kökündeki .env, kutuda compose verir).

Gizli değerler (veritabanı şifresi) koda yazılmaz. Zorunlu ayar yoksa ya da bir değer geçersizse uygulama
açılışta AÇIK hata verir (AyarEksik); sessizce varsayılanla çalışmaz.

Yeni özellik deseni (kararlar K-9): her yeni özellik bir bayrağın arkasında KAPALI başlar. Kapalıyken uygulama o
özellik hiç yokmuş gibi davranır (uç yok → 404, gövdede alan yok, ekranda düğme yok). Bayrak adı ortamda büyük
harf ve Türkçe karaktersizdir (MIZAN_ICE_AKTARMA); değerleri true/1/evet ya da false/0/hayir.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


class AyarEksik(RuntimeError):
    """Zorunlu bir ortam değişkeni yok ya da değeri geçersiz."""


@dataclass(frozen=True)
class Ayarlar:
    veritabani_url: str
    dosya_en_cok_mb: int = 20  # yüklenen tek dosyanın üst sınırı (mizan, ekstre, XML); aşan istek 413 cok_buyuk
    # T-13 oturum: çerezli oturum süresi (kayan), çerezin yalnız https'te gitmesi (canlıda true), bcrypt maliyeti (testte 4),
    # ardışık başarısız giriş eşiği ve kilit süresi. İlk yönetici kurulum adımında ortamdan açılır (kurulum.py).
    oturum_suresi_dk: int = 480
    cerez_guvenli: bool = False
    sifre_maliyeti: int = 12
    kilit_esigi: int = 5
    kilit_suresi_dk: int = 15
    # T-12 b güvenlik: uygulama veritabanına sınırlı hesapla (süper kullanıcı değil, yalıtımı atlayamaz, tablo sahibi değil) bağlanmak
    # ZORUNDA mı. Açıkken sınırsız hesapla açılmaz (fail-closed); kapalıyken yalnız uyarı yazılır (geliştirmede tek hesap). Pakette açık.
    sinirli_hesap_zorunlu: bool = False
    # T-2 mizan içe aktarma: bir mizan Excel'inden hesap planı, numaralandırma düzeni, KDV alt kod düzeni, banka hesapları
    # ve cari listeleri çıkarılır. Yeni özellik KAPALI başlar: kapalıyken uç yok (404), ekranda düğme yok.
    mizan_ice_aktarma: bool = False
    # T-4 e-fatura okuma: UBL-TR XML ve ZIP paketi mükellefe belge olarak yüklenir. KAPALI başlar (uç yok → 404, ekranda bölüm yok).
    efatura_okuma: bool = False
    # T-6 kayıt önerisi: belge için kayıt satırları, güven ve nedenler; öğrenen kurallar. KAPALI başlar. Gölgedeki kural
    # ardışık `kural_etkinlesme_esigi` doğruyla etkin olur (shadow-then-enforce).
    kayit_onerisi: bool = False
    kural_etkinlesme_esigi: int = 3
    # T-7 onay kuyruğu: bekleyen öneriler tek ekranda onaylanır ya da düzeltilir; karar kayıt yazar, kural ve cari öğretir.
    # KAPALI başlar (uç yok → 404, rayda düğme yok). Öneri bayrağı (KAYIT_ONERISI) kapalıysa kuyruk boş kalır.
    onay_kuyrugu: bool = False
    # T-5 banka ekstresi: Excel/CSV hesap hareketleri ve MT940 mükellefe yüklenir, 102 hesabıyla eşleşir. KAPALI başlar.
    ekstre_okuma: bool = False
    # T-5 b PDF ekstre: metinli PDF dökümü (tanınan banka düzenleri, ekstre/pdf/). KAPALI başlar: kapalıyken PDF eskisi gibi
    # "bicim_desteklenmiyor", ekranda dosya seçici PDF almaz. Ekstre bayrağı (EKSTRE_OKUMA) kapalıysa uç zaten yok.
    ekstre_pdf: bool = False
    # T-9 banka eşleştirme: ekstre hareketi ↔ fatura / POS / banka gideri; müşavir onaylar. KAPALI başlar.
    banka_eslestirme: bool = False
    # T-20 geçmiş defter: yevmiye defteri dökümü yüklenir, carilerin geçmiş açıklamaları öğrenilir; öneri motoru cariyi bunlarla da
    # arar. KAPALI başlar: kapalıyken uç yok (404), kartta bölüm yok, motor öğrenilenlere bakmaz.
    defter_ice_aktarma: bool = False
    # T-17 dönem ve ters kayıt (K-20): kayıtta fiş tarihi ve KDV dönemi, mükellefin kapanmış ayı (dönem kilidi), ters kayıt.
    # KAPALI başlar: kapalıyken dönem ve ters kayıt uçları yok (404), gövdelerde T-17 alanları yok, ekranda bölüm yok.
    kayit_donemi: bool = False
    # T-8 Luca aktarımı: onaylanan kayıtlardan Luca fiş aktarım Excel'i (iki yoldan doğrulanır), indirme, "Luca'ya aldım" / iptal.
    # KAPALI başlar: kapalıyken uç yok (404), kartta bölüm yok. Fiş tarihi ister (KAYIT_DONEMI): tarihsiz kayıt aktarılmaz.
    luca_aktarim: bool = False
    # İş listesi 6 Z raporu: yazar kasa gün sonu raporunun fotoğrafı görüntüden okunur, kontrol edilir, müşavir tamamlar; tutarlı Z raporu
    # belge olur ve kayıt önerisine gider. KAPALI başlar: kapalıyken uç yok (404), kartta bölüm yok. Görüntü okuma motoru ister (T-18).
    z_raporu_okuma: bool = False
    # T-19 defter görünümleri: onaylanan kayıtlardan yevmiye, mizan, muavin (iki yoldan toplam). KAPALI başlar: kapalıyken uç yok (404),
    # kartta bölüm yok. Fiş tarihi ister (KAYIT_DONEMI): tarihsiz kayıt deftere girmez.
    defter_raporlari: bool = False
    # T-58 gelir tablosu: Constat'ta onaylanan dönem kayıtlarından Tekdüzen gelir tablosu (6xx akışları; açılış bakiyesi gerekmez).
    # Defter raporları (DEFTER_RAPORLARI) ister. KAPALI başlar: kapalıyken uç yok (404), Defterler'de sekme yok. Bilanço DEĞİL
    # (bilanço dönem sonu bakiyesi = açılış gerektirir; canlı veriyle yapılmaz).
    gelir_tablosu: bool = False
    # T-59 bilanço: mükellefin YÜKLÜ mizanının yaprak bakiyelerinden özet bilanço (açılış dahil; canlı DEĞİL, snapshot). Defter
    # raporları (DEFTER_RAPORLARI) ister. KAPALI başlar: kapalıyken uç yok (404), Defterler'de sekme yok. Mizan yoksa bilanço üretilmez.
    bilanco: bool = False
    # T-22 alışta mal / gider ayrımı: geçmiş defterin alış fişlerinden satıcı başına alışın yazıldığı hesap öğrenilir; carisi bulunan
    # satıcının yeni faturasında baskın hesap önerilir (kuraldan sonra, kelimeden önce). KAPALI başlar: kapalıyken motor geçmişe hiç
    # bakmaz, defter gövdesinde ve ekranda alış sayıları yok. Geçmiş defter ister (DEFTER_ICE_AKTARMA). İzler her yüklemede yazılır
    # (bayrak sonra açılınca defteri yeniden yüklemek gerekmesin).
    alis_hesap_gecmisi: bool = False
    # T-16 dövizli fatura: faturadaki kurla (PricingExchangeRate) tutarlar TL'ye çevrilir, öneri üretilir (cari ödenecek × kur; matrah
    # farktan). KAPALI başlar: kapalıyken dövizli fatura eskisi gibi öneri almaz (doviz_v1_yok). Kur okuma ve kur uyarıları bayraksız
    # (belgeyi doğru okumak); tutarın yanında belgenin para birimi de bayraksız (₺ yazmak yanlıştı).
    dovizli_oneri: bool = False
    # İş listesi 10 (T-9 b) cari eşleştirme: faturası bulunamayan banka hareketinin carisi açıklamadaki addan bulunur ("cari" türü).
    # KAPALI başlar: kapalıyken motora cari verilmez, eşleşmeler eskisi gibi. Banka eşleştirme ister (BANKA_ESLESTIRME).
    banka_cari_eslestirme: bool = False
    # T-9 c ikinci kısım (K-28 b) açıklamadaki fatura numarası: numarası TAM geçen, yönü ve karşı tarafı (ad / VKN) tutan fatura en güçlü
    # aday; numarayla alınan fatura başka hareketin tutar adayı olmaz. KAPALI başlar: kapalıyken motor numaraya bakmaz (v2 davranışı).
    banka_fatura_numarasi: bool = False
    # T-9 c ikinci kısım (K-28 a) elle cari bağlama: banka hareketi elle bir cariye bağlanır (listeden ya da yeni cari, kodu program
    # önerir). KAPALI başlar: kapalıyken "cari" elle bağlanmaz, cari uçları 404. Seçimin öğrenilmesi BANKA_KARSI_HESAP'ta (bütün hesapları
    # taşıyan bellek gerekir: yalnız carili bellek gerçek veride ortak / kasa hareketine cari önerdi, T-9 c (2) ölçümü).
    banka_elle_cari: bool = False
    # T-9 c ikinci kısım (3) (K-43, K-59) karşı hesabı öğrenme: "hesap" elle bağlanır (planın yaprağı; 102 / 120 / 320 dışı) ve müşavirin
    # kararları + geçmiş defterin banka fişleri bellek olur — temizlenmiş açıklaması ≥ 0,80 benzeyen ve tek hesap çıkan harekete o hesap
    # (120 / 320 ise cari) orta güvenle önerilir; ortaklar ve kasa önerilir ama hiçbir zaman kendiliğinden yazılmaz. KAPALI başlar.
    banka_karsi_hesap: bool = False
    # T-49 (K-82) banka kesintisinin türü ve hesabı: para çıkışında kesinti türü (BSMV, kredi faizi, POS komisyonu, hizmet ücreti, kredi
    # kartı borcu) açıklamadan tanınır, hesap önce büronun geçmişinden (açıklama öğrenmesi, sonra tür belleği: müşavirin kararı, yoksa
    # geçmiş defter), geçmiş yoksa Tuğçe'nin tablosundan seçilir ve eşleşmede görünür; elle banka giderinde hesap seçilir, banka fişi o
    # hesabı yazar. KAPALI başlar: kapalıyken motor v6 gibi (banka gideri hesapsız, fiş 780), elle banka giderine hesap verilmez.
    banka_kesinti_hesabi: bool = False
    # T-11 ölçüm panosu (K-8): değişmeden onay oranı, düzeltme, kalibrasyon hatası, belge başına süre, sonradan ters çevrilen; büro ve
    # mükellef bazında. KAPALI başlar: kapalıyken uç yok (404), rayda sayfa yok.
    olcum_panosu: bool = False
    # T-24 hesap planı (K-34 b): geçmiş defterde görülüp mizanda olmayan hesaplar plana "defterden" eklenir, düzen birleşik plandan yeniden
    # çıkarılır (mizan ya da defter yüklenince). KAPALI başlar: kapalıyken plan yalnız mizandır, gövdelerde plan alanları yok, ekranda
    # satır yok. Geçmiş defter ister (DEFTER_ICE_AKTARMA). Defterin hesapları her yüklemede yazılır (bayrak sonra açılınca defteri
    # yeniden yüklemek ya da mizanı yeniden yüklemek planı tamamlar).
    hesap_plani_defterden: bool = False
    # T-26 tevkifat (K-36, K-46): tevkifatlı faturada mükellefin planındaki adlardan çıkarılan tevkifat tablosu kullanılır (alışta KDV iki
    # satır, 360 orana göre, matrah tevkifat koduna göre; satışta tevkifatlı satış ve hesaplanan KDV kırılımı, 136 / 392 izleme çifti).
    # KAPALI başlar: kapalıyken tevkifatlı fatura eskisi gibi önerilir (tek KDV satırı, 360'ın en çok kullanılan tevkifat kırılımı).
    tevkifat_tablosu: bool = False
    # T-26 b tevkifat öğrenmesi (K-36 a, d; K-61): tevkifat tablosu adların üstüne geçmiş defterin tevkifatlı fişlerinden ve müşavirin
    # onayladığı tevkifatlı kayıtlardan öğrenilir (öncelik onay → defter → ad), hemen kullanılır, öneride kaynağı yazar; düzeltme onay
    # bekleyen öteki tevkifatlı önerileri yeniler. TEVKIFAT_TABLOSU ile birlikte çalışır. KAPALI başlar: kapalıyken tablo yalnız adlardan.
    tevkifat_ogrenme: bool = False
    # T-27 b KDV dışı vergilerde öğrenme (K-38 c, K-62): müşavir bir vergi türünü bir hesaba taşıyınca o tür (yalnız o tür) bir sonraki
    # faturada ayrı satırda o hesaba önerilir; düzeltme onay bekleyen KDV dışı vergili önerileri yeniler. Özel iletişim vergisi için "gidere
    # kat" öğrenilmez (kanun). KAPALI başlar: kapalıyken yalnız ÖİV ayrı satırda (T-27), öteki vergiler ana satıra.
    vergi_ogrenme: bool = False
    # T-28 sektöre göre sınıflandırma (K-48): alış kalemi mükellefin faaliyet konusuna (ana ve yan NACE kodlarının tanımları) giriyorsa mal
    # (ticaret 153, imalat 150, hizmet 740); tanınmayan kalemde sektörün varsayılanı (imalat 150, hizmet 740; ticaret bugünkü gibi 153).
    # Mükellef kartında yan faaliyet kodları ve faaliyet ucu. KAPALI başlar: kapalıyken öneri eskisi gibi, kartta yan kod alanı yok, uç 404.
    sektor_siniflandirma: bool = False
    # T-29 sabit kıymet (K-49): demirbaş / taşıt / makine kalemi değerlendirilir — demirbaşta yıl sınırının altı gider ("doğrudan gider
    # yazılabilir"), üstü sabit kıymet; makine ve taşıtta alt sınır yok; sabit kıymet önerisi en çok orta güven, onay ekranında üç soru.
    # KAPALI başlar: kapalıyken demirbaş eskisi gibi 255. Sınır tablosu (yıl → doğrudan gider yazma haddi, VUK 313) her yıl güncellenir:
    # SABIT_KIYMET_SINIRLARI="2026:12000,2027:…"; yılın sınırı yoksa tutar kontrolü yapılmaz (uydurulmaz), müşaviri uyarır.
    sabit_kiymet: bool = False
    # T-23 iade faturası (K-30 a): satıştan iade (gelen) ve alıştan iade (giden) kalıplarıyla öneri; hesaplar planın adlarından, güven en
    # çok orta. KAPALI başlar: kapalıyken iade faturası eskisi gibi "uygulanamaz" (müşavir elle kaydeder).
    iade_onerisi: bool = False
    # T-9 c banka günü fişi (K-27): onaylanmış / elle bağlanmış banka eşleşmelerinden 102 hesabı ve gün başına tek fiş önerisi (tahsilat,
    # ödeme, POS, banka masrafı, transfer) → onay kuyruğu → Luca. Banka eşleştirme ve kayıt önerisi ister. KAPALI başlar: kapalıyken uç 404,
    # ekranda düğme yok.
    banka_fisi: bool = False
    # T-17 b geç gelen fatura (K-39, K-47): alış faturasının fişi sonraki yıla düşünce onay ekranında satırlar kurala göre yeniden
    # kurulur (gider ve mal 689'a; KDV süresi geçtiyse KDV de), müşavir kaydeder; 689 seçimi hatırlanır; süresi geçmiş KDV 191'de
    # kalırsa uyarı. Kayıt dönemi ve onay kuyruğu ister. KAPALI başlar: kapalıyken uç 404, ekranda yeniden kurma yok.
    gec_fatura: bool = False
    # T-30 ilk kısım ay sonu KDV durumu (K-50): GET /api/kdv-durumu — mükellef başına hesaplanan, indirilecek, sorumlu sıfatıyla,
    # devreden, fark; yalnız onaylanan kayıtlardan, KDV dönemine göre. Kayıt dönemi ve onay kuyruğu ister. KAPALI başlar: kapalıyken
    # uç 404. Sayfası arayüz işinde (K-50 d).
    kdv_durumu: bool = False
    # T-12 c Yedekler sayfası (K-24, K-25, K-31): yöneticiye yedek durumu, "Şimdi yedek al" (yedekciye istek), yedek parolası ve kurtarma
    # kodu. Yedeği uygulama almaz (yedekci hizmeti, süper hesap). KAPALI başlar: kapalıyken uçlar 404, rayda düğme yok.
    yedekler: bool = False
    # T-32 deneme tek yükleme kutusu: mükellef sayfasında her türlü dosya tek yere bırakılır; program dosyanın içine bakıp ne olduğunu
    # söyler (kaydetmeden), kullanıcı onaylar ya da türü değiştirir, dosya o türün kendi ucuna gider. KAPALI başlar: kapalıyken uç 404,
    # ekranda kutu yok.
    tek_yukleme: bool = False
    # T-50 (K-83) toplu fatura yükleme: Belgeler'de birden çok XML / ZIP seçilir, üstteki yükleme kutusunda birden çok dosya
    # bırakılınca faturalar birlikte yüklenir (dosyalar sırayla, faturanın kendi ucuna; sonuç tek özette). Yalnız ekran: yeni uç yok.
    # KAPALI başlar: kapalıyken eskisi gibi bir seferde bir dosya.
    toplu_yukleme: bool = False
    # T-51 (K-84) işleme merkezi: onay kuyruğu iki sütun — solda belge (Standart görünüm / GİB görünümü düğmeleri), sağda fiş ve karar;
    # üstte sayı kartları ve önceki / sonraki. Yüklemede faturanın aslı ve görünüm şablonu saklanır; GİB görünümü ucu şablonu dosya ve ağ
    # erişimi kapalı uygular, çıktıyı temizler. KAPALI başlar: kapalıyken eski onay ekranı, uç 404, aslı saklanmaz, gövdede alan yok.
    isleme_merkezi: bool = False
    # T-57 toplu onay: onay kuyruğunda "Hazır" (yüksek güven) önerilerden birkaçı seçilip tek seferde onaylanır (olduğu gibi; düzeltme
    # toplu yapılmaz). Her öğe kendi savepoint'inde, tek-tek onaydaki bütün fail-closed kapılarından (dengesiz, cari kodu başkasında,
    # dönem kapalı, karar verilmiş) geçer; geçemeyen ATLANIR ve sebebiyle raporlanır. KAPALI başlar: kapalıyken uç yok (404), ekranda
    # seçim kutusu ve toplu çubuk yok. Onay kuyruğu ister (ONAY_KUYRUGU).
    toplu_onay: bool = False
    # T-53 (K-86) pano, birinci parça (Tuğçe'nin 23.11 taslağının kalanı): menüde onay kuyruğunun bekleyen sayısı; onay ekranının
    # özetinde KDV ve vade; belgeyi büyütme / küçültme / tam ekran / yazdırma. KAPALI başlar: kuyruk gövdesinde kdv / vade yok, menüde
    # sayı yok, belge bölmesinde yeni düğme yok.
    pano: bool = False
    # T-34 deneme Bugün sayfası: büronun mükellef başına yapılacakları (onay bekleyen belge, kararı bekleyen banka hareketi, Luca'ya
    # aktarılmayı bekleyen kayıt, mizanı yok / eski) tek listede; satır işin yerine götürür. KAPALI başlar: kapalıyken uç 404, Bugün
    # sayfası eskisi gibi (son mükellefler).
    bugun_yapilacaklar: bool = False
    # T-35 deneme Öğrenilenler ekranı (K-36 f): mükellef sayfasında programın öğrendikleri tek sekmede — kayıt kuralları, cari eşlemeleri,
    # tevkifat tablosu, KDV dışı vergi hesapları, banka açıklama kalıpları; her biri kaynağıyla. KAPALI başlar: kapalıyken uç 404, sekme
    # yok, kurallar eskisi gibi Ayarlar'da.
    ogrenilenler: bool = False
    # T-31 açılış sözleşmesi (K-52): her girişte kullanım sözleşmesi; "okudum, anladım, kabul ediyorum" denmeden veri uçları 403. KAPALI
    # başlar; metin Mehmet'le kesinleşip bir hukukçuya gösterilmeden pakette de açılmaz (sozlesme_metni.py TASLAK).
    sozlesme: bool = False
    # T-31 2. parça lisans (K-52): program yalnız Geliştirici'nin imzaladığı, bu kuruluma bağlı ve süresi dolmamış anahtarla açılır
    # (lisans/). 🔴 Teslim paketinde bu ayar KULLANILMAZ: lisans her zaman zorunlu, açık anahtar yapımda gömülü (lisans/paket.py) —
    # ortamla kapatılamaz, başka anahtara çevrilemez. Bu iki ayar yalnız geliştirmede ve testte denemek içindir; zorunluyken açık anahtar
    # yoksa ya da bozuksa uygulama açılmaz.
    lisans_zorunlu: bool = False
    lisans_acik_anahtar: str = ""
    # T-41 gizli paket izi (K-72; lisans/iz.py): verilirse kurulum numarası bu izi örtülü taşır. Yalnız geliştirmede ve testte denemek
    # için; teslim paketinde iz yapımda gömülür (lisans/paket.py IZ), bu ayar işlemez. Lisans zorunluyken geçersiz iz açılışı durdurur.
    lisans_paket_izi: str = ""
    sabit_kiymet_sinirlari: tuple[tuple[int, str], ...] = ((2026, "12000"),)

    @property
    def sabit_kiymet_tablosu(self) -> dict[int, Decimal] | None:
        """Bayrak açıksa yıl → sınır; kapalıysa None (motor sabit kıymete hiç bakmaz)."""
        return {yil: Decimal(tutar) for yil, tutar in self.sabit_kiymet_sinirlari} if self.sabit_kiymet else None


def _evet_hayir(kaynak: Mapping[str, str], ad: str, varsayilan: bool) -> bool:
    ham = kaynak.get(ad, "").strip().lower()
    if not ham:
        return varsayilan
    if ham in ("true", "1", "evet"):
        return True
    if ham in ("false", "0", "hayir", "hayır"):
        return False
    raise AyarEksik(f"{ad} geçersiz: true ya da false olmalı")


def _tam_sayi(kaynak: Mapping[str, str], ad: str, varsayilan: int, en_az: int, en_cok: int) -> int:
    ham = kaynak.get(ad, "").strip()
    if not ham:
        return varsayilan
    if not ham.isdigit() or not en_az <= int(ham) <= en_cok:
        raise AyarEksik(f"{ad} geçersiz: {en_az}–{en_cok} arası tam sayı olmalı")
    return int(ham)


def _sinir_tablosu(kaynak: Mapping[str, str]) -> tuple[tuple[int, str], ...]:
    """SABIT_KIYMET_SINIRLARI="2026:12000,2027:15000" → ((2026, "12000"), …); boşsa 2026 (resmî metin, K-49); bozuksa açılmaz."""
    ham = kaynak.get("SABIT_KIYMET_SINIRLARI", "").strip()
    if not ham:
        return ((2026, "12000"),)
    tablo: dict[int, str] = {}
    for parca in ham.split(","):
        yil, _, tutar = parca.strip().partition(":")
        try:
            gecerli = yil.strip().isdigit() and 2000 <= int(yil) <= 2100 and Decimal(tutar.strip()) > 0
        except InvalidOperation:
            gecerli = False
        if not gecerli or int(yil) in tablo:
            raise AyarEksik("SABIT_KIYMET_SINIRLARI geçersiz: YIL:TUTAR,YIL:TUTAR biçiminde olmalı (ör. 2026:12000)")
        tablo[int(yil)] = str(Decimal(tutar.strip()))
    return tuple(sorted(tablo.items()))


def ayarlari_oku(ortam: Mapping[str, str] | None = None) -> Ayarlar:
    """Ortamdan ayarları okur. Testlerde `ortam` ile sözlük verilir."""
    kaynak = os.environ if ortam is None else ortam
    url = kaynak.get("VERITABANI_URL", "").strip()
    if not url:
        raise AyarEksik("VERITABANI_URL tanımlı değil (.env ya da ortam değişkeni)")
    return Ayarlar(
        veritabani_url=url,
        dosya_en_cok_mb=_tam_sayi(kaynak, "DOSYA_EN_COK_MB", 20, 1, 200),
        oturum_suresi_dk=_tam_sayi(kaynak, "OTURUM_SURESI_DAKIKA", 480, 5, 24 * 60),
        cerez_guvenli=_evet_hayir(kaynak, "OTURUM_CEREZ_GUVENLI", False),
        sifre_maliyeti=_tam_sayi(kaynak, "SIFRE_MALIYETI", 12, 4, 15),
        kilit_esigi=_tam_sayi(kaynak, "GIRIS_KILIT_ESIGI", 5, 3, 20),
        kilit_suresi_dk=_tam_sayi(kaynak, "GIRIS_KILIT_DAKIKA", 15, 1, 24 * 60),
        sinirli_hesap_zorunlu=_evet_hayir(kaynak, "SINIRLI_HESAP_ZORUNLU", False),
        mizan_ice_aktarma=_evet_hayir(kaynak, "MIZAN_ICE_AKTARMA", False),
        efatura_okuma=_evet_hayir(kaynak, "EFATURA_OKUMA", False),
        kayit_onerisi=_evet_hayir(kaynak, "KAYIT_ONERISI", False),
        kural_etkinlesme_esigi=_tam_sayi(kaynak, "KURAL_ETKINLESME_ESIGI", 3, 1, 20),
        onay_kuyrugu=_evet_hayir(kaynak, "ONAY_KUYRUGU", False),
        ekstre_okuma=_evet_hayir(kaynak, "EKSTRE_OKUMA", False),
        ekstre_pdf=_evet_hayir(kaynak, "EKSTRE_PDF", False),
        banka_eslestirme=_evet_hayir(kaynak, "BANKA_ESLESTIRME", False),
        defter_ice_aktarma=_evet_hayir(kaynak, "DEFTER_ICE_AKTARMA", False),
        kayit_donemi=_evet_hayir(kaynak, "KAYIT_DONEMI", False),
        luca_aktarim=_evet_hayir(kaynak, "LUCA_AKTARIM", False),
        z_raporu_okuma=_evet_hayir(kaynak, "Z_RAPORU_OKUMA", False),
        defter_raporlari=_evet_hayir(kaynak, "DEFTER_RAPORLARI", False),
        gelir_tablosu=_evet_hayir(kaynak, "GELIR_TABLOSU", False),
        bilanco=_evet_hayir(kaynak, "BILANCO", False),
        alis_hesap_gecmisi=_evet_hayir(kaynak, "ALIS_HESAP_GECMISI", False),
        dovizli_oneri=_evet_hayir(kaynak, "DOVIZLI_ONERI", False),
        banka_cari_eslestirme=_evet_hayir(kaynak, "BANKA_CARI_ESLESTIRME", False),
        banka_fatura_numarasi=_evet_hayir(kaynak, "BANKA_FATURA_NUMARASI", False),
        banka_elle_cari=_evet_hayir(kaynak, "BANKA_ELLE_CARI", False),
        banka_karsi_hesap=_evet_hayir(kaynak, "BANKA_KARSI_HESAP", False),
        banka_kesinti_hesabi=_evet_hayir(kaynak, "BANKA_KESINTI_HESABI", False),
        olcum_panosu=_evet_hayir(kaynak, "OLCUM_PANOSU", False),
        hesap_plani_defterden=_evet_hayir(kaynak, "HESAP_PLANI_DEFTERDEN", False),
        tevkifat_tablosu=_evet_hayir(kaynak, "TEVKIFAT_TABLOSU", False),
        tevkifat_ogrenme=_evet_hayir(kaynak, "TEVKIFAT_OGRENME", False),
        vergi_ogrenme=_evet_hayir(kaynak, "VERGI_OGRENME", False),
        sektor_siniflandirma=_evet_hayir(kaynak, "SEKTOR_SINIFLANDIRMA", False),
        sabit_kiymet=_evet_hayir(kaynak, "SABIT_KIYMET", False),
        iade_onerisi=_evet_hayir(kaynak, "IADE_ONERISI", False),
        banka_fisi=_evet_hayir(kaynak, "BANKA_FISI", False),
        gec_fatura=_evet_hayir(kaynak, "GEC_FATURA", False),
        kdv_durumu=_evet_hayir(kaynak, "KDV_DURUMU", False),
        yedekler=_evet_hayir(kaynak, "YEDEKLER", False),
        tek_yukleme=_evet_hayir(kaynak, "TEK_YUKLEME", False),
        toplu_yukleme=_evet_hayir(kaynak, "TOPLU_YUKLEME", False),
        isleme_merkezi=_evet_hayir(kaynak, "ISLEME_MERKEZI", False),
        toplu_onay=_evet_hayir(kaynak, "TOPLU_ONAY", False),
        pano=_evet_hayir(kaynak, "PANO", False),
        bugun_yapilacaklar=_evet_hayir(kaynak, "BUGUN_YAPILACAKLAR", False),
        ogrenilenler=_evet_hayir(kaynak, "OGRENILENLER", False),
        sozlesme=_evet_hayir(kaynak, "SOZLESME", False),
        lisans_zorunlu=_evet_hayir(kaynak, "LISANS_ZORUNLU", False),
        lisans_acik_anahtar=kaynak.get("LISANS_ACIK_ANAHTAR", "").strip(),
        lisans_paket_izi=kaynak.get("LISANS_PAKET_IZI", "").strip().upper(),
        sabit_kiymet_sinirlari=_sinir_tablosu(kaynak),
    )
