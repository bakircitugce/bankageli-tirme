/**
 * Gelir tablosu (T-58): canlı mizanın 6xx akışlarından bölümler, ara toplamlar ve dönem net kârı/zararı. Gider bölümleri "(−)";
 * sonuç satırında Kâr/Zarar rozeti. Sunucu iki yoldan doğrular; burada doğrulanmış gövdeyle ekranın doğru çizdiği test edilir.
 */
import { screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import GelirTablosu from '../src/bilesenler/rapor/GelirTablosu'
import { sahteFetch, sayfaCiz } from './yardimci'

const VERI = {
  bas: '2026-01-01', bit: '2026-12-31', tarihsiz: 0,
  satirlar: [
    { anahtar: 'brut_satislar', tur: 'bolum', isaret: 1, tutar: '10000.00' },
    { anahtar: 'satis_indirimleri', tur: 'bolum', isaret: -1, tutar: '0.00' },
    { anahtar: 'net_satislar', tur: 'ara_toplam', tutar: '10000.00' },
    { anahtar: 'satis_maliyeti', tur: 'bolum', isaret: -1, tutar: '6000.00' },
    { anahtar: 'brut_satis_kari', tur: 'ara_toplam', tutar: '4000.00' },
    { anahtar: 'faaliyet_giderleri', tur: 'bolum', isaret: -1, tutar: '1000.00' },
    { anahtar: 'faaliyet_kari', tur: 'ara_toplam', tutar: '3000.00' },
    { anahtar: 'donem_net_kari', tur: 'sonuc', tutar: '3000.00' },
  ],
  donem_net_kari: '3000.00', toplam_6xx: '3000.00', kar: true,
}

afterEach(() => vi.restoreAllMocks())

describe('gelir tablosu', () => {
  it('bölümleri, ara toplamları ve dönem net kârını gösterir', async () => {
    const f = sahteFetch([{ yol: '/api/mukellefler/m1/raporlar/gelir-tablosu', govde: VERI }])
    sayfaCiz(<GelirTablosu mukellefId="m1" bas="2026-01-01" bit="2026-12-31" />)
    expect(await screen.findByText('Brüt satışlar')).toBeInTheDocument()
    expect(screen.getByText('Net satışlar')).toBeInTheDocument()
    expect(screen.getByText('Faaliyet kârı/zararı')).toBeInTheDocument()
    expect(screen.getByText('Dönem net kârı/zararı')).toBeInTheDocument()
    expect(screen.getByText('Kâr')).toBeInTheDocument() // kar=true → başarı rozeti
    expect(screen.getByText('4.000,00')).toBeInTheDocument() // brüt satış kârı (benzersiz)
    expect(f.mock.calls.some(([u]) => String(u).includes('/raporlar/gelir-tablosu'))).toBe(true)
  })
})
