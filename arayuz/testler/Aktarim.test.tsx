/**
 * Luca'ya aktarım bölümü (T-8, mükellef kartı): bekleyen sayısı, çift kayıt ve tarihsiz kayıt uyarıları; "Aktarım dosyası hazırla"
 * sunucuya gider, hazır dosya listelenir; "Luca'ya aldım" ve gerekçeli iptal sunucuya gider; İndir dosyayı tek kapıdan çeker;
 * özellik kapalıyken bölüm de istek de yok. Kırılırsa: aynı kayıt iki kez aktarılır ya da müşavir dosyanın durumunu göremez.
 */
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Aktarim, AktarimDurumu } from '../src/api/aktarim'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { BOS_DONEM, ESLESME_KURALI, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali, BOS_YEVMIYE } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const A1: Aktarim = {
  id: 'a1', durum: 'hazir', kayit_sayisi: 2, satir_sayisi: 6, borc_toplami: '30864.00', alacak_toplami: '30864.00', ilk_fis_tarihi: '2026-11-03',
  son_fis_tarihi: '2026-11-18', dosya_adi: 'luca_fis_2026-11-03_2026-11-18_2_kayit.xlsx', parmak_izi: 'x', hazirlayan: 'tugce', hazirlandi: '2026-11-18T10:00:00Z',
  karar_veren: '', karar_zamani: null, gerekce: '',
}
// T-57 Faz 1: düzende "numaralandirma_kirik" bulgusu olan mükellef (aktarım öncesi uyarı için). AktarimBolumu yalnız cozum.bulgular okur.
const DUZEN_KIRIK = {
  kaynak_dosya: 'mizan.xlsx', isletme: 'Örnek Gıda Ltd.', donem: '2026', baslangic: '2026-01-01', bitis: '2026-11-30',
  maliyet_secenegi: '7A', kayit_sayisi: 120, tutuyor: true, yuklendi: '2026-11-18T10:00:00Z',
  cozum: {
    isletme: 'Örnek Gıda Ltd.', donem: '2026', kayit_sayisi: 120, yaprak_sayisi: 80, kademeler: {},
    toplamlar: { borc: '0', alacak: '0', fark: '0', tutuyor: true, yollar_tutarli: true },
    cari_gruplama: {}, maliyet_secenegi: '7A', bankalar: [],
    bulgular: [{ kod: 'numaralandirma_kirik', seviye: 'uyari', hesap: '120.01', aciklama: '', ayrinti: { genislikler: [3, 4], ornekler: ['001', '0001'] } }],
    bulgu_sayilari: { numaralandirma_kirik: 1 },
  },
}
const kurallar = (aktarim: AktarimDurumu | (() => AktarimDurumu), ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/mukellefler/m1/aktarim', govde: aktarim },
  { yol: '/api/mukellefler/m1/donem', govde: BOS_DONEM },
  { yol: '/api/onay/kayitlar', govde: { kayitlar: [] } },
  ESLESME_KURALI,
  { yol: '/api/mukellefler/m1/defter/ozet', govde: { cari_hesap: 0, metin: 0, donem_basi: null, donem_sonu: null, yukleme_sayisi: 0, son_yukleme: null } },
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } },
  { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
  { yol: '/api/mukellefler/m1/raporlar/yevmiye', govde: BOS_YEVMIYE },
  { yol: '/api/mukellefler/m1/zraporlari', govde: { z_raporlari: [] } },
  { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1', govde: KART },
]
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<MukellefKarti />, oturum, '/mukellefler/m1/kayitlar', '/mukellefler/:id/:sekme?')

afterEach(() => vi.restoreAllMocks())

