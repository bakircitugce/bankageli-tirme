/** Mükellef kartı: etiket, mizan düzeni (bulgular sözlükten, banka tablosu), düzen yokken mesaj, araç ekleme. */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { DONEM_KURALLARI, ESLESME_KURALI, YONETICI_OTURUMU, oturumluCiz, sahteFetch } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: '46.32.01', defter_tipi: 'bilanco', program: 'Luca', notlar: '',
  duzen_var: true, duzen_yuklendi: '2026-11-04T01:00:00Z', kayit_sayisi: 703, tutuyor: true, maliyet_secenegi: '7A', arac_sayisi: 0,
  etiket: { nace_kodu: '46.32.01', nace_tanim: 'Kümes hayvanı eti toptan', meslek_kodu: 'D.23', meslek_tanim: 'Tavukçuluk', sektor_kodu: 'D', sektor_tanim: 'GIDA, TARIM' },
  kimlik_turu: 'vkn', araclar: [],
}
const DUZEN = {
  kaynak_dosya: 'mizan.xlsx', isletme: 'ÖRNEK', donem: '01/01/2026 - 31/12/2026', baslangic: '2026-01-01', bitis: '2026-12-31',
  maliyet_secenegi: '7A', kayit_sayisi: 703, tutuyor: true, yuklendi: '2026-11-04T01:00:00Z',
  cozum: {
    isletme: 'ÖRNEK', donem: '', kayit_sayisi: 703, yaprak_sayisi: 559, kademeler: { sinif: 7, grup: 29, hesap: 55, alt1: 93, alt2: 519 },
    toplamlar: { borc: '10.00', alacak: '10.00', fark: '0.00', tutuyor: true, yollar_tutarli: true },
    cari_gruplama: { '120': { gruplama: 'harf', grup_sayisi: 15, cari_sayisi: 239 }, '320': { gruplama: 'harf', grup_sayisi: 14, cari_sayisi: 99 } },
    maliyet_secenegi: '7A',
    bankalar: [{ kod: '102.01.002', ad: 'ZİRAAT BANKASI A.Ş - 4242', banka: 'Ziraat Bankası', iban: null, iban_maskeli: null, borc_bakiyesi: '79669.37', alacak_bakiyesi: '0.00' }],
    bulgular: [
      { kod: 'numaralandirma_kirik', seviye: 'uyari', hesap: '120.01', aciklama: 'x', ayrinti: {} },
      { kod: 'pos_bakiyesi', seviye: 'bilgi', hesap: '108.01.001', aciklama: 'y', ayrinti: {} },
      { kod: 'uydurma_kod', seviye: 'bilgi', hesap: null, aciklama: 'z', ayrinti: {} },
    ],
    bulgu_sayilari: { numaralandirma_kirik: 1, pos_bakiyesi: 1 },
  },
}

