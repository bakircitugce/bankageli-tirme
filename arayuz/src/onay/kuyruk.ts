/**
 * Onay kuyruğunun saf kuralları — ekran bunları çağırır, testler doğrudan sınar.
 * Karar sonrası seçim: çıkan öğenin yerine aynı konumdaki sıradaki gelir, liste bitince hiçbiri. "Sonra": öğe listenin sonuna
 * gider. Düzenleme satırları: tutar metni ekran dilinden ("1.234,56", "1234,56", "1.234") API biçimine ("1234.56") çevrilir;
 * kayıt ancak her satırda hesap kodu ve tek yönlü tutar varsa ve borç = alacak ise geçerlidir. Toplamlar kuruş tam sayısıyla
 * (float yok). Güven seviyesi: ≥0,90 yüksek · ≥0,70 orta · altı düşük (sunucuyla aynı eşikler).
 */
import type { KayitSatiri } from '../api/onay'
import type { OneriSatiri } from '../api/oneriler'

export type GuvenSeviyesi = 'yuksek' | 'orta' | 'dusuk'

export interface DuzenlemeSatiri {
  hesap_kodu: string
  hesap_adi: string
  borc: string
  alacak: string
  aciklama: string
}

export type KayitSorunu = 'bos' | 'hesap' | 'tutar' | 'ikiYon' | 'tutarYok' | 'dengesiz'

export function guvenSeviyesi(guven: number): GuvenSeviyesi {
  if (guven >= 0.9) return 'yuksek'
  if (guven >= 0.7) return 'orta'
  return 'dusuk'
}

/** Çıkan öğeden sonra seçim: seçili başka bir öğeyse o kalır; değilse aynı konumdaki sıradaki, sondaysa bir önceki; liste bitince null */
export function sonrakiSecim<T extends { id: string }>(liste: T[], kaldirilan: string, secili: string | null): string | null {
  const sira = liste.findIndex((o) => o.id === kaldirilan)
  const kalan = liste.filter((o) => o.id !== kaldirilan)
  if (kalan.length === 0) return null
  if (secili !== null && secili !== kaldirilan && kalan.some((o) => o.id === secili)) return secili
  return kalan[Math.min(Math.max(sira, 0), kalan.length - 1)]!.id
}

export function sonaAt<T extends { id: string }>(liste: T[], id: string): T[] {
  const oge = liste.find((o) => o.id === id)
  if (!oge) return liste
  return [...liste.filter((o) => o.id !== id), oge]
}

/** "1.234,56" · "1234,5" · "1.234" · "12.5" · "12860.00" → "1234.56" · "1234.50" · "1234.00" · "12.50" · "12860.00"; boş → "0.00"; bozuk → "" */
export function tutarMetniDuzelt(metin: string): string {
  const ham = metin.replace(/\s/g, '')
  if (!ham) return '0.00'
  let sade = ham
  if (ham.includes(',')) sade = ham.replace(/\./g, '').replace(',', '.')
  else if ((ham.match(/\./g) ?? []).length > 1 || /^\d+\.\d{3}$/.test(ham)) sade = ham.replace(/\./g, '')
  if (!/^\d+(\.\d{1,2})?$/.test(sade)) return ''
  const [tam = '0', ondalik = ''] = sade.split('.')
  return `${tam}.${(ondalik + '00').slice(0, 2)}`
}

export function duzenlemeyeHazirla(satirlar: OneriSatiri[]): DuzenlemeSatiri[] {
  return satirlar.map((s) => ({ hesap_kodu: s.hesap_kodu, hesap_adi: s.hesap_adi, borc: s.borc === '0.00' ? '' : s.borc, alacak: s.alacak === '0.00' ? '' : s.alacak, aciklama: s.aciklama }))
}

export function satirDegistir(satirlar: DuzenlemeSatiri[], sira: number, alan: keyof DuzenlemeSatiri, deger: string): DuzenlemeSatiri[] {
  return satirlar.map((s, i) => (i === sira ? { ...s, [alan]: deger } : s))
}

export function satirEkle(satirlar: DuzenlemeSatiri[]): DuzenlemeSatiri[] {
  return [...satirlar, { hesap_kodu: '', hesap_adi: '', borc: '', alacak: '', aciklama: '' }]
}

export function satirSil(satirlar: DuzenlemeSatiri[], sira: number): DuzenlemeSatiri[] {
  return satirlar.filter((_, i) => i !== sira)
}

/** "1234.56" → 123456n: API biçimindeki işaretsiz tutarın kuruş tam sayısı (float yok). Tek kaynak; banka eşleştirme de bunu kullanır. */
export function kurus(metin: string): bigint {
  const [tam = '0', ondalik = ''] = metin.split('.')
  return BigInt(tam || '0') * 100n + BigInt((ondalik + '00').slice(0, 2))
}

/** Satırların borç ve alacak toplamı metin olarak (kuruş düzeyinde tam sayı aritmetiği; float yok). Girdi API biçiminde olmalı. */
export function toplamlar(satirlar: { borc: string; alacak: string }[]): { borc: string; alacak: string; tutuyor: boolean } {
  const yaz = (k: bigint): string => `${k / 100n}.${String(k % 100n).padStart(2, '0')}`
  const borc = satirlar.reduce((t, s) => t + kurus(s.borc), 0n)
  const alacak = satirlar.reduce((t, s) => t + kurus(s.alacak), 0n)
  return { borc: yaz(borc), alacak: yaz(alacak), tutuyor: borc === alacak }
}

/** Düzenleme satırlarını API kaydına çevirir; ilk sorunu ve (sorun tutar biçimi değilse) toplamları söyler. */
export function kayitHazirla(satirlar: DuzenlemeSatiri[]): { satirlar: KayitSatiri[]; sorun: KayitSorunu | null; toplam: ReturnType<typeof toplamlar> | null } {
  if (satirlar.length === 0) return { satirlar: [], sorun: 'bos', toplam: null }
  const hazir: KayitSatiri[] = []
  let sorun: KayitSorunu | null = null
  for (const s of satirlar) {
    const borc = tutarMetniDuzelt(s.borc)
    const alacak = tutarMetniDuzelt(s.alacak)
    if (borc === '' || alacak === '') return { satirlar: [], sorun: 'tutar', toplam: null }
    if (!s.hesap_kodu.trim()) sorun ??= 'hesap'
    else if (borc !== '0.00' && alacak !== '0.00') sorun ??= 'ikiYon'
    else if (borc === '0.00' && alacak === '0.00') sorun ??= 'tutarYok'
    hazir.push({ hesap_kodu: s.hesap_kodu.trim(), hesap_adi: s.hesap_adi.trim(), borc, alacak, aciklama: s.aciklama })
  }
  const toplam = toplamlar(hazir)
  if (!toplam.tutuyor) sorun ??= 'dengesiz'
  return { satirlar: hazir, sorun, toplam }
}

/** Farkı kuruş aritmetiğiyle metin olarak ("0.01"); borç büyükse eksi işaretsiz, yön ekranda söylenir */
export function fark(toplam: { borc: string; alacak: string }): string {
  const f = kurus(toplam.borc) - kurus(toplam.alacak)
  const mutlak = f < 0n ? -f : f
  return `${mutlak / 100n}.${String(mutlak % 100n).padStart(2, '0')}`
}
