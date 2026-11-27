/** Mükellefler sayfası: liste, yeni mükellef formu, sunucunun alan hatası. Kırılırsa: form yanlış gövde gönderir ya da hata alanın altında görünmez. */
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Mukellefler from '../src/sayfalar/Mukellefler'
import { sahteFetch } from './yardimci'
import { sayfaCiz } from './yardimci'

const ETIKET = { nace_kodu: '46.32.01', nace_tanim: 'Kümes hayvanı eti toptan', meslek_kodu: 'D.23', meslek_tanim: 'Tavukçuluk', sektor_kodu: 'D', sektor_tanim: 'GIDA, TARIM' }
const MUKELLEF = { id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: '46.32.01', defter_tipi: 'bilanco', program: 'Luca', notlar: '', duzen_var: true, duzen_yuklendi: null, kayit_sayisi: 703, tutuyor: true, maliyet_secenegi: '7A', arac_sayisi: 0, etiket: ETIKET, kimlik_turu: 'vkn' }

describe('mükellefler', () => {
  it('listeyi etiket ve rozetle gösterir', async () => {
    sahteFetch([{ yol: '/api/mukellefler', govde: { mukellefler: [MUKELLEF] } }])
    sayfaCiz(<Mukellefler />, '/mukellefler')
    expect(await screen.findByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.getByText('1 mükellef')).toBeInTheDocument()
    expect(screen.getByText(/Tavukçuluk/)).toBeInTheDocument()
    expect(screen.getByText('Mizan yüklü')).toBeInTheDocument()
    expect(screen.getByText('Bilanço esası')).toBeInTheDocument()
  })

  it('arama unvana ve VKN’ye göre süzer; uyan yoksa söyler', async () => {
    const ikinci = { ...MUKELLEF, id: 'm2', unvan: 'Mavi Kafe', vkn: '1234567890', duzen_var: false }
    sahteFetch([{ yol: '/api/mukellefler', govde: { mukellefler: [MUKELLEF, ikinci] } }])
    sayfaCiz(<Mukellefler />, '/mukellefler')
    expect(await screen.findByText('2 mükellef')).toBeInTheDocument()
    const arama = screen.getByLabelText('Unvan ya da VKN ara')
    await userEvent.type(arama, 'kafe')
    expect(screen.getByText('Mavi Kafe')).toBeInTheDocument()
    expect(screen.queryByText('Örnek Gıda Ltd.')).not.toBeInTheDocument()
    await userEvent.clear(arama)
    await userEvent.type(arama, '3850')
    expect(screen.getByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.queryByText('Mavi Kafe')).not.toBeInTheDocument()
    await userEvent.clear(arama)
    await userEvent.type(arama, 'yok böyle')
    expect(screen.getByText('Aramaya uyan mükellef yok.')).toBeInTheDocument()
  })

  it('yeni mükellef formu sunucuya JSON gönderir ve listeye ekler', async () => {
    const sahte = sahteFetch([
      { yol: '/api/mukellefler', govde: { mukellefler: [] } },
      { yontem: 'POST', yol: '/api/mukellefler', durum: 201, govde: (init: RequestInit | undefined) => ({ ...MUKELLEF, id: 'm2', ...(JSON.parse(String(init?.body)) as object), duzen_var: false }) },
    ])
    sayfaCiz(<Mukellefler />, '/mukellefler')
    expect(await screen.findByText('Henüz mükellef yok.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Yeni mükellef' }))
    await userEvent.type(screen.getByLabelText('Unvan'), 'Mavi Kafe')
    await userEvent.type(screen.getByLabelText('VKN / TCKN'), '1234567890')
    await userEvent.selectOptions(screen.getByLabelText('Defter tipi'), 'isletme')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Mükellef oluşturuldu.')).toBeInTheDocument()
    expect(screen.getByText('Mavi Kafe')).toBeInTheDocument()
    const gonderim = sahte.mock.calls.find(([, init]) => init?.method === 'POST')
    expect(gonderim).toBeDefined()
    const govde = JSON.parse(String(gonderim![1]?.body)) as Record<string, unknown>
    expect(govde).toMatchObject({ unvan: 'Mavi Kafe', vkn: '1234567890', defter_tipi: 'isletme' })
    expect((gonderim![1]?.headers as Record<string, string>)['X-Istek-Kaynagi']).toBe('constat-arayuz')
  })

  it('sunucunun alan hatası ilgili alanın altında görünür', async () => {
    sahteFetch([
      { yol: '/api/mukellefler', govde: { mukellefler: [] } },
      { yontem: 'POST', yol: '/api/mukellefler', durum: 400, govde: { kod: 'kimlik_gecersiz', mesaj: 'x', alan: 'vkn' } },
    ])
    sayfaCiz(<Mukellefler />, '/mukellefler')
    await screen.findByText('Henüz mükellef yok.')
    await userEvent.click(screen.getByRole('button', { name: 'Yeni mükellef' }))
    await userEvent.type(screen.getByLabelText('Unvan'), 'Mavi Kafe')
    await userEvent.type(screen.getByLabelText('VKN / TCKN'), '1234567891')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
    await waitFor(() => expect(screen.getByText('Vergi ya da T.C. kimlik numarası sağlaması tutmuyor.')).toBeInTheDocument())
    expect(screen.queryByText('Mükellef oluşturuldu.')).not.toBeInTheDocument()
  })
})
