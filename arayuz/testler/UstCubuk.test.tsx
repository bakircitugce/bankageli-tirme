/**
 * Üst çubuk (T-55; K-86; ozellikler.pano): genel arama — en az 2 harfte sunucuya sorar, sonuçlar gruplu (mükellefler, faturalar,
 * hesaplar), onay bekleyen fatura işaretli; ok tuşları seçer, Enter / tıklama gider (mükellef sayfası, onay bekleyen fatura onay
 * ekranında o öneri, öteki fatura Belgeler sekmesi, hesap Defterler'de muavin), Esc kapatır; sonuç yoksa ve hata olursa söylenir.
 * Bildirim zili — sayı rozeti, liste ve her bildirimin götürdüğü yer (lisans personelde bağlantısız), yedekte en önemli uyarı, boşta
 * ve hatada rozet yok, onay kararından sonra yenilenir. Bayrak kapalıyken ikisi de yok, sunucuya sorulmaz.
 * Kırılırsa: arama tek harfte sunucuyu yorar ya da yanlış yere götürür, onay bekleyen fatura onay ekranında açılmaz, zil yanlış sayı
 * gösterir, personel yöneticinin sayfasına yönlenir, kapalı özellik görünür.
 */
import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import { useLocation } from 'react-router'
import type { AramaSonucu } from '../src/api/arama'
import type { Bildirim } from '../src/api/bildirimler'
import Kabuk from '../src/bilesenler/Kabuk'
import { onaySayilariDegisti } from '../src/onay/sayilarOlayi'
import { aramaOgeleri } from '../src/ust/aramaOgeleri'
import { oturumluCiz, PERSONEL_OTURUMU, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const ac = (oturum: typeof YONETICI_OTURUMU, ek: Record<string, boolean> = {}) => ({ ...oturum, ozellikler: { ...oturum.ozellikler, pano: true, ...ek } })
const PANO = ac(YONETICI_OTURUMU)
const FATURA = {
  id: 'b1', mukellef_id: 'm1', mukellef: 'Örnek Gıda Ltd.', numara: 'ABC2026000000001', tarih: '2026-10-05', karsi_taraf: 'Yıldız Yem San. A.Ş.',
  odenecek: '15432.00', para_birimi: 'TRY', yon: 'gelen' as const, tur: 'efatura' as const, oneri_id: 'o1', oneri_durumu: 'bekliyor',
}
const SONUC: AramaSonucu = {
  q: 'gı',
  mukellefler: [{ id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456' }],
  faturalar: [FATURA, { ...FATURA, id: 'b2', numara: 'ABC2026000000002', oneri_id: 'o2', oneri_durumu: 'onaylandi' }],
  hesaplar: [{ mukellef_id: 'm1', mukellef: 'Örnek Gıda Ltd.', kod: '320.01.001', ad: 'YILDIZ YEM' }],
}
const BILDIRIMLER: Bildirim[] = [
  { tur: 'onay_bekleyen', sayi: 42 }, { tur: 'mizan_eski', sayi: 3 }, { tur: 'lisans_bitiyor', kalan_gun: 10 },
  { tur: 'yedek', uyarilar: ['parola_yok', 'yedekci_calismiyor'] },
]
const SAYILAR = { bekleyen: 42, bekleyen_yuksek: 0, bekleyen_orta: 0, bekleyen_dusuk: 42, ertelenen: 0, uygulanamaz: 0, onaylanan: 0, duzeltilen: 0,
  bugun_onaylanan: 0, bugun_duzeltilen: 0, kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } } }

function Konum() {
  const k = useLocation()
  return <output data-testid="konum">{k.pathname + k.search}</output>
}
const kurallar = (ara: unknown = SONUC, bildirim: unknown = { bildirimler: BILDIRIMLER }, ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/ara', govde: ara },
  { yol: '/api/bildirimler', govde: bildirim },
  { yol: '/api/onay/sayilar', govde: SAYILAR },
]
const ciz = (oturum = PANO) => oturumluCiz(<><Kabuk /><Konum /></>, oturum)
const kutu = () => screen.getByRole('combobox', { name: 'Ara' })

describe('arama sonuçlarının yeri (saf)', () => {
  it('sıra mükellef → fatura → hesap; onay bekleyen fatura onay ekranında, öteki Belgeler; hesap Defterler ya da Ayarlar', () => {
    const ogeler = aramaOgeleri(SONUC, true)
    expect(ogeler.map((o) => o.yol)).toEqual(['/mukellefler/m1', '/onay?oneri=o1', '/mukellefler/m1/belgeler', '/mukellefler/m1/defterler?hesap=320.01.001'])
    expect(ogeler.map((o) => o.onayda)).toEqual([false, true, false, false])
    expect(ogeler[1]!.ana).toBe('ABC2026000000001 · Yıldız Yem San. A.Ş.')
    expect(aramaOgeleri(SONUC, false)[3]!.yol).toBe('/mukellefler/m1/ayarlar')
    expect(aramaOgeleri({ q: 'ab', mukellefler: [] }, true)).toEqual([])  // kapalı özelliğin grubu gelmez
  })
})

describe('genel arama', () => {
  it('tek harfte sormaz; iki harfte gruplu sonuç, onay bekleyen işaretli; ok + Enter onay ekranında o öneriyi açar', async () => {
    const sahte = sahteFetch(kurallar())
    ciz()
    await userEvent.type(kutu(), 'g')
    expect(await screen.findByText('En az 2 harf yazın.')).toBeInTheDocument()
    await new Promise((r) => setTimeout(r, 400))  // bekleme süresi (250 ms) geçsin: tek harfle istek gitmemeli (bozmada yakalanmadı: ikinci harf çabuk geliyordu)
    await userEvent.type(kutu(), 'ı')
    const liste = within(await screen.findByRole('listbox', { name: 'Ara' }))
    expect(sahte.mock.calls.filter(([u]) => String(u).startsWith('/api/ara')).map(([u]) => String(u))).toEqual(['/api/ara?q=g%C4%B1'])
    expect(liste.getByText('Mükellefler')).toBeInTheDocument()
    expect(liste.getByText('Faturalar')).toBeInTheDocument()
    expect(liste.getByText('Hesaplar')).toBeInTheDocument()
    const secenekler = liste.getAllByRole('option')
    expect(secenekler).toHaveLength(4)
    expect(secenekler[1]).toHaveTextContent('ABC2026000000001 · Yıldız Yem San. A.Ş.')
    expect(within(secenekler[1]!).getByText('Onay bekliyor')).toBeInTheDocument()
    expect(secenekler[1]).toHaveTextContent('Örnek Gıda Ltd. · 05.10.2026 · 15.432,00 ₺')
    expect(secenekler[2]).not.toHaveTextContent('Onay bekliyor')
    expect(secenekler[0]).toHaveAttribute('aria-selected', 'true')
    await userEvent.keyboard('{ArrowDown}')
    expect(liste.getAllByRole('option')[1]).toHaveAttribute('aria-selected', 'true')
    await userEvent.keyboard('{Enter}')
    expect(screen.getByTestId('konum')).toHaveTextContent('/onay?oneri=o1')
    expect(kutu()).toHaveValue('')
    expect(screen.queryByRole('listbox')).toBeNull()
  })

  it('tıklayınca hesap Defterler\'de muavinle açılır; Esc kapatır', async () => {
    sahteFetch(kurallar())
    ciz(ac(YONETICI_OTURUMU, { defter_raporlari: true }))
    await userEvent.type(kutu(), 'yıldız')
    await screen.findByRole('listbox', { name: 'Ara' })
    await userEvent.keyboard('{Escape}')
    expect(screen.queryByRole('listbox')).toBeNull()
    await userEvent.type(kutu(), ' yem')
    await userEvent.click(within(await screen.findByRole('listbox', { name: 'Ara' })).getByText('320.01.001 YILDIZ YEM'))
    expect(screen.getByTestId('konum')).toHaveTextContent('/mukellefler/m1/defterler?hesap=320.01.001')
  })

  it('sonuç yoksa ve sunucu hata verirse söylenir', async () => {
    sahteFetch(kurallar({ q: 'xy', mukellefler: [], faturalar: [], hesaplar: [] }))
    const { unmount } = ciz()
    await userEvent.type(kutu(), 'xy')
    expect(await screen.findByText('"xy" için sonuç yok.')).toBeInTheDocument()
    unmount()
    sahteFetch([{ yol: '/api/ara', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }, ...kurallar()])
    ciz()
    await userEvent.type(kutu(), 'xy')
    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })
})

describe('bildirim zili', () => {
  it('sayı rozeti; her bildirim işin yerine götürür; yedekte en önemli uyarı; Esc kapatır', async () => {
    sahteFetch(kurallar())
    ciz()
    const zil = await screen.findByRole('button', { name: 'Bildirimleri aç (4 bildirim)' })
    expect(zil).toHaveTextContent('4')
    await userEvent.click(zil)
    const panel = within(screen.getByRole('region', { name: 'Bildirimler' }))
    expect(panel.getByRole('link', { name: '42 belge onay bekliyor' })).toHaveAttribute('href', '/onay')
    expect(panel.getByRole('link', { name: '3 mükellefin mizanı eski' })).toHaveAttribute('href', '/mukellefler')
    expect(panel.getByRole('link', { name: 'Lisansın bitmesine 10 gün kaldı' })).toHaveAttribute('href', '/lisans')
    expect(panel.getByRole('link', { name: 'Otomatik yedek çalışmıyor' })).toHaveAttribute('href', '/yedekler')
    await userEvent.keyboard('{Escape}')
    expect(screen.queryByRole('region', { name: 'Bildirimler' })).toBeNull()
  })

  it('Bugün\'ün yapılacakları açıkken mizan bildirimi Bugün\'e; personelde lisans bağlantısız, "yöneticinize"', async () => {
    sahteFetch(kurallar())
    ciz(ac(PERSONEL_OTURUMU, { bugun_yapilacaklar: true }))
    await userEvent.click(await screen.findByRole('button', { name: /Bildirimleri aç/ }))
    const panel = within(screen.getByRole('region', { name: 'Bildirimler' }))
    expect(panel.getByRole('link', { name: '3 mükellefin mizanı eski' })).toHaveAttribute('href', '/')
    expect(panel.queryByRole('link', { name: /Lisansın bitmesine/ })).toBeNull()
    expect(panel.getByText('Lisansın bitmesine 10 gün kaldı')).toBeInTheDocument()
    expect(panel.getByText('Yöneticinize söyleyin.')).toBeInTheDocument()
  })

  it('bildirim yoksa ve alınamazsa rozet yok; onay kararından sonra yenilenir', async () => {
    let govde: unknown = { bildirimler: [] }
    sahteFetch(kurallar(SONUC, () => govde))
    ciz()
    const zil = await screen.findByRole('button', { name: 'Bildirimleri aç' })
    expect(zil).toHaveTextContent('')
    await userEvent.click(zil)
    expect(await screen.findByText('Şu an bildirim yok.')).toBeInTheDocument()
    govde = { bildirimler: [{ tur: 'onay_bekleyen', sayi: 1 }] }
    act(() => onaySayilariDegisti())
    expect(await screen.findByRole('button', { name: 'Bildirimleri aç (1 bildirim)' })).toHaveTextContent('1')
  })

  it('sunucu hata verirse rozet yok, "alınamadı"', async () => {
    sahteFetch([{ yol: '/api/bildirimler', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }, ...kurallar()])
    ciz()
    const zil = await screen.findByRole('button', { name: 'Bildirimleri aç' })
    await waitFor(() => expect(zil).toHaveTextContent(''))
    await userEvent.click(zil)
    expect(await screen.findByText('Bildirimler alınamadı.')).toBeInTheDocument()
  })
})

describe('bayrak kapalıyken', () => {
  it('arama kutusu ve zil yok, sunucuya sorulmaz', async () => {
    const sahte = sahteFetch(kurallar())
    ciz(YONETICI_OTURUMU)
    expect(await screen.findByRole('link', { name: /Bugün/ })).toBeInTheDocument()
    expect(screen.queryByRole('combobox', { name: 'Ara' })).toBeNull()
    expect(screen.queryByRole('button', { name: /Bildirimleri aç/ })).toBeNull()
    expect(sahte.mock.calls.some(([u]) => /\/api\/(ara|bildirimler)/.test(String(u)))).toBe(false)
  })
})
