/**
 * Önerilen kayıt ve kurallar (mükellef kartı): öneri satırları, güven, nedenler ve kontroller sözlükten; öneri yoksa "üret" POST
 * eder; kurallar listelenir, yeni kural JSON gider, kapatılır; özellik kapalıyken bölüm ve istek yok.
 * Kırılırsa: öneri ham kodla görünür, gölge kural "uygulandı" sanılır ya da kapalı özelliğin bölümü ekranda kalır.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { BelgeOzeti, Fatura } from '../src/api/belgeler'
import type { Kural, Oneri } from '../src/api/oneriler'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { DONEM_KURALLARI, ESLESME_KURALI, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const BELGE: BelgeOzeti = {
  id: 'b1', tur: 'efatura', yon: 'gelen', ettn: 'e1', numara: 'ABC2026000000001', fatura_turu: 'SATIS', tarih: '2026-10-05', karsi_taraf_kimlik: '1234567890',
  karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', para_birimi: 'TRY', odenecek: '15432.00', kdv: '2572.00', tutarli: true, uyari_sayisi: 0, kaynak_dosya: 'a.xml', yuklendi: '2026-11-04T10:00:00Z',
}
const TARAF = { kimlik: '1234567890', kimlik_turu: 'vkn' as const, unvan: 'Yıldız Yem San. A.Ş.', vergi_dairesi: '', il: '', ilce: '', adres: '' }
const FATURA: Fatura = {
  belge_turu: 'efatura', profil: 'TEMELFATURA', tur: 'SATIS', ettn: 'e1', numara: 'ABC2026000000001', tarih: '2026-10-05', saat: '', para_birimi: 'TRY',
  satici: TARAF, alici: { ...TARAF, kimlik: '3850123456', unvan: 'Örnek Gıda Ltd.' },
  kalemler: [{ sira: '1', ad: 'Piliç yemi', aciklama: '', miktar: '1200', birim: 'KGM', birim_adi: 'Kilogram', birim_fiyat: '10.30', iskonto: '0.00', tutar: '12360.00', kdv_orani: '20', kdv_tutari: '2472.00', diger_vergi: '0.00', tevkifat_orani: null, satici_kodu: '' }],
  vergiler: [{ tur_kodu: '0015', ad: 'KDV', oran: '20', matrah: '12360.00', tutar: '2472.00', istisna_kodu: '', istisna_nedeni: '' }],
  tevkifatlar: [], toplamlar: { mal_hizmet: '12360.00', iskonto: '0.00', ek_ucret: '0.00', vergiler_haric: '12360.00', vergi: '2472.00', kdv: '2472.00', vergiler_dahil: '14832.00', tevkifat: '0.00', yuvarlama: '0.00', odenecek: '14832.00' },
  odeme: null, notlar: [], kaynak_dosya: 'a.xml', uyarilar: [], tutarli: true,
}
const ONERI: Oneri = {
  id: 'o1', belge_id: 'b1', durum: 'bekliyor', uygulanabilir: true, guven: '0.700', seviye: 'orta', kaynak: 'kural',
  satirlar: [
    { hesap_kodu: '153.01.001', hesap_adi: 'TİCARİ MAL A', borc: '12360.00', alacak: '0.00', aciklama: 'ABC2026000000001', yeni_hesap: false },
    { hesap_kodu: '191.01.020', hesap_adi: '%20 İndirilecek KDV', borc: '2472.00', alacak: '0.00', aciklama: 'KDV %20', yeni_hesap: false },
    { hesap_kodu: '320.04.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.', borc: '0.00', alacak: '14832.00', aciklama: 'Yıldız Yem San. A.Ş.', yeni_hesap: true },
  ],
  nedenler: [
    { kod: 'hesap_kural', etki: '0', ayrinti: { hesap: '153.01.001', ad: 'TİCARİ MAL A', dogru: 4, kelime: '' } },
    { kod: 'cari_yeni', etki: '-0.25', ayrinti: { hesap: '320.04.001', ad: 'YILDIZ YEM SAN. A.Ş.', grup_yeni: true } },
    // Sunucu tutarı ve tarihi ham gönderir; ekran dilinde biçimlenmeli (kural 5) — kırılırsa nedende "1286.00" / "2026-10-05" görünür
    { kod: 'tevkifat', etki: '0', ayrinti: { tutar: '1286.00', hesap: '391.99.020' } },
    { kod: 'donem_disi', etki: '-0.05', ayrinti: { tarih: '2026-10-05' } },
  ],
  kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }, { kod: 'mukerrer', sonuc: 'uyari', ayrinti: {} }],
  kural_id: 'k1', golge_kural_id: 'k2', golge_hesap: '770.01.001', motor_surumu: 'v1', olusturuldu: '2026-11-04T10:00:00Z',
  numara: 'ABC2026000000001', yon: 'gelen', tur: 'efatura', tarih: '2026-10-05', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', karsi_taraf_kimlik: '1234567890', odenecek: '14832.00', tutarli: true,
}
const KURALLAR: Kural[] = [
  { id: 'k1', karsi_taraf_kimlik: '1234567890', yon: 'gelen', kelime: '', hesap_kodu: '153.01.001', hesap_adi: 'Ticari mal', durum: 'etkin', kaynak: 'elle', dogru: 4, yanlis: 0 },
  { id: 'k2', karsi_taraf_kimlik: '1234567890', yon: 'gelen', kelime: 'nakliye', hesap_kodu: '770.01.001', hesap_adi: '', durum: 'golge', kaynak: 'elle', dogru: 1, yanlis: 0 },
]

const kurallar = (ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/mukellefler/m1/belgeler/b1/oneri', govde: ONERI },
  { yol: '/api/mukellefler/m1/belgeler/b1', govde: { ...BELGE, icerik: FATURA } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [BELGE] } },
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: KURALLAR } },
  ESLESME_KURALI,
  ...DONEM_KURALLARI,
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } },
  { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1', govde: KART },
]
const ciz = (oturum = YONETICI_OTURUMU, sekme = 'belgeler') => oturumluCiz(<MukellefKarti />, oturum, `/mukellefler/m1/${sekme}`, '/mukellefler/:id/:sekme?')

describe('önerilen kayıt', () => {
  it('satırlar, güven, nedenler ve kontroller sözlükten', async () => {
    sahteFetch(kurallar())
    ciz()
    await screen.findByText('ABC2026000000001')
    await userEvent.click(screen.getByRole('button', { name: 'Ayrıntı ABC2026000000001' }))
    const bolge = within(await screen.findByRole('region', { name: 'Önerilen kayıt' }))
    expect(await bolge.findByText('Kontrol gerekli')).toBeInTheDocument()  // T-47: orta güven → "Kontrol gerekli", yüzde yok
    expect(bolge.queryByText(/Güven %|Orta/)).toBeNull()
    expect(bolge.getByText('Öğrenilen kural')).toBeInTheDocument()
    expect(bolge.getByText('153.01.001')).toBeInTheDocument()
    expect(bolge.getByText('14.832,00')).toBeInTheDocument()
    expect(bolge.getByText('Yeni hesap')).toBeInTheDocument()
    expect(bolge.getByText('Öğrenilen kural uygulandı: 153.01.001 TİCARİ MAL A (4 doğru)')).toBeInTheDocument()
    expect(bolge.getByText('−0,25')).toBeInTheDocument()
    // grup_yeni: harf grubu da yok → ayrı metin (müşavir grubu da açacak); kırılırsa genel "yeni cari" metni görünür
    expect(bolge.getByText('Karşı taraf planda yok, harf grubu da yok; düzene göre yeni grup ve cari önerildi: 320.04.001')).toBeInTheDocument()
    expect(bolge.getByText('KDV tevkifatı 1.286,00 → 391.99.020')).toBeInTheDocument()
    expect(bolge.getByText('Belge tarihi (05.10.2026) mizan dönemi dışında')).toBeInTheDocument()
    expect(bolge.getByText('Gölgedeki kural 770.01.001 derdi; henüz uygulanmıyor.')).toBeInTheDocument()
    expect(bolge.getByText('Borç = alacak')).toBeInTheDocument()
    expect(bolge.getByText('Geçti')).toBeInTheDocument()
    expect(bolge.getByText('Mükerrer belge')).toBeInTheDocument()
  })

  it('öneri yoksa "üret" sunucuya POST eder ve sonucu gösterir', async () => {
    const sahte = sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/belgeler/b1/oneri', govde: ONERI },
      { yol: '/api/mukellefler/m1/belgeler/b1/oneri', durum: 404, govde: { kod: 'oneri_yok', mesaj: '' } },
    ]))
    ciz()
    await screen.findByText('ABC2026000000001')
    await userEvent.click(screen.getByRole('button', { name: 'Ayrıntı ABC2026000000001' }))
    expect(await screen.findByText('Bu belge için öneri yok.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Öneri üret' }))
    expect(await screen.findByText('Kontrol gerekli')).toBeInTheDocument()
    expect(sahte.mock.calls.some(([u, init]) => String(u).endsWith('/belgeler/b1/oneri') && init?.method === 'POST')).toBe(true)
  })

  it('kurallar listelenir; yeni kural JSON gider; kapatma sunucuya gider', async () => {
    const sahte = sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/kurallar/k2/kapat', govde: { id: 'k2', durum: 'kapali' } },
      { yontem: 'POST', yol: '/api/mukellefler/m1/kurallar', durum: 201, govde: (init: RequestInit | undefined) => ({ id: 'k3', hesap_adi: '', durum: 'etkin', kaynak: 'elle', dogru: 0, yanlis: 0, ...(JSON.parse(String(init?.body)) as object) }) },
    ]))
    ciz(YONETICI_OTURUMU, 'ayarlar') // T-32: kurallar Ayarlar sekmesinde
    expect(await screen.findByText('Kurallar')).toBeInTheDocument()
    expect(await screen.findByText('"nakliye"')).toBeInTheDocument()
    expect(screen.getByText('Etkin')).toBeInTheDocument()
    expect(screen.getByText('Gölge')).toBeInTheDocument()
    expect(screen.getByText('4 doğru · 0 yanlış')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Yeni kural' }))
    const form = within(screen.getByRole('form', { name: 'Yeni kural' }))
    await userEvent.type(form.getByLabelText('Karşı taraf VKN / TCKN'), '9876543217')
    await userEvent.selectOptions(form.getByLabelText('Yön'), 'giden')
    await userEvent.type(form.getByLabelText('Hesap kodu'), '600.03.001')
    await userEvent.click(form.getByLabelText(/Gölgede başlasın/))
    await userEvent.click(form.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Kural eklendi.')).toBeInTheDocument()
    const gonderim = sahte.mock.calls.find(([u, init]) => String(u).endsWith('/api/mukellefler/m1/kurallar') && init?.method === 'POST')
    expect(JSON.parse(String(gonderim![1]?.body))).toEqual({ karsi_taraf_kimlik: '9876543217', yon: 'giden', kelime: '', hesap_kodu: '600.03.001', hesap_adi: '', golgede: true })
    const kapatlar = screen.getAllByRole('button', { name: 'Kapat' })
    await userEvent.click(kapatlar[1]!)
    expect(await screen.findByText('Kural kapatıldı.')).toBeInTheDocument()
    await waitFor(() => expect(screen.getAllByText('Kapalı').length).toBe(1))
  })

  it('özellik kapalıysa kurallar bölümü ve öneri isteği yok', async () => {
    const sahte = sahteFetch(kurallar())
    ciz({ ...YONETICI_OTURUMU, ozellikler: { mizan_ice_aktarma: true, efatura_okuma: true, kayit_onerisi: false, onay_kuyrugu: false, ekstre_okuma: false, ekstre_pdf: false, banka_eslestirme: false, defter_ice_aktarma: false, kayit_donemi: false, luca_aktarim: false, z_raporu_okuma: false, defter_raporlari: false, gelir_tablosu: false, bilanco: false, alis_hesap_gecmisi: false, dovizli_oneri: false, banka_cari_eslestirme: false, banka_elle_cari: false, banka_karsi_hesap: false, banka_kesinti_hesabi: false, olcum_panosu: false, hesap_plani_defterden: false, sektor_siniflandirma: false, banka_fisi: false, tevkifat_ogrenme: false, vergi_ogrenme: false, gec_fatura: false, yedekler: false, tek_yukleme: false, toplu_yukleme: false, isleme_merkezi: false, toplu_onay: false, pano: false, bugun_yapilacaklar: false, ogrenilenler: false, kdv_durumu: false } })
    await screen.findByText('ABC2026000000001')
    await userEvent.click(screen.getByRole('button', { name: 'Ayrıntı ABC2026000000001' }))
    expect(await screen.findByText('Piliç yemi')).toBeInTheDocument()
    expect(screen.queryByText('Önerilen kayıt')).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('link', { name: 'Ayarlar' })) // T-32: kurallar bölümünün yeri; özellik kapalıyken orada da yok
    expect(await screen.findByText('Mizan')).toBeInTheDocument()
    expect(screen.queryByText('Kurallar')).not.toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/oneri') || String(u).includes('/kurallar'))).toBe(false)
  })
})
