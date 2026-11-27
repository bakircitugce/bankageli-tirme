/**
 * Açılış sözleşmesi istekleri (T-31, K-52) — metin sunucudan gelir (tek kaynak, sürümlü). Kabul bu oturum içindir: her girişte yeniden
 * sorulur. Ekranın gösterdiği sürüm güncel değilse sunucu 409 sozlesme_degisti der (metin yeniden alınır).
 */
import { istek } from './istemci'

export interface Sozlesme {
  surum: string
  metin: string
  ozet: string
  kabul_edildi: boolean
}

export const sozlesmeGetir = () => istek<Sozlesme>('/api/sozlesme')
export const sozlesmeKabulEt = (surum: string) => istek<{ kabul: boolean; surum: string }>('/api/sozlesme/kabul', { yontem: 'POST', govde: { surum, okudum: true } })
