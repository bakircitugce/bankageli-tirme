/**
 * T-32 deneme: mükellef sayfasının sekmeleri ve Özet'teki bekleyen işler. Varsayılan sekme Özet; sekmeye basınca bölüm değişir, adres
 * sekmeyi tutar; kapalı özelliğin sekmesi çizilmez, adresine ya da bilinmeyen sekmeye gidilirse Özet açılır. Bekleyen işler sunucunun
 * sayımından: onay mükellef süzgeçli sayımdan (liste uzunluğundan değil), banka kararı bekleyen hareketten (öneri ile "eşleşme yok"
 * toplanmaz — tarayıcıda 4 yerine 6 göründü); alınamayan sayı "—", hepsi sıfırsa "Bekleyen iş yok", özellik kapalıysa kart yok.
 * Kırılırsa: sayfa yine tek uzun listeye döner, kapalı özellik sekme olarak sızar ya da Özet yanlış sayı gösterir.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { BOS_ESLESMELER, DONEM_KURALLARI, YONETICI_OTURUMU, oturumluCiz, sahteFetch, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: '46.32.01', defter_tipi: 'bilanco', program: 'Luca', notlar: '',
  duzen_var: false, duzen_yuklendi: null, kayit_sayisi: 0, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: '46.32.01', nace_tanim: 'Kümes hayvanı eti toptan', meslek_kodu: 'D.23', meslek_tanim: 'Tavukçuluk', sektor_kodu: 'D', sektor_tanim: 'GIDA, TARIM' },
  kimlik_turu: 'vkn', araclar: [], yan_nace_kodlari: [], yan_etiketler: [],
}
const ORTAK: FetchKurali[] = [{ yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } }, ...DONEM_KURALLARI.filter((k) => !String(k.yol).includes('/aktarim')),
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }, { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } }, { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } }]
const KART_KURALI: FetchKurali = { yol: '/api/mukellefler/m1', govde: KART }
const sayilar = (onay: number, banka: { bekleyen_hareket: number; oneri: number; yok: number }, aktarim: number): FetchKurali[] => [
  { yol: '/api/onay/sayilar', govde: { bekleyen: onay } },
  { yol: '/api/mukellefler/m1/eslesmeler', govde: { ...BOS_ESLESMELER, sayilar: { ...BOS_ESLESMELER.sayilar, ...banka } } },
  { yol: '/api/mukellefler/m1/aktarim', govde: { bekleyen: aktarim, tarihsiz: 0, aktarimlar: [] } },
]
const ciz = (yol = '/mukellefler/m1', oturum = YONETICI_OTURUMU) => oturumluCiz(<MukellefKarti />, oturum, yol, '/mukellefler/:id/:sekme?')
const sekmeler = () => within(screen.getByRole('navigation', { name: 'Mükellef bölümleri' }))
const satir = (metin: RegExp) => screen.getByRole('link', { name: metin })

describe('mükellef sekmeleri', () => {
  it('varsayılan Özet; sekmeye basınca bölüm değişir ve adres sekmeyi tutar', async () => {
    sahteFetch([...ORTAK, ...sayilar(0, { bekleyen_hareket: 0, oneri: 0, yok: 0 }, 0), KART_KURALI])
    ciz()
    expect(await screen.findByText('Mükellef kartı')).toBeInTheDocument()
    expect(sekmeler().getAllByRole('link').map((l) => l.textContent)).toEqual(['Özet', 'Belgeler', 'Banka', 'Kayıtlar', 'Defterler', 'Ayarlar'])
    expect(sekmeler().getByRole('link', { name: 'Özet' })).toHaveAttribute('aria-current', 'page')
    expect(sekmeler().getByRole('link', { name: 'Banka' })).toHaveAttribute('href', '/mukellefler/m1/banka')
    expect(screen.queryByRole('button', { name: 'Belge yükle' })).not.toBeInTheDocument()
    await userEvent.click(sekmeler().getByRole('link', { name: 'Belgeler' }))
    expect(await screen.findByRole('button', { name: 'Belge yükle' })).toBeInTheDocument()
    expect(screen.queryByText('Mükellef kartı')).not.toBeInTheDocument()
    expect(sekmeler().getByRole('link', { name: 'Belgeler' })).toHaveAttribute('aria-current', 'page')
    expect(sekmeler().getByRole('link', { name: 'Özet' })).not.toHaveAttribute('aria-current')
  })

  it('kapalı özelliğin sekmesi yok; adresine ya da bilinmeyen sekmeye gidilirse Özet açılır', async () => {
    const kapali = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, efatura_okuma: false, z_raporu_okuma: false, defter_raporlari: false } }
    sahteFetch([...ORTAK, ...sayilar(0, { bekleyen_hareket: 0, oneri: 0, yok: 0 }, 0), KART_KURALI])
    const { unmount } = ciz('/mukellefler/m1/belgeler', kapali)
    expect(await screen.findByText('Mükellef kartı')).toBeInTheDocument()
    expect(sekmeler().getAllByRole('link').map((l) => l.textContent)).toEqual(['Özet', 'Banka', 'Kayıtlar', 'Ayarlar'])
    expect(sekmeler().getByRole('link', { name: 'Özet' })).toHaveAttribute('aria-current', 'page')
    unmount()
    ciz('/mukellefler/m1/bilinmeyen')
    expect(await screen.findByText('Mükellef kartı')).toBeInTheDocument()
    expect(sekmeler().getByRole('link', { name: 'Özet' })).toHaveAttribute('aria-current', 'page')
  })

  it('bekleyen işler sunucunun sayımından; banka hareketi iki kez sayılmaz; satır işin yerine götürür', async () => {
    // Öneri sayısı (4) "eşleşme yok"u (2) da içerir: ikisini toplamak 6 der, oysa kararı bekleyen hareket 4
    const sahte = sahteFetch([...ORTAK, ...sayilar(3, { bekleyen_hareket: 4, oneri: 4, yok: 2 }, 1), KART_KURALI])
    ciz()
    await screen.findByText('Bekleyen işler')
    expect(await within(satir(/Onay bekleyen belge/)).findByText('3')).toBeInTheDocument()
    expect(within(satir(/Karar bekleyen banka hareketi/)).getByText('4')).toBeInTheDocument()
    expect(within(satir(/aktarılmayı bekleyen kayıt/)).getByText('1')).toBeInTheDocument()
    expect(satir(/Onay bekleyen belge/)).toHaveAttribute('href', '/onay')
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/api/onay/sayilar?mukellef_id=m1'))).toBe(true)
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/api/onay/kuyruk'))).toBe(false)
    await userEvent.click(satir(/Karar bekleyen banka hareketi/))
    expect(await screen.findByRole('button', { name: 'Ekstre yükle' })).toBeInTheDocument()
    expect(sekmeler().getByRole('link', { name: 'Banka' })).toHaveAttribute('aria-current', 'page')
  })

  it('alınamayan sayı tire; hepsi sıfırsa "Bekleyen iş yok"; özellik kapalıysa kart yok', async () => {
    sahteFetch([...ORTAK, { yol: '/api/onay/sayilar', durum: 500, govde: { kod: 'beklenmeyen', mesaj: '' } }, ...sayilar(0, { bekleyen_hareket: 2, oneri: 1, yok: 1 }, 0).slice(1), KART_KURALI])
    const ilk = ciz()
    await screen.findByText('Bekleyen işler')
    expect(await within(satir(/Onay bekleyen belge/)).findByText('—')).toBeInTheDocument()
    expect(within(satir(/Karar bekleyen banka hareketi/)).getByText('2')).toBeInTheDocument()
    ilk.unmount()
    sahteFetch([...ORTAK, ...sayilar(0, { bekleyen_hareket: 0, oneri: 0, yok: 0 }, 0), KART_KURALI])
    const ikinci = ciz()
    expect(await screen.findByText('Bekleyen iş yok')).toBeInTheDocument()
    ikinci.unmount()
    const kapali = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, onay_kuyrugu: false, banka_eslestirme: false, luca_aktarim: false } }
    const sahte = sahteFetch([...ORTAK, ...sayilar(5, { bekleyen_hareket: 5, oneri: 5, yok: 0 }, 5), KART_KURALI])
    ciz('/mukellefler/m1', kapali)
    await screen.findByText('Mükellef kartı')
    expect(screen.queryByText('Bekleyen işler')).not.toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/api/onay/sayilar'))).toBe(false)
  })
})
