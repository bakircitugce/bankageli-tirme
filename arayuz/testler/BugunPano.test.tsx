/**
 * Bugün panosu (T-54; K-86; ozellikler.pano): dört kart — işlenen fatura ve onaylanan fiş eğilimle (artış yeşil, azalış gri, önceki
 * dönemde yoksa yüzde yok, değişmediyse "Değişmedi"), onay bekleyen ve kontrol gerekli "şu an"; dönem seçimi (son 7 / 30 / 90 gün)
 * sunucuya gider ve bu tarayıcıda hatırlanır; sıradaki belge (açıklama, mükellef, tutar, KDV, vade, satırlar, borç = alacak) onaylanmaz,
 * "Onay kuyruğunda aç" o öneriyi seçili açar; son işlemler sözlükten, sunucunun saatine göre "… önce", kimle; pano alınamazsa hata
 * (sıfır uydurulmaz); bayrak kapalıyken eski Bugün sayfası, pano istenmez.
 * Kırılırsa: kart yanlış eğilim gösterir (önceki dönem boşken yüzde), dönem seçimi sunucuya gitmez ya da unutulur, Bugün'den onaylanır
 * (fiş tarihi seçilmeden) ya da yanlış öneri açılır, "ne zaman" tarayıcının saatine göre kayar, kapalı özellik görünür.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it } from 'vitest'
import type { OnaySayilari } from '../src/api/onay'
import type { Pano, SiradakiBelge } from '../src/api/pano'
import { gunuKaydet, kayitliGun } from '../src/pano/donem'
import { egilim, goreliZaman } from '../src/pano/kurallar'
import Bugun from '../src/sayfalar/Bugun'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const PANO_OTURUMU = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, pano: true } }
const SAYILAR: OnaySayilari = {
  bekleyen: 4, bekleyen_yuksek: 1, bekleyen_orta: 2, bekleyen_dusuk: 1, ertelenen: 0, uygulanamaz: 0, onaylanan: 4, duzeltilen: 1, bugun_onaylanan: 2,
  bugun_duzeltilen: 1, kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } },
}
const SIRADAKI: SiradakiBelge = {
  id: 'o7', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', belge_id: 'b7', tur: 'efatura', yon: 'gelen', numara: 'ABC2026000000007',
  tarih: '2026-11-03', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', odenecek: '15432.00', para_birimi: 'TRY', kdv: '2572.00', vade: '2026-12-03', seviye: 'orta',
  satirlar: [
    { hesap_kodu: '770', hesap_adi: 'GENEL YÖNETİM GİDERLERİ', borc: '12860.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '191.01.020', hesap_adi: '%20 İNDİRİLECEK KDV', borc: '2572.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '320.30.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.', borc: '0.00', alacak: '15432.00', aciklama: '', yeni_hesap: false },
  ],
}
const PANO: Pano = {
  gun: 30, bas: '2026-10-27', bit: '2026-11-25', simdi: '2026-11-25T12:00:00+00:00',
  kartlar: {
    islenen_fatura: { sayi: 248, onceki: 221, degisim: 12 },
    onaylanan_fis: { sayi: 0, onceki: 0, degisim: null },
    onay_bekleyen: 4,
    kontrol_gerekli: 3,
  },
  sonraki: SIRADAKI,
  son_islemler: [
    { tur: 'kayit_onay', zaman: '2026-11-25T11:58:00+00:00', kim: 'Tuğçe Deneme', mukellef_id: 'm1', mukellef: 'Örnek Gıda Ltd.', sayi: null,
      belge: { tur: 'efatura', yon: 'gelen', numara: 'ABC2026000000001', karsi_taraf: 'Yıldız Yem San. A.Ş.', tarih: '2026-11-01' } },
    { tur: 'fatura_yukleme', zaman: '2026-11-25T09:00:00+00:00', kim: '', mukellef_id: 'm2', mukellef: 'Beta İnşaat A.Ş.', sayi: 12 },
    { tur: 'ekstre_yukleme', zaman: '2026-11-22T12:00:00+00:00', kim: '', mukellef_id: 'm1', mukellef: 'Örnek Gıda Ltd.', sayi: 1, ayrinti: 'Ziraat Bankası' },
    { tur: 'luca_hazir', zaman: '2026-11-10T22:30:00+00:00', kim: 'Tuğçe Deneme', mukellef_id: 'm1', mukellef: 'Örnek Gıda Ltd.', sayi: 5 },
  ],
}
const kurallar = (pano: unknown = PANO, ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/pano', govde: pano },
  { yol: '/api/onay/sayilar', govde: SAYILAR },
  { yol: '/api/mukellefler', govde: { mukellefler: [] } },
]
// Kartın etiketi (Istatistik: div.kart > div > div); sıradaki belgenin "Kontrol gerekli" rozeti sayılmaz
const kart = (etiket: string) => screen.getByText(etiket, { selector: 'div.kart > div > div' }).closest('.kart') as HTMLElement

beforeEach(() => localStorage.clear())

describe('saf kurallar', () => {
  it('eğilim: artış, azalış, değişmedi; önceki dönemde yoksa yüzde yok', () => {
    expect(egilim({ sayi: 248, onceki: 221, degisim: 12 })).toEqual({ tur: 'artis', yuzde: 12 })
    expect(egilim({ sayi: 1, onceki: 2, degisim: -50 })).toEqual({ tur: 'azalis', yuzde: 50 })
    expect(egilim({ sayi: 5, onceki: 5, degisim: 0 })).toEqual({ tur: 'ayni' })
    expect(egilim({ sayi: 3, onceki: 0, degisim: null })).toEqual({ tur: 'yok' })
  })

  it('ne zaman: sunucunun saatine göre; bir haftadan eskisi Türkiye günüyle tarih', () => {
    const simdi = '2026-11-25T12:00:00+00:00'
    expect(goreliZaman('2026-11-25T11:59:30+00:00', simdi)).toEqual({ tur: 'az' })
    expect(goreliZaman('2026-11-25T12:00:30+00:00', simdi)).toEqual({ tur: 'az' })  // saatler biraz kaymış: eksi değil
    expect(goreliZaman('2026-11-25T11:58:00+00:00', simdi)).toEqual({ tur: 'dk', sayi: 2 })
    expect(goreliZaman('2026-11-25T09:00:00+00:00', simdi)).toEqual({ tur: 'sa', sayi: 3 })
    expect(goreliZaman('2026-11-22T12:00:00+00:00', simdi)).toEqual({ tur: 'gun', sayi: 3 })
    expect(goreliZaman('2026-11-10T22:30:00+00:00', simdi)).toEqual({ tur: 'tarih', gun: '2026-11-11' })  // UTC 22:30 = Türkiye 01:30
  })

  it('dönem bu tarayıcıda hatırlanır; bilinmeyen değer 30 sayılır', () => {
    expect(kayitliGun()).toBe(30)
    gunuKaydet(90)
    expect(kayitliGun()).toBe(90)
    localStorage.setItem('constat.panoDonemi', '14')
    expect(kayitliGun()).toBe(30)
  })
})

describe('Bugün panosu', () => {
  it('dört kart: eğilim (artış yeşil, önceki dönemde yoksa yüzde yok), anlık sayılar "şu an"; eski kutular ve "Sıradaki adım" yok', async () => {
    sahteFetch(kurallar())
    oturumluCiz(<Bugun />, PANO_OTURUMU)
    expect(await screen.findByText('248')).toBeInTheDocument()
    const artis = within(kart('İşlenen fatura')).getByText('↑ %12 · önceki 30 gün')
    expect(artis).toHaveClass('text-basari')
    expect(within(kart('Onaylanan fiş')).getByText('Önceki 30 günde yok')).toBeInTheDocument()
    expect(within(kart('Onay bekleyen')).getByText('4')).toBeInTheDocument()
    expect(within(kart('Kontrol gerekli')).getByText('3')).toBeInTheDocument()
    expect(screen.getAllByText('şu an')).toHaveLength(2)
    expect(screen.queryByText('Bugün onaylanan')).toBeNull()
    expect(screen.queryByText('Sıradaki adım')).toBeNull()
  })

  it('azalış gri, değişmeyen "Değişmedi"', async () => {
    const pano = { ...PANO, kartlar: { islenen_fatura: { sayi: 19, onceki: 20, degisim: -5 }, onaylanan_fis: { sayi: 7, onceki: 7, degisim: 0 } } }
    sahteFetch(kurallar(pano))
    oturumluCiz(<Bugun />, PANO_OTURUMU)
    const azalis = await screen.findByText('↓ %5 · önceki 30 gün')
    expect(azalis).not.toHaveClass('text-basari')
    expect(screen.getByText('Değişmedi · önceki 30 gün')).toBeInTheDocument()
    expect(screen.queryByText('Onay bekleyen')).toBeNull()  // alanı gelmeyen kart çizilmez
  })

  it('dönem seçimi sunucuya gider ve hatırlanır', async () => {
    const sahte = sahteFetch(kurallar((_: unknown, url: string) => ({ ...PANO, gun: Number(new URL(url, 'http://x').searchParams.get('gun')) })))
    oturumluCiz(<Bugun />, PANO_OTURUMU)
    await screen.findByText('↑ %12 · önceki 30 gün')
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/api/pano?gun=30'))).toBe(true)
    await userEvent.selectOptions(screen.getByRole('combobox', { name: 'Dönem' }), 'Son 7 gün')
    expect(await screen.findByText('↑ %12 · önceki 7 gün')).toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/api/pano?gun=7'))).toBe(true)
    expect(kayitliGun()).toBe(7)
  })

  it('sıradaki belge: açıklama, tutar, KDV, vade, satırlar, denge; onay düğmesi yok, onay ekranında o öneriyi açar', async () => {
    sahteFetch(kurallar())
    oturumluCiz(<Bugun />, PANO_OTURUMU)
    const bolum = within(await screen.findByRole('region', { name: 'Sıradaki belge' }))
    expect(bolum.getByText('Alış faturası ABC2026000000007 · Yıldız Yem San. A.Ş.')).toBeInTheDocument()
    expect(bolum.getByText('Örnek Gıda Ltd. · 03.11.2026')).toBeInTheDocument()
    expect(bolum.getByText('Kontrol gerekli')).toBeInTheDocument()
    expect(bolum.getByText('Tutar').nextElementSibling).toHaveTextContent('15.432,00 ₺')
    expect(bolum.getByText('KDV').nextElementSibling).toHaveTextContent('2.572,00 ₺')
    expect(bolum.getByText('Vade').nextElementSibling).toHaveTextContent('03.12.2026')
    expect(bolum.getByText('GENEL YÖNETİM GİDERLERİ')).toBeInTheDocument()
    expect(bolum.getByText('Borç 15.432,00 = Alacak 15.432,00')).toBeInTheDocument()
    expect(bolum.getByRole('link', { name: 'Onay kuyruğunda aç' })).toHaveAttribute('href', '/onay?oneri=o7')
    expect(bolum.queryByRole('button', { name: /Onayla|Düzelt/ })).toBeNull()
  })

  it('sıradaki belge: vadesi yoksa "Yok"; bekleyen yoksa boş durum; onay kuyruğu kapalıysa bölüm yok', async () => {
    sahteFetch(kurallar({ ...PANO, sonraki: { ...SIRADAKI, vade: null } }))
    const { unmount } = oturumluCiz(<Bugun />, PANO_OTURUMU)
    expect(within(await screen.findByRole('region', { name: 'Sıradaki belge' })).getByText('Vade').nextElementSibling).toHaveTextContent('Yok')
    unmount()
    sahteFetch(kurallar({ ...PANO, sonraki: null }))
    const ikinci = oturumluCiz(<Bugun />, PANO_OTURUMU)
    expect(await screen.findByText('Onay bekleyen belge yok.')).toBeInTheDocument()
    ikinci.unmount()
    const { sonraki: _yok, ...sonrakisiz } = PANO
    sahteFetch(kurallar(sonrakisiz))
    oturumluCiz(<Bugun />, PANO_OTURUMU)
    expect(await screen.findByText('Son işlemler')).toBeInTheDocument()
    expect(screen.queryByText('Sıradaki belge')).toBeNull()
  })

  it('son işlemler: sözlükten, mükellef bağlantısı, belge açıklaması, sunucunun saatine göre "… önce", kim', async () => {
    sahteFetch(kurallar())
    oturumluCiz(<Bugun />, PANO_OTURUMU)
    const liste = within((await screen.findByText('Son işlemler')).closest('section') as HTMLElement)
    const satirlar = liste.getAllByRole('listitem')
    expect(satirlar).toHaveLength(4)
    expect(satirlar[0]).toHaveTextContent('Kayıt onaylandı · Örnek Gıda Ltd.')
    expect(satirlar[0]).toHaveTextContent('Alış faturası ABC2026000000001 · Yıldız Yem San. A.Ş.')
    expect(satirlar[0]).toHaveTextContent('2 dk önce · Tuğçe Deneme')
    expect(within(satirlar[0]!).getByRole('link', { name: 'Örnek Gıda Ltd.' })).toHaveAttribute('href', '/mukellefler/m1')
    expect(satirlar[1]).toHaveTextContent('12 fatura yüklendi · Beta İnşaat A.Ş.')
    expect(within(satirlar[1]!).getByText('3 sa önce')).toBeInTheDocument()  // yükleyen tutulmuyor: " · kim" eklenmez
    expect(satirlar[2]).toHaveTextContent('1 banka ekstresi yüklendi')
    expect(satirlar[2]).toHaveTextContent('Ziraat Bankası')
    expect(satirlar[2]).toHaveTextContent('3 gün önce')
    expect(satirlar[3]).toHaveTextContent('Luca dosyası hazırlandı · 5 kayıt')
    expect(satirlar[3]).toHaveTextContent('11.11.2026 · Tuğçe Deneme')
  })

  it('son işlem yoksa söylenir; pano alınamazsa hata, sıfır uydurulmaz', async () => {
    sahteFetch(kurallar({ ...PANO, son_islemler: [] }))
    const { unmount } = oturumluCiz(<Bugun />, PANO_OTURUMU)
    expect(await screen.findByText('Son 30 günde işlem yok.')).toBeInTheDocument()
    unmount()
    sahteFetch([{ yol: '/api/pano', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }, ...kurallar()])
    oturumluCiz(<Bugun />, PANO_OTURUMU)
    expect(await screen.findByRole('alert')).toHaveTextContent('Pano yüklenemedi.')
    expect(screen.queryByText('İşlenen fatura')).toBeNull()
  })

  it('bayrak kapalıyken eski Bugün: pano istenmez, dönem seçimi yok', async () => {
    const sahte = sahteFetch(kurallar())
    oturumluCiz(<Bugun />)
    expect(await screen.findByText('Bugün onaylanan')).toBeInTheDocument()
    expect(screen.getByText('Sıradaki adım')).toBeInTheDocument()
    expect(screen.queryByRole('combobox', { name: 'Dönem' })).toBeNull()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/api/pano'))).toBe(false)
  })
})
