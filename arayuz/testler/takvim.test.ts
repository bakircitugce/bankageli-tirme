/** Takvim: saate göre selam dilimi ve uzun tarih yazımı iki dilde. Kırılırsa: akşam "Günaydın" der ya da tarih İngilizce ekranda Türkçe çıkar. */
import { describe, expect, it } from 'vitest'
import { selamZamani, tarihUzunYaz } from '../src/bicim/takvim'

describe('takvim', () => {
  it('saati selam dilimine çevirir', () => {
    expect(selamZamani(5)).toBe('sabah')
    expect(selamZamani(11)).toBe('sabah')
    expect(selamZamani(12)).toBe('ogle')
    expect(selamZamani(17)).toBe('ogle')
    expect(selamZamani(18)).toBe('aksam')
    expect(selamZamani(2)).toBe('aksam')
  })

  it('tarihi dile göre uzun yazar', () => {
    const tarih = new Date(2026, 10, 4, 12)
    expect(tarihUzunYaz(tarih, 'tr')).toBe('4 Kasım 2026 Çarşamba')
    expect(tarihUzunYaz(tarih, 'en')).toBe('Wednesday, 4 November 2026')
  })
})
