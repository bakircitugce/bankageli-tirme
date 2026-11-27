/**
 * Onay kuyruğu istekleri (T-7). Kuyruk: bekleyen öneriler belge ve mükellef özetiyle + ölçüm sayıları (K-8). Karar: onayla
 * (olduğu gibi) ya da düzelt (satırlar); cevapta ne öğrenildiği (kural adayı, cari) ve güncel sayılar. Ertele: kuyruğun sonuna.
 * Tutarlar metin ("12860.00"), ekran dilinden bağımsız; biçimleme ekranda.
 * T-17 (ozellikler.kayit_donemi): kuyruk öğesi mükellefin kapanmış ayını taşır; onay / düzeltmede fiş tarihi ve KDV dönemi
 * gider, cevapta tarihler ve uyarılar (onceki_yil_faturasi) döner. Onaylı kayıtlar listesi ve ters kayıt.
 * T-17 b (ozellikler.gec_fatura): geç gelen fatura önizlemesi — seçilen tarihlerle satırların kurala göre hâli (kaydetmez); cevapta
 * "sure_gecmis_kdv" uyarısı.
 */
import type { KayitTarihleri } from '../onay/donem'
import { adres, istek } from './istemci'
import type { GuvenSeviyesi, KuralDurumu, Oneri, OneriDurumu, OneriSatiri } from './oneriler'

export interface KuyrukOgesi extends Oneri {
  mukellef_id: string
  mukellef_unvan: string
  ertelendi: string | null
  karar_veren: string
  karar_zamani: string | null
  karar_satirlari: OneriSatiri[] | null
  kapanmis_ay?: string | null // T-17: yalnız kayit_donemi açıkken
  z_raporu_id?: string | null // iş listesi 6: Z raporu belgesinin fotoğraf ve alanları
  para_birimi?: string // T-16: tutarın yanında ₺ değil belgenin para birimi
  kdv?: string // T-53: belgenin KDV toplamı — yalnız pano açıkken
  vade?: string | null // T-53: faturanın vadesi (ödeme bilgisinden; yoksa null) — yalnız pano açıkken
  mizan_yuklu?: boolean // #17: mükellefin mizanı (hesap planı) yüklü mü — false ise onay ekranı uyarır
}

export interface Kalibrasyon {
  karar: number
  onay: number
}

export interface OnaySayilari {
  bekleyen: number
  bekleyen_yuksek: number
  bekleyen_orta: number
  bekleyen_dusuk: number
  ertelenen: number
  uygulanamaz: number
  onaylanan: number
  duzeltilen: number
  bugun_onaylanan: number
  bugun_duzeltilen: number
  kalibrasyon: Record<GuvenSeviyesi, Kalibrasyon>
}

export interface KayitSatiri {
  hesap_kodu: string
  hesap_adi: string
  borc: string
  alacak: string
  aciklama?: string
}

export interface Ogrenilen {
  kural_id: string | null
  kural: string | null
  kural_durumu: KuralDurumu | null
  cari: string | null
  geri_bildirim: { kural_id: string; dogru: boolean; durum: KuralDurumu | null }[]
}

/** T-26 b: onaylanan tevkifatlı kayıttan öğrenilen tablo kaydı (rol + anahtar → hesap). */
export interface TevkifatIzi {
  rol: 'kesinti' | 'sorumlu' | 'matrah' | 'satis' | 'hesaplanan' | 'izleme_alacak' | 'izleme_borc'
  anahtar: string
  hesap_kodu: string
  hesap_adi: string
}

/** T-27 b: onaylanan kayıttan öğrenilen KDV dışı vergi hesabı (anahtar: vergi türü kodu; hesap kodu boşsa "ana satıra katılır"). */
export interface VergiIzi {
  rol: 'vergi'
  anahtar: string
  hesap_kodu: string
  hesap_adi: string
}

export interface KararSonucu {
  kayit_id: string
  durum: 'onaylandi' | 'duzeltildi'
  karar: 'onay' | 'duzeltme'
  ogrenilen: Ogrenilen
  sayilar: OnaySayilari
  fis_tarihi?: string
  kdv_donemi?: string
  uyarilar?: string[]
  tevkifat?: TevkifatIzi[] // T-26 b: yalnız tevkifatlı belgede ve ozellikler.tevkifat_ogrenme açıkken
  vergi?: VergiIzi[] // T-27 b: yalnız KDV dışı vergili belgede ve ozellikler.vergi_ogrenme açıkken
  yenilenen_oneri?: number // T-26 b / T-27 b: düzeltmeyle öğrenilen hesaplar onay bekleyen bu kadar öneriye işlendi
}