describe('mükellef kartı', () => {
  it('T-24: yalnız bakiyeli mizanda nedeni ve çaresi; defterden eklenen hesap ve yenilenen öneri söylenir', async () => {
    // Kırılırsa: müşavir mizanın eksik olduğunu ve neyi yüklemesi gerektiğini bilmez; plan değişimi önerileri sessizce değiştirir
    const ozet = { mukellef_id: 'm1', kayit_sayisi: 297, hesap_sayisi: 297, tutuyor: true, maliyet_secenegi: 'yok', bulgu_sayilari: {}, banka_sayisi: 4,
      yalniz_bakiyeli: true, yenilenen_oneri: 2, defterden: 279 }
    sahteFetch([{ yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } }, ESLESME_KURALI, ...DONEM_KURALLARI, { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }, { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } }, { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
      { yontem: 'POST', yol: '/api/mukellefler/m1/mizan', govde: ozet },
      { yol: '/api/mukellefler/m1/duzen', govde: { ...DUZEN, cozum: { ...DUZEN.cozum, defterden: { hesap: 279, kokler: { '120': 183 } },
        bulgular: [{ kod: 'yalniz_bakiyeli_mizan', seviye: 'uyari', hesap: null, aciklama: 'x', ayrinti: { eksik_ust: 15 } }] } } },
      { yol: '/api/mukellefler/m1', govde: KART },
    ])
    oturumluCiz(<MukellefKarti />, undefined, '/mukellefler/m1/ayarlar', '/mukellefler/:id/:sekme?')
    expect(await screen.findByText('Defterden 279 hesap')).toBeInTheDocument()
    expect(screen.getByText('Mizanda yalnız bakiyesi olan hesaplar var: açık mizanı ya da geçmiş defteri yükleyin')).toBeInTheDocument()
    await userEvent.upload(screen.getByLabelText('Excel dosyası seç'), new File([new Uint8Array([80, 75, 3, 4])], 'mizan.xlsx'))
    expect(await screen.findByText('297 hesap okundu, 4 banka hesabı bulundu.')).toBeInTheDocument()
    expect(screen.getByText('Geçmiş defterde görülen 279 hesap plana eklendi.')).toBeInTheDocument()
    expect(screen.getByText('Onay bekleyen 2 öneri güncel planla yeniden üretildi.')).toBeInTheDocument()
    expect(screen.getByText(/Bu mizanda yalnız bakiyesi olan hesaplar var; bakiyesi sıfırlanan hesaplar listede yok\./)).toBeInTheDocument()
  })

  it('T-33: mizan diye verilen yevmiye defterinin reddi sözlükten söylenir', async () => {
    // Kırılırsa: müşavir "Bilinmeyen hata" görür, dosyanın neden yüklenmediğini (defter, mizan değil) bilmez
    sahteFetch([{ yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } }, ESLESME_KURALI, ...DONEM_KURALLARI, { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }, { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } }, { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
      { yontem: 'POST', yol: '/api/mukellefler/m1/mizan', durum: 400, govde: { kod: 'mizan_yevmiye_defteri', mesaj: 'x' } },
      { yol: '/api/mukellefler/m1/duzen', govde: DUZEN }, { yol: '/api/mukellefler/m1', govde: KART },
    ])
    oturumluCiz(<MukellefKarti />, undefined, '/mukellefler/m1/ayarlar', '/mukellefler/:id/:sekme?')
    await screen.findByText('Mizan tutuyor')
    await userEvent.upload(screen.getByLabelText('Excel dosyası seç'), new File([new Uint8Array([80, 75, 3, 4])], 'yevmiye.xlsx'))
    expect(await screen.findByText('Bu dosya bir yevmiye defteri, mizan değil; mizan olarak yüklenmedi.')).toBeInTheDocument()
  })

  it('etiketi, düzeni, bankaları ve bulguları sözlükten gösterir', async () => {
    sahteFetch([{ yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } }, ESLESME_KURALI, ...DONEM_KURALLARI, { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }, { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } }, { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } }, { yol: '/api/mukellefler/m1/duzen', govde: DUZEN }, { yol: '/api/mukellefler/m1', govde: KART }])
    oturumluCiz(<MukellefKarti />, undefined, '/mukellefler/m1', '/mukellefler/:id/:sekme?')
    expect(await screen.findByRole('heading', { level: 1, name: 'Örnek Gıda Ltd.' })).toBeInTheDocument()
    expect(screen.getByText('Tavukçuluk')).toBeInTheDocument()
    expect(screen.queryByText('Mizan tutuyor')).not.toBeInTheDocument() // T-32: düzen Ayarlar sekmesinde
    await userEvent.click(screen.getByRole('link', { name: 'Ayarlar' }))
    expect(await screen.findByText('Mizan tutuyor')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Ayarlar' })).toHaveAttribute('aria-current', 'page')
    expect(screen.getByText('703 hesap')).toBeInTheDocument()
    expect(screen.getByText('239 alıcı · harfle gruplu')).toBeInTheDocument()
    expect(screen.getByText('Ziraat Bankası')).toBeInTheDocument()
    expect(screen.getByText('79.669,37')).toBeInTheDocument()
    expect(screen.getByText('120.01 altında sıra numarası genişliği değişiyor')).toBeInTheDocument()
    expect(screen.getByText('108.01.001: bankaya geçmemiş ya da eşleşmemiş POS tahsilatı')).toBeInTheDocument()
    expect(screen.getByText('Bulgu')).toBeInTheDocument()
    expect(screen.queryByText('z')).not.toBeInTheDocument()
  })

  it('düzen yoksa mizan yüklenmedi der ve araç eklenebilir', async () => {
    sahteFetch([{ yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } }, ESLESME_KURALI, ...DONEM_KURALLARI, { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }, { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } }, { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
      { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
      { yontem: 'POST', yol: '/api/mukellefler/m1/araclar', durum: 201, govde: { id: 'a1', plaka: '34ABC123', tur: 'binek', aciklama: '' } },
      { yol: '/api/mukellefler/m1', govde: { ...KART, duzen_var: false } },
    ])
    oturumluCiz(<MukellefKarti />, undefined, '/mukellefler/m1/ayarlar', '/mukellefler/:id/:sekme?')
    await screen.findByRole('heading', { level: 1, name: 'Örnek Gıda Ltd.' })
    expect(screen.getAllByText('Mizan yüklenmedi').length).toBeGreaterThanOrEqual(1)
    expect(screen.getByText(/Araç kartı yok/)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Araç ekle' }))
    await userEvent.type(screen.getByLabelText('Plaka'), '34 abc 123')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Araç eklendi.')).toBeInTheDocument()
    expect(screen.getByText('34ABC123')).toBeInTheDocument()
    expect(screen.getByText('Binek')).toBeInTheDocument()
  })
  it('T-28: yan faaliyet kodu eklenir, kaydedilir; yenilenen öneri sayısı söylenir; bayrak kapalıyken satır yok', async () => {
    // Kırılırsa: mükellefin yan faaliyeti girilemez (öneri yalnız ana koda bakar) ya da faaliyet değişince öneriler sessizce değişir
    let gonderilen: unknown = null
    const YAZILIM = { kod: '62.01.01', tanim: 'Bilgisayar programlama faaliyetleri', meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }
    const kurallar = [{ yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } }, ESLESME_KURALI, ...DONEM_KURALLARI, { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }, { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } }, { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
      { yol: '/api/mukellefler/m1/duzen', govde: DUZEN }, { yol: /\/api\/nace/, govde: { yuklu: true, kodlar: [YAZILIM] } },
      { yontem: 'POST', yol: '/api/mukellefler/m1/faaliyet', govde: (init: RequestInit | undefined) => {
        gonderilen = JSON.parse(String(init?.body))
        return { ...KART, yan_nace_kodlari: ['62.01.01'], yan_etiketler: [{ ...KART.etiket, nace_kodu: '62.01.01', nace_tanim: YAZILIM.tanim }], yenilenen_oneri: 2 }
      } },
      { yol: '/api/mukellefler/m1', govde: { ...KART, yan_nace_kodlari: [], yan_etiketler: [] } }]
    sahteFetch(kurallar)
    const { unmount } = oturumluCiz(<MukellefKarti />, undefined, '/mukellefler/m1', '/mukellefler/:id/:sekme?')
    await screen.findByRole('heading', { level: 1, name: 'Örnek Gıda Ltd.' })
    expect(screen.getByText('Yan faaliyet')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Faaliyet kodlarını düzenle' }))
    expect(screen.getByText(/mükellefin faaliyet konusundaki alış mal sayılır/)).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Yan faaliyet ekle'), '62.01')
    await userEvent.click(await screen.findByRole('option', { name: /Bilgisayar programlama faaliyetleri/ }))
    expect(screen.getByRole('button', { name: '62.01.01 kodunu kaldır' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Faaliyet kodları kaydedildi; onay bekleyen 2 öneri yeni bilgiyle yeniden üretildi.')).toBeInTheDocument()
    expect(gonderilen).toEqual({ nace_kodu: '46.32.01', yan_nace_kodlari: ['62.01.01'] })
    expect(screen.getByText(/Bilgisayar programlama faaliyetleri/)).toBeInTheDocument()
    unmount()
    sahteFetch(kurallar)
    oturumluCiz(<MukellefKarti />, { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, sektor_siniflandirma: false } }, '/mukellefler/m1', '/mukellefler/:id/:sekme?')
    await screen.findByRole('heading', { level: 1, name: 'Örnek Gıda Ltd.' })
    expect(screen.queryByText('Yan faaliyet')).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Faaliyet kodlarını düzenle' })).not.toBeInTheDocument()
  })
})
