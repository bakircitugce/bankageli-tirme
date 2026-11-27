/** Tutar, yüzde ve tarih biçimi (metin üzerinden, float yok). Kırılırsa: 1.234,56 yerine 1234.56 ya da yuvarlanmış tutar görünür. */
import { describe, expect, it } from 'vitest'
import { tarihYaz, tutarYaz, yuzdeYaz } from '../src/bicim/tutar'

describe('biçim', () => {
  it('tutar Türkçe ve İngilizce', () => {
    expect(tutarYaz('1234567.89')).toBe('1.234.567,89')
    expect(tutarYaz('1234567.89', 'en')).toBe('1,234,567.89')
    expect(tutarYaz('-5.5')).toBe('-5,50')
    expect(tutarYaz('0')).toBe('0,00')
    expect(tutarYaz('26549010.54')).toBe('26.549.010,54')
    expect(tutarYaz(null)).toBe('—')
  })

  it('yüzde ve tarih', () => {
    expect(yuzdeYaz(0.94)).toBe('%94')
    expect(yuzdeYaz(0.705)).toBe('%71')
    expect(tarihYaz('2026-11-04')).toBe('04.11.2026')
    expect(tarihYaz('2026-11-04T01:00:00Z', 'en')).toBe('2026-11-04')
    expect(tarihYaz(null)).toBe('—')
  })
})
