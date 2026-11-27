/**
 * Tutar ve sayı biçimi — sunucudan metin gelen tutar ("1234567.89") metin olarak biçimlenir: float yok, yuvarlama yok (kural 5).
 * Türkçe: 1.234.567,89 · İngilizce: 1,234,567.89. Yüzde ve tarih de burada.
 */
import type { Dil } from '../i18n/ceviri'

export function tutarYaz(metin: string | number | null | undefined, dil: Dil = 'tr'): string {
  if (metin === null || metin === undefined || metin === '') return '—'
  const ham = String(metin).trim()
  const negatif = ham.startsWith('-')
  const [tamHam = '0', ondalikHam = ''] = (negatif ? ham.slice(1) : ham).split('.')
  const ondalik = (ondalikHam + '00').slice(0, 2)
  const tam = tamHam.replace(/\B(?=(\d{3})+(?!\d))/g, dil === 'tr' ? '.' : ',')
  return `${negatif ? '-' : ''}${tam}${dil === 'tr' ? ',' : '.'}${ondalik}`
}

/** Tutar ve belgenin para birimi (T-16): TL ise ₺, değilse kodu (USD, EUR…). Dövizli belgede ₺ yazmak dolar tutarını lira gösteriyordu. */
export function paraYaz(metin: string | number | null | undefined, paraBirimi: string | null | undefined, dil: Dil = 'tr'): string {
  return `${tutarYaz(metin, dil)} ${!paraBirimi || paraBirimi === 'TRY' ? '₺' : paraBirimi}`
}

/** Kur oranı ("34.5678") bütün haneleriyle; Türkçe ekranda ondalık virgül (T-16). Float yok: metin üzerinden. */
export function kurYaz(metin: string | number, dil: Dil = 'tr'): string {
  const ham = String(metin).trim()
  return dil === 'tr' ? ham.replace('.', ',') : ham
}

export function yuzdeYaz(oran: number): string {
  return `%${Math.round(oran * 100)}`
}

export function tarihYaz(iso: string | null | undefined, dil: Dil = 'tr'): string {
  if (!iso) return '—'
  const [yil, ay, gun] = iso.slice(0, 10).split('-')
  if (!yil || !ay || !gun) return iso
  return dil === 'tr' ? `${gun}.${ay}.${yil}` : `${yil}-${ay}-${gun}`
}
