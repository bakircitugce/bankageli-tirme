/**
 * Defterler bölümü (T-19, mükellef kartı): yevmiye maddeleri sözlükten kurulan açıklamayla (alış faturası, Z raporu, ters kayıt) ve genel
 * toplamla; dönem sunucuya bas / bit olarak gider; mizanda hesaba basınca o hesabın muavini istenir ve devir, yürüyen bakiye, kapanış
 * görünür; iki yoldan tutmayan rapor hata metniyle (rakam yok); özellik kapalıyken bölüm ve istek yok.
 * Kırılırsa: müşavir yanlış dönemin defterine bakar, ters kayıt ya da Z raporu satırı yanlış adlanır, mizandan muavine geçilemez.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Mizan, Muavin, Yevmiye } from '../src/api/raporlar'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { DONEM_KURALLARI, ESLESME_KURALI, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const FIS = { tur: 'olagan', durum: 'gecerli', belge_turu: 'efatura', yon: 'gelen', karsi_taraf: 'Yıldız Yem San. A.Ş.' } as const
const YEVMIYE: Yevmiye = {
  bas: '2026-01-01', bit: '2026-11-18', tarihsiz: 1, toplam_borc: '16733.00', toplam_alacak: '16733.00', dengeli: true,
  maddeler: [
    { ...FIS, madde: 1, kayit_id: 'k1', fis_tarihi: '2026-08-10', numara: 'ABC2026000000001', borc: '15432.00', alacak: '15432.00', durum: 'ters_cevrildi',
      satirlar: [{ hesap_kodu: '153.01.001', hesap_adi: 'Ticari mallar', aciklama: 'Piliç yemi', borc: '12860.00', alacak: '0.00' },
                 { hesap_kodu: '320.01.001', hesap_adi: 'Yıldız Yem', aciklama: '', borc: '0.00', alacak: '15432.00' }] },
    { ...FIS, madde: 2, kayit_id: 'k2', fis_tarihi: '2026-11-18', numara: '42', belge_turu: 'z_raporu', yon: 'giden', karsi_taraf: '', borc: '1301.00', alacak: '1301.00', satirlar: [] },
    { ...FIS, madde: 3, kayit_id: 'k3', fis_tarihi: '2026-11-18', tur: 'ters', numara: 'ABC2026000000001', borc: '15432.00', alacak: '15432.00', satirlar: [] },
  ],
}
const MIZAN: Mizan = {
  bas: '2026-01-01', bit: '2026-11-18', tarihsiz: 0, toplam_borc: '15432.00', toplam_alacak: '15432.00', dengeli: true,
  satirlar: [{ kod: '320', ad: 'Satıcılar', kademe: 0, yaprak: false, borc: '0.00', alacak: '15432.00', borc_bakiye: '0.00', alacak_bakiye: '15432.00' },
             { kod: '320.01.001', ad: 'Yıldız Yem', kademe: 2, yaprak: true, borc: '0.00', alacak: '15432.00', borc_bakiye: '0.00', alacak_bakiye: '15432.00' }],
}
const MUAVIN: Muavin = {
  bas: '2026-01-01', bit: '2026-11-18', tarihsiz: 0, hesap: '320.01.001', ad: 'Yıldız Yem', devir_borc: '0.00', devir_alacak: '0.00', devir_bakiye: '0.00',
  toplam_borc: '0.00', toplam_alacak: '15432.00', kapanis_bakiye: '-15432.00',
  satirlar: [{ ...FIS, madde: 1, kayit_id: 'k1', fis_tarihi: '2026-08-10', numara: 'ABC2026000000001', hesap_kodu: '320.01.001', aciklama: '', borc: '0.00', alacak: '15432.00', bakiye: '-15432.00' }],
}
const kurallar = (ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/mukellefler/m1/raporlar/yevmiye', govde: YEVMIYE },
  { yol: '/api/mukellefler/m1/raporlar/mizan', govde: MIZAN },
  { yol: '/api/mukellefler/m1/raporlar/muavin', govde: MUAVIN },
  ...DONEM_KURALLARI.filter((k) => !String(k.yol).includes('/raporlar/')),
  ESLESME_KURALI,
  { yol: '/api/mukellefler/m1/defter/ozet', govde: { cari_hesap: 0, metin: 0, donem_basi: null, donem_sonu: null, yukleme_sayisi: 0, son_yukleme: null } },
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } },
  { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
  { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1', govde: KART },
]
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<MukellefKarti />, oturum, '/mukellefler/m1/defterler', '/mukellefler/:id/:sekme?')
const bolum = async () => (await screen.findByRole('heading', { name: 'Defterler' })).closest('section') as HTMLElement

afterEach(() => vi.restoreAllMocks())

describe('Defterler', () => {
  it('yevmiye: açıklamalar sözlükten, genel toplam, tarihsiz uyarısı; dönem sunucuya gider', async () => {
    const f = sahteFetch(kurallar())
    ciz()
    const b = await bolum()
    expect(await within(b).findByText('Alış faturası ABC2026000000001 · Yıldız Yem San. A.Ş.')).toBeInTheDocument()
    expect(within(b).getByText('Z 42')).toBeInTheDocument()
    expect(within(b).getByText('Ters kayıt: Alış faturası ABC2026000000001 · Yıldız Yem San. A.Ş.')).toBeInTheDocument()
    expect(within(b).getByText('Ters çevrildi')).toBeInTheDocument()
    expect(within(b).getByText('1 kaydın fiş tarihi yok; deftere girmedi.')).toBeInTheDocument()
    expect(within(b).getByText('Borç = alacak')).toBeInTheDocument()
    expect(within(b).getAllByText('16.733,00')).toHaveLength(2)
    const bas = within(b).getByLabelText('Başlangıç')
    await userEvent.clear(bas)
    await userEvent.type(bas, '2026-08-01')
    await waitFor(() => expect(f.mock.calls.some(([u]) => String(u).includes('/raporlar/yevmiye?bas=2026-08-01'))).toBe(true))
  })

  it('mizanda hesaba basınca muavin açılır: devir, yürüyen bakiye, kapanış', async () => {
    const f = sahteFetch(kurallar())
    ciz()
    const b = await bolum()
    await userEvent.click(within(b).getByRole('tab', { name: 'Mizan' }))
    await userEvent.click(await within(b).findByRole('button', { name: '320.01.001 muavinini aç' }))
    expect(await within(b).findByText('Devir')).toBeInTheDocument()
    expect(within(b).getByRole('tab', { name: 'Muavin' })).toHaveAttribute('aria-selected', 'true')
    expect(within(b).getAllByText('-15.432,00').length).toBeGreaterThanOrEqual(2)
    expect(f.mock.calls.some(([u]) => String(u).includes('/raporlar/muavin?') && String(u).includes('hesap=320.01.001'))).toBe(true)
  })

  it('T-55: adreste ?hesap= varsa (üst çubuktaki aramanın hesap sonucu) o hesabın muavini açık gelir', async () => {
    const f = sahteFetch(kurallar())
    oturumluCiz(<MukellefKarti />, YONETICI_OTURUMU, '/mukellefler/m1/defterler?hesap=320.01.001', '/mukellefler/:id/:sekme?')
    const b = await bolum()
    expect(await within(b).findByText('Devir')).toBeInTheDocument()
    expect(within(b).getByRole('tab', { name: 'Muavin' })).toHaveAttribute('aria-selected', 'true')
    expect(f.mock.calls.some(([u]) => String(u).includes('/raporlar/muavin?') && String(u).includes('hesap=320.01.001'))).toBe(true)
    expect(f.mock.calls.some(([u]) => String(u).includes('/raporlar/yevmiye'))).toBe(false)  // yevmiye sekmesi açılmadı
  })

  it('iki yoldan tutmayan rapor rakam yerine hata söyler', async () => {
    sahteFetch(kurallar([{ yol: '/api/mukellefler/m1/raporlar/yevmiye', durum: 500, govde: { kod: 'rapor_dogrulanamadi', mesaj: 'x' } }]))
    ciz()
    const b = await bolum()
    expect(await within(b).findByText(/Toplamlar iki ayrı yoldan tutmadı/)).toBeInTheDocument()
    expect(within(b).queryByText('Borç = alacak')).not.toBeInTheDocument()
  })

  it('özellik kapalıyken bölüm ve istek yok', async () => {
    const f = sahteFetch(kurallar())
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, defter_raporlari: false } })
    expect(await screen.findByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Defterler' })).not.toBeInTheDocument()
    expect(f.mock.calls.some(([u]) => String(u).includes('/raporlar/'))).toBe(false)
  })
})
