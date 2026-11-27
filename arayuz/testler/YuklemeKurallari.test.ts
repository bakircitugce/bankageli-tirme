/**
 * T-32 deneme: tek yükleme kutusunun saf kuralları — açık türler (eski sunucu alanı göndermezse kapalı, kural 8), "başka tür"
 * seçenekleri, tanınan dosyanın yüklenebilmesi (e-faturaların hiçbiri bu mükellefin değilse "Yükle" yok), türün sekmesi.
 * Kırılırsa: kapalı özelliğe dosya önerilir ya da sunucunun eklemeyeceği dosya için "Yükle" çıkar.
 */
import { describe, expect, it } from 'vitest'
import type { Tanima } from '../src/api/yukleme'
import { acikTurler, baskaTurler, TUR_SEKMESI, yuklenebilir } from '../src/yukleme/kurallar'
import { YONETICI_OTURUMU } from './yardimci'

const efatura = (gelen: number, giden: number, ilgisiz: number): Tanima => ({
  sonuc: 'tanindi', bicim: 'zip', tur: 'efatura', adaylar: [], neden: null, ozet: { fatura: gelen + giden + ilgisiz, gelen, giden, ilgisiz, okunamayan: 0 },
})

describe('tek yükleme kuralları', () => {
  it('açık türler sırasıyla; alanı olmayan tür kapalı sayılır', () => {
    expect(acikTurler(YONETICI_OTURUMU.ozellikler)).toEqual(['efatura', 'ekstre', 'z_raporu', 'mizan', 'defter'])
    expect(acikTurler({ ...YONETICI_OTURUMU.ozellikler, z_raporu_okuma: false, mizan_ice_aktarma: false })).toEqual(['efatura', 'ekstre', 'defter'])
    expect(acikTurler({ efatura_okuma: true })).toEqual(['efatura'])
    expect(acikTurler(undefined)).toEqual([])
  })

  it('başka tür seçenekleri önerilenleri dışarıda bırakır', () => {
    expect(baskaTurler(['efatura', 'ekstre', 'mizan'], ['mizan', null])).toEqual(['efatura', 'ekstre'])
    expect(baskaTurler(['efatura', 'ekstre', 'z_raporu'], ['z_raporu', 'ekstre'])).toEqual(['efatura'])
  })

  it('defter diye tanınan dosyaya mizan sunulmaz (mizan ucu reddeder, T-33); tersi serbest', () => {
    // Kırılırsa: kutu sonucu belli bir seçenek sunar (seçilirse mizan ucu "yevmiye defteri, mizan değil" der)
    expect(baskaTurler(['efatura', 'ekstre', 'mizan', 'defter'], ['defter'], 'defter')).toEqual(['efatura', 'ekstre'])
    expect(baskaTurler(['efatura', 'mizan', 'defter'], ['mizan'], 'mizan')).toEqual(['efatura', 'defter'])
  })

  it('e-faturaların hiçbiri bu mükellefin değilse yüklenemez; sorulan ya da kapalı tür yüklenemez', () => {
    const acik = acikTurler(YONETICI_OTURUMU.ozellikler)
    expect(yuklenebilir(efatura(0, 0, 2), acik)).toBe(false)
    expect(yuklenebilir(efatura(1, 0, 2), acik)).toBe(true)
    expect(yuklenebilir(efatura(0, 1, 0), acik)).toBe(true)
    expect(yuklenebilir(efatura(1, 0, 0), ['ekstre'])).toBe(false)
    expect(yuklenebilir({ sonuc: 'sor', bicim: 'jpeg', tur: null, ozet: null, adaylar: ['z_raporu'], neden: 'fotograf' }, acik)).toBe(false)
  })

  it('her tür yüklendiği yerin sekmesine götürür', () => {
    expect(TUR_SEKMESI).toEqual({ efatura: 'belgeler', z_raporu: 'belgeler', ekstre: 'banka', mizan: 'ayarlar', defter: 'ayarlar' })
  })
})
