/**
 * Oturum istekleri (T-13): giriş, çıkış, açık oturum. Çerez HttpOnly; tarayıcı kendisi taşır (istemci.ts, credentials same-origin).
 * Gövdede açık özellikler (ozellikler) gelir: ekran kapalı özelliğin bölümünü hiç çizmez (kural 8).
 */
import { istek } from './istemci'

export type Rol = 'yonetici' | 'personel'

export interface Ozellikler {
  mizan_ice_aktarma: boolean
  efatura_okuma: boolean
  kayit_onerisi: boolean
  onay_kuyrugu: boolean
  ekstre_okuma: boolean
  ekstre_pdf: boolean
  banka_eslestirme: boolean
  defter_ice_aktarma: boolean
  kayit_donemi: boolean
  luca_aktarim: boolean
  z_raporu_okuma: boolean
  defter_raporlari: boolean
  gelir_tablosu: boolean // T-58: Tekdüzen gelir tablosu (canlı mizanın 6xx akışlarından; açılış bakiyesi gerekmez)
  bilanco: boolean // T-59: özet bilanço (yüklü mizanın yaprak bakiyelerinden; açılış dahil, canlı değil)
  alis_hesap_gecmisi: boolean
  dovizli_oneri: boolean
  banka_cari_eslestirme: boolean
  banka_elle_cari: boolean // T-9 c ikinci kısım (K-28 a): banka hareketi elle cariye bağlanır (listeden ya da yeni cari)
  banka_karsi_hesap: boolean // T-9 c ikinci kısım (3) (K-43): elle karşı hesap ve öğrenme (cari ya da hesap önerisi)
  banka_kesinti_hesabi: boolean // T-49 (K-82): banka kesintisinin türü ve hesabı; elle banka giderinde hesap seçimi
  olcum_panosu: boolean
  hesap_plani_defterden: boolean // T-24: plan geçmiş defterle tamamlanır
  sektor_siniflandirma: boolean // T-28: alış kalemi faaliyet konusuna göre; kartta yan faaliyet kodları
  banka_fisi: boolean // T-9 c: onaylanan banka eşleşmelerinden gün başına banka fişi önerisi
  tevkifat_ogrenme: boolean // T-26 b: tevkifat tablosu geçmiş defterden ve onaylardan öğrenilir
  vergi_ogrenme: boolean // T-27 b: KDV dışı vergi türü başına onaydan öğrenilen hesap
  gec_fatura: boolean // T-17 b: geç gelen alış faturasında satırlar kurala göre yeniden kurulur
  yedekler: boolean // T-12 c: yöneticiye Yedekler sayfası
  tek_yukleme: boolean // T-32 deneme: mükellef sayfasında tek yükleme kutusu (dosyanın türünü program bulur)
  toplu_yukleme: boolean // T-50 (K-83): birden çok fatura dosyası birlikte yüklenir (Belgeler'de çoklu seçim, üst kutuda faturalar birlikte)
  isleme_merkezi: boolean // T-51 (K-84): onay kuyruğu iki sütun — belge (Standart / GİB görünümü) ve fiş; sayı kartları, önceki / sonraki
  toplu_onay: boolean // T-57: onay kuyruğunda "Hazır" öneriler seçilip tek seferde onaylanır (klasik liste; öğe başına fail-closed)
  pano: boolean // T-53 (K-86): menüde bekleyen sayısı, onay özetinde KDV ve vade, belgeyi büyütme / tam ekran / yazdırma
  bugun_yapilacaklar: boolean // T-34 deneme: Bugün sayfasında mükellef başına yapılacaklar
  ogrenilenler: boolean // T-35 deneme: mükellef sayfasında Öğrenilenler sekmesi
  kdv_durumu: boolean // T-38 deneme: KDV durumu sayfası (sunucu: KDV_DURUMU + KAYIT_DONEMI + ONAY_KUYRUGU — uç açıkken)
}

export interface Oturum {
  kullanici_adi: string
  ad_soyad: string
  rol: Rol
  buro: { id: string; ad: string }
  ozellikler: Ozellikler
  sozlesme?: { gerekli: boolean } // T-31: yalnız sözleşme bayrağı açıkken; gerekli = bu girişte henüz kabul edilmedi
  lisans?: OturumLisansi // T-31 2. parça: yalnız lisans zorunluyken (teslim paketi)
}

/** Lisansın oturumdaki özeti: geçerli değilse kapı çizilir; uyari = bitiş yaklaştı (eşik anahtarın süresine göre: aylıkta 7, yıllıkta 30 gün) */
export interface OturumLisansi {
  gecerli: boolean
  neden: string | null
  kalan_gun: number | null
  uyari: boolean
}

export const girisYap = (kullanici_adi: string, sifre: string) => istek<Oturum>('/api/oturum/giris', { yontem: 'POST', govde: { kullanici_adi, sifre } })
export const cikisYap = () => istek<{ cikis: boolean }>('/api/oturum/cikis', { yontem: 'POST' })
export const oturumAl = () => istek<Oturum>('/api/oturum')
