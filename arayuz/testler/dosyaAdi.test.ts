/**
 * T-46 dosya adı: adında ı, İ, ş, ğ olan dosya da yüklenir. 🔴 Tarayıcı istek başlığında ISO-8859-1 dışı harf taşıyamaz; ad ham
 * gönderilince fetch isteği hiç yollamaz, ekran yalnız "Sunucuya ulaşılamadı" der (Tuğçe'nin "MİZAN …" dosyası, kabul denemesi 23.11).
 * Her yükleme isteği adı yüzde kodlamasıyla gönderir; kod çözülünce ad aynen geri gelir (sunucu: arka-uc/uygulama/dosya_adi.py).
 * Sahte sunucu da başlığı tarayıcı gibi denetler (yardimci.tsx): ham adla giden istek testte de düşer.
 * Kırılırsa: Türkçe harfli adlı mizan, fatura, ekstre, defter, Z raporu ya da tanınacak dosya hiç gönderilmez.
 */
import { describe, expect, it } from 'vitest'
import { belgeYukle } from '../src/api/belgeler'
import { defterYukle } from '../src/api/defter'
import { ekstreYukle } from '../src/api/ekstreler'
import { ApiHatasi, DOSYA_BASLIGI, istek, ULASILAMADI } from '../src/api/istemci'
import { mizanYukle } from '../src/api/mukellefler'
import { dosyaTani } from '../src/api/yukleme'
import { zYukle } from '../src/api/zraporlari'
import { sahteFetch } from './yardimci'

const AD = 'MİZAN Kasım şirket ğ çö %20.xlsx'
const dosya = () => new File([new Uint8Array([1, 2, 3])], AD)

const YUKLEMELER: [string, () => Promise<unknown>][] = [
  ['fatura', () => belgeYukle('m1', dosya())],
  ['mizan', () => mizanYukle('m1', dosya())],
  ['defter', () => defterYukle('m1', dosya())],
  ['ekstre', () => ekstreYukle('m1', dosya())],
  ['Z raporu', () => zYukle('m1', dosya())],
  ['dosya tanıma', () => dosyaTani('m1', dosya())],
]

describe('dosya adı (T-46)', () => {
  it.each(YUKLEMELER)('%s yüklemesi Türkçe harfli adı kodlayarak gönderir; kod çözülünce ad aynen', async (_tur, yukle) => {
    const sahte = sahteFetch([{ yontem: 'POST', yol: /^\/api\/mukellefler\/m1\//, govde: {} }])
    await yukle()
    expect(sahte).toHaveBeenCalledTimes(1)
    const gonderilen = new Headers(sahte.mock.calls[0]![1]!.headers).get(DOSYA_BASLIGI) ?? ''
    expect(gonderilen).toMatch(/^[\x21-\x7e]+$/) // yalnız ASCII: tarayıcı taşır
    expect(decodeURIComponent(gonderilen)).toBe(AD) // "%20" de kendisi kalır (yüzde işareti de kodlanır)
  })

  it('sahte sunucu tarayıcı gibi: ad ham yazılırsa istek gitmez, ekranın gördüğü hata "sunucuya ulaşılamadı"', async () => {
    sahteFetch([{ yontem: 'POST', yol: '/api/x', govde: {} }])
    const hata: unknown = await istek('/api/x', { yontem: 'POST', basliklar: { [DOSYA_BASLIGI]: AD } }).catch((h: unknown) => h)
    expect(hata).toBeInstanceOf(ApiHatasi)
    expect((hata as ApiHatasi).kod).toBe(ULASILAMADI)
    const kodlu = await istek<object>('/api/x', { yontem: 'POST', dosyaAdi: AD })
    expect(kodlu).toEqual({})
  })
})
