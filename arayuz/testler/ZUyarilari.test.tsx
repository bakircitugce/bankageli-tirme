/**
 * Z raporu uyarıları ekranda (T-21 c (2)(3)): "tek fotoğrafta birden çok rapor" kontrolü uyarı simgesiyle ve "tek tek çekin" diye; aynı gün
 * Z + satış faturası nedeni iki dilde. Kırılırsa: uyarı "Kontrol" diye adsız görünür ya da hiç görünmez.
 */
import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import ZKontrolleri from '../src/bilesenler/zraporu/ZKontrolleri'
import { yerTutucular } from '../src/bilesenler/oneri/OneriParcalari'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'
import { sayfaCiz } from './yardimci'

describe('Z raporu uyarıları', () => {
  it('tek rapor uyarısı adıyla ve ayrıntısıyla', () => {
    sayfaCiz(<ZKontrolleri kontroller={[{ kod: 'tek_rapor', sonuc: 'uyari', ayrinti: {} }]} />)
    expect(screen.getByText('Fotoğrafta tek rapor')).toBeInTheDocument()
    expect(screen.getByText(/Fotoğrafta birden çok Z raporu seziliyor: raporları tek tek çekin/)).toBeInTheDocument()
  })

  it('aynı gün Z ve satış faturası nedeni iki dilde', () => {
    const a = { tarih: '2026-11-18', adet: 1 }
    expect(cevir(tr, 'oneri.neden.ayni_gun_z_fatura', yerTutucular(a, 'tr'))).toMatch(/^Aynı gün \(18\.11\.2026\) hem Z raporu hem satış faturası var/)
    expect(cevir(en, 'oneri.neden.ayni_gun_z_fatura', yerTutucular(a, 'en'))).toMatch(/^Both a Z report and a sales invoice on the same day \(2026-11-18\)/)
  })
})
