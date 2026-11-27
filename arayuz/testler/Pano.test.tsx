/**
 * Pano, birinci parça (T-53; K-86; ozellikler.pano; Tuğçe'nin 23.11 taslağının kalanı): menüde "Onay kuyruğu"nun yanında bekleyen sayısı
 * (99'dan çoksa 99+; karar verilince duyuruyla yenilenir), onay ekranının özetinde KDV ve vade, belge bölmesinde araçlar — küçült / gerçek
 * boyut / büyüt (yalnız faturada; %50–%200, GİB çerçevesine uygulanır), tam ekran (bölmenin kendisi), yazdır (yalnız belge; sınıf yazdırma
 * bitince kalkar). Bayrak kapalıyken hiçbiri yok.
 * Kırılırsa: menüdeki sayı yanlış ya da eski kalır, özet KDV / vadeyi göstermez, büyütme belgeye uygulanmaz ya da sınırı aşar, yazdırma
 * bütün sayfayı basar ya da sonraki yazdırmaları bozar, kapalı özelliğin düğmesi görünür.
 */
import { act, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type { Fatura } from '../src/api/belgeler'
import type { KuyrukOgesi, OnaySayilari } from '../src/api/onay'
import Kabuk from '../src/bilesenler/Kabuk'
import { ONAY_SAYILARI_DEGISTI, onaySayilariDegisti } from '../src/onay/sayilarOlayi'
import OnayKuyrugu from '../src/sayfalar/OnayKuyrugu'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const PANO = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, isleme_merkezi: true, pano: true } }
const KAPALI = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, isleme_merkezi: true, pano: false } }
const SAYILAR: OnaySayilari = {
  bekleyen: 42, bekleyen_yuksek: 1, bekleyen_orta: 0, bekleyen_dusuk: 41, ertelenen: 0, uygulanamaz: 0, onaylanan: 4, duzeltilen: 1, bugun_onaylanan: 3,
  bugun_duzeltilen: 1, kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } },
}
const TARAF = { kimlik: '1234567890', kimlik_turu: 'vkn' as const, unvan: 'Yıldız Yem San. A.Ş.', vergi_dairesi: 'Ceyhan', il: 'Adana', ilce: 'Ceyhan', adres: 'Sanayi Cad. No 5' }
const FATURA: Fatura = {
  belge_turu: 'efatura', profil: 'TEMELFATURA', tur: 'SATIS', ettn: 'e-1', numara: 'YLD2026000000001', tarih: '2026-11-03', saat: '10:15:00', para_birimi: 'TRY',
  satici: TARAF, alici: { ...TARAF, kimlik: '3850123456', unvan: 'Örnek Gıda Ltd.' },
  kalemler: [{ sira: '1', ad: 'Piliç yemi', aciklama: '', miktar: '1200', birim: 'KGM', birim_adi: 'Kilogram', birim_fiyat: '10.30', iskonto: '0.00', tutar: '12360.00',
    kdv_orani: '20', kdv_tutari: '2472.00', diger_vergi: '0.00', tevkifat_orani: null, satici_kodu: '' }],
  vergiler: [], tevkifatlar: [],
  toplamlar: { mal_hizmet: '12360.00', iskonto: '0.00', ek_ucret: '0.00', vergiler_haric: '12360.00', vergi: '2472.00', kdv: '2472.00', vergiler_dahil: '14832.00',
    tevkifat: '0.00', yuvarlama: '0.00', odenecek: '14832.00' },
  odeme: null, notlar: [], kaynak_dosya: 'a.xml', uyarilar: [], tutarli: true,
}
const OGE: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.950', seviye: 'yuksek', kaynak: 'kural',
  satirlar: [
    { hesap_kodu: '770', hesap_adi: 'GENEL YÖNETİM GİDERLERİ', borc: '12360.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '191.01.020', hesap_adi: '%20 İNDİRİLECEK KDV', borc: '2472.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '320.30.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.', borc: '0.00', alacak: '14832.00', aciklama: '', yeni_hesap: false },
  ],
  nedenler: [], kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }], kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'v1',
  olusturuldu: '2026-11-04T10:00:00Z', numara: 'YLD2026000000001', yon: 'gelen', tur: 'efatura', tarih: '2026-11-03', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.',
  karsi_taraf_kimlik: '1234567890', odenecek: '14832.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null,
}
const kurallar = (oge: KuyrukOgesi): FetchKurali[] => [
  { yol: '/api/onay/kuyruk', govde: { oneriler: [oge], sayilar: SAYILAR } },
  { yol: '/api/mukellefler/m1/belgeler/b1', govde: { id: 'b1', icerik: FATURA, gib_gorunumu: true } },
  { yontem: 'POST', yol: '/api/onay/o1/onayla', govde: { kayit_id: 'k1', durum: 'onaylandi', karar: 'onay', sayilar: { ...SAYILAR, bekleyen: 41 },
    ogrenilen: { kural_id: null, kural: null, kural_durumu: null, cari: null, geri_bildirim: [] } } },
]
const onayCiz = (oturum = PANO) => oturumluCiz(<OnayKuyrugu />, oturum, '/onay', '/onay')
const araclar = async () => within(await screen.findByRole('group', { name: 'Belge araçları' }))
const ozetDegeri = (ad: string) => screen.getByText(ad, { selector: 'dt' }).nextElementSibling

