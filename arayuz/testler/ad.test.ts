/** Baş harfler: iki kelimeden ilk harfler, Türkçe büyük harf, tek kelime ve boşluk payı. Kırılırsa: çipte "Iı" gibi yanlış harf ya da boş avatar. */
import { describe, expect, it } from 'vitest'
import { basHarfler } from '../src/bicim/ad'

describe('baş harfler', () => {
  it('ad soyaddan iki harf alır, Türkçe büyütür', () => {
    expect(basHarfler('Tuğçe Örnek')).toBe('TÖ')
    expect(basHarfler('ismail ılgaz')).toBe('İI')
    expect(basHarfler('  Ayşe   Nur  Kaya ')).toBe('AN')
  })

  it('tek kelime ve boş ad', () => {
    expect(basHarfler('Mehmet')).toBe('M')
    expect(basHarfler('   ')).toBe('')
  })
})
