/**
 * Ölçüm panosu (T-11, K-8): özet kutular sunucunun oranlarını yüzde olarak ve hedef cümlesiyle gösterir; karar yokken oranlar tire ve
 * açıklama (sıfır yüzde gösterilmez); seviye (ortalama güvenle), kaynak (sözlük adıyla), banka eşleştirme ve mükellef tabloları; dönem
 * seçimi sunucuya bas / bit, kapsam seçimi mukellef_id olarak gider ve mükellef görünümünde mükellef tablosu yoktur; sunucu hatası hata
 * metniyle (rakam yok); mükellef listesi gelmezse uyarı ve büro görünümü sürer; özellik kapalıyken sayfa kapalı, istek yok, rayda düğme
 * yok. Dönem aralığı saf: son 30 gün bugünü sayar, ay ve yıl sınırını doğru geçer. T-5 c: okunamayan PDF ekstreler bankaya göre tabloda
 * (banka yoksa "anlaşılamadı" ya da "taranmış"), liste boşsa açıklama; sunucu alanı göndermezse (PDF bayrağı kapalı) bölüm yok.
 * Kırılırsa: pano yanlış dönemin ya da başka mükellefin ölçümünü gösterir, karar yokken %0 der, hedef karşılaştırması kaybolur.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import type { Olcum as OlcumVerisi, OlcumSeviyesi, SeviyeSatiri } from '../src/api/olcum'
import Kabuk from '../src/bilesenler/Kabuk'
import { donemAraligi } from '../src/olcum/donem'
import Olcum from '../src/sayfalar/Olcum'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const bos = (seviye: OlcumSeviyesi): SeviyeSatiri => ({ seviye, karar: 0, onay: 0, oran: null, ort_guven: null })
const SEVIYE_BOS = [bos('yuksek'), bos('orta'), bos('dusuk')]
const VERI: OlcumVerisi = {
  donem: { bas: null, bit: null },
  hedefler: { otomatik: '0.70', yuksek_duzeltme: '0.05' },
  oneri: {
    karar: 3, onaylanan: 2, duzeltilen: 1, otomatik_oran: '0.667', duzeltme_oran: '0.333', yuksek_karar: 2, yuksek_duzeltilen: 0,
    yuksek_duzeltme_oran: '0.000', kalibrasyon_hatasi: '0.233',
    seviyeler: [{ seviye: 'yuksek', karar: 2, onay: 2, oran: '1.000', ort_guven: '0.9500000000' },
                { seviye: 'orta', karar: 1, onay: 0, oran: '0.000', ort_guven: '0.7000000000' }, bos('dusuk')],
    kaynaklar: [{ kaynak: 'gecmis', karar: 2, onay: 2, oran: '1.000' }, { kaynak: 'varsayilan', karar: 1, onay: 0, oran: '0.000' }],
    bekleyen: 4, uygulanamaz: 1, sure_medyan_saniye: 5400,
  },
  ters: { kayit: 3, ters: 1, oran: '0.333' },
  eslesme: { karar: 5, onay: 4, oran: '0.800', seviyeler: [{ seviye: 'yuksek', karar: 5, onay: 4, oran: '0.800', ort_guven: null }, bos('orta'), bos('dusuk')] },
  mukellefler: [{ id: 'm1', unvan: 'Deneme Yem Ltd.', karar: 3, onay: 2, otomatik_oran: '0.667', bekleyen: 4, sure_medyan_saniye: 5400 }],
}
const BOS: OlcumVerisi = {
  ...VERI,
  oneri: {
    ...VERI.oneri, karar: 0, onaylanan: 0, duzeltilen: 0, otomatik_oran: null, duzeltme_oran: null, yuksek_karar: 0, yuksek_duzeltilen: 0,
    yuksek_duzeltme_oran: null, kalibrasyon_hatasi: null, seviyeler: SEVIYE_BOS, kaynaklar: [], bekleyen: 0, uygulanamaz: 0, sure_medyan_saniye: null,
  },
  ters: { kayit: 0, ters: 0, oran: null }, eslesme: { karar: 0, onay: 0, oran: null, seviyeler: SEVIYE_BOS }, mukellefler: [],
}
const LISTE = { yol: '/api/mukellefler', govde: { mukellefler: [{ id: 'm1', unvan: 'Deneme Yem Ltd.' }, { id: 'm2', unvan: 'Başka Ltd.' }] } }
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<Olcum />, oturum, '/olcum', '/olcum')
const kutu = (etiket: string) => screen.getByText(etiket).closest('.kart') as HTMLElement
const satirlar = (ad: string) =>
  within(screen.getByRole('table', { name: ad })).getAllByRole('row').slice(1).map((r) => within(r).getAllByRole('cell').map((c) => c.textContent))

afterEach(() => vi.restoreAllMocks())

describe('Ölçüm panosu', () => {
  it('özet kutular yüzde ve hedef cümlesiyle; seviye, kaynak, eşleştirme ve mükellef tabloları', async () => {
    sahteFetch([{ yol: '/api/olcum', govde: VERI }, LISTE])
    ciz()
    await screen.findByText('Değişmeden onaylanan')
    expect(within(kutu('Değişmeden onaylanan')).getByText('%67')).toBeInTheDocument()
    expect(within(kutu('Değişmeden onaylanan')).getByText('3 karardan 2 öneri olduğu gibi onaylandı · hedef: en az %70')).toBeInTheDocument()
    expect(within(kutu('Yüksek güvende düzeltilen')).getByText('%0')).toBeInTheDocument()
    expect(within(kutu('Yüksek güvende düzeltilen')).getByText('2 yüksek güvenli öneriden 0 düzeltildi · hedef: %5 altı')).toBeInTheDocument()
    expect(within(kutu('Kalibrasyon hatası')).getByText('23 puan')).toBeInTheDocument()
    expect(within(kutu('Belge başına süre')).getByText('2 sa')).toBeInTheDocument()
    expect(within(kutu('Onay bekleyen')).getByText('4')).toBeInTheDocument()
    expect(within(kutu('Onay bekleyen')).getByText('Şu an · önerisi çıkmayan (elle kaydedilecek): 1')).toBeInTheDocument()
    expect(within(kutu('Sonradan ters çevrilen')).getByText('%33')).toBeInTheDocument()
    expect(satirlar('Güven seviyesine göre')).toEqual([['Yüksek', '2', '%100', '%95'], ['Orta', '1', '%0', '%70'], ['Düşük', '0', '—', '—']])
    expect(satirlar('Önerinin kaynağına göre')).toEqual([['Geçmiş defterden', '2', '%100'], ['Varsayılan', '1', '%0']])
    expect(satirlar('Banka eşleştirme')).toEqual([['Yüksek', '5', '%80'], ['Orta', '0', '—'], ['Düşük', '0', '—']])
    expect(screen.getByText('Eşleştirme önerilerine verilen kararlar: 5 karardan 4 onay.')).toBeInTheDocument()
    expect(satirlar('Mükelleflere göre')).toEqual([['Deneme Yem Ltd.', '3', '%67', '4', '2 sa']])
  })

  it('dönem bas / bit, kapsam mukellef_id olarak gider; mükellef görünümünde mükellef tablosu yok', async () => {
    const f = sahteFetch([{ yol: '/api/olcum', govde: VERI }, LISTE])
    ciz()
    await screen.findByRole('table', { name: 'Mükelleflere göre' })
    const olcumIstekleri = () => f.mock.calls.map(([u]) => String(u)).filter((u) => u.startsWith('/api/olcum'))
    expect(olcumIstekleri()).toEqual(['/api/olcum'])
    await userEvent.click(screen.getByRole('button', { name: 'Son 30 gün' }))
    await waitFor(() => expect(olcumIstekleri().at(-1)).toMatch(/^\/api\/olcum\?bas=\d{4}-\d{2}-\d{2}&bit=\d{4}-\d{2}-\d{2}$/))
    expect(screen.getByRole('button', { name: 'Son 30 gün' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByText(/^\d{2}\.\d{2}\.\d{4} – \d{2}\.\d{2}\.\d{4} arasında verilen kararlar$/)).toBeInTheDocument()
    await userEvent.selectOptions(await screen.findByRole('combobox', { name: /Kapsam/ }), 'm1')
    await waitFor(() => expect(olcumIstekleri().at(-1)).toMatch(/^\/api\/olcum\?mukellef_id=m1&bas=\d{4}-\d{2}-\d{2}&bit=\d{4}-\d{2}-\d{2}$/))
    await screen.findByRole('table', { name: 'Güven seviyesine göre' })
    expect(screen.queryByRole('table', { name: 'Mükelleflere göre' })).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Tüm zamanlar' }))
    await waitFor(() => expect(olcumIstekleri().at(-1)).toBe('/api/olcum?mukellef_id=m1'))
  })

  it('karar yokken oranlar tire ve açıklama görünür; sıfır yüzde gösterilmez', async () => {
    sahteFetch([{ yol: '/api/olcum', govde: BOS }, LISTE])
    ciz()
    expect(await screen.findByText('Bu dönemde karar verilmiş öneri yok; oranlar ilk kararlarla dolar.')).toBeInTheDocument()
    for (const etiket of ['Değişmeden onaylanan', 'Yüksek güvende düzeltilen', 'Kalibrasyon hatası', 'Belge başına süre', 'Sonradan ters çevrilen'])
      expect(within(kutu(etiket)).getByText('—')).toBeInTheDocument()
    expect(screen.queryByText('%0')).toBeNull()
    expect(screen.getAllByText('Bu dönemde karar yok.')).toHaveLength(2)
  })

  it('sunucu hatasında hata metni, rakam yok; mükellef listesi gelmezse uyarı, büro görünümü sürer', async () => {
    sahteFetch([{ yol: '/api/olcum', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }, LISTE])
    const sayfa = ciz()
    expect(await screen.findByText('Sunucuda beklenmeyen bir hata oluştu.')).toBeInTheDocument()
    expect(screen.queryByText('Değişmeden onaylanan')).toBeNull()
    sayfa.unmount()
    sahteFetch([{ yol: '/api/olcum', govde: VERI }, { yol: '/api/mukellefler', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }])
    ciz()
    expect(await screen.findByText('Mükellef listesi alınamadı; yalnız büro geneli gösteriliyor. (Sunucuda beklenmeyen bir hata oluştu.)')).toBeInTheDocument()
    expect(await screen.findByRole('table', { name: 'Mükelleflere göre' })).toBeInTheDocument()
  })

  it('okunamayan PDF ekstreler bankaya göre; boşsa açıklama; alan yoksa bölüm yok', async () => {
    const pdf = [{ banka: 'Garanti BBVA', neden: 'pdf_taninmadi' as const, belge: 2, deneme: 3 },
                 { banka: null, neden: 'pdf_taninmadi' as const, belge: 1, deneme: 1 }, { banka: null, neden: 'pdf_metinsiz' as const, belge: 1, deneme: 2 }]
    sahteFetch([{ yol: '/api/olcum', govde: { ...VERI, pdf_taninmayan: pdf } }, LISTE])
    const { unmount } = ciz()
    await screen.findByText('Okunamayan PDF ekstreler')
    expect(satirlar('Okunamayan PDF ekstreler')).toEqual([['Garanti BBVA', '2', '3'], ['Banka anlaşılamadı', '1', '1'], ['Taranmış (metin yok)', '1', '2']])
    unmount()
    sahteFetch([{ yol: '/api/olcum', govde: { ...VERI, pdf_taninmayan: [] } }, LISTE])
    const ikinci = ciz()
    expect(await screen.findByText('Bu dönemde okunamayan PDF ekstre yok.')).toBeInTheDocument()
    ikinci.unmount()
    sahteFetch([{ yol: '/api/olcum', govde: VERI }, LISTE])
    ciz()
    await screen.findByText('Değişmeden onaylanan')
    expect(screen.queryByText('Okunamayan PDF ekstreler')).not.toBeInTheDocument()
  })

  it('özellik kapalıyken sayfa kapalı, istek yok, rayda düğme yok; açıkken düğme var', () => {
    const kapali = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, olcum_panosu: false } }
    const f = sahteFetch([])
    const sayfa = ciz(kapali)
    expect(screen.getByText('Ölçüm panosu kapalı')).toBeInTheDocument()
    expect(f).not.toHaveBeenCalled()
    sayfa.unmount()
    const ray = oturumluCiz(<Kabuk />, kapali)
    expect(screen.queryByRole('link', { name: 'Ölçüm' })).toBeNull()
    ray.unmount()
    oturumluCiz(<Kabuk />)
    expect(screen.getByRole('link', { name: 'Ölçüm' })).toBeInTheDocument()
  })
})

describe('ölçüm dönemi', () => {
  it('son 30 gün bugünü sayar, ay ve yıl sınırını geçer; bu ay ayın 1’inden; tüm zamanlar sınırsız', () => {
    expect(donemAraligi('hepsi', new Date(2026, 10, 19))).toEqual({})
    expect(donemAraligi('son30', new Date(2026, 10, 19))).toEqual({ bas: '2026-10-21', bit: '2026-11-19' })
    expect(donemAraligi('son30', new Date(2026, 2, 1))).toEqual({ bas: '2026-01-31', bit: '2026-03-01' })
    expect(donemAraligi('son30', new Date(2027, 0, 10))).toEqual({ bas: '2026-12-12', bit: '2027-01-10' })
    expect(donemAraligi('buay', new Date(2026, 10, 19))).toEqual({ bas: '2026-11-01', bit: '2026-11-19' })
  })
})
