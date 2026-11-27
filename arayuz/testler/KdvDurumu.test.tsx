/**
 * T-38 deneme: KDV durumu sayfası (K-50; Mehmet 22.11 — büronun kendi kontrolü, Excel / e-posta yok). Varsayılan ay geçen ay (beyanname
 * ayı); ay değişince sunucuya o ay sorulur, gelecek aya geçilmez. Her mükellef bir satır: tutarlar ekran dilinde, sonuç ödenecek / devreden /
 * fark yok; devreden bilinmiyorsa "Bilinmiyor" ve sonuç "devreden bilinmeden" (açıklamasıyla) — sıfır gibi gösterilmez; onay bekleyen
 * belge varsa "rakam eksik olabilir" ve kuyruğa (o mükellefe süzülmüş) götüren etiket; ay kapalı / açık; kayıt yok. Rakamların yalnız
 * Constat'tan geldiği en üstte yazar. Sunucu hatası hata cümlesiyle (rakam yok). Özellik kapalıyken sayfa kapalı, istek yok, rayda düğme yok.
 * Kırılırsa: müşavir yanlış ayın rakamını görür, bilinmeyen devredeni sıfır sanır ya da eksik rakamı tam sanar.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { KdvDurumu as Veri, KdvSatiri } from '../src/api/kdvDurumu'
import Kabuk from '../src/bilesenler/Kabuk'
import { artiMi, ayKaydir, ayMetni, sonuc } from '../src/kdv/ay'
import KdvDurumu from '../src/sayfalar/KdvDurumu'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const ACIK = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, kdv_durumu: true } }
const satir = (o: Partial<KdvSatiri>): KdvSatiri => ({
  mukellef_id: 'm1', unvan: 'Örnek Gıda Ltd.', hesaplanan: '2000.00', indirilecek: '2572.00', sorumlu_indirilecek: '0.00', sorumlu_odenecek: '0.00',
  devreden_onceki: '1000.00', devreden_kaynagi: 'mizan', devreden_kesin: true, fark: '-1572.00', odenecek: '0.00', sonraki_devreden: '1572.00',
  kayit: 2, bekleyen: 0, kapali: false, ...o,
})
const VERI: Veri = {
  ay: '2026-10', kapsam: 'yalniz_constat', satirlar: [
    satir({}),
    satir({ mukellef_id: 'm2', unvan: 'Beta Fırın Ltd.', hesaplanan: '5000.00', indirilecek: '3765.44', devreden_onceki: null, devreden_kaynagi: null,
      devreden_kesin: false, fark: '1234.56', odenecek: '1234.56', sonraki_devreden: '0.00', sorumlu_odenecek: '300.00', bekleyen: 3 }),
    satir({ mukellef_id: 'm3', unvan: 'Can Yapı Ltd.', hesaplanan: '0.00', indirilecek: '0.00', devreden_onceki: '0.00', devreden_kaynagi: 'onceki_ay',
      fark: '0.00', odenecek: '0.00', sonraki_devreden: '0.00', kayit: 0, kapali: true }),
  ],
}
const istenenAylar = (sahte: ReturnType<typeof sahteFetch>) =>
  sahte.mock.calls.map(([u]) => String(u)).filter((u) => u.startsWith('/api/kdv-durumu')).map((u) => new URLSearchParams(u.split('?')[1]).get('ay'))
const satirAl = (unvan: string) => within(screen.getByRole('link', { name: unvan }).closest('tr') as HTMLElement)

describe('KDV durumu: saf kurallar', () => {
  it('ay metni ve kaydırma yıl sınırını geçer; sonuç ödenecek / devreden / fark yok', () => {
    expect(ayMetni(new Date(2026, 0, 31))).toBe('2026-01')
    expect([ayKaydir('2026-01', -1), ayKaydir('2025-12', 1), ayKaydir('2026-10', -13)]).toEqual(['2025-12', '2026-01', '2025-09'])
    expect([artiMi('0.00'), artiMi('0'), artiMi('-12.00'), artiMi('0.01')]).toEqual([false, false, false, true])
    expect(sonuc({ odenecek: '1234.56', sonraki_devreden: '0.00' })).toEqual({ tur: 'odenecek', tutar: '1234.56' })
    expect(sonuc({ odenecek: '0.00', sonraki_devreden: '1572.00' })).toEqual({ tur: 'devreden', tutar: '1572.00' })
    expect(sonuc({ odenecek: '0.00', sonraki_devreden: '0.00' })).toEqual({ tur: 'sifir' })
  })
})

describe('KDV durumu sayfası', () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ['Date'] })
    vi.setSystemTime(new Date(2026, 10, 22, 10, 0))
  })
  afterEach(() => vi.useRealTimers())

  it('varsayılan geçen ay; her mükellef bir satır, tutarlar ekran dilinde, bilinmeyen devreden ve onay bekleyen belge açıkça söylenir', async () => {
    const sahte = sahteFetch([{ yol: '/api/kdv-durumu', govde: VERI }])
    oturumluCiz(<KdvDurumu />, ACIK)
    expect(await screen.findByRole('link', { name: 'Örnek Gıda Ltd.' })).toHaveAttribute('href', '/mukellefler/m1')
    expect(istenenAylar(sahte)).toEqual(['2026-10'])
    expect(screen.getByText('Ekim 2026')).toBeInTheDocument()
    expect(screen.getByText(/yalnız Constat'ta onaylanan kayıtlardan/)).toBeInTheDocument()

    const ornek = satirAl('Örnek Gıda Ltd.')
    expect(ornek.getByText('2.000,00')).toBeInTheDocument()
    expect(ornek.getByText('1.000,00')).toBeInTheDocument()
    expect(ornek.getByText('Devreden 1.572,00')).toBeInTheDocument()
    expect(ornek.queryByText('devreden bilinmeden')).toBeNull()
    expect(ornek.getByText('Ay açık')).toBeInTheDocument()

    const beta = satirAl('Beta Fırın Ltd.')
    expect(beta.getByText('Bilinmiyor')).toBeInTheDocument()
    expect(beta.getByText('Ödenecek 1.234,56')).toBeInTheDocument()
    expect(beta.getByText('devreden bilinmeden')).toBeInTheDocument()
    expect(beta.getByText('rakam eksik olabilir')).toBeInTheDocument()
    expect(beta.getByText('300,00')).toBeInTheDocument()
    expect(beta.getByText('3 belge onay bekliyor').closest('a')).toHaveAttribute('href', '/onay?mukellef=m2')
    expect(screen.getByText(/^"Devreden bilinmeden"/)).toBeInTheDocument()

    const can = satirAl('Can Yapı Ltd.')
    expect(can.getByText('Fark yok')).toBeInTheDocument()
    expect(can.getByText('Ay kapalı')).toBeInTheDocument()
    expect(can.getByText('Bu ay kayıt yok')).toBeInTheDocument()
  })

  it('ay değişince o ay istenir; bu aydan ileri gidilmez; devreden kesinse açıklama yok', async () => {
    const sahte = sahteFetch([{ yol: '/api/kdv-durumu', govde: { ...VERI, satirlar: [satir({})] } }])
    oturumluCiz(<KdvDurumu />, ACIK)
    await screen.findByRole('link', { name: 'Örnek Gıda Ltd.' })
    expect(screen.queryByText(/^"Devreden bilinmeden"/)).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Önceki ay' }))
    expect(await screen.findByText('Eylül 2026')).toBeInTheDocument()
    await screen.findByRole('link', { name: 'Örnek Gıda Ltd.' })
    const sonraki = screen.getByRole('button', { name: 'Sonraki ay' })
    await userEvent.click(sonraki)
    await userEvent.click(sonraki)
    expect(await screen.findByText('Kasım 2026')).toBeInTheDocument()
    expect(sonraki).toBeDisabled()
    expect(istenenAylar(sahte)).toEqual(['2026-10', '2026-09', '2026-10', '2026-11'])
  })

  it('sunucu hatası hata cümlesiyle, tablo yok; mükellef yoksa boş durumu', async () => {
    sahteFetch([{ yol: '/api/kdv-durumu', durum: 500, govde: { kod: 'rapor_dogrulanamadi', mesaj: '' } }])
    const { unmount } = oturumluCiz(<KdvDurumu />, ACIK)
    expect(await screen.findByText(/Toplamlar iki ayrı yoldan tutmadı/)).toBeInTheDocument()
    expect(screen.queryByRole('table')).toBeNull()
    unmount()
    sahteFetch([{ yol: '/api/kdv-durumu', govde: { ...VERI, satirlar: [] } }])
    oturumluCiz(<KdvDurumu />, ACIK)
    expect(await screen.findByText('Henüz mükellef yok.')).toBeInTheDocument()
  })

  it('özellik kapalıyken sayfa kapalı, istek yok, rayda düğme yok; açıkken düğme var', () => {
    const sahte = sahteFetch([{ yol: '/api/kdv-durumu', govde: VERI }])
    const sayfa = oturumluCiz(<KdvDurumu />)
    expect(screen.getByText('KDV durumu kapalı')).toBeInTheDocument()
    expect(istenenAylar(sahte)).toEqual([])
    sayfa.unmount()
    const ray = oturumluCiz(<Kabuk />)
    expect(screen.queryByRole('link', { name: 'KDV durumu' })).toBeNull()
    ray.unmount()
    oturumluCiz(<Kabuk />, ACIK)
    expect(screen.getByRole('link', { name: 'KDV durumu' })).toHaveAttribute('href', '/kdv')
  })
})
