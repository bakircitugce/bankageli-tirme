/**
 * Belgeler bölümü (mükellef kartı): liste ve rozetler, yön süzgeci sunucuya gider, ayrıntı belgeyi çeker ve uyarıyı sözlükten
 * gösterir, yükleme sonucu sayılarla söylenir ve liste yenilenir, özellik kapalıyken bölüm hiç çizilmez. T-50 (K-83): toplu yükleme
 * açıkken birden çok dosya seçilir, sırayla yüklenir, sonuç tek özette (sorunlu dosyalar adlarıyla); yükleme durursa yüklenmeyen
 * dosyalar söylenir; kapalıyken bir seferde bir dosya.
 * Kırılırsa: tutmayan belge "tutuyor" görünür, süzgeç yanlış listeyi gösterir, kapalı özelliğin düğmesi ekranda kalır ya da seçilen
 * dosyaların yalnız ilki yüklenir, sorunlu dosya sessizce düşer.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { BelgeOzeti, Fatura } from '../src/api/belgeler'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { DONEM_KURALLARI, ESLESME_KURALI, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const BELGE1: BelgeOzeti = {
  id: 'b1', tur: 'efatura', yon: 'gelen', ettn: 'e1', numara: 'ABC2026000000001', fatura_turu: 'SATIS', tarih: '2026-10-05', karsi_taraf_kimlik: '1234567890',
  karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', para_birimi: 'TRY', odenecek: '15432.00', kdv: '2572.00', tutarli: true, uyari_sayisi: 0, kaynak_dosya: 'a.xml', yuklendi: '2026-11-04T10:00:00Z',
}
const BELGE2: BelgeOzeti = { ...BELGE1, id: 'b2', yon: 'giden', numara: 'ABC2026000000002', tutarli: false, uyari_sayisi: 1, odenecek: '1.00' }
const TARAF = { kimlik: '1234567890', kimlik_turu: 'vkn' as const, unvan: 'Yıldız Yem San. A.Ş.', vergi_dairesi: 'Ceyhan', il: 'Adana', ilce: 'Ceyhan', adres: '' }
const FATURA: Fatura = {
  belge_turu: 'efatura', profil: 'TEMELFATURA', tur: 'SATIS', ettn: 'e2', numara: 'ABC2026000000002', tarih: '2026-10-05', saat: '10:15:00', para_birimi: 'TRY',
  satici: { ...TARAF, kimlik: '3850123456', unvan: 'Örnek Gıda Ltd.' }, alici: TARAF,
  kalemler: [{ sira: '1', ad: 'Piliç yemi', aciklama: '', miktar: '1200', birim: 'KGM', birim_adi: 'Kilogram', birim_fiyat: '10.30', iskonto: '0.00', tutar: '12360.00', kdv_orani: '20', kdv_tutari: '2472.00', diger_vergi: '0.00', tevkifat_orani: null, satici_kodu: 'PY-01' }],
  vergiler: [{ tur_kodu: '0015', ad: 'KDV', oran: '20', matrah: '12360.00', tutar: '2472.00', istisna_kodu: '', istisna_nedeni: '' }],
  tevkifatlar: [],
  toplamlar: { mal_hizmet: '12360.00', iskonto: '0.00', ek_ucret: '0.00', vergiler_haric: '12360.00', vergi: '2472.00', kdv: '2472.00', vergiler_dahil: '14832.00', tevkifat: '0.00', yuvarlama: '0.00', odenecek: '1.00' },
  odeme: { yontem_kodu: '42', yontem: 'Banka hesabına ödeme', vade: '2026-11-05', iban: 'TR120001000000000000000001', aciklama: '' },
  notlar: [], kaynak_dosya: 'a.xml',
  uyarilar: [{ kod: 'odenecek_tutmuyor', seviye: 'hata', ayrinti: { beklenen: '14832.00', belge: '1.00' } }], tutarli: false,
}

const kurallar = (ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } },
  ESLESME_KURALI,
  ...DONEM_KURALLARI,
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } },
  { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: (_: RequestInit | undefined, url: string) => ({ belgeler: url.includes('yon=giden') ? [BELGE2] : [BELGE1, BELGE2] }) },
  { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1', govde: KART },
]
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<MukellefKarti />, oturum, '/mukellefler/m1/belgeler', '/mukellefler/:id/:sekme?')
const TOPLU = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, toplu_yukleme: true } }
const adi = (init: RequestInit | undefined) => decodeURIComponent(new Headers(init?.headers).get('X-Dosya-Adi') ?? '')
const yuklenenler = (sahte: ReturnType<typeof sahteFetch>) => sahte.mock.calls.filter(([, init]) => init?.method === 'POST').map(([, init]) => adi(init))
const dosyalar = (...adlar: string[]) => adlar.map((ad) => new File(['<Invoice/>'], ad))
const SONUC = { okunan: 1, eklenen: 1, mukerrer: 0, hatali: 0, atlanan: 0, belgeler: [], hatalar: [], atlananlar: [] }

describe('belgeler', () => {
  it('listeyi rozetlerle gösterir; yön süzgeci sunucuya gider', async () => {
    const sahte = sahteFetch(kurallar())
    ciz()
    expect(await screen.findByText('ABC2026000000001')).toBeInTheDocument()
    expect(screen.getByText('ABC2026000000002')).toBeInTheDocument()
    expect(screen.getByText('Tutuyor')).toBeInTheDocument()
    expect(screen.getByText('Tutmuyor')).toBeInTheDocument()
    expect(screen.getByText('1 uyarı')).toBeInTheDocument()
    expect(screen.getAllByText('Gelen (alış)')).toHaveLength(2) // süzgeç düğmesi + satır rozeti
    await userEvent.click(screen.getByRole('button', { name: 'Giden (satış)' }))
    await waitFor(() => expect(screen.queryByText('ABC2026000000001')).not.toBeInTheDocument())
    expect(screen.getByText('ABC2026000000002')).toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/api/mukellefler/m1/belgeler?yon=giden'))).toBe(true)
  })

  it('ayrıntı belgeyi çeker; kalemler ve uyarı sözlükten', async () => {
    sahteFetch(kurallar([
      { yol: '/api/mukellefler/m1/belgeler/b2/oneri', durum: 404, govde: { kod: 'oneri_yok', mesaj: '' } },
      { yol: '/api/mukellefler/m1/belgeler/b2', govde: { ...BELGE2, icerik: FATURA } },
    ]))
    ciz()
    await screen.findByText('ABC2026000000002')
    await userEvent.click(screen.getByRole('button', { name: 'Ayrıntı ABC2026000000002' }))
    expect(await screen.findByText('Piliç yemi')).toBeInTheDocument()
    expect(screen.getByText('Ödenecek tutar tutmuyor: beklenen 14.832,00, belgede 1,00')).toBeInTheDocument()
    expect(screen.getByText(/Banka hesabına ödeme/)).toBeInTheDocument()
    expect(screen.getByText('12.360,00')).toBeInTheDocument()
  })

  it('yükleme sonucu sayılarla söylenir ve liste yenilenir', async () => {
    const sahte = sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/belgeler', govde: { okunan: 2, eklenen: 1, mukerrer: 1, hatali: 0, atlanan: 0, belgeler: [], hatalar: [], atlananlar: [] } },
    ]))
    ciz()
    await screen.findByText('ABC2026000000001')
    const listeIstekleri = () => sahte.mock.calls.filter(([u, init]) => String(u).includes('/m1/belgeler') && !String(u).includes('/belgeler/b') && (init?.method ?? 'GET') === 'GET').length
    const once = listeIstekleri()
    await userEvent.upload(screen.getByLabelText('XML ya da ZIP seç'), new File(['<Invoice/>'], 'paket.xml', { type: 'text/xml' }))
    expect(await screen.findByText('2 belge okundu: 1 eklendi, 1 zaten vardı, 0 hatalı, 0 atlandı.')).toBeInTheDocument()
    await waitFor(() => expect(listeIstekleri()).toBe(once + 1))
    const gonderim = sahte.mock.calls.find(([, init]) => init?.method === 'POST')
    expect((gonderim![1]?.headers as Record<string, string>)['X-Dosya-Adi']).toBe('paket.xml')
  })

  it('T-50: toplu yükleme açıkken birden çok dosya sırayla yüklenir; tek özet, sorunlu dosyalar adlarıyla; liste yenilenir', async () => {
    const CEVAP: Record<string, unknown> = {
      'a.xml': SONUC,
      'paket.zip': { ...SONUC, okunan: 3, eklenen: 1, mukerrer: 1, hatali: 1, hatalar: [{ dosya: 'f3.xml', kod: 'ilgisiz_belge', mesaj: 'başka firma' }] },
    }
    const sahte = sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/belgeler', durum: (init) => (adi(init) in CEVAP ? 200 : 400),
      govde: (init: RequestInit | undefined) => CEVAP[adi(init)] ?? { kod: 'belge_okunamadi', mesaj: 'XML değil' } }]))
    ciz(TOPLU)
    await screen.findByText('ABC2026000000001')
    const listeIstekleri = () => sahte.mock.calls.filter(([u, init]) => String(u).includes('/m1/belgeler') && !String(u).includes('/belgeler/b') && (init?.method ?? 'GET') === 'GET').length
    const once = listeIstekleri()
    const girdi = screen.getByLabelText('XML ya da ZIP seç')
    expect(girdi).toHaveAttribute('multiple')
    await userEvent.upload(girdi, dosyalar('a.xml', 'bozuk.xml', 'paket.zip'))
    expect(await screen.findByText('3 dosyada 4 fatura okundu: 2 eklendi, 1 zaten vardı (atlandı).')).toBeInTheDocument()
    expect(screen.getByText('1 fatura bu mükellefin değil: eklenmedi.')).toBeInTheDocument()
    expect(screen.getByText('1 dosya okunamadı.')).toBeInTheDocument()
    const sorunlar = within(screen.getByRole('list', { name: 'Sorunlu dosyalar' }))
    expect(sorunlar.getByText('bozuk.xml')).toBeInTheDocument()
    expect(sorunlar.getByText('paket.zip › f3.xml')).toBeInTheDocument()
    expect(yuklenenler(sahte)).toEqual(['a.xml', 'bozuk.xml', 'paket.zip'])
    await waitFor(() => expect(listeIstekleri()).toBe(once + 1))
  })

  it('T-50: yükleme durursa (sunucuya ulaşılamadı) nedeni ve yüklenmeyen dosyalar söylenir; sonrası gönderilmez', async () => {
    const sahte = sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/belgeler', durum: (init) => (adi(init) === 'b.xml' ? 502 : 200),
      govde: (init: RequestInit | undefined) => (adi(init) === 'b.xml' ? {} : SONUC) }]))
    ciz(TOPLU)
    await screen.findByText('ABC2026000000001')
    await userEvent.upload(screen.getByLabelText('XML ya da ZIP seç'), dosyalar('a.xml', 'b.xml', 'c.xml'))
    expect(await screen.findByText('Yükleme durdu: Sunucuya ulaşılamadı. Yüklenmeyen 2 dosya: b.xml, c.xml')).toBeInTheDocument()
    expect(screen.getByText('1 dosyada 1 fatura okundu: 1 eklendi, 0 zaten vardı (atlandı).')).toBeInTheDocument()
    expect(yuklenenler(sahte)).toEqual(['a.xml', 'b.xml'])
  })

  it('T-50: toplu yükleme kapalıyken bir seferde bir dosya (çoklu seçim yok)', async () => {
    const sahte = sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/belgeler', govde: SONUC }]))
    ciz()
    await screen.findByText('ABC2026000000001')
    const girdi = screen.getByLabelText('XML ya da ZIP seç')
    expect(girdi).not.toHaveAttribute('multiple')
    await userEvent.upload(girdi, dosyalar('a.xml', 'b.xml'))
    expect(await screen.findByText('1 belge okundu: 1 eklendi, 0 zaten vardı, 0 hatalı, 0 atlandı.')).toBeInTheDocument()
    expect(yuklenenler(sahte)).toEqual(['a.xml'])
  })

  it('özellik kapalıysa bölüm hiç çizilmez', async () => {
    const sahte = sahteFetch(kurallar())
    ciz({ ...YONETICI_OTURUMU, ozellikler: { mizan_ice_aktarma: true, efatura_okuma: false, kayit_onerisi: false, onay_kuyrugu: false, ekstre_okuma: false, ekstre_pdf: false, banka_eslestirme: false, defter_ice_aktarma: false, kayit_donemi: false, luca_aktarim: false, z_raporu_okuma: false, defter_raporlari: false, gelir_tablosu: false, bilanco: false, alis_hesap_gecmisi: false, dovizli_oneri: false, banka_cari_eslestirme: false, banka_elle_cari: false, banka_karsi_hesap: false, banka_kesinti_hesabi: false, olcum_panosu: false, hesap_plani_defterden: false, sektor_siniflandirma: false, banka_fisi: false, tevkifat_ogrenme: false, vergi_ogrenme: false, gec_fatura: false, yedekler: false, tek_yukleme: false, toplu_yukleme: false, isleme_merkezi: false, toplu_onay: false, pano: false, bugun_yapilacaklar: false, ogrenilenler: false, kdv_durumu: false } })
    expect(await screen.findByRole('heading', { level: 1, name: /Örnek Gıda Ltd\./ })).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Belgeler' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Belge yükle' })).not.toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/m1/belgeler'))).toBe(false)
    expect(within(document.body).queryByText('Henüz belge yok.')).not.toBeInTheDocument()
  })
})
