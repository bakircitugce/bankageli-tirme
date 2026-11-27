/**
 * Banka eşleştirme bölümü (mükellef kartı): özet satırı (T-47: kalibrasyon satırı yok), sekmeler, öneri satırı (belge, nedenler
 * sözlükten, durum: "Hazır" / "Kontrol gerekli" — güven yüzdesi yok),
 * Onayla sunucuya gider ve liste yenilenir; "Eşleştir" sonucu sayılarla söyler; eşleşmeyen hareket elle bağlanır (adaylar yönüne
 * göre, başka harekete bağlı fatura yok, tutmayan toplam söylenir, belgesiz tür); karar verilmiş hata sözlükten; özellik kapalıyken
 * bölüm hiç çizilmez. İş listesi 10: cari önerisi satırda cari hesabıyla, bankanın ikinci açıklaması ve nedeniyle; onaylanabilir; sonuç
 * cümlesi cari sayısını söyler. Elle cari (K-28 a, bayrakla): listeden seçilir (yöndeki kök önce, kaynak rozeti, arama), yeni cari kodu
 * önerilir ve değiştirilebilir, başka cariye ait kod kimin olduğuyla söylenir, cari önerisi olan satır önerilen cari seçili açılır.
 * Karşı hesap (K-43, bayrakla): banka ve cariler listede yok, seçilen hesabın yalnız kodu gider, öğrenilen hesap önerisi kasa
 * işaretiyle görünür ve seçili açılır.
 * T-48: sekmelerin üstündeki akış satırı karar verilen hareketin nereye gittiğini söyler (banka fişi kapalıyken fişten söz etmez);
 * karar mesajındaki düğme hareketin taşındığı sekmeyi açar.
 * Kırılırsa: yanlış fatura kapatılır, kilitli fatura aday görünür, kapalı özelliğin düğmesi kalır ya da yanlış cari bağlanır.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { BelgeOzeti } from '../src/api/belgeler'
import type { BankaCarisi, Eslesme, EslesmeSayilari } from '../src/api/eslesmeler'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { BOS_ESLESMELER, DONEM_KURALLARI, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: null, defter_tipi: null, program: '', notlar: '', duzen_var: false, duzen_yuklendi: null,
  kayit_sayisi: null, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: null, nace_tanim: null, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null }, kimlik_turu: 'vkn', araclar: [],
}
const ORTAK = { karar_veren: '', karar_zamani: null, referans: '', banka: 'Yapı Kredi', hesap_kodu: '102.01.003', iban: 'TR000006700000000000000777' }
const FATURA: Eslesme = {
  ...ORTAK, id: 'x1', hareket_id: 'h1', tur: 'fatura', belge_ids: ['b1'], guven: '0.950', seviye: 'yuksek', durum: 'oneri',
  nedenler: [
    { kod: 'tutar_eslesti', ayrinti: { belge: 'ABC2026000000001', tutar: '15432.00', hareket: '15432.00' } },
    { kod: 'ad_eslesti', ayrinti: { unvan: 'Yıldız Yem San. A.Ş.', belge: 'ABC2026000000001' } },
  ],
  islem_tarihi: '2026-10-07', aciklama: 'HAVALE YILDIZ YEM SAN A.S.', tutar: '-15432.00',
  belgeler: [{ id: 'b1', numara: 'ABC2026000000001', tarih: '2026-10-05', yon: 'gelen', odenecek: '15432.00', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', karsi_taraf_kimlik: '1234567890', tutarli: true }],
}
const POS: Eslesme = {
  ...ORTAK, id: 'x2', hareket_id: 'h2', tur: 'pos', belge_ids: [], guven: '0.900', seviye: 'yuksek', durum: 'oneri', nedenler: [{ kod: 'pos', ayrinti: { aciklama: 'POS TAHSILAT 123' } }],
  islem_tarihi: '2026-10-09', aciklama: 'POS TAHSILAT 123', tutar: '1200.00', belgeler: [],
}
const YOK: Eslesme = {
  ...ORTAK, id: 'x3', hareket_id: 'h3', tur: 'yok', belge_ids: [], guven: '0.000', seviye: 'dusuk', durum: 'oneri', nedenler: [{ kod: 'aday_yok', ayrinti: { yon: 'gelen', tutar: '999.00' } }],
  islem_tarihi: '2026-10-10', aciklama: 'BILINMEYEN ODEME', tutar: '-999.00', belgeler: [],
}
const sayilar = (ek: Partial<EslesmeSayilari> = {}): EslesmeSayilari => ({ ...BOS_ESLESMELER.sayilar, bekleyen_hareket: 3, hareket: 3, oneri: 3, fatura: 1, pos: 1, yok: 1, ...ek })
const belge = (id: string, numara: string, odenecek: string, unvan: string): BelgeOzeti => ({
  id, tur: 'efatura', yon: 'gelen', ettn: id, numara, fatura_turu: 'SATIS', tarih: '2026-10-05', karsi_taraf_kimlik: '1234567890', karsi_taraf_unvan: unvan, para_birimi: 'TRY',
  odenecek, kdv: '0.00', tutarli: true, uyari_sayisi: 0, kaynak_dosya: '', yuklendi: '',
})
const ADAYLAR = [belge('b1', 'ABC2026000000001', '15432.00', 'Yıldız Yem San. A.Ş.'), belge('b2', 'ABC2026000000002', '1000.00', 'Başka Tedarik Ltd.'), belge('b3', 'ABC2026000000003', '999.00', 'İnci Gıda A.Ş.')]
const kurallar = (ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  ...DONEM_KURALLARI,
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } },
  { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } },
  // Belgeler bölümü süzgeçsiz ister (boş); elle bağlama paneli yönle ister (adaylar)
  { yol: '/api/mukellefler/m1/belgeler', govde: (_i: RequestInit | undefined, url: string) => ({ belgeler: url.includes('yon=gelen') ? ADAYLAR : [] }) },
  { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1', govde: KART },
]
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<MukellefKarti />, oturum, '/mukellefler/m1/banka', '/mukellefler/:id/:sekme?')

describe('banka eşleştirme', () => {
  it('özet, sekmeler ve öneri satırı; Onayla sunucuya gider, liste yenilenir', async () => {
    let onaylandi = false
    const f = sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/eslesmeler/x1/onayla', govde: () => { onaylandi = true; return { ...FATURA, durum: 'onaylandi', karar_veren: 'tugce' } } },
      { yol: '/api/mukellefler/m1/eslesmeler', govde: () => (onaylandi
        ? { eslesmeler: [{ ...FATURA, durum: 'onaylandi', karar_veren: 'tugce' }, POS, YOK], sayilar: sayilar({ bekleyen_hareket: 2, oneri: 2, onaylanan: 1, fatura: 0, kalibrasyon: { ...BOS_ESLESMELER.sayilar.kalibrasyon, yuksek: { karar: 1, onay: 1 } } }) }
        : { eslesmeler: [FATURA, POS, YOK], sayilar: sayilar() }) },
    ]))
    ciz()
    expect(await screen.findByText('Banka eşleştirme')).toBeInTheDocument()
    expect(await screen.findByText('3 hareket: 3 bekliyor, 0 onaylandı, 0 elle bağlandı, 0 reddedildi')).toBeInTheDocument()
    expect(screen.queryByText(/Kalibrasyon/)).toBeNull()  // T-47: güven seviyesine göre kalibrasyon yalnız Ölçüm sayfasında
    expect(screen.getByRole('button', { name: 'Öneriler 2' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByRole('button', { name: 'Eşleşmeyenler 1' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Kararlar 0' })).toBeInTheDocument()
    expect(screen.getByText('HAVALE YILDIZ YEM SAN A.S.')).toBeInTheDocument()
    expect(screen.getByText('-15.432,00')).toBeInTheDocument()
    expect(screen.getByText('Yıldız Yem San. A.Ş. · 15.432,00 · 05.10.2026')).toBeInTheDocument()
    expect(screen.getByText('Tutar kuruşu kuruşuna tutuyor: ABC2026000000001 (15.432,00)')).toBeInTheDocument()
    expect(screen.getByText('Açıklamada karşı tarafın adı geçiyor: Yıldız Yem San. A.Ş.')).toBeInTheDocument()
    expect(screen.getAllByText('Hazır').length).toBeGreaterThan(0)  // T-47: yüksek güven → "Hazır", yüzde yok
    expect(screen.queryByText(/Güven %/)).toBeNull()
    expect(screen.getByText('Açıklama POS tahsilatı diyor; Z raporu gelince onunla eşleşir')).toBeInTheDocument()
    expect(screen.queryByText('BILINMEYEN ODEME')).toBeNull()
    // T-48: akış satırı karar verilen hareketin nereye gittiğini söyler (banka fişi açıkken fişin onay kuyruğuna gittiğini de)
    expect(screen.getByText('Onayladığın ya da elle bağladığın hareketler “Kararlar” sekmesine geçer. “Banka fişi önerilerini hazırla” onlardan gün başına banka fişi önerir; fişler onay kuyruğunda onaylanır.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Onayla HAVALE YILDIZ YEM SAN A.S. 07.10.2026' }))
    expect(await screen.findByText('Eşleşme onaylandı; hareket “Kararlar” sekmesine taşındı.')).toBeInTheDocument()
    expect(f.mock.calls.some(([u, i]) => String(u) === '/api/mukellefler/m1/eslesmeler/x1/onayla' && i?.method === 'POST')).toBe(true)
    expect(screen.getByRole('button', { name: 'Öneriler 1' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Kararlar 1' })).toBeInTheDocument()
    expect(screen.getByText('3 hareket: 2 bekliyor, 1 onaylandı, 0 elle bağlandı, 0 reddedildi')).toBeInTheDocument()
    expect(screen.queryByText(/Kalibrasyon/)).toBeNull()
    expect(screen.queryByText('HAVALE YILDIZ YEM SAN A.S.')).toBeNull()
    expect(screen.getByRole('button', { name: 'Öneriler 1' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.queryByRole('link', { name: 'Onay kuyruğunda gör' })).toBeNull()  // eşleşme kararı onay kuyruğuna gitmez
    // T-48: mesajdaki düğme hareketin taşındığı sekmeyi açar
    await userEvent.click(screen.getByRole('button', { name: '“Kararlar” sekmesine git' }))
    expect(screen.getByRole('button', { name: 'Kararlar 1' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.queryByRole('button', { name: '“Kararlar” sekmesine git' })).toBeNull()  // sekme ekrandayken düğme yok
    expect(screen.getByText('Onaylandı')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Değiştir HAVALE YILDIZ YEM SAN A.S. 07.10.2026' })).toBeInTheDocument()
  })

  it('"Eşleştir" sonucu sayılarla söyler; taranmamış hareket önceden haber verilir', async () => {
    let calisti = false
    sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/eslestir', govde: () => { calisti = true; return { hareket: 3, belge: 1, yenilenen: 0, fatura: 1, pos: 1, banka_gideri: 0, transfer: 0, yok: 1, yuksek: 2, orta: 0, dusuk: 0, sayilar: sayilar() } } },
      { yol: '/api/mukellefler/m1/eslesmeler', govde: () => (calisti ? { eslesmeler: [FATURA, POS, YOK], sayilar: sayilar() } : { eslesmeler: [], sayilar: sayilar({ oneri: 0, fatura: 0, pos: 0, yok: 0 }) }) },
    ]))
    ciz()
    expect(await screen.findByText('Henüz eşleştirme yok.')).toBeInTheDocument()
    expect(screen.getByText('3 hareket henüz taranmadı')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Eşleştir' }))
    expect(await screen.findByText('3 hareket tarandı: 1 fatura, 1 POS, 0 banka gideri, 0 transfer, 1 eşleşmedi.')).toBeInTheDocument()
    expect(screen.getByText('HAVALE YILDIZ YEM SAN A.S.')).toBeInTheDocument()
    expect(screen.queryByText('3 hareket henüz taranmadı')).toBeNull()
  })

  it('eşleşmeyen hareket elle bağlanır: adaylar yönüne göre, kilitli fatura yok, tutmayan toplam söylenir', async () => {
    let govde: unknown = null
    let baglandi = false
    const onayli = { ...FATURA, durum: 'onaylandi' as const, karar_veren: 'tugce' }
    const elle = { ...YOK, tur: 'fatura' as const, durum: 'elle' as const, belge_ids: ['b3'], karar_veren: 'tugce', nedenler: [{ kod: 'elle', ayrinti: { tutar_tutuyor: true, belge_toplami: '999.00', hareket: '999.00' } }] }
    sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h3/esle', govde: (init: RequestInit | undefined) => { govde = JSON.parse(String(init?.body)); baglandi = true; return elle } },
      { yol: '/api/mukellefler/m1/eslesmeler', govde: () => ({ eslesmeler: [onayli, baglandi ? elle : YOK], sayilar: sayilar({ hareket: 2, bekleyen_hareket: 1, oneri: 1, onaylanan: 1, fatura: 0, pos: 0 }) }) },
    ]))
    ciz()
    // Öneri kalmadı: ilk dolu sekme (Eşleşmeyenler) kendiliğinden açılır
    expect(await screen.findByText('BILINMEYEN ODEME')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Eşleşmeyenler 1' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByText('Bu tutarda (999,00) açık alış faturası yok')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /^Onayla / })).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Elle bağla BILINMEYEN ODEME 10.10.2026' }))
    const panel = await screen.findByRole('group', { name: 'Hareketin karşılığını seç BILINMEYEN ODEME' })
    const kutular = await within(panel).findAllByRole('checkbox')
    expect(kutular).toHaveLength(2)
    expect(within(panel).queryByText('ABC2026000000001')).toBeNull()
    // En yakın tutar önce: 999,00 (b3), sonra 1.000,00 (b2)
    expect(within(panel).getAllByText(/^ABC2026/).map((x) => x.textContent)).toEqual(['ABC2026000000003', 'ABC2026000000002'])
    expect(within(panel).getByRole('button', { name: 'Bağla' })).toBeDisabled()
    await userEvent.click(within(panel).getByRole('checkbox', { name: /ABC2026000000002/ }))
    expect(within(panel).getByText('1 fatura seçildi: 1.000,00 · hareket 999,00')).toBeInTheDocument()
    expect(within(panel).getByText('Tutmuyor; yine de bağlanabilir (kısmi ödeme gibi)')).toBeInTheDocument()
    await userEvent.click(within(panel).getByRole('checkbox', { name: /ABC2026000000002/ }))
    await userEvent.click(within(panel).getByRole('checkbox', { name: /ABC2026000000003/ }))
    expect(within(panel).getByText('1 fatura seçildi: 999,00 · hareket 999,00')).toBeInTheDocument()
    expect(within(panel).getByText('Tutuyor')).toBeInTheDocument()
    await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
    expect(await screen.findByText('Hareket elle bağlandı; “Kararlar” sekmesine taşındı.')).toBeInTheDocument()
    expect(govde).toEqual({ tur: 'fatura', belge_ids: ['b3'] })
    await waitFor(() => expect(screen.getByRole('button', { name: 'Kararlar 2' })).toHaveAttribute('aria-pressed', 'true'))
    // T-48: başka sekmede iş kalmadı, Kararlar kendiliğinden açıldı: oraya götüren düğme gereksiz
    expect(screen.queryByRole('button', { name: '“Kararlar” sekmesine git' })).toBeNull()
    expect(screen.getByText('Elle bağlandı; fatura toplamı hareketi tutuyor (999,00)')).toBeInTheDocument()
  })

  it('belgesiz tür elle işaretlenir: belge gitmez; mesajdaki düğme Kararlar sekmesini açar (T-48)', async () => {
    let govde: unknown = null
    // İkinci eşleşmeyen hareket: bağlamadan sonra Eşleşmeyenler dolu kalır, Kararlar kendiliğinden açılmaz
    const ikinci: Eslesme = { ...YOK, id: 'x4', hareket_id: 'h4', islem_tarihi: '2026-10-11', aciklama: 'DIGER ODEME', tutar: '-50.00',
      nedenler: [{ kod: 'aday_yok', ayrinti: { yon: 'gelen', tutar: '50.00' } }] }
    const elle = { ...YOK, tur: 'banka_gideri' as const, durum: 'elle' as const, karar_veren: 'tugce' }
    sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h3/esle', govde: (init: RequestInit | undefined) => { govde = JSON.parse(String(init?.body)); return elle } },
      { yol: '/api/mukellefler/m1/eslesmeler', govde: () => ({ eslesmeler: [govde ? elle : YOK, ikinci],
        sayilar: sayilar({ hareket: 2, bekleyen_hareket: govde ? 1 : 2, oneri: govde ? 1 : 2, elle: govde ? 1 : 0, fatura: 0, pos: 0, yok: 2 }) }) },
    ]))
    ciz()
    await userEvent.click(await screen.findByRole('button', { name: 'Elle bağla BILINMEYEN ODEME 10.10.2026' }))
    const panel = await screen.findByRole('group', { name: 'Hareketin karşılığını seç BILINMEYEN ODEME' })
    await userEvent.click(within(panel).getByRole('button', { name: 'Banka gideri' }))
    expect(within(panel).queryByRole('checkbox')).toBeNull()
    await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
    await waitFor(() => expect(govde).toEqual({ tur: 'banka_gideri', belge_ids: [] }))
    expect(await screen.findByText('Hareket elle bağlandı; “Kararlar” sekmesine taşındı.')).toBeInTheDocument()
    await waitFor(() => expect(screen.getByRole('button', { name: 'Kararlar 1' })).toBeInTheDocument())
    expect(screen.getByRole('button', { name: 'Eşleşmeyenler 1' })).toHaveAttribute('aria-pressed', 'true')
    await userEvent.click(screen.getByRole('button', { name: '“Kararlar” sekmesine git' }))
    expect(screen.getByRole('button', { name: 'Kararlar 1' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByText('BILINMEYEN ODEME')).toBeInTheDocument()
    expect(screen.queryByText('DIGER ODEME')).toBeNull()
  })

  // T-48 (Tuğçe 23.11: "onaylanan kayıtlar nereye gidiyor?"). Kırılırsa: müşavir reddettiği hareketin nereye gittiğini bilmez,
  // banka fişi kapalıyken akış satırı olmayan bir düğmeden söz eder.
  it('reddedilen hareketin mesajı Eşleşmeyenler sekmesine götürür; banka fişi kapalıyken akış satırı fişten söz etmez', async () => {
    let reddedildi = false
    const reddedilen = { ...FATURA, durum: 'reddedildi' as const, karar_veren: 'tugce' }
    sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/eslesmeler/x1/reddet', govde: () => { reddedildi = true; return reddedilen } },
      { yol: '/api/mukellefler/m1/eslesmeler', govde: () => ({ eslesmeler: [reddedildi ? reddedilen : FATURA, POS],
        sayilar: sayilar({ hareket: 2, bekleyen_hareket: 2, oneri: reddedildi ? 1 : 2, reddedilen: reddedildi ? 1 : 0, yok: 0 }) }) },
    ]))
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, banka_fisi: false } })
    expect(await screen.findByText('Onayladığın ya da elle bağladığın hareketler “Kararlar” sekmesine geçer; reddettiklerin “Eşleşmeyenler”de elle bağlanmayı bekler.')).toBeInTheDocument()
    expect(screen.queryByText(/Banka fişi önerilerini hazırla/)).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Reddet HAVALE YILDIZ YEM SAN A.S. 07.10.2026' }))
    expect(await screen.findByText('Öneri reddedildi; hareket “Eşleşmeyenler”de elle bağlanmayı bekliyor.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Öneriler 1' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.queryByText('HAVALE YILDIZ YEM SAN A.S.')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: '“Eşleşmeyenler” sekmesine git' }))
    expect(screen.getByRole('button', { name: 'Eşleşmeyenler 1' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByText('HAVALE YILDIZ YEM SAN A.S.')).toBeInTheDocument()
  })

  it('karar başka pencerede verilmişse sözlükten söylenir', async () => {
    sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/eslesmeler/x1/reddet', durum: 409, govde: { kod: 'karar_verilmis', mesaj: 'Bu eşleşme için karar verilmiş' } },
      { yol: '/api/mukellefler/m1/eslesmeler', govde: { eslesmeler: [FATURA], sayilar: sayilar({ hareket: 1, bekleyen_hareket: 1, oneri: 1, pos: 0, yok: 0 }) } },
    ]))
    ciz()
    await userEvent.click(await screen.findByRole('button', { name: 'Reddet HAVALE YILDIZ YEM SAN A.S. 07.10.2026' }))
    expect(await screen.findByText('Bu öneri için karar zaten verilmiş.')).toBeInTheDocument()
  })

  it('özellik kapalıyken bölüm çizilmez', async () => {
    const f = sahteFetch(kurallar())
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, banka_eslestirme: false } })
    expect(await screen.findByText('Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(screen.queryByText('Banka eşleştirme')).toBeNull()
    expect(f.mock.calls.some(([u]) => String(u).includes('/eslesmeler'))).toBe(false)
  })

  it('cari önerisi: cari hesabı, ikinci açıklama ve neden; onaylanabilir; sonuç cari sayısını söyler', async () => {
    const CARI: Eslesme = {
      ...ORTAK, id: 'x4', hareket_id: 'h4', tur: 'cari', belge_ids: [], guven: '0.900', seviye: 'yuksek', durum: 'oneri',
      nedenler: [{ kod: 'cari_adi_gecer', ayrinti: { hesap: '120.01.0001', ad: 'ALFA GIDA', kelimeler: 'alfa gida' } }],
      islem_tarihi: '2026-10-11', aciklama: 'GELEN EFT', detay: 'ALFA GIDA SAN VE TIC LTD STI', tutar: '1200.00', belgeler: [],
      cari_kodu: '120.01.0001', cari_adi: 'ALFA GIDA',
    }
    let calisti = false
    sahteFetch(kurallar([
      { yontem: 'POST', yol: '/api/mukellefler/m1/eslestir', govde: () => { calisti = true; return { hareket: 1, belge: 0, yenilenen: 0, fatura: 0, pos: 0, banka_gideri: 0, transfer: 0, cari: 1, yok: 0, yuksek: 1, orta: 0, dusuk: 0, sayilar: sayilar({ hareket: 1, oneri: 1, fatura: 0, pos: 0, yok: 0 }) } } },
      { yol: '/api/mukellefler/m1/eslesmeler', govde: () => (calisti ? { eslesmeler: [CARI], sayilar: sayilar({ hareket: 1, oneri: 1, fatura: 0, pos: 0, yok: 0 }) } : { eslesmeler: [], sayilar: sayilar({ oneri: 0, fatura: 0, pos: 0, yok: 0 }) }) },
    ]))
    ciz()
    await userEvent.click(await screen.findByRole('button', { name: 'Eşleştir' }))
    expect(await screen.findByText('1 hareket tarandı: 0 fatura, 0 POS, 0 banka gideri, 0 transfer, 0 eşleşmedi. 1 hareketin carisi açıklamadan bulundu.')).toBeInTheDocument()
    expect(screen.getByText('Cari')).toBeInTheDocument()
    expect(screen.getByText('ALFA GIDA SAN VE TIC LTD STI')).toBeInTheDocument()
    expect(screen.getByText('120.01.0001')).toBeInTheDocument()
    expect(screen.getByText('Faturası yok; açıklamada carinin adı geçiyor: 120.01.0001 ALFA GIDA (alfa gida)')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Onayla GELEN EFT 11.10.2026' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Elle bağla GELEN EFT 11.10.2026' }))
    expect(await screen.findByRole('button', { name: 'Fatura' })).toHaveAttribute('aria-pressed', 'true') // bayrak kapalı: elle cari yok, fatura ile açılır
    expect(screen.queryByRole('button', { name: 'Cari' })).toBeNull()
    expect(screen.queryByRole('button', { name: 'Hesap' })).toBeNull()
  })

  describe('elle cari (K-28 a, bayrak banka_elle_cari)', () => {
    const CARILI = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, banka_elle_cari: true } }
    const CARILER: BankaCarisi[] = [
      { kod: '120.01.0001', ad: 'ALFA GIDA', kaynak: 'plan' }, { kod: '320.05.001', ad: 'DOĞAN KIRTASİYE', kaynak: 'banka' },
      { kod: '320.01.002', ad: 'ATLAS NAKLİYAT', kaynak: 'plan' },
    ]
    const ONERI = {
      kod: '320.05.002', ad: 'DİLEK MATBAA', grup_yeni: false, belirsiz: { neden: 'mizan_eski', gun: 40 },
      benzerler: [{ kod: '320.05.001', ad: 'DOĞAN KIRTASİYE', kaynak: 'banka', benzerlik: '0.50' }],
    }
    const govdesi = (init: RequestInit | undefined) => JSON.parse(String(init?.body)) as Record<string, unknown>
    const elleCari = (g: Record<string, unknown>): Eslesme => ({
      ...YOK, tur: 'cari', durum: 'elle', karar_veren: 'tugce', cari_kodu: String(g.cari_kodu), cari_adi: String(g.cari_adi ?? 'DOĞAN KIRTASİYE'),
      nedenler: [{ kod: 'elle', ayrinti: { hesap: g.cari_kodu, ad: g.cari_adi ?? 'DOĞAN KIRTASİYE', yeni: g.yeni === true } }],
    })
    async function paneliAc(satir = 'BILINMEYEN ODEME 10.10.2026', aciklama = 'BILINMEYEN ODEME') {
      await userEvent.click(await screen.findByRole('button', { name: `Elle bağla ${satir}` }))
      return screen.findByRole('group', { name: `Hareketin karşılığını seç ${aciklama}` })
    }

    it('listeden seçilir: yöndeki kök önce, kaynak rozeti, Türkçe arama; gövdede yalnız kod; satırda neden', async () => {
      let govde: Record<string, unknown> | null = null
      sahteFetch(kurallar([
        { yol: '/api/mukellefler/m1/banka-carileri', govde: { cariler: CARILER, plan_var: true } },
        { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h3/esle', govde: (init: RequestInit | undefined) => { govde = govdesi(init); return elleCari(govde) } },
        { yol: '/api/mukellefler/m1/eslesmeler', govde: () => ({ eslesmeler: [govde ? elleCari(govde) : YOK], sayilar: sayilar({ hareket: 1, bekleyen_hareket: govde ? 0 : 1, oneri: govde ? 0 : 1, elle: govde ? 1 : 0, fatura: 0, pos: 0, yok: govde ? 0 : 1 }) }) },
      ]))
      ciz(CARILI)
      const panel = await paneliAc()
      await userEvent.click(within(panel).getByRole('button', { name: 'Cari' }))
      expect(within(panel).getByRole('button', { name: 'Listeden seç' })).toHaveAttribute('aria-pressed', 'true')
      expect(await within(panel).findAllByRole('radio')).toHaveLength(3)
      // Para çıkışı: satıcılar (320) önce, sonra kod sırası
      expect(within(panel).getAllByText(/^\d{3}\.\d/).map((x) => x.textContent)).toEqual(['320.01.002', '320.05.001', '120.01.0001'])
      expect(within(panel).getByText('Banka hareketinde açıldı')).toBeInTheDocument()
      expect(within(panel).getByRole('button', { name: 'Bağla' })).toBeDisabled()
      await userEvent.type(within(panel).getByRole('textbox', { name: 'Cari ara (kod ya da ad)' }), 'doğan')
      expect(within(panel).getAllByRole('radio')).toHaveLength(1)
      await userEvent.click(within(panel).getByRole('radio', { name: /DOĞAN KIRTASİYE/ }))
      expect(within(panel).getByText('Seçilen cari: 320.05.001 DOĞAN KIRTASİYE')).toBeInTheDocument()
      await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
      expect(await screen.findByText('Hareket elle bağlandı; “Kararlar” sekmesine taşındı.')).toBeInTheDocument()
      expect(govde).toEqual({ tur: 'cari', belge_ids: [], cari_kodu: '320.05.001' })
      expect(await screen.findByText('Elle cariye bağlandı: 320.05.001 DOĞAN KIRTASİYE')).toBeInTheDocument()
    })

    it('yeni cari: kod önerilir, belirsizlik ve benzer cari söylenir; başka cariye ait kod kimin olduğuyla reddedilir, düzeltilen kodla bağlanır', async () => {
      const govdeler: Record<string, unknown>[] = []
      let oneriGovdesi: unknown = null
      sahteFetch(kurallar([
        { yol: '/api/mukellefler/m1/banka-carileri', govde: { cariler: CARILER, plan_var: true } },
        { yontem: 'POST', yol: '/api/mukellefler/m1/banka-carileri/yeni-kod', govde: (init: RequestInit | undefined) => { oneriGovdesi = govdesi(init); return ONERI } },
        { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h3/esle', durum: (init: RequestInit | undefined) => (govdesi(init).cari_kodu === '320.05.002' ? 409 : 200),
          govde: (init: RequestInit | undefined) => {
            const g = govdesi(init)
            govdeler.push(g)
            return g.cari_kodu === '320.05.002' ? { kod: 'cari_kodu_baskasinda', mesaj: '', hesap_kodu: '320.05.002', hesap_adi: 'DİLEK KAĞIT' } : elleCari(g)
          } },
        { yol: '/api/mukellefler/m1/eslesmeler', govde: { eslesmeler: [YOK], sayilar: sayilar({ hareket: 1, bekleyen_hareket: 1, oneri: 1, fatura: 0, pos: 0 }) } },
      ]))
      ciz(CARILI)
      const panel = await paneliAc()
      await userEvent.click(within(panel).getByRole('button', { name: 'Cari' }))
      await userEvent.click(within(panel).getByRole('button', { name: 'Yeni cari aç' }))
      expect(within(panel).getByRole('button', { name: 'Satıcı (320)' })).toHaveAttribute('aria-pressed', 'true') // para çıkışı
      expect(within(panel).getByRole('button', { name: 'Kod öner' })).toBeDisabled()
      await userEvent.type(within(panel).getByRole('textbox', { name: 'Carinin adı' }), 'Dilek Matbaa')
      await userEvent.click(within(panel).getByRole('button', { name: 'Kod öner' }))
      expect(await within(panel).findByRole('textbox', { name: 'Cari kodu' })).toHaveValue('320.05.002')
      expect(oneriGovdesi).toEqual({ ad: 'Dilek Matbaa', kok: '320' })
      expect(within(panel).getByText('Bu kod muhasebe programında dolu olabilir: mizan 40 gün önce yüklendi, sonradan açılan cariler bilinmiyor. Programda kontrol et.')).toBeInTheDocument()
      expect(within(panel).getByText('DOĞAN KIRTASİYE')).toBeInTheDocument()
      expect(within(panel).getByText('Açılacak yeni cari: 320.05.002 DİLEK MATBAA')).toBeInTheDocument()
      await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
      expect(await within(panel).findByText('Bu kod (320.05.002) zaten DİLEK KAĞIT carisine ait. Başka kod yaz ya da yeniden kod öner.')).toBeInTheDocument()
      const kodKutusu = within(panel).getByRole('textbox', { name: 'Cari kodu' })
      await userEvent.clear(kodKutusu)
      await userEvent.type(kodKutusu, '320.05.003')
      await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
      expect(await screen.findByText('Hareket elle bağlandı; “Kararlar” sekmesine taşındı.')).toBeInTheDocument()
      expect(govdeler).toEqual([
        { tur: 'cari', belge_ids: [], cari_kodu: '320.05.002', cari_adi: 'DİLEK MATBAA', yeni: true },
        { tur: 'cari', belge_ids: [], cari_kodu: '320.05.003', cari_adi: 'DİLEK MATBAA', yeni: true },
      ])
    })

    it('benzer cari "Bunu seç" ile listeden seçime döner; ad değişince eski öneri düşer', async () => {
      let govde: Record<string, unknown> | null = null
      sahteFetch(kurallar([
        { yol: '/api/mukellefler/m1/banka-carileri', govde: { cariler: CARILER, plan_var: true } },
        { yontem: 'POST', yol: '/api/mukellefler/m1/banka-carileri/yeni-kod', govde: ONERI },
        { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h3/esle', govde: (init: RequestInit | undefined) => { govde = govdesi(init); return elleCari(govde) } },
        { yol: '/api/mukellefler/m1/eslesmeler', govde: { eslesmeler: [YOK], sayilar: sayilar({ hareket: 1, bekleyen_hareket: 1, oneri: 1, fatura: 0, pos: 0 }) } },
      ]))
      ciz(CARILI)
      const panel = await paneliAc()
      await userEvent.click(within(panel).getByRole('button', { name: 'Cari' }))
      await userEvent.click(within(panel).getByRole('button', { name: 'Yeni cari aç' }))
      const adKutusu = within(panel).getByRole('textbox', { name: 'Carinin adı' })
      await userEvent.type(adKutusu, 'Dilek Matbaa')
      await userEvent.click(within(panel).getByRole('button', { name: 'Kod öner' }))
      expect(await within(panel).findByRole('textbox', { name: 'Cari kodu' })).toBeInTheDocument()
      await userEvent.type(adKutusu, ' Ltd')
      expect(within(panel).queryByRole('textbox', { name: 'Cari kodu' })).toBeNull()
      expect(within(panel).getByRole('button', { name: 'Bağla' })).toBeDisabled()
      await userEvent.click(within(panel).getByRole('button', { name: 'Kod öner' }))
      await userEvent.click(await within(panel).findByRole('button', { name: 'Bunu seç' }))
      expect(within(panel).getByRole('button', { name: 'Listeden seç' })).toHaveAttribute('aria-pressed', 'true')
      expect(within(panel).getByText('Seçilen cari: 320.05.001 DOĞAN KIRTASİYE')).toBeInTheDocument()
      await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
      await waitFor(() => expect(govde).toEqual({ tur: 'cari', belge_ids: [], cari_kodu: '320.05.001' }))
    })

    it('cari önerisi olan satır cari türüyle ve önerilen cari seçili açılır', async () => {
      const ONERILEN: Eslesme = {
        ...ORTAK, id: 'x5', hareket_id: 'h5', tur: 'cari', belge_ids: [], guven: '0.750', seviye: 'orta', durum: 'oneri',
        nedenler: [{ kod: 'cari_ogrenildi', ayrinti: { hesap: '120.01.0001', ad: 'ALFA GIDA', metin: 'GELEN ALFA', benzerlik: '1.00' } }],
        islem_tarihi: '2026-10-12', aciklama: 'GELEN EFT 778', tutar: '640.00', belgeler: [], cari_kodu: '120.01.0001', cari_adi: 'ALFA GIDA',
      }
      let govde: Record<string, unknown> | null = null
      sahteFetch(kurallar([
        { yol: '/api/mukellefler/m1/banka-carileri', govde: { cariler: CARILER, plan_var: true } },
        { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h5/esle', govde: (init: RequestInit | undefined) => { govde = govdesi(init); return { ...ONERILEN, durum: 'elle' } } },
        { yol: '/api/mukellefler/m1/eslesmeler', govde: { eslesmeler: [ONERILEN], sayilar: sayilar({ hareket: 1, bekleyen_hareket: 1, oneri: 1, fatura: 0, pos: 0, yok: 0 }) } },
      ]))
      ciz(CARILI)
      expect(await screen.findByText('Faturası yok; açıklama daha önce bu cariye bağlanan bir hareketinkine benziyor: 120.01.0001 ALFA GIDA (“GELEN ALFA”, benzerlik 1.00) — kontrol et')).toBeInTheDocument()
      const panel = await paneliAc('GELEN EFT 778 12.10.2026', 'GELEN EFT 778')
      expect(within(panel).getByRole('button', { name: 'Cari' })).toHaveAttribute('aria-pressed', 'true')
      expect(within(panel).getByText('Seçilen cari: 120.01.0001 ALFA GIDA')).toBeInTheDocument()
      // Para girişi: alıcılar (120) önce
      expect((await within(panel).findAllByText(/^\d{3}\.\d/)).map((x) => x.textContent)).toEqual(['120.01.0001', '320.01.002', '320.05.001'])
      await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
      await waitFor(() => expect(govde).toEqual({ tur: 'cari', belge_ids: [], cari_kodu: '120.01.0001' }))
    })
  })

  describe('karşı hesap (K-43, bayrak banka_karsi_hesap)', () => {
    const HESAPLI = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, banka_karsi_hesap: true } }
    const PLAN = [
      { kod: '100.01.001', ad: 'MERKEZ KASA' }, { kod: '102.01.001', ad: 'ZİRAAT BANKASI' }, { kod: '120.01.0001', ad: 'ALFA GIDA' },
      { kod: '320.01.002', ad: 'ATLAS NAKLİYAT' }, { kod: '770.02.001', ad: 'SGK İŞVEREN PAYI' }, { kod: '335.01.001', ad: 'PERSONELE BORÇLAR' },
    ]
    // Liste yalnız yaprakları istemeli: yaprak=true yoksa grup hesapları da gelir (770.02, 770)
    const hesapKurali = { yol: '/api/mukellefler/m1/hesaplar', govde: (_i: RequestInit | undefined, url: string) => ({
      hesaplar: url.includes('kok=') ? [] : url.includes('yaprak=true') ? PLAN : [...PLAN, { kod: '770.02', ad: 'SGK' }, { kod: '770', ad: 'GENEL YÖNETİM GİDERLERİ' }] }) }
    const elleHesap = (g: Record<string, unknown>): Eslesme => ({
      ...YOK, tur: 'hesap', durum: 'elle', karar_veren: 'tugce', cari_kodu: String(g.hesap_kodu), cari_adi: 'SGK İŞVEREN PAYI',
      nedenler: [{ kod: 'elle', ayrinti: { hesap: g.hesap_kodu, ad: 'SGK İŞVEREN PAYI' } }],
    })

    it('hesap seçilir: banka ve cariler listede yok, arama, seçilmeden Bağla kapalı; gövdede yalnız hesap kodu; satırda neden', async () => {
      let govde: Record<string, unknown> | null = null
      sahteFetch(kurallar([
        hesapKurali,
        { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h3/esle', govde: (init: RequestInit | undefined) => { govde = JSON.parse(String(init?.body)); return elleHesap(govde!) } },
        { yol: '/api/mukellefler/m1/eslesmeler', govde: () => ({ eslesmeler: [govde ? elleHesap(govde) : YOK], sayilar: sayilar({ hareket: 1, bekleyen_hareket: govde ? 0 : 1, oneri: govde ? 0 : 1, elle: govde ? 1 : 0, fatura: 0, pos: 0, yok: govde ? 0 : 1 }) }) },
      ]))
      ciz(HESAPLI)
      await userEvent.click(await screen.findByRole('button', { name: 'Elle bağla BILINMEYEN ODEME 10.10.2026' }))
      const panel = await screen.findByRole('group', { name: 'Hareketin karşılığını seç BILINMEYEN ODEME' })
      expect(within(panel).queryByRole('button', { name: 'Cari' })).toBeNull() // elle cari bayrağı ayrı
      await userEvent.click(within(panel).getByRole('button', { name: 'Hesap' }))
      expect(await within(panel).findAllByRole('radio')).toHaveLength(3)
      expect(within(panel).getAllByText(/^\d{3}\.\d/).map((x) => x.textContent)).toEqual(['100.01.001', '335.01.001', '770.02.001'])
      expect(within(panel).getByRole('button', { name: 'Bağla' })).toBeDisabled()
      await userEvent.type(within(panel).getByRole('textbox', { name: 'Hesap ara (kod ya da ad)' }), 'sgk')
      expect(within(panel).getAllByRole('radio')).toHaveLength(1)
      await userEvent.click(within(panel).getByRole('radio', { name: /SGK İŞVEREN PAYI/ }))
      expect(within(panel).getByText('Seçilen hesap: 770.02.001 SGK İŞVEREN PAYI')).toBeInTheDocument()
      await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
      expect(await screen.findByText('Hareket elle bağlandı; “Kararlar” sekmesine taşındı.')).toBeInTheDocument()
      expect(govde).toEqual({ tur: 'hesap', belge_ids: [], hesap_kodu: '770.02.001' })
      expect(await screen.findByText('Elle karşı hesaba bağlandı: 770.02.001 SGK İŞVEREN PAYI')).toBeInTheDocument()
    })

    it('Eşleştir sonucu öğrenilen öneri sayısını söyler', async () => {
      let calisti = false
      sahteFetch(kurallar([
        { yontem: 'POST', yol: '/api/mukellefler/m1/eslestir', govde: () => { calisti = true; return { hareket: 3, belge: 0, yenilenen: 0, fatura: 0, pos: 0, banka_gideri: 0, transfer: 0, cari: 1, hesap: 1, yok: 1, ogrenilen: 2, yuksek: 0, orta: 2, dusuk: 0, sayilar: sayilar({ hareket: 3, oneri: 3, fatura: 0, pos: 0 }) } } },
        { yol: '/api/mukellefler/m1/eslesmeler', govde: () => ({ eslesmeler: calisti ? [YOK] : [], sayilar: sayilar({ oneri: 0, fatura: 0, pos: 0, yok: 0 }) }) },
      ]))
      ciz(HESAPLI)
      await userEvent.click(await screen.findByRole('button', { name: 'Eşleştir' }))
      expect(await screen.findByText(/2 harekete geçmiş seçimlerden cari ya da hesap önerildi./)).toBeInTheDocument()
    })

    it('öğrenilen hesap önerisi: kasa işaretiyle; satır hesap türüyle ve önerilen hesap seçili açılır', async () => {
      const ONERILEN: Eslesme = {
        ...ORTAK, id: 'x6', hareket_id: 'h6', tur: 'hesap', belge_ids: [], guven: '0.750', seviye: 'orta', durum: 'oneri',
        nedenler: [{ kod: 'hesap_ogrenildi', ayrinti: { hesap: '100.01.001', ad: 'MERKEZ KASA', metin: 'ATM PARA CEKME', benzerlik: '1.00' } },
          { kod: 'ortak_kasa', ayrinti: { hesap: '100.01.001' } }],
        islem_tarihi: '2026-10-14', aciklama: 'ATM PARA CEKME 2', tutar: '-400.00', belgeler: [], cari_kodu: '100.01.001', cari_adi: 'MERKEZ KASA',
      }
      let govde: Record<string, unknown> | null = null
      sahteFetch(kurallar([
        hesapKurali,
        { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h6/esle', govde: (init: RequestInit | undefined) => { govde = JSON.parse(String(init?.body)); return { ...ONERILEN, durum: 'elle' } } },
        { yol: '/api/mukellefler/m1/eslesmeler', govde: { eslesmeler: [ONERILEN], sayilar: sayilar({ hareket: 1, bekleyen_hareket: 1, oneri: 1, fatura: 0, pos: 0, yok: 0 }) } },
      ]))
      ciz(HESAPLI)
      expect(await screen.findByText('Faturası ve carisi yok; açıklama daha önce bu hesaba yazılmış bir harekete benziyor: 100.01.001 MERKEZ KASA (“ATM PARA CEKME”, benzerlik 1.00) — kontrol et')).toBeInTheDocument()
      expect(screen.getByText('Ortaklar ya da kasa hesabı: program önerir, hiçbir zaman kendiliğinden yazmaz')).toBeInTheDocument()
      expect(screen.getByText('100.01.001')).toBeInTheDocument()
      await userEvent.click(screen.getByRole('button', { name: 'Elle bağla ATM PARA CEKME 2 14.10.2026' }))
      const panel = await screen.findByRole('group', { name: 'Hareketin karşılığını seç ATM PARA CEKME 2' })
      expect(within(panel).getByRole('button', { name: 'Hesap' })).toHaveAttribute('aria-pressed', 'true')
      expect(within(panel).getByText('Seçilen hesap: 100.01.001 MERKEZ KASA')).toBeInTheDocument()
      await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
      await waitFor(() => expect(govde).toEqual({ tur: 'hesap', belge_ids: [], hesap_kodu: '100.01.001' }))
    })
  })
})
