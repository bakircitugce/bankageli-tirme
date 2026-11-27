/**
 * Luca aktarım istekleri (T-8). Bekleyen kayıtlardan Luca fiş aktarım dosyası hazırlanır (sunucu iki yoldan doğrular), indirilir;
 * müşavir Luca'ya aldığını onaylayınca kayıtlar "aktarıldı" olur; hazırken iptal edilirse kayıtlar sonraki dosyaya girer.
 * Tutarlar metin ("15432.00"); biçimleme ekranda. Dosya indirme de tek kapıdan (istemci.ts dosyaIndir).
 * Hazır dosyada `yeni_hesaplar` (T-25): dosyadaki, hesap planında olmayan hesaplar — Luca'ya almadan önce açılır; plan yoksa null.
 */
import { dosyaIndir, istek } from './istemci'

export interface YeniHesap {
  kod: string
  ad: string
  cari: boolean
}

export interface Aktarim {
  id: string
  durum: 'hazir' | 'aktarildi' | 'iptal'
  kayit_sayisi: number
  satir_sayisi: number
  borc_toplami: string
  alacak_toplami: string
  ilk_fis_tarihi: string
  son_fis_tarihi: string
  dosya_adi: string
  parmak_izi: string
  hazirlayan: string
  hazirlandi: string
  karar_veren: string
  karar_zamani: string | null
  gerekce: string
  yeni_hesaplar?: YeniHesap[] | null
}

export interface AktarimDurumu {
  bekleyen: number
  tarihsiz: number
  aktarimlar: Aktarim[]
}

export const aktarimDurumu = (mukellefId: string) => istek<AktarimDurumu>(`/api/mukellefler/${mukellefId}/aktarim`)
export const aktarimHazirla = (mukellefId: string) =>
  istek<AktarimDurumu & { aktarim_id: string }>(`/api/mukellefler/${mukellefId}/aktarim`, { yontem: 'POST', govde: {} })
export const aktarimOnayla = (mukellefId: string, aktarimId: string) =>
  istek<AktarimDurumu>(`/api/mukellefler/${mukellefId}/aktarim/${aktarimId}/onayla`, { yontem: 'POST' })
export const aktarimIptal = (mukellefId: string, aktarimId: string, gerekce: string) =>
  istek<AktarimDurumu>(`/api/mukellefler/${mukellefId}/aktarim/${aktarimId}/iptal`, { yontem: 'POST', govde: { gerekce } })
export const aktarimDosyasi = (mukellefId: string, aktarimId: string) => dosyaIndir(`/api/mukellefler/${mukellefId}/aktarim/${aktarimId}/dosya`)
