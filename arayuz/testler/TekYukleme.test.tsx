/**
 * T-32 deneme: tek yükleme kutusu. Bayrak kapalıyken kutu yok. Dosya önce TANINIR (sunucu kaydetmez) ve ne anlaşıldığı söylenir
 * ("Bunu banka ekstresi olarak okudum: …"); "Yükle"ye basılmadan hiçbir yükleme isteği gitmez; "Yükle" dosyayı türün kendi ucuna
 * gönderir, sonuç o türün cümlesiyle söylenir ve türün sekmesi açılır. Emin olunmayan dosyada sorulur (fotoğraf: Z raporu mu?; PDF: iki
 * aday); e-faturaların hiçbiri bu mükellefin değilse "Yükle" yok; "Başka tür seç" yalnız açık türleri sunar; yükleme hatası sözlükten,
 * başka türle yeniden denenebilir; tanınmayan dosyada neden söylenir; birden çok dosya bırakılırsa yalnız ilkinin alındığı söylenir.
 * T-50 (K-83 "Faturalar birlikte"; toplu yükleme açıkken): birden çok dosyanın hepsine bakılır, faturalar birlikte sunulur, fatura
 * olmayanlar adlarıyla söylenir; "Yükle" yalnız faturaları sırayla yükler, sonuç tek özette, Belgeler sekmesi açılır; hiç fatura yoksa
 * ilk dosyayla bildik akış.
 * Kırılırsa: dosya sorulmadan yanlış türe kaydedilir, program emin olmadığı hâlde seçer, kapalı özelliğe dosya gider ya da bırakılan
 * dosyalar sessizce düşer; toplu yüklemede fatura olmayan dosya fatura diye gönderilir.
 */
import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { Tanima } from '../src/api/yukleme'
import MukellefKarti from '../src/sayfalar/MukellefKarti'
import { BOS_ESLESMELER, DONEM_KURALLARI, YONETICI_OTURUMU, oturumluCiz, sahteFetch, type FetchKurali } from './yardimci'

const KART = {
  id: 'm1', unvan: 'Örnek Gıda Ltd.', vkn: '3850123456', nace_kodu: '46.32.01', defter_tipi: 'bilanco', program: 'Luca', notlar: '',
  duzen_var: false, duzen_yuklendi: null, kayit_sayisi: 0, tutuyor: null, maliyet_secenegi: null, arac_sayisi: 0,
  etiket: { nace_kodu: '46.32.01', nace_tanim: 'Kümes hayvanı eti toptan', meslek_kodu: 'D.23', meslek_tanim: 'Tavukçuluk', sektor_kodu: 'D', sektor_tanim: 'GIDA, TARIM' },
  kimlik_turu: 'vkn', araclar: [], yan_nace_kodlari: [], yan_etiketler: [],
}
const ORTAK: FetchKurali[] = [{ yol: '/api/mukellefler/m1/kurallar', govde: { kurallar: [] } }, ...DONEM_KURALLARI,
  { yol: '/api/mukellefler/m1/ekstreler', govde: { ekstreler: [] } }, { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: [] } },
  { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } }, { yol: '/api/mukellefler/m1/duzen', durum: 404, govde: { kod: 'duzen_yok', mesaj: '' } },
  { yol: '/api/mukellefler/m1/defter/ozet', govde: { yukleme_sayisi: 0, son_yukleme: null, cari_hesap: 0, metin: 0, donem_basi: null, donem_sonu: null } },
  { yol: '/api/onay/sayilar', govde: { bekleyen: 0 } }, { yol: '/api/mukellefler/m1/eslesmeler', govde: BOS_ESLESMELER }]
