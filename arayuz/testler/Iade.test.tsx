/**
 * İade faturası ekranda (T-23): belge ayrıntısında iade edilen fatura (numara ve tarih, ekran dilinde); öneri nedenleri ve kaynak adı
 * iki dilde. Kırılırsa: müşavir hangi faturanın iade edildiğini göremez ya da iade önerisinin kaynağı ham kodla görünür.
 */
import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { Fatura } from '../src/api/belgeler'
import BelgeAyrinti from '../src/bilesenler/belge/BelgeAyrinti'
import { yerTutucular } from '../src/bilesenler/oneri/OneriParcalari'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'
import { sayfaCiz } from './yardimci'

const TARAF = { kimlik: '1234567890', kimlik_turu: 'vkn' as const, unvan: 'Beta Ticaret A.Ş.', vergi_dairesi: '', il: '', ilce: '', adres: '' }
const IADE: Fatura = {
  belge_turu: 'efatura', profil: 'TICARIFATURA', tur: 'IADE', ettn: 'e1', numara: 'BTA2026000000101', tarih: '2026-10-05', saat: '10:15:00', para_birimi: 'TRY',
  satici: TARAF, alici: { ...TARAF, kimlik: '3850123456', unvan: 'Örnek Gıda Ltd.' }, kalemler: [], vergiler: [], tevkifatlar: [],
  toplamlar: { mal_hizmet: '1000.00', iskonto: '0.00', ek_ucret: '0.00', vergiler_haric: '1000.00', vergi: '200.00', kdv: '200.00', vergiler_dahil: '1200.00', tevkifat: '0.00', yuvarlama: '0.00', odenecek: '1200.00' },
  odeme: null, notlar: [], kaynak_dosya: 'iade.xml', uyarilar: [], tutarli: true, iade_referanslari: [{ numara: 'BTA2026000000077', tarih: '2026-09-30' }],
}

describe('iade faturası', () => {
  it('belge ayrıntısında iade edilen fatura numara ve tarihiyle', () => {
    sayfaCiz(<BelgeAyrinti fatura={IADE} />)
    expect(screen.getByText('İade edilen fatura')).toBeInTheDocument()
    expect(screen.getByText('BTA2026000000077 · 30.09.2026')).toBeInTheDocument()
  })

  it('nedenler ve kaynak adı iki dilde', () => {
    const a = { numara: 'BTA2026000000077', tarih: '2026-09-30' }
    expect(cevir(tr, 'oneri.neden.iade_referans', yerTutucular(a, 'tr'))).toBe('İade edilen fatura: BTA2026000000077 (30.09.2026)')
    expect(cevir(en, 'oneri.neden.iade_referans', yerTutucular(a, 'en'))).toBe('Returned invoice: BTA2026000000077 (2026-09-30)')
    expect(cevir(tr, 'oneri.neden.iade_hesap_yok', yerTutucular({ kokler: '153, 391' }, 'tr'))).toMatch(/\(153, 391\)/)
    expect([tr.oneri.kaynakAd.iade, en.oneri.kaynakAd.iade]).toEqual(['İade kalıbı', 'Return pattern'])
  })
})
