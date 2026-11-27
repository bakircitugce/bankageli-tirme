/**
 * Tek yükleme kutusunun saf kuralları (T-32 deneme): hangi türler açık (özelliği kapalı tür seçenek olmaz, kural 8), tür hangi sekmede
 * görünür, tanınan dosya yüklenebilir mi (e-faturanın hiçbiri bu mükellefin değilse yükleme önerilmez: sunucu zaten eklemez), kullanıcıya
 * sunulacak "başka tür" seçenekleri.
 */
import type { Ozellikler } from '../api/oturum'
import type { DosyaTuru, Tanima } from '../api/yukleme'
import type { Sekme } from '../bilesenler/mukellef/Sekmeler'

/** Ekrandaki sıra: en sık yüklenenden başlayarak */
export const DOSYA_TURLERI: readonly DosyaTuru[] = ['efatura', 'ekstre', 'z_raporu', 'mizan', 'defter']

const OZELLIK: Record<DosyaTuru, keyof Ozellikler> = {
  efatura: 'efatura_okuma', ekstre: 'ekstre_okuma', z_raporu: 'z_raporu_okuma', mizan: 'mizan_ice_aktarma', defter: 'defter_ice_aktarma',
}

/** Yüklenen dosyanın görüneceği sekme (yüklemeden sonra oraya gidilir) */
export const TUR_SEKMESI: Record<DosyaTuru, Sekme> = { efatura: 'belgeler', z_raporu: 'belgeler', ekstre: 'banka', mizan: 'ayarlar', defter: 'ayarlar' }

/** Özelliği açık türler; eski bir sunucu alanı göndermezse kapalı sayılır (fail-closed) */
export function acikTurler(ozellikler: Partial<Ozellikler> | undefined): DosyaTuru[] {
  return DOSYA_TURLERI.filter((t) => ozellikler?.[OZELLIK[t]] === true)
}

/** Sonucu belli olduğu için sunulmayan seçenek: defter diye tanınan dosyaya "Mizan olarak yükle" yok — mizan ucu yevmiye defterini
 * reddeder (T-33; T-32'de mizan diye kaydediyordu, deneme veritabanında görüldü). */
const SUNULMAZ: Partial<Record<DosyaTuru, readonly DosyaTuru[]>> = { defter: ['mizan'] }

/** "Başka tür seç"in seçenekleri: açık türlerden, önerilenler ve tanınan tür için sonucu belli olanlar dışında */
export function baskaTurler(acik: readonly DosyaTuru[], haric: readonly (DosyaTuru | null)[], tanindi: DosyaTuru | null = null): DosyaTuru[] {
  const yasak = tanindi ? SUNULMAZ[tanindi] ?? [] : []
  return acik.filter((t) => !haric.includes(t) && !yasak.includes(t))
}

/** Tanınan dosya için "Yükle" düğmesi çıkar mı: e-faturada en az bir fatura bu mükellefin olmalı */
export function yuklenebilir(tanima: Tanima, acik: readonly DosyaTuru[]): boolean {
  if (tanima.sonuc !== 'tanindi' || !acik.includes(tanima.tur)) return false
  return tanima.tur !== 'efatura' || tanima.ozet.gelen + tanima.ozet.giden > 0
}