const ACIK = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, tek_yukleme: true } }
const tanima = (govde: Tanima, gorulen?: { init?: RequestInit }): FetchKurali => ({
  yontem: 'POST', yol: '/api/mukellefler/m1/dosya-tani', govde: (init: RequestInit | undefined) => { if (gorulen) gorulen.init = init; return govde },
})
const kur = (ek: FetchKurali[], oturum = ACIK) => {
  const sahte = sahteFetch([...ek, ...ORTAK, { yol: '/api/mukellefler/m1', govde: KART }])
  oturumluCiz(<MukellefKarti />, oturum, '/mukellefler/m1', '/mukellefler/:id/:sekme?')
  return sahte
}
const kutu = () => within(screen.getByRole('region', { name: 'Dosya yükle' }))
const birak = async (ad: string) => {
  await screen.findByRole('region', { name: 'Dosya yükle' })
  await userEvent.upload(screen.getByLabelText('Dosya seç'), new File([new Uint8Array([1, 2, 3])], ad))
}
const yuklemeGitti = (sahte: ReturnType<typeof sahteFetch>, yol: string) =>
  sahte.mock.calls.some(([u, init]) => String(u).startsWith(`/api/mukellefler/m1/${yol}`) && init?.method === 'POST')
const sekme = (ad: string) => within(screen.getByRole('navigation', { name: 'Mükellef bölümleri' })).getByRole('link', { name: ad })

const EKSTRE: Tanima = { sonuc: 'tanindi', bicim: 'xlsx', tur: 'ekstre', adaylar: [], neden: null,
  ozet: { ekstre: 1, banka: 'Ziraat Bankası', iban: 'TR850000100000000000005001', hareket: 4, bas: '2026-10-01', son: '2026-10-31' } }
// T-50: toplu yükleme açık oturum; isteğin dosya adı; birden çok dosya bırakma; e-fatura tanıması
const TOPLU = { ...ACIK, ozellikler: { ...ACIK.ozellikler, toplu_yukleme: true } }
const adi = (init: RequestInit | undefined) => decodeURIComponent(new Headers(init?.headers).get('X-Dosya-Adi') ?? '')
const birakCok = (adlar: string[]) =>
  fireEvent.drop(screen.getByRole('region', { name: 'Dosya yükle' }), { dataTransfer: { files: adlar.map((ad) => new File([new Uint8Array([1])], ad)) } })
const fatura = (fatura: number, gelen: number, giden: number, ilgisiz = 0): Tanima =>
  ({ sonuc: 'tanindi', bicim: 'xml', tur: 'efatura', adaylar: [], neden: null, ozet: { fatura, gelen, giden, ilgisiz, okunamayan: 0 } })

