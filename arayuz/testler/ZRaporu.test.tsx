/**
 * Z raporları bölümü (iş listesi 6, mükellef kartı): liste (tarih, Z no, toplam, durum, onayda / kayıtta); satıra basınca fotoğraf (tek
 * kapıdan) ve okunan alanlar; tutar Türkçe yazılınca sunucuya "1301.00" gider, anlaşılmayan tutar hiç gitmez; yükleme ham bayt ve dosya
 * adıyla gider, hatalı dosyanın adı söylenir; onaylanmış kaydı olan Z kilitli; belge olmamış Z iki adımda silinir; özellik kapalıyken bölüm
 * yok. Form kuralları (zraporu/form.ts) saf sınanır.
 * Kırılırsa: düzeltilen tutar sunucuya yanlış gider ya da bozuk tutar "0" sayılır; onaylı kayıt ekrandan değiştirilmeye çalışılır;
 * müşavir fotoğrafı görmeden alan düzeltir.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { ZRaporu } from '../src/api/zraporlari'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { alanlaraCevir, formaCevir } from '../src/zraporu/form'
import { ozetTonu, sayfaOzeti } from '../src/zraporu/sayfalar'
import { DONEM_KURALLARI, ESLESME_KURALI, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali, BOS_YEVMIYE } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const ALANLAR = {
  tarih: '2026-11-18', saat: '21:45', z_no: '42', fis_no: '7', cihaz_no: 'AB1234567890', vkn: '3850123456', toplam: '1301.00', topkdv: '201.00',
  kdv_dagilimi: [{ oran: 1, brut: '101.00', kdv: '1.00' }, { oran: 20, brut: '1200.00', kdv: '200.00' }],
  odemeler: { nakit: '301.00', kredi_karti: '1000.00' }, kumulatif_toplam: null, kumulatif_kdv: null, mali_fis_sayisi: 35,
}
const Z1: ZRaporu = {
  id: 'z1', durum: 'tutmuyor', alanlar: { ...ALANLAR, toplam: '1300.00' }, dosya_adi: 'z.jpg', gorsel_turu: 'image/jpeg', belge_id: null, kayit_id: null,
  yukleyen: 'tugce', yuklendi: '2026-11-18T21:50:00Z', guncellendi: '2026-11-18T21:50:00Z',
  kontroller: [{ kod: 'odeme_toplami', sonuc: 'hata', ayrinti: { toplam: '1300.00', odemeler: '1301.00' } }, { kod: 'vkn', sonuc: 'gecti', ayrinti: {} }],
}
const kurallar = (liste: ZRaporu[] | (() => ZRaporu[]), ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: /\/api\/mukellefler\/m1\/zraporlari\/z\d\/gorsel/, govde: { gorsel: 'jpeg' } },
  { yol: '/api/mukellefler/m1/zraporlari', govde: () => ({ z_raporlari: typeof liste === 'function' ? liste() : liste }) },
  ...DONEM_KURALLARI.filter((k) => !String(k.yol).includes('zraporlari')),
  ESLESME_KURALI,
  { yol: '/api/mukellefler/m1/defter/ozet', govde: { cari_hesap: 0, metin: 0, donem_basi: null, donem_sonu: null, yukleme_sayisi: 0, son_yukleme: null } },
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } },
  { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
  { yol: '/api/mukellefler/m1/raporlar/yevmiye', govde: BOS_YEVMIYE },
  { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1', govde: KART },
]
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<MukellefKarti />, oturum, '/mukellefler/m1/belgeler', '/mukellefler/:id/:sekme?')

afterEach(() => vi.restoreAllMocks())

describe('Z raporları', () => {
  it('liste, ayrıntıda fotoğraf ve alanlar; Türkçe tutar sunucuya düz gider, bozuk tutar gitmez', async () => {
    let govde: unknown = null
    const f = sahteFetch(kurallar([Z1], [{ yontem: 'POST', yol: '/api/mukellefler/m1/zraporlari/z1/duzelt', govde: (init: RequestInit | undefined) => {
      govde = JSON.parse(String(init?.body))
      return { ...Z1, durum: 'tutarli', alanlar: ALANLAR, belge_id: 'b1', kontroller: [{ kod: 'odeme_toplami', sonuc: 'gecti', ayrinti: {} }], guncellendi: 'x' }
    } }]))
    vi.stubGlobal('URL', { ...URL, createObjectURL: vi.fn(() => 'blob:z1'), revokeObjectURL: vi.fn() })
    ciz()
    const satir = await screen.findByRole('button', { name: /18\.11\.2026/ })
    expect(within(satir).getByText('Z 42')).toBeInTheDocument()
    expect(within(satir).getByText('Tutmuyor')).toBeInTheDocument()
    await userEvent.click(satir)
    expect(await screen.findByRole('img', { name: 'Z raporu fotoğrafı' })).toHaveAttribute('src', 'blob:z1')
    expect(f.mock.calls.some(([u, i]) => String(u) === '/api/mukellefler/m1/zraporlari/z1/gorsel' && (i?.headers as Record<string, string>)['X-Istek-Kaynagi'] === 'constat-arayuz')).toBe(true)
    expect(screen.getByText(/Ödemeler 1\.301,00, TOPLAM 1\.300,00/)).toBeInTheDocument()
    const toplam = screen.getByLabelText('TOPLAM (KDV dahil)')
    await userEvent.clear(toplam)
    await userEvent.type(toplam, '1.30x')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet ve kontrol et' }))
    expect(await screen.findByText('TOPLAM (KDV dahil): tutar anlaşılmadı')).toBeInTheDocument()
    expect(govde).toBeNull()
    await userEvent.clear(toplam)
    await userEvent.type(toplam, '1.301,00')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet ve kontrol et' }))
    await waitFor(() => expect(govde).not.toBeNull())
    expect((govde as { alanlar: { toplam: string } }).alanlar.toplam).toBe('1301.00')
    expect(await screen.findByText('Tutarlı')).toBeInTheDocument()
    expect(screen.getByText('Onay kuyruğunda')).toBeInTheDocument()
  })

  it('yükleme ham bayt ve dosya adıyla gider, liste yenilenir', async () => {
    let liste: ZRaporu[] = []
    let dosyaAdi = ''
    const f = sahteFetch(kurallar(() => liste, [{ yontem: 'POST', yol: '/api/mukellefler/m1/zraporlari', govde: (init: RequestInit | undefined) => {
      dosyaAdi = (init?.headers as Record<string, string>)['X-Dosya-Adi'] ?? ''
      liste = [Z1]
      return Z1
    } }]))
    ciz()
    const secici = (await screen.findByText('Fotoğraf yükle')).querySelector('input') as HTMLInputElement
    await userEvent.upload(secici, [new File(['jpeg'], 'z.jpg', { type: 'image/jpeg' })])
    expect(await screen.findByText('1 fotoğraf yüklendi.')).toBeInTheDocument()
    const istek = f.mock.calls.find(([u, i]) => String(u) === '/api/mukellefler/m1/zraporlari' && i?.method === 'POST')
    expect((istek?.[1]?.headers as Record<string, string>)['Content-Type']).toBe('application/octet-stream')
    expect(dosyaAdi).toBe('z.jpg')
    expect(await screen.findByRole('button', { name: /Z 42/ })).toBeInTheDocument()
  })

  it('çok sayfalı PDF: her sayfa ayrı Z raporu; sonuç sayılarla söylenir, listede sayfası yazar, ayrıntı kendiliğinden açılmaz', async () => {
    let liste: ZRaporu[] = []
    const sayfali = (id: string, no: number, durum: ZRaporu['durum'], zNo: string): ZRaporu =>
      ({ ...Z1, id, durum, alanlar: { ...ALANLAR, z_no: zNo }, dosya_adi: 'kasim.pdf', sayfa: no, sayfa_sayisi: 4 })
    sahteFetch(kurallar(() => liste, [{ yontem: 'POST', yol: '/api/mukellefler/m1/zraporlari', govde: () => {
      liste = [sayfali('z2', 2, 'tutarli', '41'), sayfali('z3', 3, 'eksik', '42'), sayfali('z4', 4, 'tutmuyor', '43')]
      return { ...liste[0], sayfalar: [{ sayfa: 1, sonuc: 'mukerrer' }, { sayfa: 2, sonuc: 'eklendi', id: 'z2', durum: 'tutarli' },
        { sayfa: 3, sonuc: 'eklendi', id: 'z3', durum: 'eksik' }, { sayfa: 4, sonuc: 'eklendi', id: 'z4', durum: 'tutmuyor' }] }
    } }]))
    ciz()
    const secici = (await screen.findByText('Fotoğraf yükle')).querySelector('input') as HTMLInputElement
    await userEvent.upload(secici, [new File(['pdf'], 'kasim.pdf', { type: 'application/pdf' })])
    expect(await screen.findByText(
      'kasim.pdf: 4 sayfanın her biri ayrı Z raporu olarak okundu — 1 tutarlı, 1 eksik, 1 tutmuyor. 1 sayfa daha önce yüklenmişti; yeniden eklenmedi.',
    )).toBeInTheDocument()
    expect(screen.queryByText(/fotoğraf yüklendi/)).not.toBeInTheDocument()
    expect(await screen.findByText('kasim.pdf · sayfa 3 / 4')).toBeInTheDocument()
    expect(screen.getAllByText(/^kasim\.pdf · sayfa \d \/ 4$/)).toHaveLength(3)
    const satirlar = screen.getAllByRole('button', { name: /kasim\.pdf · sayfa/ })
    expect(satirlar).toHaveLength(3)
    for (const satir of satirlar) expect(satir).toHaveAttribute('aria-expanded', 'false')  // hangi sayfanın açılacağına müşavir karar verir
  })

  it('hatalı dosyanın adı söylenir', async () => {
    sahteFetch(kurallar([], [{ yontem: 'POST', yol: '/api/mukellefler/m1/zraporlari', durum: 400, govde: { kod: 'z_okunamadi', mesaj: 'x', neden: 'bicim' } }]))
    ciz()
    const secici = (await screen.findByText('Fotoğraf yükle')).querySelector('input') as HTMLInputElement
    await userEvent.upload(secici, [new File(['gif'], 'bozuk.jpg', { type: 'image/jpeg' })])
    expect(await screen.findByText(/^bozuk\.jpg: Dosya Z raporu fotoğrafı olarak açılamadı/)).toBeInTheDocument()
  })

  it('kayıtta olan Z kilitli; belge olmamış Z iki adımda silinir', async () => {
    const kayitta: ZRaporu = { ...Z1, id: 'z2', durum: 'tutarli', alanlar: { ...ALANLAR, z_no: '43' }, belge_id: 'b2', kayit_id: 'k2' }
    const f = sahteFetch(kurallar([Z1, kayitta], [{ yontem: 'POST', yol: '/api/mukellefler/m1/zraporlari/z1/sil', govde: { silindi: 'z1' } }]))
    ciz()
    await userEvent.click(await screen.findByRole('button', { name: /Z 43/ }))
    expect(await screen.findByText(/Onaylanmış kaydı var/)).toBeInTheDocument()
    expect(screen.getByLabelText('TOPLAM (KDV dahil)')).toBeDisabled()
    expect(screen.getByRole('button', { name: 'Kaydet ve kontrol et' })).toBeDisabled()
    expect(screen.queryByRole('button', { name: 'Sil' })).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: /Z 42/ }))
    await userEvent.click(await screen.findByRole('button', { name: 'Sil' }))
    expect(screen.getByText('Bu Z raporu ve fotoğrafı silinsin mi?')).toBeInTheDocument()
    await userEvent.click(screen.getAllByRole('button', { name: 'Sil' })[0] as HTMLElement)
    expect(await screen.findByText('Z raporu silindi.')).toBeInTheDocument()
    expect(f.mock.calls.some(([u, i]) => String(u) === '/api/mukellefler/m1/zraporlari/z1/sil' && i?.method === 'POST')).toBe(true)
    expect(screen.queryByRole('button', { name: /Z 42/ })).not.toBeInTheDocument()
  })

  it('özellik kapalıyken bölüm ve istek yok', async () => {
    const f = sahteFetch(kurallar([Z1]))
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, z_raporu_okuma: false } })
    expect(await screen.findByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.queryByText('Z raporları')).not.toBeInTheDocument()
    expect(f.mock.calls.some(([u]) => String(u).includes('zraporlari'))).toBe(false)
  })
})

describe('çok sayfalı yüklemenin özeti', () => {
  it('sayılar sayfa sonuçlarından; hepsi tutarlıysa başarı, bakılacak ya da atlanan sayfa varsa uyarı', () => {
    const tutarli = (sayfa: number) => ({ sayfa, sonuc: 'eklendi' as const, id: `z${sayfa}`, durum: 'tutarli' as const })
    const temiz = sayfaOzeti([tutarli(1), tutarli(2)])
    expect(temiz).toEqual({ sayfa: 2, tutarli: 2, eksik: 0, tutmuyor: 0, mukerrer: 0 })
    expect(ozetTonu(temiz)).toBe('basari')
    const karisik = sayfaOzeti([tutarli(1), { sayfa: 2, sonuc: 'eklendi', id: 'z2', durum: 'eksik' }, { sayfa: 3, sonuc: 'eklendi', id: 'z3', durum: 'tutmuyor' },
      { sayfa: 4, sonuc: 'mukerrer' }])
    expect(karisik).toEqual({ sayfa: 4, tutarli: 1, eksik: 1, tutmuyor: 1, mukerrer: 1 })
    for (const tek of [{ sayfa: 2, sonuc: 'eklendi' as const, id: 'x', durum: 'eksik' as const }, { sayfa: 2, sonuc: 'eklendi' as const, id: 'x', durum: 'tutmuyor' as const },
      { sayfa: 2, sonuc: 'mukerrer' as const }]) {
      expect(ozetTonu(sayfaOzeti([tutarli(1), tek]))).toBe('uyari')
    }
  })
})

describe('Z raporu form kuralları', () => {
  it('sunucu alanları ↔ form; boş KDV satırı atılır, bozuk tutar adıyla söylenir', () => {
    const form = formaCevir(ALANLAR)
    expect(alanlaraCevir(form)).toEqual({ alanlar: { ...ALANLAR, odemeler: { nakit: '301.00', kredi_karti: '1000.00' } }, bozuk: null })
    expect(alanlaraCevir({ ...form, toplam: '1.301,5', kdv: [...form.kdv, { oran: '', brut: '', kdv: '' }] }).alanlar?.toplam).toBe('1301.50')
    expect(alanlaraCevir({ ...form, odemeler: { ...form.odemeler, yemek_karti: 'on' } }).bozuk).toBe('odemeler.yemek_karti')
    expect(alanlaraCevir({ ...form, kdv: [{ oran: '%20', brut: '1', kdv: '1' }] }).bozuk).toBe('kdv_dagilimi.0')
    expect(alanlaraCevir({ ...form, mali_fis_sayisi: '3a' }).bozuk).toBe('mali_fis_sayisi')
    expect(alanlaraCevir({ ...form, toplam: '' }).alanlar?.toplam).toBeNull()
    const turkce = formaCevir(ALANLAR, 'tr')
    expect([turkce.toplam, turkce.odemeler.kredi_karti, turkce.kdv[1]?.brut]).toEqual(['1.301,00', '1.000,00', '1.200,00'])
    expect(alanlaraCevir(turkce).alanlar).toEqual(alanlaraCevir(form).alanlar)
  })
})