beforeEach(() => localStorage.clear())

describe('menüdeki bekleyen sayısı', () => {
  it('pano açıkken "Onay kuyruğu"nun yanında; duyuruyla yenilenir, 99\'dan çoksa 99+, sıfırda yok', async () => {
    let bekleyen = 42
    sahteFetch([{ yol: '/api/onay/sayilar', govde: () => ({ ...SAYILAR, bekleyen }) }])
    oturumluCiz(<Kabuk />, PANO)
    const rozet = await screen.findByLabelText('42 belge onay bekliyor')
    expect(rozet).toHaveTextContent('42')
    expect(screen.getByRole('link', { name: /Onay kuyruğu/ })).toContainElement(rozet)
    bekleyen = 41
    act(() => onaySayilariDegisti())
    expect(await screen.findByLabelText('41 belge onay bekliyor')).toHaveTextContent('41')
    bekleyen = 120
    act(() => onaySayilariDegisti())
    expect(await screen.findByLabelText('120 belge onay bekliyor')).toHaveTextContent('99+')
    bekleyen = 0
    act(() => onaySayilariDegisti())
    await waitFor(() => expect(screen.queryByLabelText(/belge onay bekliyor/)).toBeNull())
  })

  it('pano kapalıyken sayı istenmez, rozet yok', async () => {
    const sahte = sahteFetch([{ yol: '/api/onay/sayilar', govde: SAYILAR }])
    oturumluCiz(<Kabuk />, KAPALI)
    expect(await screen.findByRole('link', { name: 'Onay kuyruğu' })).toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/api/onay/sayilar'))).toBe(false)
    expect(screen.queryByLabelText(/belge onay bekliyor/)).toBeNull()
  })

  it('karar verilince onay sayfası duyurur', async () => {
    const dinleyici = vi.fn()
    window.addEventListener(ONAY_SAYILARI_DEGISTI, dinleyici)
    try {
      sahteFetch(kurallar(OGE))
      onayCiz()
      await userEvent.click(await screen.findByRole('button', { name: 'Onayla' }))
      await waitFor(() => expect(dinleyici).toHaveBeenCalledOnce())
    } finally {
      window.removeEventListener(ONAY_SAYILARI_DEGISTI, dinleyici)
    }
  })
})

describe('onay ekranının özeti', () => {
  it('pano açıkken KDV ve vade; vadesiz faturada "Yok"', async () => {
    sahteFetch(kurallar({ ...OGE, kdv: '2472.00', vade: '2026-12-03' }))
    const { unmount } = onayCiz()
    await screen.findByText('KDV', { selector: 'dt' })
    expect(ozetDegeri('KDV')).toHaveTextContent('2.472,00 ₺')
    expect(ozetDegeri('Vade')).toHaveTextContent('03.12.2026')
    unmount()
    sahteFetch(kurallar({ ...OGE, kdv: '2472.00', vade: null }))
    onayCiz()
    await screen.findByText('Vade', { selector: 'dt' })
    expect(ozetDegeri('Vade')).toHaveTextContent('Yok')
  })

  it('sunucu alanları göndermezse (pano kapalı) satırlar yok', async () => {
    sahteFetch(kurallar(OGE))
    onayCiz(KAPALI)
    await screen.findByText('Tutar', { selector: 'dt' })
    expect(screen.queryByText('KDV', { selector: 'dt' })).toBeNull()
    expect(screen.queryByText('Vade', { selector: 'dt' })).toBeNull()
  })
})