describe('tek yükleme kutusu', () => {
  it('bayrak kapalıyken kutu yok', async () => {
    kur([], YONETICI_OTURUMU)
    await screen.findByText('Mükellef kartı')
    expect(screen.queryByRole('region', { name: 'Dosya yükle' })).not.toBeInTheDocument()
  })

  it('tanınan dosya: ne okunduğu söylenir, "Yükle"ye basılmadan yükleme yok; "Yükle" türün ucuna gider, sonuç söylenir, sekmesi açılır', async () => {
    const gorulen: { init?: RequestInit } = {}
    const sahte = kur([tanima(EKSTRE, gorulen),
      { yontem: 'POST', yol: '/api/mukellefler/m1/ekstreler', govde: { okunan: 1, eklenen: 1, mukerrer: 0, hareket_eklenen: 4, hareket_mukerrer: 0, ekstreler: [] } }])
    await birak('ekim.xlsx')
    expect(await kutu().findByText('Bunu banka ekstresi olarak okudum: Ziraat Bankası, 01.10.2026 – 31.10.2026, 4 hareket.')).toBeInTheDocument()
    expect((gorulen.init?.headers as Record<string, string>)['X-Dosya-Adi']).toBe('ekim.xlsx')
    expect((gorulen.init?.body as File).name).toBe('ekim.xlsx')
    expect(yuklemeGitti(sahte, 'ekstreler')).toBe(false)
    await userEvent.click(kutu().getByRole('button', { name: 'Yükle' }))
    expect(await kutu().findByText('1 ekstre okundu: 1 eklendi, 0 zaten vardı · 4 hareket eklendi, 0 zaten vardı.')).toBeInTheDocument()
    expect(yuklemeGitti(sahte, 'ekstreler')).toBe(true)
    await waitFor(() => expect(sekme('Banka')).toHaveAttribute('aria-current', 'page')) // yönlendirici geçişi sonucu yazdıktan sonra işler
  })

  it('adında ı, İ, ş, ğ olan dosya da tanınır ve yüklenir (T-46: ad kodlanarak gider)', async () => {
    // Kırılırsa: Tuğçe'nin "MİZAN …" dosyası gibi Türkçe harfli adlı dosyada istek hiç gitmez, kutu "Sunucuya ulaşılamadı." der
    const gorulen: { init?: RequestInit } = {}
    const ad = 'Şubat ekstresi İş Bankası ğ.xlsx'
    const sahte = kur([tanima(EKSTRE, gorulen),
      { yontem: 'POST', yol: '/api/mukellefler/m1/ekstreler', govde: { okunan: 1, eklenen: 1, mukerrer: 0, hareket_eklenen: 4, hareket_mukerrer: 0, ekstreler: [] } }])
    await birak(ad)
    expect(await kutu().findByText('Bunu banka ekstresi olarak okudum: Ziraat Bankası, 01.10.2026 – 31.10.2026, 4 hareket.')).toBeInTheDocument()
    expect(decodeURIComponent((gorulen.init?.headers as Record<string, string>)['X-Dosya-Adi'] ?? '')).toBe(ad)
    await userEvent.click(kutu().getByRole('button', { name: 'Yükle' }))
    expect(await kutu().findByText('1 ekstre okundu: 1 eklendi, 0 zaten vardı · 4 hareket eklendi, 0 zaten vardı.')).toBeInTheDocument()
    expect(yuklemeGitti(sahte, 'ekstreler')).toBe(true)
  })

  it('fotoğraf Z raporu mu diye sorulur; seçilince Z ucuna gider ve Belgeler sekmesi açılır', async () => {
    const sahte = kur([tanima({ sonuc: 'sor', bicim: 'jpeg', tur: null, ozet: null, adaylar: ['z_raporu'], neden: 'fotograf' }),
      { yontem: 'POST', yol: '/api/mukellefler/m1/zraporlari', govde: { id: 'z1' } }])
    await birak('z.jpg')
    expect(await kutu().findByText('Bu bir fotoğraf. Z raporu olarak yükleyeyim mi?')).toBeInTheDocument()
    expect(kutu().queryByRole('button', { name: 'Yükle' })).not.toBeInTheDocument()
    await userEvent.click(kutu().getByRole('button', { name: 'Z raporu olarak yükle' }))
    expect(await kutu().findByText('1 fotoğraf yüklendi.')).toBeInTheDocument()
    expect(yuklemeGitti(sahte, 'zraporlari')).toBe(true)
    await waitFor(() => expect(sekme('Belgeler')).toHaveAttribute('aria-current', 'page'))
  })

  it('emin olunmayan PDF iki adayla sorulur; tanınmayan dosyada neden söylenir', async () => {
    kur([tanima({ sonuc: 'sor', bicim: 'pdf', tur: null, ozet: null, adaylar: ['z_raporu', 'ekstre'], neden: 'pdf_metinsiz' })])
    await birak('tarama.pdf')
    expect(await kutu().findByText('Bu PDF taranmış, içinde yazı yok. Ne olduğunu seçer misiniz?')).toBeInTheDocument()
    expect(kutu().getAllByRole('button', { name: /olarak yükle$/ }).map((d) => d.textContent)).toEqual(['Z raporu olarak yükle', 'Banka ekstresi olarak yükle'])
    await userEvent.click(kutu().getByRole('button', { name: 'Vazgeç' }))
    expect(kutu().getByText(/Dosyayı buraya bırakın/)).toBeInTheDocument()
  })

  it('e-faturaların hiçbiri bu mükellefin değilse Yükle yok; bir kısmıysa söylenir', async () => {
    kur([tanima({ sonuc: 'tanindi', bicim: 'zip', tur: 'efatura', adaylar: [], neden: null, ozet: { fatura: 2, gelen: 0, giden: 0, ilgisiz: 2, okunamayan: 1 } })])
    await birak('paket.zip')
    expect(await kutu().findByText('Bunu e-fatura olarak okudum: 2 fatura (0 alış, 0 satış).')).toBeInTheDocument()
    expect(kutu().getByText(/Faturaların hiçbiri bu mükellefin değil; yüklenmez/)).toBeInTheDocument()
    expect(kutu().getByText('1 dosya fatura olarak okunamadı.')).toBeInTheDocument()
    expect(kutu().queryByRole('button', { name: 'Yükle' })).not.toBeInTheDocument()
  })

  it('Başka tür seç yalnız açık türleri sunar; yükleme hatası sözlükten, başka türle yeniden denenir', async () => {
    const zKapali = { ...ACIK, ozellikler: { ...ACIK.ozellikler, z_raporu_okuma: false } }
    const sahte = kur([tanima({ sonuc: 'tanindi', bicim: 'xlsx', tur: 'mizan', adaylar: [], neden: null, ozet: { hesap: 92, isletme: 'ÖRNEK GIDA', bitis: '2026-12-31' } }),
      { yontem: 'POST', yol: '/api/mukellefler/m1/defter', durum: 400, govde: { kod: 'defter_okunamadi', mesaj: 'başlık yok' } }], zKapali)
    await birak('mizan.xlsx')
    expect(await kutu().findByText('Bunu mizan olarak okudum: 92 hesap, dönem sonu 31.12.2026.')).toBeInTheDocument()
    expect(kutu().getByText('Dosyadaki işletme: ÖRNEK GIDA')).toBeInTheDocument()
    await userEvent.click(kutu().getByRole('button', { name: 'Başka tür seç' }))
    expect(kutu().getAllByRole('button', { name: /olarak yükle$/ }).map((d) => d.textContent)).toEqual(
      ['E-fatura olarak yükle', 'Banka ekstresi olarak yükle', 'Yevmiye defteri olarak yükle'])
    await userEvent.click(kutu().getByRole('button', { name: 'Yevmiye defteri olarak yükle' }))
    expect(await kutu().findByText('Dosya yevmiye defteri olarak okunamadı.')).toBeInTheDocument()
    expect(yuklemeGitti(sahte, 'mizan')).toBe(false)
    await userEvent.click(kutu().getByRole('button', { name: 'Başka tür seç' }))
    expect(kutu().getByRole('button', { name: 'Yükle' })).toBeInTheDocument()
  })

  it('tanınmayan dosya nedenini söyler; birden çok dosya bırakılırsa yalnız ilki alınır ve söylenir', async () => {
    const sahte = kur([tanima({ sonuc: 'taninmadi', bicim: 'xls', tur: null, ozet: null, adaylar: [], neden: 'xls' })])
    await screen.findByRole('region', { name: 'Dosya yükle' })
    const dosyalar = ['eski.xls', 'b.xls', 'c.xls'].map((ad) => new File([new Uint8Array([1])], ad))
    fireEvent.drop(screen.getByRole('region', { name: 'Dosya yükle' }), { dataTransfer: { files: dosyalar } })
    expect(await kutu().findByText('Bu dosyayı tanıyamadım.')).toBeInTheDocument()
    expect(kutu().getByText(/Eski Excel biçimi \(\.xls\)/)).toBeInTheDocument()
    expect(kutu().getByText('Bir seferde bir dosya: yalnız ilki alındı, öteki 2 dosya alınmadı.')).toBeInTheDocument()
    expect(kutu().queryByRole('button', { name: 'Yükle' })).not.toBeInTheDocument()
    expect(sahte.mock.calls.filter(([u]) => String(u).includes('/dosya-tani'))).toHaveLength(1)
  })

  it('defter diye tanınan dosyaya "Mizan olarak yükle" sunulmaz; özelliği kapalı türde başka tür sunulmaz', async () => {
    // Kırılırsa: kutu sonucu belli bir seçenek sunar (mizan ucu yevmiye defterini reddeder, T-33)
    kur([tanima({ sonuc: 'tanindi', bicim: 'xlsx', tur: 'defter', adaylar: [], neden: null, ozet: { fis: 2, tutmayan: 0, ilk: '2026-09-03', son: '2026-09-10' } })])
    await birak('yevmiye.xlsx')
    expect(await kutu().findByText('Bunu yevmiye defteri olarak okudum: 2 fiş, 03.09.2026 – 10.09.2026.')).toBeInTheDocument()
    await userEvent.click(kutu().getByRole('button', { name: 'Başka tür seç' }))
    expect(kutu().getAllByRole('button', { name: /olarak yükle$/ }).map((d) => d.textContent)).toEqual(
      ['E-fatura olarak yükle', 'Banka ekstresi olarak yükle', 'Z raporu olarak yükle'])
    await userEvent.click(kutu().getByRole('button', { name: 'Vazgeç' }))
    expect(kutu().getByText(/Dosyayı buraya bırakın/)).toBeInTheDocument()
  })

  it('özelliği kapalı tür için başka tür seçeneği yok', async () => {
    kur([tanima({ sonuc: 'taninmadi', bicim: 'xlsx', tur: null, ozet: null, adaylar: [], neden: 'kapali' })])
    await birak('yevmiye.xlsx')
    expect(await kutu().findByText('Bu tür dosya için özellik açık değil.')).toBeInTheDocument()
    expect(kutu().queryByRole('button', { name: 'Başka tür seç' })).not.toBeInTheDocument()
  })

  it('T-50: birden çok dosya — hepsine bakılır, faturalar birlikte sunulur, fatura olmayan adıyla söylenir; "Yükle"ye basılmadan yükleme yok; yalnız faturalar sırayla yüklenir, tek özet, Belgeler sekmesi açılır', async () => {
    // Kırılırsa: yalnız ilk dosya alınır (Tuğçe'nin 4. maddesi), fatura olmayan dosya fatura diye gönderilir ya da sorulmadan kaydedilir
    const TANIMALAR: Record<string, Tanima> = { 'a.xml': fatura(1, 1, 0), 'paket.zip': fatura(3, 2, 0, 1), 'ekim.xlsx': EKSTRE }
    const SONUCLAR: Record<string, object> = {
      'a.xml': { okunan: 1, eklenen: 1, mukerrer: 0, hatali: 0, atlanan: 0, belgeler: [], hatalar: [], atlananlar: [] },
      'paket.zip': { okunan: 3, eklenen: 2, mukerrer: 0, hatali: 1, atlanan: 0, belgeler: [], hatalar: [{ dosya: 'f3.xml', kod: 'ilgisiz_belge', mesaj: '' }], atlananlar: [] },
    }
    const sahte = kur([{ yontem: 'POST', yol: '/api/mukellefler/m1/dosya-tani', govde: (init: RequestInit | undefined) => TANIMALAR[adi(init)] },
      { yontem: 'POST', yol: '/api/mukellefler/m1/belgeler', govde: (init: RequestInit | undefined) => SONUCLAR[adi(init)] }], TOPLU)
    await screen.findByRole('region', { name: 'Dosya yükle' })
    expect(kutu().getByText(/Birden çok faturayı birlikte bırakabilirsiniz\./)).toBeInTheDocument()
    expect(screen.getByLabelText('Dosya seç')).toHaveAttribute('multiple')
    birakCok(['a.xml', 'ekim.xlsx', 'paket.zip'])
    expect(await kutu().findByText('Bu 2 dosyayı e-fatura olarak okudum: 4 fatura (3 alış, 0 satış).')).toBeInTheDocument()
    expect(kutu().getByText('1 fatura bu mükellefin değil; onlar yüklenmez.')).toBeInTheDocument()
    expect(kutu().getByText('Fatura olmayan 1 dosya bu yüklemeye girmez; onları tek tek yükleyin:')).toBeInTheDocument()
    expect(within(kutu().getByRole('list', { name: 'Fatura olmayan dosyalar' })).getByText('ekim.xlsx')).toBeInTheDocument()
    expect(sahte.mock.calls.filter(([u]) => String(u).includes('/dosya-tani')).map(([, init]) => adi(init))).toEqual(['a.xml', 'ekim.xlsx', 'paket.zip'])
    expect(yuklemeGitti(sahte, 'belgeler')).toBe(false)
    await userEvent.click(kutu().getByRole('button', { name: '2 dosyayı yükle' }))
    expect(await kutu().findByText('2 dosyada 4 fatura okundu: 3 eklendi, 0 zaten vardı (atlandı).')).toBeInTheDocument()
    expect(kutu().getByText('1 fatura bu mükellefin değil: eklenmedi.')).toBeInTheDocument()
    expect(sahte.mock.calls.filter(([u, init]) => String(u).startsWith('/api/mukellefler/m1/belgeler') && init?.method === 'POST').map(([, init]) => adi(init)))
      .toEqual(['a.xml', 'paket.zip'])
    expect(yuklemeGitti(sahte, 'ekstreler')).toBe(false)
    await waitFor(() => expect(sekme('Belgeler')).toHaveAttribute('aria-current', 'page'))
  })

  it('T-50: toplu faturaların hiçbiri bu mükellefin değilse "Yükle" yok', async () => {
    // Kırılırsa: başka mükellefin faturaları yüklenmeye çalışılır (sunucu reddeder ama müşavir boşuna bekler)
    kur([{ yontem: 'POST', yol: '/api/mukellefler/m1/dosya-tani', govde: fatura(1, 0, 0, 1) }], TOPLU)
    await screen.findByRole('region', { name: 'Dosya yükle' })
    birakCok(['a.xml', 'b.xml'])
    expect(await kutu().findByText('Bu 2 dosyayı e-fatura olarak okudum: 2 fatura (0 alış, 0 satış).')).toBeInTheDocument()
    expect(kutu().getByText(/Faturaların hiçbiri bu mükellefin değil; yüklenmez/)).toBeInTheDocument()
    expect(kutu().queryByRole('button', { name: /dosyayı yükle$/ })).not.toBeInTheDocument()
  })

  it('T-50: birden çok dosyada hiç fatura yoksa ilk dosyayla devam edilir, öteki dosyaların alınmadığı söylenir; Vazgeç kutuyu boşaltır', async () => {
    const sahte = kur([tanima(EKSTRE)], TOPLU)
    await screen.findByRole('region', { name: 'Dosya yükle' })
    birakCok(['ekim.xlsx', 'kasim.xlsx'])
    expect(await kutu().findByText('Bunu banka ekstresi olarak okudum: Ziraat Bankası, 01.10.2026 – 31.10.2026, 4 hareket.')).toBeInTheDocument()
    expect(kutu().getByText('Birden çok dosya yalnız faturalarda birlikte yüklenir: yalnız ilki alındı, öteki 1 dosya alınmadı.')).toBeInTheDocument()
    expect(kutu().getByText('ekim.xlsx')).toBeInTheDocument()
    expect(sahte.mock.calls.filter(([u]) => String(u).includes('/dosya-tani'))).toHaveLength(2)
    await userEvent.click(kutu().getByRole('button', { name: 'Vazgeç' }))
    expect(kutu().getByText(/Dosyayı buraya bırakın/)).toBeInTheDocument()
  })
})
