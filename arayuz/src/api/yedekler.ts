/**
 * Yedekler istekleri (T-12 c; K-24, K-25, K-31) — yalnız yönetici, yalnız ozellikler.yedekler açıkken. Durum: parola belirlendi mi, son
 * yedek, liste, bekleyen istek, yedekcinin son bakışı ve hatası, uyarı kodları. "Şimdi yedek al" yedeği almaz, yedekciye istek bırakır.
 * Parola belirlenince kurtarma kodu cevapta BİR KEZ gelir (hiçbir yerde saklanmaz).
 */
import { istek } from './istemci'

export type YedekUyarisi = 'parola_yok' | 'ikinci_yer_yok' | 'yedek_yok' | 'eski_yedek' | 'yedekci_calismiyor' | 'son_hata'

export interface Yedek {
  dosya: string
  alindi: string // ISO zaman
  bayt: number
  dogrulandi: boolean
  sifreli: boolean
  ikinci_yer: boolean
  neden: 'otomatik' | 'istek' | 'elle'
}

export interface YedekDurumu {
  parola_var: boolean
  ikinci_yer: boolean
  son_yedek: Yedek | null
  yedekler: Yedek[]
  bekleyen_istek: { istendi: string } | null
  yedekci_son_bakis: string | null
  son_hata: string
  hata_zamani: string | null
  uyarilar: YedekUyarisi[]
}

export const yedekDurumu = () => istek<YedekDurumu>('/api/yedekler')
export const simdiYedekAl = () => istek<{ istek_id: number; yeni: boolean }>('/api/yedekler/simdi', { yontem: 'POST' })
export const yedekParolasiBelirle = (parola: string, parola_tekrar: string) =>
  istek<{ kurtarma_kodu: string }>('/api/yedekler/parola', { yontem: 'POST', govde: { parola, parola_tekrar } })
export const yedekParolasiYenile = (kurtarma_kodu: string, yeni_parola: string, yeni_parola_tekrar: string) =>
  istek<{ tamam: boolean }>('/api/yedekler/parola/yenile', { yontem: 'POST', govde: { kurtarma_kodu, yeni_parola, yeni_parola_tekrar } })