describe('belge araçları', () => {
  afterEach(() => {
    for (const ad of ['fullscreenEnabled', 'fullscreenElement', 'exitFullscreen'] as const) Reflect.deleteProperty(document, ad)
    Reflect.deleteProperty(HTMLElement.prototype, 'requestFullscreen')
  })

  it('büyüt / küçült %50–%200 arasında, GİB çerçevesine uygulanır; orana basınca gerçek boyut', async () => {
    localStorage.setItem('constat.belgeGorunumu', 'gib')
    sahteFetch(kurallar(OGE))
    onayCiz()
    const a = await araclar()
    const cerceve = await screen.findByTitle('GİB görünümü')
    expect(cerceve.style.transform).toBe('scale(1)')
    await userEvent.click(a.getByRole('button', { name: 'Büyüt' }))
    expect(a.getByTitle('Gerçek boyut')).toHaveTextContent('%110')
    expect(cerceve.style.transform).toBe('scale(1.1)')
    while (!a.getByRole('button', { name: 'Büyüt' }).hasAttribute('disabled')) await userEvent.click(a.getByRole('button', { name: 'Büyüt' }))
    expect(a.getByTitle('Gerçek boyut')).toHaveTextContent('%200')
    await userEvent.click(a.getByTitle('Gerçek boyut'))
    expect(a.getByTitle('Gerçek boyut')).toHaveTextContent('%100')
    while (!a.getByRole('button', { name: 'Küçült' }).hasAttribute('disabled')) await userEvent.click(a.getByRole('button', { name: 'Küçült' }))
    expect(a.getByTitle('Gerçek boyut')).toHaveTextContent('%50')
    expect(cerceve.style.transform).toBe('scale(0.5)')
  })

  it('yazdır: yalnız belge alanı basılır, sınıf yazdırma bitince kalkar', async () => {
    const yazdir = vi.fn(() => expect(document.body).toHaveClass('yazdir-belge'))
    vi.stubGlobal('print', yazdir)
    sahteFetch(kurallar(OGE))
    onayCiz()
    await userEvent.click((await araclar()).getByRole('button', { name: 'Yazdır' }))
    expect(yazdir).toHaveBeenCalledOnce()
    expect(screen.getByRole('region', { name: 'Belge görünümü' }).querySelector('[data-yazdir]')).toHaveTextContent('Piliç yemi')
    act(() => { window.dispatchEvent(new Event('afterprint')) })
    expect(document.body).not.toHaveClass('yazdir-belge')
  })

  it('tam ekran bölmenin kendisini açar; tarayıcı bildirince düğme "Tam ekrandan çık" olur ve çıkar', async () => {
    Object.defineProperty(document, 'fullscreenEnabled', { configurable: true, value: true })
    const ac = vi.fn(() => Promise.resolve())
    const cik = vi.fn(() => Promise.resolve())
    Object.defineProperty(HTMLElement.prototype, 'requestFullscreen', { configurable: true, value: ac })
    Object.defineProperty(document, 'exitFullscreen', { configurable: true, value: cik })
    sahteFetch(kurallar(OGE))
    onayCiz()
    const bolme = await screen.findByRole('region', { name: 'Belge görünümü' })
    await userEvent.click((await araclar()).getByRole('button', { name: 'Tam ekran' }))
    expect(ac).toHaveBeenCalledOnce()
    expect(ac.mock.contexts[0]).toBe(bolme)
    Object.defineProperty(document, 'fullscreenElement', { configurable: true, value: bolme })
    act(() => { document.dispatchEvent(new Event('fullscreenchange')) })
    await userEvent.click(within(bolme).getByRole('button', { name: 'Tam ekrandan çık' }))
    expect(cik).toHaveBeenCalledOnce()
  })

  it('pano kapalıyken araç yok', async () => {
    sahteFetch(kurallar(OGE))
    onayCiz(KAPALI)
    await screen.findByText('Piliç yemi')
    expect(screen.queryByRole('group', { name: 'Belge araçları' })).toBeNull()
  })
})
