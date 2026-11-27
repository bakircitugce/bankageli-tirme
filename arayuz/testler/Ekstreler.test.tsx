/**
 * Banka ekstreleri bölümü (mükellef kartı): liste ve rozetler, eşleşmemiş ekstrede hesap seçimi sunucuya gider, "Hareketler"
 * ekstreyi çekip hareketleri ve uyarıyı sözlükten gösterir, yükleme sonucu sayılarla söylenir ve liste yenilenir, özellik kapalıyken
 * bölüm hiç çizilmez. Kırılırsa: tutmayan ekstre "tutuyor" görünür, hesap seçimi kaybolur ya da kapalı özelliğin düğmesi kalır.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { Ekstre, EkstreOzeti } from '../src/api/ekstreler'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { DONEM_KURALLARI, ESLESME_KURALI, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const E1: EkstreOzeti = {
  id: 'e1', hesap_kodu: '102.01.001', hesap_adi: 'ZİRAAT BANKASI TR00', eslesme_yolu: 'iban', banka: 'Ziraat Bankası', iban: 'TR110001000000000000005001', hesap_no: '',
  para_birimi: 'TRY', donem_basi: '2026-10-01', donem_sonu: '2026-10-31', acilis: '10000.00', kapanis: '9200.00', hareket_sayisi: 3, borc_toplami: '1300.00',
  alacak_toplami: '500.00', tutarli: true, uyarilar: [], okuyucu: 'hareket_tablosu/1', bicim: 'xlsx', kaynak_dosya: 'ziraat_ekim.xlsx', yuklendi: '2026-11-04T10:00:00Z',
}
const E2: EkstreOzeti = {
  ...E1, id: 'e2', hesap_kodu: '', hesap_adi: '', eslesme_yolu: '', banka: 'Yapı Kredi', iban: 'TR000006700000000000000777', acilis: '1000.00', kapanis: '2000.00', hareket_sayisi: 2,
  tutarli: false, uyarilar: [
    { kod: 'hesap_eslesmedi', seviye: 'uyari', ayrinti: { iban: 'TR000006700000000000000777', banka: 'Yapı Kredi' } },
    { kod: 'bakiye_zinciri_tutmuyor', seviye: 'hata', ayrinti: { satir: 7, onceki: '1000.00', tutar: '-250.00', bakiye: '800.00' } },
  ],
}
const E2_TAM: Ekstre = {
  ...E2,
  hareketler: [
    { id: 'h1', sira: 1, islem_tarihi: '2026-10-06', valor: '2026-10-06', aciklama: 'EFT GİDEN', referans: 'DK1', tutar: '-250.00', bakiye: '800.00', eslesme_durumu: 'bekliyor' },
    { id: 'h2', sira: 2, islem_tarihi: '2026-10-08', valor: '2026-10-09', aciklama: 'HAVALE GELEN', referans: 'DK2', tutar: '1250.00', bakiye: '2000.00', eslesme_durumu: 'bekliyor' },
  ],
}
const kurallar = (ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/mukellefler/m1/ekstreler/e2', govde: E2_TAM },
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [E1, E2] } },
  ESLESME_KURALI,
  ...DONEM_KURALLARI,
  { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [{ kod: '102.01.001', ad: 'ZİRAAT BANKASI TR00' }, { kod: '102.01.002', ad: 'AKBANK T.A.Ş.' }] } },
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
  { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1', govde: KART },
]
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<MukellefKarti />, oturum, '/mukellefler/m1/banka', '/mukellefler/:id/:sekme?')

describe('banka ekstreleri', () => {
  it('listeyi rozetleriyle çizer; eşleşmemiş ekstrede hesap seçimi sunucuya gider', async () => {
    let govde: unknown = null
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/ekstreler/e2/hesap', govde: (init: RequestInit | undefined) => { govde = JSON.parse(String(init?.body)); return { ...E2, hesap_kodu: '102.01.002', hesap_adi: 'AKBANK T.A.Ş.', eslesme_yolu: 'elle' } } }]))
    ciz()
    expect(await screen.findByText('Banka ekstreleri')).toBeInTheDocument()
    expect(await screen.findByText('Ziraat Bankası')).toBeInTheDocument()
    expect(screen.getByText('102.01.001')).toBeInTheDocument()
    expect(screen.getByText('Tutuyor')).toBeInTheDocument()
    expect(screen.getByText('Tutmuyor')).toBeInTheDocument()
    expect(screen.getByText('2 uyarı')).toBeInTheDocument()
    expect(screen.getByText('10.000,00 → 9.200,00')).toBeInTheDocument()
    const secim = screen.getByLabelText('Hesap seç TR000006700000000000000777')
    await userEvent.selectOptions(secim, '102.01.002')
    await waitFor(() => expect(screen.getByText('102.01.002')).toBeInTheDocument())
    expect(govde).toEqual({ hesap_kodu: '102.01.002' })
    expect(screen.queryByLabelText('Hesap seç TR000006700000000000000777')).toBeNull()
  })

  it('hareketler sunucudan gelir, uyarı sözlükten ve tutarlar biçimli', async () => {
    sahteFetch(kurallar())
    ciz()
    await screen.findByText('Yapı Kredi')
    await userEvent.click(screen.getByRole('button', { name: 'Hareketler TR000006700000000000000777 31.10.2026' }))
    expect(await screen.findByText('Satır 7: bakiye zinciri tutmuyor (1.000,00 + -250,00 ≠ 800,00).')).toBeInTheDocument()
    expect(screen.getByText('Mizanda bu IBAN’a ait 102 hesabı yok; hesabı elle seç.')).toBeInTheDocument()
    const tablo = screen.getByText('HAVALE GELEN').closest('table')!
    expect(within(tablo).getByText('1.250,00')).toBeInTheDocument()
    expect(within(tablo).getByText('-250,00')).toBeInTheDocument()
    expect(within(tablo).getByText('2.000,00')).toBeInTheDocument()
  })

  it('yükleme sonucu sayılarla söylenir ve liste yenilenir', async () => {
    let sayac = 0
    sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/ekstreler', govde: { okunan: 1, eklenen: 1, mukerrer: 0, hareket_eklenen: 3, hareket_mukerrer: 0, ekstreler: [E1] } },
      { yol: '/api/mukellefler/m1/ekstreler/e2', govde: E2_TAM },
      { yol: '/api/mukellefler/m1/ekstreler', govde: () => ({ ekstreler: sayac++ === 0 ? [] : [E1] }) },
    ]))
    ciz()
    expect(await screen.findByText('Henüz ekstre yok.')).toBeInTheDocument()
    const dosya = new File([new Uint8Array([80, 75, 3, 4])], 'ekim.xlsx', { type: 'application/octet-stream' })
    await userEvent.upload(screen.getByLabelText('Excel, CSV ya da MT940 seç'), dosya)
    expect(await screen.findByText('1 ekstre okundu: 1 eklendi, 0 zaten vardı · 3 hareket eklendi, 0 zaten vardı.')).toBeInTheDocument()
    expect(await screen.findByText('Ziraat Bankası')).toBeInTheDocument()
  })

  it('okunamayan dosyada sunucunun nedeni ve satırı görünür', async () => {
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/ekstreler', durum: 400, govde: { kod: 'ekstre_okunamadi', mesaj: '2. satırdaki hareket okunamadı: tutar okunamadı', neden: 'tutar', satir: 2, dosya: 'x.csv' } }]))
    ciz()
    await screen.findByText('Ziraat Bankası')
    await userEvent.upload(screen.getByLabelText('Excel, CSV ya da MT940 seç'), new File(['a'], 'x.csv'))
    expect(await screen.findByText('Dosya banka ekstresi olarak okunamadı.')).toBeInTheDocument()
    expect(screen.getByText(/2\. satırdaki hareket okunamadı.*satır 2/)).toBeInTheDocument()
  })

  it('özellik kapalıyken bölüm çizilmez', async () => {
    const f = sahteFetch(kurallar())
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, ekstre_okuma: false } })
    expect(await screen.findByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.queryByText('Banka ekstreleri')).toBeNull()
    expect(f.mock.calls.some(([u]) => String(u).includes('/ekstreler'))).toBe(false)
  })
})

/**
 * PDF ekstre (T-5 b, bayrak ozellikler.ekstre_pdf): açıkken dosya seçici PDF'i de alır ve metinler PDF'i anar; PDF ekstresinin
 * bekleyen işlem bilgisi sözlükten, tutar biçimli. Kapalıyken seçici PDF almaz, hiçbir metin PDF demez. Kırılırsa: kapalı özellik
 * ekranda görünür ya da açıkken PDF seçilemez.
 */
