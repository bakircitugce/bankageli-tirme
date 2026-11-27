/**
 * Dönem kuralları, ekran tarafı (T-17): varsayılan tarihler belgeden, kapanmış ayda boş; sorunların sırası sunucuyla aynı;
 * önceki yıl tespiti; sonraki ay; ay adı iki dilde. Kırılırsa: ekran kapanmış aya onay düğmesini açar ya da sunucunun
 * reddedeceği tarihi "uygun" gösterir.
 */
import { describe, expect, it } from 'vitest'
import { ayYaz } from '../src/bicim/takvim'
import { kapaliMi, oncekiYil, sonrakiAy, tarihSorunu, varsayilanTarihler } from '../src/onay/donem'

describe('dönem kuralları (ekran)', () => {
  it('varsayılan belgeden; kapanmış ayda boş', () => {
    expect(varsayilanTarihler('2026-10-05', null)).toEqual({ fis_tarihi: '2026-10-05', kdv_donemi: '2026-10' })
    expect(varsayilanTarihler('2026-10-05', '2026-09')).toEqual({ fis_tarihi: '2026-10-05', kdv_donemi: '2026-10' })
    expect(varsayilanTarihler('2026-10-05', '2026-10')).toEqual({ fis_tarihi: '', kdv_donemi: '' })
    expect(kapaliMi('2026-09', '2026-10') && !kapaliMi('2026-11', '2026-10') && !kapaliMi('2026-11', null)).toBe(true)
  })

  it('sorun sırası: seçim → belgeden önce → kapanmış ay', () => {
    const belge = '2026-10-20'
    expect(tarihSorunu(belge, { fis_tarihi: '', kdv_donemi: '2026-11' }, null)).toBe('secim')
    expect(tarihSorunu(belge, { fis_tarihi: '2026-10-19', kdv_donemi: '2026-11' }, '2026-10')).toBe('fis_belgeden_once')
    expect(tarihSorunu(belge, { fis_tarihi: '2026-11-02', kdv_donemi: '2026-09' }, null)).toBe('kdv_belgeden_once')
    expect(tarihSorunu(belge, { fis_tarihi: '2026-10-25', kdv_donemi: '2026-11' }, '2026-10')).toBe('fis_kapali')
    expect(tarihSorunu(belge, { fis_tarihi: '2026-11-02', kdv_donemi: '2026-10' }, '2026-10')).toBe('kdv_kapali')
    expect(tarihSorunu(belge, { fis_tarihi: '2026-11-02', kdv_donemi: '2026-11' }, '2026-10')).toBeNull()
  })

  it('önceki yıl, sonraki ay, ay adı', () => {
    expect(oncekiYil('2025-12-20', { fis_tarihi: '2026-01-05', kdv_donemi: '2025-12' })).toBe(true)
    expect(oncekiYil('2025-12-20', { fis_tarihi: '2025-12-20', kdv_donemi: '2025-12' })).toBe(false)
    expect([sonrakiAy('2026-12'), sonrakiAy('2026-08')]).toEqual(['2027-01', '2026-09'])
    expect([ayYaz('2026-10', 'tr'), ayYaz('2026-10', 'en'), ayYaz(null, 'tr')]).toEqual(['Ekim 2026', 'October 2026', '—'])
  })
})
