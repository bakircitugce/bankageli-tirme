/**
 * Bugün panosunun saf kuralları (T-54; K-86): kartın eğilimi (sunucunun değişiminden: artış, azalış, değişmedi, önceki dönemde yok —
 * yüzde uydurulmaz) ve son işlemin "ne zaman"ı. Zaman sunucunun saatine göre (simdi): tarayıcının saati yanlışsa da doğru; bir
 * dakikadan az "az önce", bir saatten az dakika, bir günden az saat, bir haftadan az gün, daha eskisi Türkiye günüyle tarih.
 */
import type { Akis } from '../api/pano'

export type Egilim = { tur: 'artis' | 'azalis'; yuzde: number } | { tur: 'ayni' } | { tur: 'yok' }

export function egilim(akis: Akis): Egilim {
  if (akis.degisim === null) return { tur: 'yok' }
  if (akis.degisim > 0) return { tur: 'artis', yuzde: akis.degisim }
  if (akis.degisim < 0) return { tur: 'azalis', yuzde: -akis.degisim }
  return { tur: 'ayni' }
}

export type GoreliZaman = { tur: 'az' } | { tur: 'dk' | 'sa' | 'gun'; sayi: number } | { tur: 'tarih'; gun: string }

const DAKIKA = 60_000
const TURKIYE_FARKI = 3 * 60 * DAKIKA // 2016'dan beri sabit UTC+3 (sunucuyla aynı: donem/servis.py)

export function goreliZaman(zaman: string, simdi: string): GoreliZaman {
  const an = Date.parse(zaman)
  const dakika = (Date.parse(simdi) - an) / DAKIKA // sunucuyla saat kaymışsa eksi çıkabilir: o da "az önce"
  if (dakika < 1) return { tur: 'az' }
  if (dakika < 60) return { tur: 'dk', sayi: Math.floor(dakika) }
  if (dakika < 24 * 60) return { tur: 'sa', sayi: Math.floor(dakika / 60) }
  if (dakika < 7 * 24 * 60) return { tur: 'gun', sayi: Math.floor(dakika / (24 * 60)) }
  return { tur: 'tarih', gun: new Date(an + TURKIYE_FARKI).toISOString().slice(0, 10) }
}
