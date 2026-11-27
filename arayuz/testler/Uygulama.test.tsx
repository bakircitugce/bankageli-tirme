/**
 * Kabuk ve oturum: oturumsuzken giriş sayfası, giriş (yanlış şifre, kilit), büro adı ve kullanıcı oturumdan, rolle gezinme,
 * sunucu durumu, dil değişimi, oturum düşmesi, çıkış. Kırılırsa: oturumsuz kullanıcı iç ekranları görür, personel yönetici
 * ekranına girer, süresi dolan oturum ekranı kilitler ya da ham hata görünür.
 */
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Uygulama from '../src/Uygulama'
import { PERSONEL_OTURUMU, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const SAGLIK = { durum: 'ok', veritabani: 'ok', sema: 3, surum: '0.1.0' }
/** Saate göre selam: sabah, öğle ya da akşam; adla birlikte */
const SELAM = /^(Günaydın|İyi günler|İyi akşamlar), /
const OTURUM_YOK: FetchKurali = { yol: '/api/oturum', durum: 401, govde: { kod: 'oturum_yok', mesaj: '' } }
const ortak = (oturum: unknown): FetchKurali[] => [
  { yol: '/api/saglik', govde: SAGLIK },
  { yol: '/api/oturum', govde: oturum },
  { yol: '/api/mukellefler', govde: { mukellefler: [] } },
]

async function girisYap(ad = 'tugce', sifre = 'gizli-1234') {
  await userEvent.type(await screen.findByLabelText('Kullanıcı adı'), ad)
  await userEvent.type(screen.getByLabelText('Şifre'), sifre)
  await userEvent.click(screen.getByRole('button', { name: 'Giriş yap' }))
}

describe('oturum', () => {
  it('oturum yoksa giriş sayfası açılır, iç gezinme görünmez', async () => {
    sahteFetch([{ yol: '/api/saglik', govde: SAGLIK }, OTURUM_YOK])
    render(<Uygulama />)
    expect(await screen.findByRole('button', { name: 'Giriş yap' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Bugün' })).not.toBeInTheDocument()
    expect(screen.queryByText('Oturumunuz sona erdi. Yeniden girin.')).not.toBeInTheDocument()
  })

  it('giriş yapınca kabuk, büro adı ve kullanıcı görünür; gövde JSON gider', async () => {
    const sahte = sahteFetch([...ortak(null), OTURUM_YOK, { yontem: 'POST', yol: '/api/oturum/giris', govde: YONETICI_OTURUMU }].filter((k) => k.govde !== null))
    render(<Uygulama />)
    await girisYap()
    expect(await screen.findByText('Örnek Mali Müşavirlik')).toBeInTheDocument()
    expect(screen.getByText('Tuğçe Örnek')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Kullanıcılar' })).toBeInTheDocument()
    expect(screen.getByText(SELAM)).toBeInTheDocument()
    const gonderim = sahte.mock.calls.find(([, init]) => init?.method === 'POST')
    expect(JSON.parse(String(gonderim![1]?.body))).toEqual({ kullanici_adi: 'tugce', sifre: 'gizli-1234' })
  })

  it('yanlış şifre sözlükten söylenir, şifre alanı boşalır, giriş sayfasında kalınır', async () => {
    sahteFetch([OTURUM_YOK, { yontem: 'POST', yol: '/api/oturum/giris', durum: 401, govde: { kod: 'giris_hatali', mesaj: 'x' } }])
    render(<Uygulama />)
    await girisYap('tugce', 'yanlis')
    expect(await screen.findByText('Kullanıcı adı ya da şifre yanlış.')).toBeInTheDocument()
    expect(screen.getByLabelText('Şifre')).toHaveValue('')
    expect(screen.queryByRole('link', { name: 'Bugün' })).not.toBeInTheDocument()
  })

  it('kilitli hesapta kalan dakika söylenir', async () => {
    sahteFetch([OTURUM_YOK, { yontem: 'POST', yol: '/api/oturum/giris', durum: 429, govde: { kod: 'hesap_kilitli', mesaj: 'x', kalan_dk: 12 } }])
    render(<Uygulama />)
    await girisYap()
    expect(await screen.findByText(/hesap geçici olarak kilitli\. 12 dakika sonra/)).toBeInTheDocument()
  })

  it('oturum düşünce giriş sayfasına döner ve nedenini söyler', async () => {
    sahteFetch([
      { yol: '/api/saglik', govde: SAGLIK },
      { yol: '/api/oturum', govde: YONETICI_OTURUMU },
      { yol: '/api/mukellefler', durum: 401, govde: { kod: 'oturum_yok', mesaj: '' } },
    ])
    render(<Uygulama />)
    // Bugün sayfası açılışta mükellef listesini ister; sunucu 401 oturum_yok deyince oturum düşer
    expect(await screen.findByText('Oturumunuz sona erdi. Yeniden girin.')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Bugün' })).not.toBeInTheDocument()
  })

  it('çıkış sunucuya gider ve giriş sayfasına döner', async () => {
    const sahte = sahteFetch([...ortak(YONETICI_OTURUMU), { yontem: 'POST', yol: '/api/oturum/cikis', govde: { cikis: true } }])
    render(<Uygulama />)
    await screen.findByText('Örnek Mali Müşavirlik')
    await userEvent.click(screen.getByRole('button', { name: 'Çıkış' }))
    expect(await screen.findByText('Çıkış yapıldı.')).toBeInTheDocument()
    expect(sahte.mock.calls.some(([u, init]) => String(u).includes('/api/oturum/cikis') && init?.method === 'POST')).toBe(true)
  })

  it('çıkış sunucuda başarısızsa oturum düşmez, hata söylenir', async () => {
    sahteFetch([...ortak(YONETICI_OTURUMU), { yontem: 'POST', yol: '/api/oturum/cikis', durum: 503, govde: { kod: 'veritabani_yok', mesaj: '' } }])
    render(<Uygulama />)
    await screen.findByText('Örnek Mali Müşavirlik')
    await userEvent.click(screen.getByRole('button', { name: 'Çıkış' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Veritabanına ulaşılamıyor.')
    expect(screen.getByText('Örnek Mali Müşavirlik')).toBeInTheDocument()
  })

  it('kullanıcı çipi Hesabım sayfasına götürür', async () => {
    sahteFetch(ortak(YONETICI_OTURUMU))
    render(<Uygulama />)
    await screen.findByText('Örnek Mali Müşavirlik')
    await userEvent.click(screen.getByRole('link', { name: 'Hesabım' }))
    expect(await screen.findByRole('heading', { name: 'Şifre değiştir' })).toBeInTheDocument()
    expect(screen.getByText('tugce')).toBeInTheDocument()
  })

  it('personel Kullanıcılar bağlantısını görmez; /kullanicilar ana sayfaya döner', async () => {
    sahteFetch(ortak(PERSONEL_OTURUMU))
    window.history.pushState(null, '', '/kullanicilar')
    render(<Uygulama />)
    expect(await screen.findByText(SELAM)).toBeInTheDocument()
    expect(screen.getByText('Ayşe Örnek')).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Kullanıcılar' })).not.toBeInTheDocument()
  })
})

describe('kabuk', () => {
  it('gezinmeyi ve sunucu durumunu gösterir', async () => {
    sahteFetch(ortak(YONETICI_OTURUMU))
    render(<Uygulama />)
    expect(await screen.findByRole('link', { name: 'Bugün' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Onay kuyruğu' })).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Mükellefler' })).toBeInTheDocument()
    expect(await screen.findByText(/Çalışıyor · Şema sürümü 3/)).toBeInTheDocument()
    expect(screen.getByText(SELAM)).toBeInTheDocument()
  })

  it('veritabanı yoksa durum sözlükten ve yeniden dener', async () => {
    const sahte = sahteFetch([{ yol: '/api/saglik', durum: 503, govde: { kod: 'veritabani_yok', mesaj: 'x' } }, { yol: '/api/oturum', govde: YONETICI_OTURUMU }])
    render(<Uygulama />)
    const dugme = await screen.findByRole('button', { name: /Veritabanına ulaşılamıyor\./ })
    expect(screen.queryByText(/Failed to fetch/)).not.toBeInTheDocument()
    await userEvent.click(dugme)
    await waitFor(() => expect(sahte.mock.calls.filter(([u]) => String(u).includes('/api/saglik')).length).toBeGreaterThanOrEqual(2))
  })

  it('dil değişince gezinme İngilizce olur ve seçim kalır', async () => {
    sahteFetch(ortak(YONETICI_OTURUMU))
    render(<Uygulama />)
    await screen.findByRole('link', { name: 'Bugün' })
    await userEvent.selectOptions(screen.getByRole('combobox'), 'en')
    await waitFor(() => expect(screen.getByRole('link', { name: 'Today' })).toBeInTheDocument())
    expect(screen.getByRole('link', { name: 'Clients' })).toBeInTheDocument()
    expect(screen.getByText('Administrator')).toBeInTheDocument()
    expect(localStorage.getItem('constat.dil')).toBe('en')
  })
})
