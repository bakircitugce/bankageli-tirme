/**
 * Benzer faturalar (T-56; K-86 g; yalnız ozellikler.pano ve onay kuyruğu açıkken): onaydaki faturanın karşı tarafından aynı mükellefe
 * gelen / giden öteki faturalar, yeniden eskiye, en çok 5 — her birinin durumu (kayıtlı: kaydın ana hesabıyla; onay bekliyor; kaydı yok).
 * Karşı tarafı olmayan belgede (Z raporu, banka fişi) liste boş. Tutarlar metin.
 */
import { istek } from './istemci'

export interface BenzerFatura {
  belge_id: string
  numara: string
  tarih: string
  odenecek: string
  para_birimi: string
  durum: 'kayitli' | 'bekliyor' | 'yok'
  hesap?: { kod: string; ad: string } | null
}

export interface BenzerFaturalar {
  karsi_taraf: string
  faturalar: BenzerFatura[]
}

export const benzerFaturalar = (oneriId: string) => istek<BenzerFaturalar>(`/api/onay/${oneriId}/benzer`)
