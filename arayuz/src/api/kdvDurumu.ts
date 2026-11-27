/**
 * KDV durumu isteği (T-30, K-50; T-38 deneme sayfası): ay sonu KDV özeti, büro geneli — her mükellef bir satır. Tutarlar metin (kural 5).
 * Rakamlar yalnız Constat'ta onaylanan kayıtlardan, KDV dönemine göre (kapsam "yalniz_constat"); muhasebe programına doğrudan girilenler
 * yok. Yalnız ozellikler.kdv_durumu açıkken istenir.
 */
import { adres, istek } from './istemci'

export interface KdvSatiri {
  mukellef_id: string
  unvan: string
  hesaplanan: string
  indirilecek: string
  sorumlu_indirilecek: string // sorumlu sıfatıyla indirilecek: farka girmez
  sorumlu_odenecek: string // 2 No'lu beyannameyle ödenecek (sorumlu sıfatıyla)
  devreden_onceki: string | null // null: bilinmiyor (zincirin ilk ayı, mizan bu ayın hemen öncesinde bitmiyor)
  devreden_kaynagi: 'mizan' | 'onceki_ay' | null
  devreden_kesin: boolean // zincir bilinen bir başlangıçtan mı geliyor; değilse sonuç devreden bilinmeden hesaplandı
  fark: string
  odenecek: string
  sonraki_devreden: string
  kayit: number
  bekleyen: number // onay bekleyen belge: rakam eksik olabilir
  kapali: boolean // ay kapatılmış (KDV'si beyan edilmiş)
}

export interface KdvDurumu {
  ay: string
  kapsam: 'yalniz_constat'
  satirlar: KdvSatiri[]
}

export const kdvDurumu = (ay: string) => istek<KdvDurumu>(adres('/api/kdv-durumu', { ay }))
