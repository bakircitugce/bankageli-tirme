/**
 * Geçmiş yevmiye defteri bölümü (T-20, mükellef kartı): özet sunucudan; yükleme sonucu sayılarla, tutmayan fişler satırıyla söylenir
 * ve özet yenilenir; aynı defter ikinci kez "değişen bir şey yok"; okunamayan dosyada sözlük metni, nedeni ve satırı; özellik
 * kapalıyken bölüm de istek de yok; öneri nedeni (cari geçmişten) tarih ekran dilinde. T-22: alış hesabı öğrenimi — açıklama yalnız
 * özellik açıkken, sonuçta ve özette sayılar, mükerrer yüklemede tamamlanan alış izleri; öneri nedeni (geçmiş alış hesabı).
 * T-26 b: sunucu "tevkifat_izi" gönderirse tevkifatlı fişlerden öğrenilen tevkifat hesapları söylenir; mükerrerde tamamlandıysa "değişen
 * bir şey yok" denmez. Kırılırsa: tutmayan fiş görünmez, mükerrer yükleme "öğrenildi" der ya da kapalı özelliğin düğmesi kalır.
 */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { DefterOzeti, DefterYuklemeSonucu } from '../src/api/defter'
import { yerTutucular } from '../src/bilesenler/oneri/OneriParcalari'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { DONEM_KURALLARI, ESLESME_KURALI, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const BOS_OZET: DefterOzeti = { cari_hesap: 0, metin: 0, donem_basi: null, donem_sonu: null, yukleme_sayisi: 0, son_yukleme: null }
const DOLU_OZET: DefterOzeti = {
  cari_hesap: 2, metin: 3, donem_basi: '2026-09-03', donem_sonu: '2026-09-26', yukleme_sayisi: 1,
  son_yukleme: { id: 'y1', kaynak_dosya: 'yevmiye_eylul.xlsx', donem_basi: '2026-09-03', donem_sonu: '2026-09-26', fis_sayisi: 4, tutmayan_fis: 1, cari_hesap: 2, metin: 3, yuklendi: '2026-11-18T10:00:00Z' },
}
const SONUC: DefterYuklemeSonucu = {
  mukerrer: false, fis: 4, tutmayan_fis: 1, tutmayanlar: [{ madde: 4, fis_no: 4, tarih: '2026-09-26', satir: 45, sorunlar: ['toplam_tutmuyor', 'denge_yok'] }],
  donem_basi: '2026-09-03', donem_sonu: '2026-09-26', cari_hesap: 2, metin: 3, yeni_metin: 3, yenilenen_oneri: 0, ozet: DOLU_OZET,
}
const kurallar = (ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/mukellefler/m1/defter/ozet', govde: BOS_OZET },
  ESLESME_KURALI,
  ...DONEM_KURALLARI,
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } },
  { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
  { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1', govde: KART },
]
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<MukellefKarti />, oturum, '/mukellefler/m1/ayarlar', '/mukellefler/:id/:sekme?')
const xlsx = () => new File([new Uint8Array([80, 75, 3, 4])], 'yevmiye_eylul.xlsx', { type: 'application/octet-stream' })

