/**
 * Bilanço (T-59): yüklü mizanın yaprak bakiyelerinden özet bilanço — aktif/pasif tarafları, toplamlar, denge rozeti. Mizan yoksa
 * "mizan yükle" mesajı (sahte bilanço yok). Burada doğrulanmış gövdeyle ekranın doğru çizdiği test edilir.
 */
import { screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Bilanco from '../src/bilesenler/rapor/Bilanco'
import { sahteFetch, sayfaCiz } from './yardimci'

const DENGELI = {
  mizan_yok: false,
  aktif: [{ anahtar: 'donen_varliklar', tutar: '8000.00' }, { anahtar: 'duran_varliklar', tutar: '0.00' }],
  pasif: [{ anahtar: 'kisa_vadeli_yk', tutar: '2000.00' }, { anahtar: 'uzun_vadeli_yk', tutar: '0.00' },
    { anahtar: 'ozkaynaklar', tutar: '3000.00' }, { anahtar: 'donem_sonucu', tutar: '3000.00' }],
  toplam_aktif: '8000.00', toplam_pasif: '8000.00', dengeli: true, fark: '0.00',
}

afterEach(() => vi.restoreAllMocks())

describe('bilanço', () => {
  it('aktif/pasif tarafları, toplamları ve denge rozetini gösterir', async () => {
    sahteFetch([{ yol: '/api/mukellefler/m1/raporlar/bilanco', govde: DENGELI }])
    sayfaCiz(<Bilanco mukellefId="m1" />)
    expect(await screen.findByText('Aktif (Varlıklar)')).toBeInTheDocument()
    expect(screen.getByText('Pasif (Kaynaklar)')).toBeInTheDocument()
    expect(screen.getByText('Dönem net kârı/zararı')).toBeInTheDocument()
    expect(screen.getByText('Aktif = Pasif')).toBeInTheDocument() // dengeli
    expect(screen.getAllByText('8.000,00').length).toBeGreaterThanOrEqual(2) // toplam aktif + toplam pasif
  })

  it('mizan yoksa yükle mesajı gösterir (sahte bilanço yok)', async () => {
    sahteFetch([{ yol: '/api/mukellefler/m1/raporlar/bilanco', govde: { mizan_yok: true } }])
    sayfaCiz(<Bilanco mukellefId="m1" />)
    expect(await screen.findByText(/önce mizan yüklenmeli/)).toBeInTheDocument()
  })
})