export interface Kayit {
  id: string
  mukellef_id: string
  belge_id: string
  karar: 'onay' | 'duzeltme'
  satirlar: KayitSatiri[]
  onaylayan: string
  olusturuldu: string
  aktarim_durumu: 'bekliyor' | 'aktarildi' | 'hata'
  numara: string
  yon: 'gelen' | 'giden'
  tarih: string
  karsi_taraf_unvan: string
  odenecek: string
  belge_turu?: 'efatura' | 'earsiv' | 'z_raporu'
  fis_tarihi: string | null
  kdv_donemi: string | null
  tur: 'olagan' | 'ters'
  asil_kayit_id: string | null
  durum: 'gecerli' | 'ters_cevrildi'
  ters_ceviren: string
  ters_cevrilme: string | null
  gerekce: string
  kdv_duzeltmesi: boolean
}

export interface TersKayitIstegi {
  fis_tarihi?: string
  gerekce: string
  yeniden_onaya: boolean
}

export interface TersKayitSonucu {
  ters_kayit_id: string
  asil_kayit_id: string
  fis_tarihi: string
  kdv_donemi: string | null
  kdv_duzeltmesi: boolean
  oneri_id: string | null
}

export interface KuyrukSorgusu {
  durum?: OneriDurumu
  seviye?: GuvenSeviyesi
  mukellef_id?: string
}

export const kuyruk = (sorgu: KuyrukSorgusu = {}) => {
  const temiz: Record<string, string> = {}
  for (const [ad, deger] of Object.entries(sorgu)) if (deger) temiz[ad] = deger
  return istek<{ oneriler: KuyrukOgesi[]; sayilar: OnaySayilari }>(adres('/api/onay/kuyruk', temiz))
}
/** Büronun sayıları; mükellef verilirse yalnız onunki (T-32: mükellef sayfasının bekleyen işleri) */
export const onaySayilari = (mukellefId?: string) =>
  istek<OnaySayilari>(adres('/api/onay/sayilar', mukellefId ? { mukellef_id: mukellefId } : {}))
export const onayla = (oneriId: string, tarihler?: KayitTarihleri) =>
  istek<KararSonucu>(`/api/onay/${oneriId}/onayla`, tarihler ? { yontem: 'POST', govde: tarihler } : { yontem: 'POST' })
export const duzelt = (oneriId: string, satirlar: KayitSatiri[], tarihler?: KayitTarihleri) =>
  istek<KararSonucu>(`/api/onay/${oneriId}/duzelt`, { yontem: 'POST', govde: { satirlar, ...tarihler } })
export const kayitlar = (mukellefId: string) => istek<{ kayitlar: Kayit[] }>(adres('/api/onay/kayitlar', { mukellef_id: mukellefId })).then((c) => c.kayitlar)
export const tersKayit = (kayitId: string, govde: TersKayitIstegi) =>
  istek<TersKayitSonucu>(`/api/onay/kayitlar/${kayitId}/ters`, { yontem: 'POST', govde })
export interface GecFaturaNedeni {
  kod: string
  yil?: number
  hesap?: string
  son_donem?: string // "YYYY-AA"
}
export interface GecFaturaOnizleme {
  uygulanir: boolean
  satirlar: OneriSatiri[]
  nedenler: GecFaturaNedeni[]
}
export const gecFaturaOnizle = (oneriId: string, tarihler: KayitTarihleri) =>
  istek<GecFaturaOnizleme>(`/api/onay/${oneriId}/gec-fatura`, { yontem: 'POST', govde: tarihler })
export const ertele = (oneriId: string) => istek<KuyrukOgesi>(`/api/onay/${oneriId}/ertele`, { yontem: 'POST' })

export interface TopluOnaySonucu {
  onaylanan: { oneri_id: string; kayit_id: string; durum: 'onaylandi' | 'duzeltildi' }[]
  atlanan: { oneri_id: string; kod: string; mesaj: string }[]
  sayilar: OnaySayilari
}
/** T-57: "Hazır" önerileri toplu onay — her öğe sunucuda kendi savepoint'inde tek-tek onaydan geçer; atlananlar kod + mesajıyla döner. */
export const topluOnayla = (oneriIds: string[]) =>
  istek<TopluOnaySonucu>('/api/onay/toplu-onayla', { yontem: 'POST', govde: { oneri_ids: oneriIds } })
