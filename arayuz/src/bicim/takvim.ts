/**
 * Takvim yardımcıları: bugünün uzun yazımı ve saate göre selam anahtarı. Saat ve tarih bileşen DIŞINDAN verilir
 * (render sırasında Date kullanılmaz; bileşen effect'te okur) — testler sabit değerle çağırır.
 */
import type { Dil } from '../i18n/ceviri'

export type SelamZamani = 'sabah' | 'ogle' | 'aksam'

/** 05–11 sabah, 12–17 öğle (iyi günler), 18–04 akşam. */
export function selamZamani(saat: number): SelamZamani {
  if (saat >= 5 && saat < 12) return 'sabah'
  if (saat >= 12 && saat < 18) return 'ogle'
  return 'aksam'
}

/** "4 Kasım 2026 Çarşamba" / "Wednesday 4 November 2026" */
export function tarihUzunYaz(tarih: Date, dil: Dil): string {
  return new Intl.DateTimeFormat(dil === 'tr' ? 'tr-TR' : 'en-GB', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' }).format(tarih)
}

/** "2026-10" → "Ekim 2026" / "October 2026"; boş ay → "—" (T-17 dönem) */
export function ayYaz(ay: string | null | undefined, dil: Dil): string {
  if (!ay || !/^\d{4}-\d{2}$/.test(ay)) return '—'
  const yil = Number(ay.slice(0, 4))
  const a = Number(ay.slice(5, 7))
  return new Intl.DateTimeFormat(dil === 'tr' ? 'tr-TR' : 'en-GB', { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(Date.UTC(yil, a - 1, 1)))
}