describe('geçmiş yevmiye defteri', () => {
  it('T-24: plan defterle tamamlanınca ve bekleyen öneriler yenilenince söylenir; mizan yokken saklandığı söylenir', async () => {
    // Kırılırsa: müşavir defterin plana hesap eklediğini ve onay kuyruğundaki önerilerin değiştiğini bilmez
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter',
      govde: { ...SONUC, yenilenen_oneri: 3, plan: { mizan_var: true, defterden: 279, kokler: { '120': 183 } } } }]))
    ciz()
    await userEvent.upload(await screen.findByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('Defterde görülüp mizanda olmayan 279 hesap plana eklendi.')).toBeInTheDocument()
    expect(screen.getByText('Onay bekleyen 3 öneri yeniden üretildi.')).toBeInTheDocument()
  })

  it('T-24: mizan yokken defterin hesapları saklanır; mükerrer yüklemede de plan satırı', async () => {
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter',
      govde: { ...SONUC, mukerrer: true, yeni_metin: 0, plan: { mizan_var: false, defterden: 0, kokler: {} } } }]))
    ciz()
    await userEvent.upload(await screen.findByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('Bu defter daha önce yüklenmişti; değişen bir şey yok.')).toBeInTheDocument()
    expect(screen.getByText('Defterdeki hesaplar saklandı; mizan yüklenince plana eklenecek.')).toBeInTheDocument()
    expect(screen.queryByText(/öneri yeniden üretildi/)).toBeNull()
  })

  it('yükleme sonucu ve tutmayan fiş söylenir, özet yenilenir', async () => {
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter', govde: SONUC }]))
    ciz()
    expect(await screen.findByText('Geçmiş yevmiye defteri')).toBeInTheDocument()
    expect(await screen.findByText('Henüz defter yüklenmedi.')).toBeInTheDocument()
    await userEvent.upload(screen.getByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('4 fiş okundu: 2 cari hesabından 3 açıklama öğrenildi (3 yeni).')).toBeInTheDocument()
    expect(screen.getByText('1 fiş tutmadı (borç ≠ alacak) ve öğrenmeye alınmadı: fiş 4 (satır 45)')).toBeInTheDocument()
    expect(screen.getByText('03.09.2026 – 26.09.2026')).toBeInTheDocument()
    expect(screen.getByText('yevmiye_eylul.xlsx')).toBeInTheDocument()
    expect(screen.getByText('18.11.2026 · 4 fiş')).toBeInTheDocument()
    expect(screen.queryByText('Henüz defter yüklenmedi.')).toBeNull()
  })

  it('aynı defter ikinci kez: değişen bir şey yok', async () => {
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter', govde: { ...SONUC, mukerrer: true, yeni_metin: 0 } },
      { yol: '/api/mukellefler/m1/defter/ozet', govde: DOLU_OZET }]))
    ciz()
    expect(await screen.findByText('yevmiye_eylul.xlsx')).toBeInTheDocument()
    await userEvent.upload(screen.getByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('Bu defter daha önce yüklenmişti; değişen bir şey yok.')).toBeInTheDocument()
    expect(screen.queryByText(/açıklama öğrenildi/)).toBeNull()
  })

  it('okunamayan dosyada sözlük metni, nedeni ve satırı', async () => {
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter', durum: 400,
      govde: { kod: 'defter_okunamadi', mesaj: 'sayı hücresinde kuruştan küçük hane var', neden: 'tutar', satir: 17, dosya: 'x.xlsx' } }]))
    ciz()
    await screen.findByText('Henüz defter yüklenmedi.')
    await userEvent.upload(screen.getByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('Dosya yevmiye defteri olarak okunamadı.')).toBeInTheDocument()
    expect(screen.getByText(/kuruştan küçük hane var.*satır 17/)).toBeInTheDocument()
  })

  it('özellik kapalıyken bölüm çizilmez, istek gitmez', async () => {
    const f = sahteFetch(kurallar())
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, defter_ice_aktarma: false } })
    expect(await screen.findByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.queryByText('Geçmiş yevmiye defteri')).toBeNull()
    expect(f.mock.calls.some(([u]) => String(u).includes('/defter'))).toBe(false)
  })

  it('öneri nedeni: cari geçmişten, tarih ve benzerlik ekran dilinde', () => {
    const ayrinti = { hesap: '320.03.001', ad: 'CAN AMBALAJ', metin: 'YILDIZ YEM SAN', benzerlik: '0.60', tarih: '2026-09-03' }
    expect(cevir(tr, 'oneri.neden.cari_gecmis', yerTutucular(ayrinti, 'tr'))).toBe('Karşı taraf geçmiş defterden tanındı: 320.03.001 CAN AMBALAJ (açıklama “YILDIZ YEM SAN”, son kayıt 03.09.2026)')
    expect(cevir(en, 'oneri.neden.cari_gecmis_benzer', yerTutucular(ayrinti, 'en'))).toBe(
      'A similar description exists in the past ledger: 320.03.001 CAN AMBALAJ (description “YILDIZ YEM SAN”, similarity %60, last entry 2026-09-03)')
  })

  it('alış hesabı: açıklama, sonuç ve özette sayılar; özellik kapalıyken söylenmez', async () => {
    const alisli: DefterOzeti = { ...DOLU_OZET, alis: { fis: 12, satici: 3, hesabi_belli: 2 } }
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter', govde: { ...SONUC, alis: { fis: 12, satici: 3, yeni_fis: 12 }, ozet: alisli } }]))
    ciz()
    expect(await screen.findByText(/Alışların hangi hesaba yazıldığını da öğrenir/)).toBeInTheDocument()
    await userEvent.upload(screen.getByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('12 alış fişinden 3 satıcının alış hesabı öğrenildi (12 yeni).')).toBeInTheDocument()
    expect(screen.getByText('Alış hesabı belli')).toBeInTheDocument()
    expect(screen.getByText('3 satıcının 12 alış fişinden')).toBeInTheDocument()
  })

  it('özellik kapalıyken alış açıklaması yok', async () => {
    sahteFetch(kurallar())
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, alis_hesap_gecmisi: false } })
    expect(await screen.findByText('Henüz defter yüklenmedi.')).toBeInTheDocument()
    expect(screen.queryByText(/Alışların hangi hesaba/)).toBeNull()
    expect(screen.queryByText('Alış hesabı belli')).toBeNull()
  })

  it('mükerrer yüklemede tamamlanan alış izleri söylenir', async () => {
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter', govde: { ...SONUC, mukerrer: true, yeni_metin: 0, alis: { fis: 12, satici: 3, yeni_fis: 12 } } },
      { yol: '/api/mukellefler/m1/defter/ozet', govde: DOLU_OZET }]))
    ciz()
    expect(await screen.findByText('yevmiye_eylul.xlsx')).toBeInTheDocument()
    await userEvent.upload(screen.getByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('Bu defter daha önce yüklenmişti; alış hesapları tamamlandı (12 alış fişi).')).toBeInTheDocument()
    expect(screen.queryByText(/değişen bir şey yok/)).toBeNull()
  })

  it('T-26 b: tevkifatlı fişlerden öğrenilen tevkifat hesapları söylenir; alan yoksa satır yok', async () => {
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter', govde: { ...SONUC, tevkifat_izi: { fis: 19, iz: 37, yeni: 37 } } }]))
    ciz()
    await screen.findByText('Henüz defter yüklenmedi.')
    await userEvent.upload(screen.getByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('19 tevkifatlı fişten tevkifat hesapları öğrenildi (37 yeni).')).toBeInTheDocument()
  })

  it('T-26 b: mükerrer yüklemede tamamlanan tevkifat izleri söylenir', async () => {
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/mukellefler/m1/defter', govde: { ...SONUC, mukerrer: true, yeni_metin: 0, tevkifat_izi: { fis: 19, iz: 37, yeni: 37 } } },
      { yol: '/api/mukellefler/m1/defter/ozet', govde: DOLU_OZET }]))
    ciz()
    expect(await screen.findByText('yevmiye_eylul.xlsx')).toBeInTheDocument()
    await userEvent.upload(screen.getByLabelText('Yevmiye defteri seç (.xlsx)'), xlsx())
    expect(await screen.findByText('Bu defter daha önce yüklenmişti; tevkifat hesapları tamamlandı (37 yeni).')).toBeInTheDocument()
    expect(screen.queryByText(/değişen bir şey yok/)).toBeNull()
  })

  it('öneri nedeni: satıcının geçmiş alış hesabı', () => {
    const ayrinti = { hesap: '153.01.001', ad: 'TİCARİ MAL A', fis: 4, toplam: 5 }
    expect(cevir(tr, 'oneri.neden.hesap_gecmis', yerTutucular(ayrinti, 'tr'))).toBe('Bu satıcıdan alışlar geçmiş defterde 153.01.001 TİCARİ MAL A hesabına yazılmış (5 fişten 4 tanesi)')
    expect(cevir(en, 'oneri.neden.hesap_gecmis_zayif', yerTutucular(ayrinti, 'en'))).toBe(
      'Past purchases from this supplier were mostly posted to 153.01.001 TİCARİ MAL A (4 of 5 vouchers); the history is short or mixed, check it')
    expect(cevir(tr, 'oneri.kaynakAd.gecmis', {})).toBe('Geçmiş defterden')
  })
})
