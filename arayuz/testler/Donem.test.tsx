/**
 * Mükellef kartında dönem kilidi ve onaylanan kayıtlar (T-17): ay kapatma bekleyen belgeyi sayıyla sorar, "yine de kapat"
 * onaylanınca gider; yönetici son kapanan ayı gerekçeyle açar, personel açamaz; olaylar listelenir. Kayıtlar durum rozetleriyle;
 * ters kayıt formu gerekçe ister, sunucuya gider, sonuç söylenir, liste yenilenir; ters kayda ve ters çevrilmişe düğme yok.
 * Özellik kapalıyken bölümler de istekler de yok. Kırılırsa: ay habersiz kapanır, personel dönemi açar ya da kayıt ikinci kez ters çevrilir.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { DonemDurumu } from '../src/api/donem'
import type { Kayit } from '../src/api/onay'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { BOS_AKTARIM, BOS_DONEM, ESLESME_KURALI, oturumluCiz, PERSONEL_OTURUMU, sahteFetch, YONETICI_OTURUMU, type FetchKurali, BOS_YEVMIYE } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const KAPALI: DonemDurumu = {
  ...BOS_DONEM, kapanmis_ay: '2026-08', kapali_ayda_bekleyen: 2,
  olaylar: [{ islem: 'kapat', onceki_ay: null, yeni_ay: '2026-08', kim: 'tugce', gerekce: '', zaman: '2026-11-18T09:00:00Z' }],
}
const SATIRLAR = [
  { hesap_kodu: '153.01.001', hesap_adi: 'TİCARİ MAL A', borc: '1000.00', alacak: '0.00' },
  { hesap_kodu: '320.01.001', hesap_adi: 'ARI YEM SAN. LTD.', borc: '0.00', alacak: '1000.00' },
]
const K1: Kayit = {
  id: 'k1', mukellef_id: 'm1', belge_id: 'b1', karar: 'onay', satirlar: SATIRLAR, onaylayan: 'tugce', olusturuldu: '2026-11-18T10:00:00Z', aktarim_durumu: 'bekliyor',
  numara: 'ABC2026000000001', yon: 'gelen', tarih: '2026-08-12', karsi_taraf_unvan: 'Arı Yem Ltd.', odenecek: '1000.00', fis_tarihi: '2026-08-12', kdv_donemi: '2026-08',
  tur: 'olagan', asil_kayit_id: null, durum: 'gecerli', ters_ceviren: '', ters_cevrilme: null, gerekce: '', kdv_duzeltmesi: false,
}
const K2: Kayit = { ...K1, id: 'k2', numara: 'ABC2026000000002', durum: 'ters_cevrildi', ters_ceviren: 'tugce' }
const K3: Kayit = { ...K2, id: 'k3', tur: 'ters', durum: 'gecerli', asil_kayit_id: 'k2', gerekce: 'Yanlış hesap', kdv_duzeltmesi: true, kdv_donemi: null }

const kurallar = (ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/mukellefler/m1/donem', govde: BOS_DONEM },
  { yol: '/api/onay/kayitlar', govde: { kayitlar: [] } },
  { yol: '/api/mukellefler/m1/aktarim', govde: BOS_AKTARIM },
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

describe('dönem kilidi', () => {
  it('kapatma bekleyeni sorar, onaylanınca gider; yönetici son ayı gerekçeyle açar', async () => {
    const kapatmalar: unknown[] = []
    let acma: unknown = null
    let sunucu: DonemDurumu = BOS_DONEM // sunucudaki güncel dönem: yazan istek değiştirir, bölüm her değişiklikten sonra yeniden okur
    sahteFetch(kurallar([
      { yol: '/api/mukellefler/m1/donem', govde: () => sunucu },
      { yontem: 'POST', yol: '/api/mukellefler/m1/donem/kapat', durum: (init) => (String(init?.body).includes('"bekleyenle":true') ? 200 : 409), govde: (init: RequestInit | undefined) => {
        const g = JSON.parse(String(init?.body)) as { bekleyenle: boolean }
        kapatmalar.push(g)
        if (!g.bekleyenle) return { kod: 'donemde_bekleyen_var', mesaj: '', sayi: 2 }
        sunucu = KAPALI
        return sunucu
      } },
      { yontem: 'POST', yol: '/api/mukellefler/m1/donem/ac', govde: (init: RequestInit | undefined) => {
        acma = JSON.parse(String(init?.body))
        sunucu = { ...KAPALI, kapanmis_ay: '2026-07' }
        return sunucu
      } },
    ]))
    ciz()
    expect(await screen.findByText('Henüz kapatılmış ay yok.')).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Kapatılacak ay'), '2026-08')
    await userEvent.click(screen.getByRole('button', { name: 'Ayı kapat' }))
    expect(await screen.findByText(/Ağustos 2026 ve öncesine düşen 2 belge onay bekliyor/)).toBeInTheDocument()
    expect(screen.queryByText(/KDV’si beyan edilmiş son ay/)).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Yine de kapat' }))
    expect(await screen.findByText('KDV’si beyan edilmiş son ay: Ağustos 2026')).toBeInTheDocument()
    expect(kapatmalar).toEqual([{ ay: '2026-08', bekleyenle: false }, { ay: '2026-08', bekleyenle: true }])
    expect(screen.getByText('Ağustos 2026 kapatıldı.')).toBeInTheDocument()
    expect(screen.getByText(/Ağustos 2026 kapatıldı · tugce · 18\.11\.2026/)).toBeInTheDocument()
    expect(screen.getByLabelText('Kapatılacak ay')).toHaveValue('2026-09')
    const ac = screen.getByRole('button', { name: 'Ağustos 2026 ayını aç' })
    expect(ac).toBeDisabled()
    await userEvent.type(screen.getByLabelText('Açma gerekçesi (yönetici)'), 'Beyan düzeltilecek')
    await userEvent.click(ac)
    await waitFor(() => expect(acma).toEqual({ gerekce: 'Beyan düzeltilecek' }))
    expect(await screen.findByText('Ağustos 2026 yeniden açıldı.')).toBeInTheDocument()
  })

  it('personel son ayı açamaz', async () => {
    sahteFetch(kurallar([{ yol: '/api/mukellefler/m1/donem', govde: KAPALI }]))
    ciz(PERSONEL_OTURUMU)
    expect(await screen.findByText('KDV’si beyan edilmiş son ay: Ağustos 2026')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /ayını aç/ })).toBeNull()
  })

  it('kayıtlar rozetlerle; ters kayıt gerekçeyle gider, sonuç söylenir, liste yenilenir', async () => {
    let istek: unknown = null
    let listeIstegi = 0
    sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/onay/kayitlar/k1/ters', govde: (init: RequestInit | undefined) => {
        istek = JSON.parse(String(init?.body))
        return { ters_kayit_id: 'k4', asil_kayit_id: 'k1', fis_tarihi: '2026-11-18', kdv_donemi: '2026-08', kdv_duzeltmesi: false, oneri_id: 'o9' }
      } },
      { yol: '/api/onay/kayitlar', govde: () => { listeIstegi += 1; return { kayitlar: [K1, K2, K3] } } },
    ]))
    ciz()
    const tablo = (await screen.findByText('ABC2026000000001')).closest('table') as HTMLElement
    expect(within(tablo).getByText('Geçerli')).toBeInTheDocument()
    expect(within(tablo).getByText('Ters çevrildi')).toBeInTheDocument()
    expect(within(tablo).getAllByText('Ters kayıt')).toHaveLength(2) // ters kaydın rozeti + geçerli kaydın düğmesi
    expect(within(tablo).getByText('KDV düzeltmesi')).toBeInTheDocument()
    expect(within(tablo).getByText('Gerekçe: Yanlış hesap')).toBeInTheDocument()
    expect(within(tablo).getAllByText('1.000,00')).toHaveLength(3)
    expect(within(tablo).getAllByRole('button', { name: /^Ters kayıt ABC/ })).toHaveLength(1)
    await userEvent.click(within(tablo).getByRole('button', { name: 'Ters kayıt ABC2026000000001' }))
    const yaz = screen.getByRole('button', { name: 'Ters kaydı yaz' })
    expect(yaz).toBeDisabled()
    await userEvent.type(screen.getByLabelText('Gerekçe'), 'Yanlış gider hesabı')
    await userEvent.click(yaz)
    expect(await screen.findByText('Ters kayıt yazıldı (fiş tarihi 18.11.2026). Belge yeniden onay kuyruğunda.')).toBeInTheDocument()
    expect(istek).toEqual({ gerekce: 'Yanlış gider hesabı', yeniden_onaya: true })
    await waitFor(() => expect(listeIstegi).toBeGreaterThanOrEqual(2))
  })

  it('özellik kapalıyken bölümler ve istekler yok', async () => {
    const f = sahteFetch(kurallar())
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, kayit_donemi: false } })
    expect(await screen.findByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.queryByText('Dönem ve KDV beyanı')).toBeNull()
    expect(screen.queryByText('Onaylanan kayıtlar')).toBeNull()
    expect(f.mock.calls.some(([u]) => String(u).includes('/donem') || String(u).includes('/api/onay/kayitlar'))).toBe(false)
  })
})
