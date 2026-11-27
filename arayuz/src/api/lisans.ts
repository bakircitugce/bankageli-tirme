/**
 * Lisans istekleri (T-31 2. parça, K-52) — kurulum numarası, lisansın durumu, yeni anahtar (yalnız yönetici). Sunucu anahtarı imzası, bu
 * kuruluma ait olup olmadığı ve tarihleriyle denetler; tutmazsa 400 lisans_reddedildi {neden}. Teslim paketinde hep açık; geliştirmede
 * LISANS_ZORUNLU kapalıyken uçlar 404 ve oturumda lisans alanı yok.
 */
import type { Anahtar } from '../i18n/ceviri'
import { ApiHatasi, istek } from './istemci'

/** Sunucunun lisans nedenleri (lisans/kontrol.py); her birinin iki dilde cümlesi var (testler/sozluk.test.ts) */
export const LISANS_NEDENLERI = ['lisans_yok', 'gecersiz', 'baska_kurulum', 'saat_geri_alinmis', 'henuz_baslamadi', 'suresi_doldu'] as const
export type LisansNedeni = (typeof LISANS_NEDENLERI)[number]

export interface LisansDurumu {
  gecerli: boolean
  neden: string | null
  kurulum: string
  lisans: { no: string; buro: string; baslangic: string; bitis: string } | null
  kalan_gun: number | null
  uyari_gunu: number // bu anahtarın uyarı eşiği (süresine göre: aylıkta 7, yıllıkta 30); anahtar yoksa 30
}

export const lisansGetir = () => istek<LisansDurumu>('/api/lisans')
export const lisansKaydet = (anahtar: string) => istek<LisansDurumu>('/api/lisans', { yontem: 'POST', govde: { anahtar } })

/** Nedenin cümlesi; bilinmeyen neden "geçersiz" sayılır (ham kod ekrana çıkmaz). */
export function nedenAnahtari(neden: unknown): Anahtar {
  return (LISANS_NEDENLERI as readonly unknown[]).includes(neden) ? (`lisans.neden.${neden as LisansNedeni}` as Anahtar) : 'lisans.neden.gecersiz'
}

/** Anahtar kaydedilemediyse ekranda gösterilecek cümle: sunucu nedenini söylediyse o neden, değilse genel hata. */
export function kayitHatasiAnahtari(hata: unknown, genel: (h: unknown) => Anahtar): Anahtar {
  if (hata instanceof ApiHatasi && hata.kod === 'lisans_reddedildi') return nedenAnahtari(hata.ek.neden)
  return genel(hata)
}