describe('PDF ekstre', () => {
  const PDF_OTURUMU = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, ekstre_pdf: true } }
  const BOS = { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }
  const E3: EkstreOzeti = {
    ...E1, id: 'e3', hesap_kodu: '', hesap_adi: '', eslesme_yolu: '', banka: 'Yapı Kredi', iban: 'TR510006700000000000000777', bicim: 'pdf',
    okuyucu: 'yapikredi_hesap_hareketleri_pdf/1', kaynak_dosya: 'hareketler.pdf',
    uyarilar: [{ kod: 'bekleyen_islem', seviye: 'bilgi', ayrinti: { tutar: '-125.40', para_birimi: 'TRY' } }],
  }
  const E3_TAM: Ekstre = { ...E3, hareketler: [{ id: 'h9', sira: 1, islem_tarihi: '2026-10-05', valor: null, aciklama: 'KIRA ODEMESI · Para Gonder', referans: '', tutar: '-800.00', bakiye: '9200.00', eslesme_durumu: 'bekliyor' }] }

  it('bayrak açıkken seçici PDF de alır, boş durum PDF\'i anar', async () => {
    sahteFetch(kurallar([BOS]))
    ciz(PDF_OTURUMU)
    expect(await screen.findByText(/hesap hareketleri dökümünü \(Excel, CSV ya da PDF\)/)).toBeInTheDocument()
    expect(screen.getByLabelText('Excel, CSV, MT940 ya da PDF seç').getAttribute('accept')?.split(',')).toContain('.pdf')
  })

  it('PDF ekstresinin bekleyen işlem bilgisi sözlükten, tutar biçimli', async () => {
    sahteFetch(kurallar([{ yol: '/api/mukellefler/m1/ekstreler/e3', govde: E3_TAM }, { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [E3] } }]))
    ciz(PDF_OTURUMU)
    await screen.findByText('Yapı Kredi')
    await userEvent.click(screen.getByRole('button', { name: 'Hareketler TR510006700000000000000777 31.10.2026' }))
    expect(await screen.findByText('Bankada hesaba henüz geçmemiş -125,40 TRY bekleyen işlem var; bu dökümde yer almıyor.')).toBeInTheDocument()
    expect(screen.getByText('KIRA ODEMESI · Para Gonder')).toBeInTheDocument()
  })

  it('bayrak kapalıyken seçici PDF almaz, hiçbir metin PDF demez', async () => {
    sahteFetch(kurallar([BOS]))
    ciz()
    expect(await screen.findByText('Henüz ekstre yok.')).toBeInTheDocument()
    expect(screen.getByLabelText('Excel, CSV ya da MT940 seç').getAttribute('accept')?.split(',')).not.toContain('.pdf')
    // Ekstre bölümünün içinde aranır: Z raporları bölümü PDF'ten haklı olarak söz ediyor (T-21 c: taranmış PDF yüklenebilir). Eskiden
    // bütün sayfada aranıyordu; korunan şey değişmedi — ekstre PDF'i kapalıyken ekstre bölümü PDF vaat etmez.
    const ekstreBolumu = screen.getByRole('heading', { name: 'Banka ekstreleri' }).closest('section') as HTMLElement
    expect(within(ekstreBolumu).getByText('Henüz ekstre yok.')).toBeInTheDocument()
    expect(within(ekstreBolumu).queryByText(/PDF/)).toBeNull()
  })
})
