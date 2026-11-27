/**
 * Dövizli fatura (T-16) ekranda: belge ayrıntısında toplamlar belgenin para birimiyle (₺ değil) ve faturanın kuru; onay kuyruğunda tutar
 * belgenin para birimiyle; TL belgede yine ₺; öneri nedenleri (kur, matrah farkı, kur yok) ekran dilinde, kur bütün haneleriyle.
 * Kırılırsa: dolar tutarı lira gibi görünür, müşavir kuru göremez ya da kur "34.5678" diye ham yazılır.
 */
import { screen, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { Fatura } from '../src/api/belgeler'
import type { KuyrukOgesi } from '../src/api/onay'
import BelgeAyrinti from '../src/bilesenler/belge/BelgeAyrinti'
import KuyrukListesi from '../src/bilesenler/onay/KuyrukListesi'
import { yerTutucular } from '../src/bilesenler/oneri/OneriParcalari'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'
import { sayfaCiz } from './yardimci'

const TARAF = { kimlik: '1234567890', kimlik_turu: 'vkn' as const, unvan: 'Yıldız Yem San. A.Ş.', vergi_dairesi: '', il: '', ilce: '', adres: '' }
const USD: Fatura = {
  belge_turu: 'efatura', profil: 'TICARIFATURA', tur: 'TEVKIFAT', ettn: 'e9', numara: 'YIL2026000000077', tarih: '2026-10-05', saat: '10:15:00', para_birimi: 'USD',
  satici: TARAF, alici: { ...TARAF, kimlik: '3850123456', unvan: 'Örnek Gıda Ltd.' }, kalemler: [], vergiler: [], tevkifatlar: [],
  toplamlar: { mal_hizmet: '12860.00', iskonto: '0.00', ek_ucret: '0.00', vergiler_haric: '12860.00', vergi: '2572.00', kdv: '2572.00', vergiler_dahil: '15432.00', tevkifat: '1286.00', yuvarlama: '0.00', odenecek: '14146.00' },
  odeme: null, notlar: [], kaynak_dosya: 'usd.xml', uyarilar: [], tutarli: true,
  kur: { kaynak_para: 'USD', hedef_para: 'TRY', oran: '34.5678', tarih: '2026-10-05' },
}
const OGE: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.850', seviye: 'orta', kaynak: 'kelime',
  satirlar: [], nedenler: [], kontroller: [], kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'v1', olusturuldu: '2026-11-04T10:00:00Z',
  numara: 'YIL2026000000077', yon: 'gelen', tur: 'efatura', tarih: '2026-10-05', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', karsi_taraf_kimlik: '1234567890',
  odenecek: '14146.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null, para_birimi: 'USD',
}

describe('dövizli fatura ekranda', () => {
  it('belge ayrıntısında toplamlar belgenin para birimiyle, kur görünür', () => {
    sayfaCiz(<BelgeAyrinti fatura={USD} />)
    expect(screen.getByText('14.146,00 USD')).toBeInTheDocument()
    expect(screen.getAllByText('12.860,00 USD')).toHaveLength(2) // mal / hizmet ve vergiler hariç
    expect(screen.getByText('1.286,00 USD')).toBeInTheDocument() // tevkifat
    expect(screen.queryByText(/₺/)).toBeNull()
    expect(screen.getByText('Kur')).toBeInTheDocument()
    expect(screen.getByText('1 USD = 34,5678 TRY · 05.10.2026')).toBeInTheDocument()
  })

  it('TL belgede ₺ kalır, kur satırı yok', () => {
    sayfaCiz(<BelgeAyrinti fatura={{ ...USD, para_birimi: 'TRY', kur: null }} />)
    expect(screen.getByText('14.146,00 ₺')).toBeInTheDocument()
    expect(screen.queryByText('Kur')).toBeNull()
  })

  it('onay kuyruğunda tutar belgenin para birimiyle; para birimi gelmezse ₺', () => {
    sayfaCiz(<KuyrukListesi ogeler={[OGE, { ...OGE, id: 'o2', numara: 'ABC2026000000001', para_birimi: undefined }]} seciliId={null} sec={vi.fn()} />)
    const liste = screen.getByRole('list')
    expect(within(liste).getByText('14.146,00 USD')).toBeInTheDocument()
    expect(within(liste).getByText('14.146,00 ₺')).toBeInTheDocument()
  })

  it('öneri nedenleri: kur bütün haneleriyle ve ekran dilinde', () => {
    const ayrinti = { para_birimi: 'USD', kur: '34.5678', tarih: '2026-10-05', doviz_tutar: '14146.00', tutar: '488996.10' }
    expect(cevir(tr, 'oneri.neden.doviz_kur', yerTutucular(ayrinti, 'tr'))).toBe(
      'Dövizli fatura kurla TL’ye çevrildi: 1 USD = 34,5678 TL (05.10.2026); ödenecek 14.146,00 USD → 488.996,10 TL')
    expect(cevir(en, 'oneri.neden.doviz_kur', yerTutucular(ayrinti, 'en'))).toBe(
      'Foreign-currency invoice converted to TRY at the rate: 1 USD = 34.5678 TRY (2026-10-05); payable 14,146.00 USD → 488,996.10 TRY')
    expect(cevir(tr, 'oneri.neden.doviz_yuvarlama', yerTutucular({ tutar: '-0.35' }, 'tr'))).toContain('-0,35 TL')
    expect(cevir(tr, 'oneri.neden.doviz_kur_yok', yerTutucular({ para_birimi: 'EUR' }, 'tr'))).toContain('(EUR)')
  })
})
