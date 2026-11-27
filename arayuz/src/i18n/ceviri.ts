/**
 * Çeviri — sözlükten anahtarla metin; {ad} yer tutucuları değerlerle doldurulur.
 * Anahtar 'bolum.alan' biçimindedir ve derleyici tarafından denetlenir (Anahtar türü): yanlış anahtar derlenmez.
 */
import { en } from './en'
import { tr, type Sozluk } from './tr'

export type Dil = 'tr' | 'en'
export const DILLER: readonly Dil[] = ['tr', 'en']
export const sozlukler: Record<Dil, Sozluk> = { tr, en }

type Yollar<T, Onek extends string = ''> = {
  [K in keyof T & string]: T[K] extends string ? `${Onek}${K}` : Yollar<T[K], `${Onek}${K}.`>
}[keyof T & string]

export type Anahtar = Yollar<Sozluk>

export function cevir(sozluk: Sozluk, anahtar: Anahtar, degerler?: Record<string, string | number>): string {
  // Anahtar istediği kadar derin olabilir (mukellef.defter.bilanco); yol boyunca inilir, metin değilse anahtarın kendisi döner
  let deger: unknown = sozluk
  for (const parca of anahtar.split('.')) deger = deger && typeof deger === 'object' ? (deger as Record<string, unknown>)[parca] : undefined
  const metin = typeof deger === 'string' ? deger : anahtar
  if (!degerler) return metin
  return metin.replace(/\{(\w+)\}/g, (_, ad: string) => (ad in degerler ? String(degerler[ad]) : `{${ad}}`))
}
