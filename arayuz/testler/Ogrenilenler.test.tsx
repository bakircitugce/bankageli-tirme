/**
 * T-35 deneme: mükellef sayfasının Öğrenilenler sekmesi. Bayrak açıkken sekme Defterler ile Ayarlar arasında çıkar ve kayıt kuralları
 * Ayarlar'dan buraya taşınır; kapalıyken sekme yok, kurallar Ayarlar'da kalır (kural 8). Bölümler yalnız sunucu gönderdiyse çizilir (özellik
 * kapalıysa alan yok); her satır nereden öğrenildiğini söyler (hesap adından / geçmiş defterden / onayınızdan / düzeltmenizden); boş bölüm
 * "Henüz öğrenilen yok" der. Kırılırsa: müşavir programın neyi nereden öğrendiğini göremez, kapalı özelliğin bölümü sızar ya da kurallar
 * iki sekmede birden çıkar.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Ogrenilenler from '../src/bilesenler/ogrenilen/Ogrenilenler'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { BOS_ESLESMELER, DONEM_KURALLARI, YONETICI_OTURUMU, oturumluCiz, sahteFetch, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: '46.32.01', defter_tipi: 'bilanco', program: 'Luca', notlar: '',
  duzen_var: false, duzen_yuklendi: null, kayit_sayisi: 0, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: '46.32.01', nace_tanim: 'Kümes hayvanı eti toptan', meslek_kodu: 'D.23', meslek_tanim: 'Tavukçuluk', sektor_kodu: 'D', sektor_tanim: 'GIDA, TARIM' },
  kimlik_turu: 'vkn', araclar: [], yan_nace_kodlari: [], yan_etiketler: [],
}
const DOLU = {
  cariler: [
    { karsi_taraf_kimlik: '1234567890', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', kok: '320', hesap_kodu: '320.01.001', hesap_adi: 'YILDIZ YEM', kaynak: 'duzeltme', guncellendi: '2026-11-20T10:00:00+03:00' },
    { karsi_taraf_kimlik: '9876543210', karsi_taraf_unvan: null, kok: '120', hesap_kodu: '120.01.004', hesap_adi: 'DENİZ MARKET', kaynak: 'onay', guncellendi: '2026-11-21T10:00:00+03:00' },
  ],
  tevkifat: [
    { rol: 'kesinti', anahtar: '50', etiket: '', hesap_kodu: '360.01.005', hesap_adi: 'TEVKİF EDİLEN KDV 5/10', kaynak: 'ad', ikili: false },
    { rol: 'sorumlu', anahtar: '20', etiket: '', hesap_kodu: '191.01.003', hesap_adi: 'İNDİRİLECEK KDV', kaynak: 'onay', ikili: false },
    { rol: 'matrah', anahtar: '627', etiket: 'Temizlik hizmeti', hesap_kodu: '770.01.020', hesap_adi: 'TEMİZLİK GİDERLERİ', kaynak: 'defter', ikili: false },
  ],
  vergi: [
    { tur: '4071', tur_adi: 'Elektrik ve havagazı tüketim vergisi', hesap_kodu: '770.01.007', hesap_adi: 'ELEKTRİK GİDERLERİ', ana: false, kaynak: 'onay' },
    { tur: '0075', tur_adi: 'Belediye ilan reklam vergisi', hesap_kodu: '', hesap_adi: '', ana: true, kaynak: 'onay' },
  ],
  banka: { kararlar: [{ metin: 'sgk prim odemesi', hesap_kodu: '361.01.001', hesap_adi: 'ÖDENECEK SGK PRİMLERİ' }], karar_sayisi: 140, defter_kalibi: 12 },
}
const bolum = (baslik: string) => within(screen.getByRole('heading', { name: baslik }).closest('section') as HTMLElement)

describe('Öğrenilenler bölümleri', () => {
  it('her satır nereden öğrenildiğini söyler; tevkifatın rolü, verginin ana satırı ve banka kalıplarının sayısı yazar', async () => {
    const sahte = sahteFetch([{ yol: '/api/mukellefler/m1/ogrenilenler', govde: DOLU }])
    oturumluCiz(<Ogrenilenler mukellefId="m1" />)
    expect(await screen.findByRole('heading', { name: 'Cari eşlemeleri' })).toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u) === '/api/mukellefler/m1/ogrenilenler')).toBe(true)

    const cari = bolum('Cari eşlemeleri')
    const yildiz = cari.getByText('Yıldız Yem San. A.Ş.').closest('li') as HTMLElement
    expect(within(yildiz).getByText('320.01.001')).toBeInTheDocument()
    expect(within(yildiz).getByText('Düzeltmenizden')).toBeInTheDocument()
    const unvansiz = cari.getByText('9876543210').closest('li') as HTMLElement // unvan bilinmiyorsa kimlik numarası görünür
    expect(within(unvansiz).getByText('Onayınızdan')).toBeInTheDocument()

    const tevkifat = bolum('Tevkifat hesapları')
    expect(within(tevkifat.getByText('Tevkifat kesintisi 5/10').closest('li') as HTMLElement).getByText('Hesap adından')).toBeInTheDocument()
    expect(within(tevkifat.getByText('Sorumlu sıfatıyla KDV %20').closest('li') as HTMLElement).getByText('Onayınızdan')).toBeInTheDocument()
    const matrah = tevkifat.getByText('Matrah: Temizlik hizmeti (627)').closest('li') as HTMLElement
    expect(within(matrah).getByText('770.01.020')).toBeInTheDocument()
    expect(within(matrah).getByText('Geçmiş defterden')).toBeInTheDocument()

    const vergi = bolum('KDV dışı vergi hesapları')
    expect(within(vergi.getByText('Elektrik ve havagazı tüketim vergisi').closest('li') as HTMLElement).getByText('770.01.007')).toBeInTheDocument()
    expect(within(vergi.getByText('Belediye ilan reklam vergisi').closest('li') as HTMLElement).getByText('Ana satıra katılır')).toBeInTheDocument()

    const banka = bolum('Banka açıklamaları')
    expect(within(banka.getByText('sgk prim odemesi').closest('li') as HTMLElement).getByText('361.01.001')).toBeInTheDocument()
    expect(banka.getByText('İlk 1 kalıp gösteriliyor (toplam 140).')).toBeInTheDocument()
    expect(banka.getByText('Geçmiş defterden de 12 açıklama kalıbı öğrenildi.')).toBeInTheDocument()
  })

  it('boş bölüm "Henüz öğrenilen yok" der; sunucunun göndermediği bölüm (özellik kapalı) çizilmez', async () => {
    sahteFetch([{ yol: '/api/mukellefler/m1/ogrenilenler', govde: { cariler: [], banka: { kararlar: [], karar_sayisi: 0, defter_kalibi: 0 } } }])
    oturumluCiz(<Ogrenilenler mukellefId="m1" />)
    expect(await screen.findByRole('heading', { name: 'Cari eşlemeleri' })).toBeInTheDocument()
    expect(bolum('Cari eşlemeleri').getByText('Henüz öğrenilen yok.')).toBeInTheDocument()
    expect(bolum('Banka açıklamaları').getByText('Henüz öğrenilen yok.')).toBeInTheDocument()
    expect(bolum('Banka açıklamaları').queryByText(/kalıp gösteriliyor|açıklama kalıbı öğrenildi/)).not.toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Tevkifat hesapları' })).not.toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'KDV dışı vergi hesapları' })).not.toBeInTheDocument()
  })

  it('sunucu hata verirse sözlükteki hata cümlesi görünür', async () => {
    sahteFetch([{ yol: '/api/mukellefler/m1/ogrenilenler', durum: 404, govde: { kod: 'bulunamadi', mesaj: '' } }])
    oturumluCiz(<Ogrenilenler mukellefId="m1" />)
    expect(await screen.findByText('İstenen kayıt bulunamadı.')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Cari eşlemeleri' })).not.toBeInTheDocument()
  })
})

const KART_KURALLARI: FetchKurali[] = [
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } }, ...DONEM_KURALLARI,
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }, { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } }, { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1/eslesmeler', govde: BOS_ESLESMELER }, { yol: '/api/onay/sayilar', govde: { bekleyen: 0 } },
  { yol: '/api/mukellefler/m1/defter/ozet', govde: { cari_hesap: 0, metin: 0, donem_basi: null, donem_sonu: null, yukleme_sayisi: 0, son_yukleme: null } },
  { yol: '/api/mukellefler/m1/ogrenilenler', govde: { cariler: [] } }, { yol: '/api/mukellefler/m1', govde: KART },
]
const ACIK = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, ogrenilenler: true } }
const ciz = (yol: string, oturum = ACIK) => oturumluCiz(<MukellefKarti />, oturum, yol, '/mukellefler/:id/:sekme?')
const sekmeler = () => within(screen.getByRole('navigation', { name: 'Mükellef bölümleri' }))

describe('Öğrenilenler sekmesi', () => {
  it('bayrak açıkken sekme Defterler ile Ayarlar arasında; açıklama en üstte, kurallar bu sekmede, Ayarlar\'da değil', async () => {
    sahteFetch(KART_KURALLARI)
    ciz('/mukellefler/m1')
    expect(await screen.findByText('Mükellef kartı')).toBeInTheDocument()
    expect(sekmeler().getAllByRole('link').map((l) => l.textContent)).toEqual(['Özet', 'Belgeler', 'Banka', 'Kayıtlar', 'Defterler', 'Öğrenilenler', 'Ayarlar'])
    await userEvent.click(sekmeler().getByRole('link', { name: 'Öğrenilenler' }))
    expect(await screen.findByRole('heading', { name: 'Cari eşlemeleri' })).toBeInTheDocument()
    expect(screen.getByText('Kurallar')).toBeInTheDocument()
    // Açıklama bütün sekmeyi anlatır (kuralları da): kuralların üstünde, bir kez (tarayıcıda kurallarla öğrenilenlerin arasında kalıyordu)
    const aciklama = screen.getByText(/^Program bunları sizin kararlarınızdan/)
    expect(aciklama.compareDocumentPosition(screen.getByText('Kurallar')) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy()
    expect(sekmeler().getByRole('link', { name: 'Öğrenilenler' })).toHaveAttribute('aria-current', 'page')
    await userEvent.click(sekmeler().getByRole('link', { name: 'Ayarlar' }))
    expect(await screen.findByText('Mizan')).toBeInTheDocument()
    expect(screen.queryByText('Kurallar')).not.toBeInTheDocument()
  })

  it('bayrak kapalıyken sekme yok, adresine gidilirse Özet açılır; kurallar Ayarlar\'da kalır ve öğrenilenler istenmez', async () => {
    const sahte = sahteFetch(KART_KURALLARI)
    const { unmount } = ciz('/mukellefler/m1/ogrenilenler', YONETICI_OTURUMU)
    expect(await screen.findByText('Mükellef kartı')).toBeInTheDocument()
    expect(sekmeler().queryByRole('link', { name: 'Öğrenilenler' })).not.toBeInTheDocument()
    expect(sekmeler().getByRole('link', { name: 'Özet' })).toHaveAttribute('aria-current', 'page')
    unmount()
    ciz('/mukellefler/m1/ayarlar', YONETICI_OTURUMU)
    expect(await screen.findByText('Kurallar')).toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/ogrenilenler'))).toBe(false)
  })
})
