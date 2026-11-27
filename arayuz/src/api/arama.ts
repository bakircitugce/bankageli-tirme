/**
 * Genel arama (T-55; K-86; yalnız ozellikler.pano açıkken): büro içinde mükellef (unvan, VKN), fatura (numara, karşı taraf, karşı
 * tarafın VKN'si) ve hesap (kod, ad). Türkçe harflerde büyük-küçük ve noktalı-noktasız fark etmez (sunucu katlar). Özelliği kapalı
 * grubun alanı gelmez. Aranan en az 2 harf. Tutarlar metin.
 */
import { adres, istek } from './istemci'
import type { FisBilgisi } from './raporlar'

export const ARAMA_EN_AZ = 2

export interface MukellefSonucu {
  id: string
  unvan: string
  vkn: string
}

export interface FaturaSonucu {
  id: string
  mukellef_id: string
  mukellef: string
  numara: string
  tarih: string
  karsi_taraf: string
  odenecek: string
  para_birimi: string
  yon: FisBilgisi['yon']
  tur: FisBilgisi['belge_turu']
  oneri_id: string | null
  oneri_durumu: string | null
}

export interface HesapSonucu {
  mukellef_id: string
  mukellef: string
  kod: string
  ad: string
}

export interface AramaSonucu {
  q: string
  mukellefler: MukellefSonucu[]
  faturalar?: FaturaSonucu[]
  hesaplar?: HesapSonucu[]
}

export const ara = (q: string) => istek<AramaSonucu>(adres('/api/ara', { q }))
