/**
 * Yedekler (T-12 c; K-24, K-25, K-31): zaman Türkiye saatiyle, boyut KB / MB, Bugün'de en ağır uyarı öne çıkar; sayfa özellik kapalıyken
 * kapalı; uyarılar sözlükten; "Şimdi yedek al" istek bırakır (bekleyen istek varken düğme kapalı); parola iki kez yazılır, kurtarma kodu
 * bir kez gösterilir ve "yazdım" işaretlenince kapanır; parola varsa kurtarma koduyla yeni parola; yedek listesi; Bugün'de yöneticiye son
 * yedek satırı ve uyarı (personele yok); rayda Yedekler yalnız yöneticiye ve özellik açıkken.
 * Kırılırsa: müşavir yedeğin alınmadığını ya da açık kaldığını görmez, kurtarma kodu hiç gösterilmez ya da personel yedek ayarına girer.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { Yedek, YedekDurumu } from '../src/api/yedekler'
import Kabuk from '../src/bilesenler/Kabuk'
import Bugun from '../src/sayfalar/Bugun'
import Yedekler from '../src/sayfalar/Yedekler'
import { boyutYaz, oneCikanUyari, zamanYaz } from '../src/yedek/bicim'
import { oturumluCiz, PERSONEL_OTURUMU, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const ACIK = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, yedekler: true } }
const YEDEK: Yedek = { dosya: 'constat-yedek-20261121-030000.sifreli', alindi: '2026-11-21T00:00:00Z', bayt: 3_500_000, dogrulandi: true, sifreli: true,
  ikinci_yer: false, neden: 'otomatik' }
const ILK: YedekDurumu = { parola_var: false, ikinci_yer: false, son_yedek: null, yedekler: [], bekleyen_istek: null, yedekci_son_bakis: null, son_hata: '',
  hata_zamani: null, uyarilar: ['parola_yok', 'ikinci_yer_yok', 'yedek_yok', 'yedekci_calismiyor'] }
const DOLU: YedekDurumu = { ...ILK, parola_var: true, son_yedek: YEDEK, yedekler: [YEDEK], yedekci_son_bakis: '2026-11-21T09:00:00Z', uyarilar: ['ikinci_yer_yok'] }
const KOD = 'ZWMRJ-NAPQC-NQDE9-XCE00-6A8SN'

describe('yedekler', () => {
  it('zaman Türkiye saatiyle, boyut, öne çıkan uyarı', () => {
    expect(zamanYaz('2026-11-21T00:00:00Z', 'tr')).toBe('21 Kasım 2026 03:00')
    expect([zamanYaz(null, 'tr'), boyutYaz(3_500_000, 'tr'), boyutYaz(2048, 'en')]).toEqual(['—', '3,3 MB', '2 KB'])
    expect(oneCikanUyari(['ikinci_yer_yok', 'eski_yedek', 'parola_yok'])).toBe('eski_yedek')
    expect(oneCikanUyari([])).toBeNull()
  })

  it('özellik kapalıyken sayfa kapalı ve istek yok; rayda düğme yalnız yöneticiye ve açıkken', () => {
    const sahte = sahteFetch([])
    oturumluCiz(<Yedekler />, YONETICI_OTURUMU, '/yedekler', '/yedekler')
    expect(screen.getByText('Yedekler sayfası kapalı')).toBeInTheDocument()
    expect(sahte.mock.calls.filter(([u]) => String(u).includes('/api/yedekler'))).toEqual([])
  })

  it('uyarılar, şimdi yedek al, parola ve kurtarma kodu bir kez', async () => {
    let parolaGovdesi: unknown = null
    sahteFetch([{ yol: '/api/yedekler/simdi', yontem: 'POST', govde: { istek_id: 1, yeni: true } },
      { yol: '/api/yedekler/parola', yontem: 'POST', govde: (init: RequestInit | undefined) => { parolaGovdesi = JSON.parse(String(init?.body)); return { kurtarma_kodu: KOD } } },
      { yol: '/api/yedekler', govde: ILK }])
    oturumluCiz(<Yedekler />, ACIK, '/yedekler', '/yedekler')
    expect(await screen.findByText(/Yedek parolası belirlenmedi: yedekler şifresiz/)).toBeInTheDocument()
    expect(screen.getByText(/Otomatik yedek çalışmıyor \(son bakış: —\)/)).toBeInTheDocument()
    expect(screen.getAllByText('Henüz yedek yok.').length).toBe(2)
    await userEvent.click(screen.getByRole('button', { name: 'Şimdi yedek al' }))
    expect(await screen.findByText(/İstek bırakıldı/)).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Yedek parolası'), 'uzun-bir-parola-1')
    await userEvent.type(screen.getByLabelText('Parola (tekrar)'), 'uzun-bir-parola-1')
    await userEvent.click(screen.getByRole('button', { name: 'Parolayı belirle' }))
    expect(await screen.findByTestId('kurtarma-kodu')).toHaveTextContent(KOD)
    expect(parolaGovdesi).toEqual({ parola: 'uzun-bir-parola-1', parola_tekrar: 'uzun-bir-parola-1' })
    await userEvent.click(screen.getByLabelText('Kodu kâğıda yazdım'))
    expect(screen.queryByTestId('kurtarma-kodu')).not.toBeInTheDocument()
  })

  it('parola varken kurtarma koduyla yeni parola; liste ve bekleyen istekte düğme kapalı', async () => {
    let yenileme: unknown = null
    sahteFetch([{ yol: '/api/yedekler/parola/yenile', yontem: 'POST', govde: (init: RequestInit | undefined) => { yenileme = JSON.parse(String(init?.body)); return { tamam: true } } },
      { yol: '/api/yedekler', govde: { ...DOLU, bekleyen_istek: { istendi: '2026-11-21T09:30:00Z' } } }])
    oturumluCiz(<Yedekler />, ACIK, '/yedekler', '/yedekler')
    expect(await screen.findByText(/Yedek parolası belirlendi/)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Şimdi yedek al' })).toBeDisabled()
    expect(screen.getByText('Yedek isteği bekliyor (21 Kasım 2026 12:30).')).toBeInTheDocument()
    const satir = within(screen.getByRole('table', { name: 'Eldeki yedekler' })).getAllByRole('row')[1]!
    expect(satir).toHaveTextContent('Otomatik · Şifreli') && expect(satir).toHaveTextContent('3,3 MB')
    await userEvent.click(screen.getByRole('button', { name: 'Parolayı unuttum: kurtarma koduyla yeni parola' }))
    await userEvent.type(screen.getByLabelText('Kurtarma kodu'), KOD)
    await userEvent.type(screen.getByLabelText('Yeni yedek parolası'), 'yeni-parola-2026-x')
    await userEvent.type(screen.getByLabelText('Parola (tekrar)'), 'yeni-parola-2026-x')
    await userEvent.click(screen.getByRole('button', { name: 'Yeni parolayı kaydet' }))
    expect(await screen.findByText('Yeni yedek parolası kaydedildi; eski yedekler de açılır.')).toBeInTheDocument()
    expect(yenileme).toEqual({ kurtarma_kodu: KOD, yeni_parola: 'yeni-parola-2026-x', yeni_parola_tekrar: 'yeni-parola-2026-x' })
  })

  it('Bugün: yöneticiye son yedek satırı ve öne çıkan uyarı; personele yok; rayda Yedekler', async () => {
    sahteFetch([{ yol: '/api/yedekler', govde: { ...DOLU, uyarilar: ['ikinci_yer_yok', 'eski_yedek'] } }, { yol: '/api/mukellefler', govde: { mukellefler: [] } }])
    const { unmount } = oturumluCiz(<Bugun />, ACIK)
    expect(await screen.findByText('Son yedek: 21 Kasım 2026 03:00, doğrulandı')).toBeInTheDocument()
    expect(screen.getByText('· iki günden eski')).toBeInTheDocument()
    unmount()
    const ikinci = oturumluCiz(<Bugun />, { ...PERSONEL_OTURUMU, ozellikler: ACIK.ozellikler })
    await screen.findByText('Henüz mükellef yok.')
    expect(screen.queryByText(/Son yedek/)).not.toBeInTheDocument()
    ikinci.unmount()
    const ray = oturumluCiz(<Kabuk />, ACIK)
    expect(screen.getByRole('link', { name: 'Yedekler' })).toBeInTheDocument()
    ray.unmount()
    oturumluCiz(<Kabuk />, YONETICI_OTURUMU)
    expect(screen.getByRole('link', { name: 'Kullanıcılar' })).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Yedekler' })).not.toBeInTheDocument()
  })
})
