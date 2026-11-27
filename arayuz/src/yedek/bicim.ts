/**
 * Yedekler sayfasının saf yardımcıları (T-12 c) — zaman Türkiye saatiyle (kutunun saati UTC; sunucu ISO zaman verir), boyut KB / MB,
 * Bugün satırında hangi uyarının öne çıkacağı (en ağır olan: yedekci çalışmıyor > son hata > yedek yok > eski > parola yok > ikinci yer yok).
 */
import type { Dil } from '../i18n/ceviri'
import type { YedekUyarisi } from '../api/yedekler'

export function zamanYaz(iso: string | null | undefined, dil: Dil): string {
  if (!iso) return '—'
  const zaman = new Date(iso)
  if (Number.isNaN(zaman.getTime())) return '—'
  return new Intl.DateTimeFormat(dil === 'tr' ? 'tr-TR' : 'en-GB', { dateStyle: 'long', timeStyle: 'short', timeZone: 'Europe/Istanbul' }).format(zaman)
}

export function boyutYaz(bayt: number, dil: Dil): string {
  const sayi = (n: number) => new Intl.NumberFormat(dil === 'tr' ? 'tr-TR' : 'en-GB', { maximumFractionDigits: 1 }).format(n)
  return bayt >= 1024 * 1024 ? `${sayi(bayt / 1024 / 1024)} MB` : `${sayi(Math.max(1, Math.round(bayt / 1024)))} KB`
}

const AGIRLIK: YedekUyarisi[] = ['yedekci_calismiyor', 'son_hata', 'yedek_yok', 'eski_yedek', 'parola_yok', 'ikinci_yer_yok']

export function oneCikanUyari(uyarilar: YedekUyarisi[]): YedekUyarisi | null {
  return AGIRLIK.find((u) => uyarilar.includes(u)) ?? null
}
