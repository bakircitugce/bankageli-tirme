/**
 * Sunucu hata kodu → sözlük anahtarı. Her bilinen kodun iki dilde mesajı vardır; karşılıksız kod "bilinmeyen"e düşer,
 * ham hata metni ekrana çıkmaz. Yeni bir sunucu kodu eklenince sözlüğe de eklenir (testler/sozluk.test.ts).
 * alanHataMetni: sunucunun belli bir alana işaret ettiği hatayı o alanın altına yazılacak metne çevirir; zayıf şifrede
 * nedeni (kisa, uzun, kullanici_adi, tek_tur) sözlükten söyler.
 */
import type { Anahtar } from '../i18n/ceviri'
import { tr } from '../i18n/tr'
import { ApiHatasi } from './istemci'

const SIFRE_NEDENLERI = ['kisa', 'uzun', 'kullanici_adi', 'tek_tur'] as const
type SifreNedeni = (typeof SIFRE_NEDENLERI)[number]
type Ceviri = (anahtar: Anahtar, degerler?: Record<string, string | number>) => string

/** Sunucunun hata kodu → sözlük anahtarı (karşılıksız kod: hata.bilinmeyen); tek yer — belge yüklemesi ve toplu özet de bunu kullanır */
export function kodAnahtari(kod: string): Anahtar {
  return kod in tr.hata ? (`hata.${kod}` as Anahtar) : 'hata.bilinmeyen'
}

export function hataAnahtari(hata: unknown): Anahtar {
  return kodAnahtari(hata instanceof ApiHatasi ? hata.kod : 'bilinmeyen')
}

/** Hata verilen alana aitse metni, değilse null. */
export function alanHataMetni(t: Ceviri, hata: unknown, alan: string): string | null {
  if (!(hata instanceof ApiHatasi) || hata.alan !== alan) return null
  if (hata.kod === 'sifre_zayif') {
    const neden = String(hata.ek.neden ?? '')
    if ((SIFRE_NEDENLERI as readonly string[]).includes(neden)) return t(`kullanici.sifreNeden.${neden as SifreNedeni}`)
  }
  return t(hataAnahtari(hata))
}

/** Onay / düzeltme hatası (T-45): yeni cari kodu başka bir firmaya verilmişse kimin olduğu ve sıradaki boş kod söylenir (sunucu
 *  409 cari_kodu_baskasinda ile hesap_kodu, hesap_adi, siradaki gönderir); öteki hatalar sözlükten. */
export function kararHataMetni(t: Ceviri, hata: unknown): string {
  if (hata instanceof ApiHatasi && hata.kod === 'cari_kodu_baskasinda' && hata.ek.siradaki) {
    return t('onay.cariKoduDolu', { hesap: String(hata.ek.hesap_kodu ?? ''), ad: String(hata.ek.hesap_adi ?? ''), siradaki: String(hata.ek.siradaki) })
  }
  return t(hataAnahtari(hata))
}

/** Hata bir alana ait değilse (genel hata) true; formlar genel hatayı bildirim şeridinde gösterir. */
export function genelHataMi(hata: unknown): boolean {
  return hata !== null && hata !== undefined && !(hata instanceof ApiHatasi && hata.alan)
}