describe("Luca'ya aktarım", () => {
  it('bekleyen ve uyarılar; hazırla sunucuya gider, hazır dosya listelenir', async () => {
    let sunucu: AktarimDurumu = { bekleyen: 2, tarihsiz: 1, aktarimlar: [] }
    const f = sahteFetch(kurallar(() => sunucu, [{ yontem: 'POST', yol: '/api/mukellefler/m1/aktarim', govde: () => {
      sunucu = { bekleyen: 0, tarihsiz: 1, aktarimlar: [A1] }
      return { aktarim_id: 'a1', ...sunucu }
    } }]))
    ciz()
    expect(await screen.findByText('2 kayıt Luca’ya aktarılmayı bekliyor.')).toBeInTheDocument()
    expect(screen.getByText(/aynı faturalar iki kez girer/)).toBeInTheDocument()
    expect(screen.getByText('1 kaydın fiş tarihi yok (dönem özelliğinden önce onaylanmış); aktarılmaz.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Aktarım dosyası hazırla' }))
    expect(await screen.findByText('Aktarım dosyası hazırlandı ve doğrulandı.')).toBeInTheDocument()
    expect(screen.getByText('03.11.2026 – 18.11.2026 · 2 kayıt · 6 satır')).toBeInTheDocument()
    expect(screen.getByText(/Borç toplamı 30\.864,00/)).toBeInTheDocument()
    expect(screen.getByText('Hazır')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Aktarım dosyası hazırla' })).toBeDisabled()
    expect(f.mock.calls.some(([u, i]) => String(u) === '/api/mukellefler/m1/aktarim' && i?.method === 'POST')).toBe(true)
  })

  it("Luca'ya aldım ve gerekçeli iptal sunucuya gider", async () => {
    let iptalGovdesi: unknown = null
    sahteFetch(kurallar({ bekleyen: 0, tarihsiz: 0, aktarimlar: [A1, { ...A1, id: 'a2' }] }, [
      { yontem: 'POST', yol: '/api/mukellefler/m1/aktarim/a1/onayla', govde: { bekleyen: 0, tarihsiz: 0, aktarimlar: [{ ...A1, durum: 'aktarildi' }, { ...A1, id: 'a2' }] } },
      { yontem: 'POST', yol: '/api/mukellefler/m1/aktarim/a2/iptal', govde: (init: RequestInit | undefined) => {
        iptalGovdesi = JSON.parse(String(init?.body))
        return { bekleyen: 2, tarihsiz: 0, aktarimlar: [{ ...A1, durum: 'aktarildi' }, { ...A1, id: 'a2', durum: 'iptal', gerekce: 'yanlış dönem' }] }
      } },
    ]))
    ciz()
    const aldim = await screen.findAllByRole('button', { name: 'Luca’ya aldım' })
    await userEvent.click(aldim[0] as HTMLElement)
    expect(await screen.findByText('Kayıtlar aktarıldı olarak işaretlendi.')).toBeInTheDocument()
    expect(screen.getByText('Aktarıldı')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'İptal' }))
    const iptalEt = screen.getByRole('button', { name: 'Dosyayı iptal et' })
    expect(iptalEt).toBeDisabled()
    await userEvent.type(screen.getByLabelText('İptal gerekçesi'), 'yanlış dönem')
    await userEvent.click(iptalEt)
    expect(await screen.findByText('Dosya iptal edildi; kayıtlar sonraki dosyaya girer.')).toBeInTheDocument()
    expect(iptalGovdesi).toEqual({ gerekce: 'yanlış dönem' })
    expect(screen.getByText('İptal edildi')).toBeInTheDocument()
  })

  it('İndir dosyayı tek kapıdan çeker', async () => {
    const f = sahteFetch(kurallar({ bekleyen: 0, tarihsiz: 0, aktarimlar: [A1] }, [{ yol: '/api/mukellefler/m1/aktarim/a1/dosya', govde: { dosya: 'xlsx' } }]))
    const nesne = vi.fn((_dosya: { size: number }) => 'blob:aktarim')
    vi.stubGlobal('URL', { ...URL, createObjectURL: nesne, revokeObjectURL: vi.fn() })
    const tik = vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(() => undefined)
    ciz()
    await userEvent.click(await screen.findByRole('button', { name: `İndir ${A1.dosya_adi}` }))
    await waitFor(() => expect(tik).toHaveBeenCalled())
    expect(nesne).toHaveBeenCalledTimes(1)
    expect(nesne.mock.calls[0]?.[0].size).toBeGreaterThan(0) // sunucunun gövdesi (Node ile jsdom'un Blob sınıfı ayrı: türe değil içeriğe bakılır)
    expect(f.mock.calls.some(([u, i]) => String(u) === '/api/mukellefler/m1/aktarim/a1/dosya' && (i?.headers as Record<string, string>)['X-Istek-Kaynagi'] === 'constat-arayuz')).toBe(true)
  })

  it('hazır dosyada hesap planında olmayan hesaplar listelenir (T-25)', async () => {
    // Kırılırsa: müşavir yeni cariyi Luca'da açmadan dosyayı içe alır; kayıt reddedilir ya da yanlış hesaba gider.
    const yeni = [{ kod: '320.30.001', ad: 'YILDIZ YEM SAN. A.Ş.', cari: true }, { kod: '689.01.009', ad: 'YENİ GİDER', cari: false }]
    sahteFetch(kurallar({ bekleyen: 0, tarihsiz: 0, aktarimlar: [{ ...A1, yeni_hesaplar: yeni }, { ...A1, id: 'a2', durum: 'aktarildi' }, { ...A1, id: 'a3', yeni_hesaplar: [] }] }))
    ciz()
    expect(await screen.findByText('Bu dosyada hesap planında olmayan 2 hesap var. Dosyayı Luca’ya almadan önce Luca’da aç:')).toBeInTheDocument()
    expect(screen.getByText('320.30.001')).toBeInTheDocument()
    expect(screen.getByText('YILDIZ YEM SAN. A.Ş.')).toBeInTheDocument()
    expect(screen.getByText('Yeni cari')).toBeInTheDocument()
    expect(screen.getByText('689.01.009')).toBeInTheDocument()
    expect(screen.getByText('Yeni hesap')).toBeInTheDocument()
    expect(screen.getAllByText(/hesap planında olmayan/)).toHaveLength(1) // boş liste ve aktarılmış dosya uyarı çizmez
  })

  it('hesap planı sıra numarası tutarsızlığı aktarım öncesi uyarı olarak gösterilir (T-57)', async () => {
    // Gerçek "numaralandirma_kirik" bulgusu düzenden okunur; otomatik düzeltme YOK, yalnız uyarı. Kırılırsa: müşavir tutarsız
    // genişlikle Luca'ya aktarır, fişler yanlış/yeni hesaplara düşer.
    sahteFetch(kurallar({ bekleyen: 0, tarihsiz: 0, aktarimlar: [] }, [{ yol: '/api/mukellefler/m1/duzen', govde: DUZEN_KIRIK }]))
    ciz()
    expect(await screen.findByText('Hesap planı sıra numarası')).toBeInTheDocument()
    expect(screen.getByText('120.01 altında sıra numarası genişliği değişiyor')).toBeInTheDocument()
  })

  it('özellik kapalıyken bölüm ve istek yok', async () => {
    const f = sahteFetch(kurallar({ bekleyen: 0, tarihsiz: 0, aktarimlar: [] }))
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, luca_aktarim: false } })
    expect(await screen.findByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.queryByText('Luca’ya aktarım')).toBeNull()
    expect(f.mock.calls.some(([u]) => String(u).includes('/aktarim'))).toBe(false)
  })
})
