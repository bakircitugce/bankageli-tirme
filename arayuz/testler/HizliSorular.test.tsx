/**
 * Onay ekranının sohbetsiz üç düğmesi (T-56; K-86 g; ozellikler.pano): "Bu hesap neden?" ve "KDV kontrolü" o bölümü çerçeveler (bilgi
 * zaten panelde; yeni hesap yok), "Benzer faturalar" sunucudan aynı karşı tarafın önceki faturalarını getirir — kayıtlı olanın ana hesabı,
 * onay bekleyen, kaydı olmayan; boşsa ve hata olursa söylenir; ikinci basış kapatır. Fatura olmayan belgede (Z raporu) "Benzer faturalar"
 * yok; bayrak kapalıyken düğmeler yok.
 * Kırılırsa: düğme yanlış bölüme götürür, benzer faturalar yanlış durumla ya da hatada boş liste olarak görünür, kapalı özellik sızar.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import type { BenzerFaturalar } from '../src/api/benzerFaturalar'
import type { KuyrukOgesi } from '../src/api/onay'
import KararPaneli from '../src/bilesenler/onay/KararPaneli'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const PANO = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, pano: true } }
const OGE: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.600', seviye: 'orta', kaynak: 'kelime',
  satirlar: [
    { hesap_kodu: '770', hesap_adi: 'GENEL YÖNETİM GİDERLERİ', borc: '12860.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '191.01.020', hesap_adi: '%20 İNDİRİLECEK KDV', borc: '2572.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '320.30.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.', borc: '0.00', alacak: '15432.00', aciklama: '', yeni_hesap: false },
  ],
  nedenler: [{ kod: 'hesap_varsayilan', etki: '-0.25', ayrinti: { hesap: '770', ad: 'GENEL YÖNETİM GİDERLERİ', kalem: 'Piliç yemi' } }],
  kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }], kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'v1',
  olusturuldu: '2026-11-04T10:00:00Z', numara: 'ABC2026000000004', yon: 'gelen', tur: 'efatura', tarih: '2026-10-04', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.',
  karsi_taraf_kimlik: '1234567890', odenecek: '15432.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null,
}
const BENZER: BenzerFaturalar = {
  karsi_taraf: 'Yıldız Yem San. A.Ş.',
  faturalar: [
    { belge_id: 'b3', numara: 'ABC2026000000003', tarih: '2026-10-03', odenecek: '15432.00', para_birimi: 'TRY', durum: 'bekliyor' },
    { belge_id: 'b2', numara: 'ABC2026000000002', tarih: '2026-10-02', odenecek: '9000.00', para_birimi: 'TRY', durum: 'yok' },
    { belge_id: 'b1x', numara: 'ABC2026000000001', tarih: '2026-10-01', odenecek: '15432.00', para_birimi: 'TRY', durum: 'kayitli', hesap: { kod: '153.01.001', ad: 'TİCARİ MAL A' } },
  ],
}
const ciz = (oge: KuyrukOgesi = OGE, oturum = PANO) =>
  oturumluCiz(<KararPaneli oge={oge} mesgul={false} onayla={vi.fn()} duzelt={vi.fn()} ertele={vi.fn()} belgeAyri />, oturum)
const sorular = () => within(screen.getByRole('group', { name: 'Hızlı sorular' }))

describe('hızlı sorular', () => {
  it('"Bu hesap neden?" nedenleri, "KDV kontrolü" kontrolleri çerçeveler', async () => {
    sahteFetch([])
    const { container } = ciz()
    const neden = container.querySelector('#neden-o1') as HTMLElement
    const kontrol = container.querySelector('#kontrol-o1') as HTMLElement
    expect(neden).toHaveTextContent('Neden bu kayıt?')
    expect(neden.className).not.toContain('ring-2')
    await userEvent.click(sorular().getByRole('button', { name: 'Bu hesap neden?' }))
    expect(neden.className).toContain('ring-2')
    await userEvent.click(sorular().getByRole('button', { name: 'KDV kontrolü' }))
    expect(kontrol.className).toContain('ring-2')
    expect(neden.className ?? '').not.toContain('ring-2')
  })

  it('"Benzer faturalar": kayıtlının ana hesabı, onay bekleyen, kaydı yok; ikinci basış kapatır', async () => {
    const sahte = sahteFetch([{ yol: '/api/onay/o1/benzer', govde: BENZER }])
    ciz()
    const dugme = sorular().getByRole('button', { name: 'Benzer faturalar' })
    await userEvent.click(dugme)
    const bolum = within(await screen.findByRole('region', { name: 'Benzer faturalar' }))
    expect(await bolum.findByText('Benzer faturalar · Yıldız Yem San. A.Ş.')).toBeInTheDocument()
    const satirlar = bolum.getAllByRole('listitem')
    expect(satirlar).toHaveLength(3)
    expect(satirlar[0]).toHaveTextContent('ABC2026000000003 · 03.10.2026 · 15.432,00 ₺')
    expect(satirlar[0]).toHaveTextContent('Onay bekliyor')
    expect(satirlar[1]).toHaveTextContent('Kaydı yok')
    expect(satirlar[2]).toHaveTextContent('153.01.001 TİCARİ MAL A')
    expect(dugme).toHaveAttribute('aria-expanded', 'true')
    expect(sahte.mock.calls.filter(([u]) => String(u) === '/api/onay/o1/benzer')).toHaveLength(1)
    await userEvent.click(dugme)
    expect(screen.queryByRole('region', { name: 'Benzer faturalar' })).toBeNull()
  })

  it('benzer fatura yoksa ve sunucu hata verirse söylenir (boş liste uydurulmaz)', async () => {
    sahteFetch([{ yol: '/api/onay/o1/benzer', govde: { karsi_taraf: 'Yıldız Yem San. A.Ş.', faturalar: [] } }])
    const { unmount } = ciz()
    await userEvent.click(sorular().getByRole('button', { name: 'Benzer faturalar' }))
    expect(await screen.findByText('Bu karşı taraftan önceki fatura yok.')).toBeInTheDocument()
    unmount()
    sahteFetch([{ yol: '/api/onay/o1/benzer', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }])
    ciz()
    await userEvent.click(sorular().getByRole('button', { name: 'Benzer faturalar' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Benzer faturalar alınamadı.')
    expect(screen.queryByText('Bu karşı taraftan önceki fatura yok.')).toBeNull()
  })

  it('Z raporunda "Benzer faturalar" yok; bayrak kapalıyken düğmeler yok', () => {
    sahteFetch([])
    const { unmount } = ciz({ ...OGE, tur: 'z_raporu', karsi_taraf_unvan: '', karsi_taraf_kimlik: '' })
    expect(sorular().getByRole('button', { name: 'Bu hesap neden?' })).toBeInTheDocument()
    expect(sorular().queryByRole('button', { name: 'Benzer faturalar' })).toBeNull()
    unmount()
    ciz(OGE, YONETICI_OTURUMU)
    expect(screen.queryByRole('group', { name: 'Hızlı sorular' })).toBeNull()
  })
})
