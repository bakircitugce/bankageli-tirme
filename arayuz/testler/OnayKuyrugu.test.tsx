/**
 * Onay kuyruğu ekranı (gerçek kuyruk): liste ve ilk öğenin paneli (satırlar, nedenler, kontroller, ölçüm); onayla sunucuya gider,
 * öğe çıkar, sıradaki açılır, öğrenilen söylenir; düzelt düzeltilmiş satırları gönderir; dengesiz düzeltme gönderilemez;
 * sonra sona atar; tutmayan belge olduğu gibi onaylanamaz; durum süzgeci (T-47: "Kontrol gerekli" / "Hazır"; güven yüzdesi,
 * üç seviye ve kalibrasyon satırı ekranda yok — Tuğçe 23.11: yüzde müşaviri incelemeden onaylamaya itebilir); belge ayrıntısı istenince çekilir; özellik
 * kapalıyken sayfa kapalı ve rayda düğme yok. T-26 b: tevkifatlı kayıttan öğrenilenler söylenir; sunucu bekleyen önerileri yenilediyse
 * liste sunucudan tazelenir (tazelenemezse söylenir). Kırılırsa: onay sunucuya gitmeden "onaylandı" denir ya da dengesiz kayıt gider;
 * öğrenilen tevkifat hesabı sıradaki öneride sayfa yenilenene kadar görünmez.
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { KararSonucu, KuyrukOgesi, OnaySayilari } from '../src/api/onay'
import type { OneriSatiri } from '../src/api/oneriler'
import Kabuk from '../src/bilesenler/Kabuk'
import OnayKuyrugu from '../src/sayfalar/OnayKuyrugu'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const SATIRLAR: OneriSatiri[] = [
  { hesap_kodu: '770', hesap_adi: 'GENEL YÖNETİM GİDERLERİ', borc: '12860.00', alacak: '0.00', aciklama: 'Piliç yemi', yeni_hesap: true },
  { hesap_kodu: '191.01.020', hesap_adi: '%20 İNDİRİLECEK KDV', borc: '2572.00', alacak: '0.00', aciklama: 'KDV %20', yeni_hesap: false },
  { hesap_kodu: '320.30.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.', borc: '0.00', alacak: '15432.00', aciklama: 'Yıldız Yem San. A.Ş.', yeni_hesap: true },
]
const OGE1: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.250', seviye: 'dusuk', kaynak: 'kelime',
  satirlar: SATIRLAR,
  nedenler: [
    { kod: 'hesap_varsayilan', etki: '-0.25', ayrinti: { hesap: '770', ad: 'GENEL YÖNETİM GİDERLERİ', kalem: 'Piliç yemi' } },
    { kod: 'cari_yeni', etki: '-0.25', ayrinti: { hesap: '320.30.001', ad: 'YILDIZ YEM SAN. A.Ş.', grup_yeni: true } },
  ],
  kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }, { kod: 'belge_dogrulamasi', sonuc: 'gecti', ayrinti: {} }],
  kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'v1', olusturuldu: '2026-11-04T10:00:00Z',
  numara: 'ABC2026000000001', yon: 'gelen', tur: 'efatura', tarih: '2026-10-05', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', karsi_taraf_kimlik: '1234567890',
  odenecek: '15432.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null,
}
const OGE2: KuyrukOgesi = {
  ...OGE1, id: 'o2', belge_id: 'b2', guven: '0.950', seviye: 'yuksek', kaynak: 'kural', numara: 'ABC2026000000002', yon: 'giden', karsi_taraf_unvan: 'Müşteri A.Ş.', odenecek: '14146.00',
  satirlar: [
    { hesap_kodu: '120.15.049', hesap_adi: 'MÜŞTERİ A.Ş.', borc: '14146.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '600.03.001', hesap_adi: 'Y.İÇİ SATIŞLAR % 20', borc: '0.00', alacak: '12860.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '391.99.020', hesap_adi: '%20 HESAPLANAN KDV', borc: '0.00', alacak: '1286.00', aciklama: '', yeni_hesap: false },
  ],
  nedenler: [{ kod: 'hesap_kural', etki: '0', ayrinti: { hesap: '600.03.001', ad: 'Y.İÇİ SATIŞLAR % 20', dogru: 3, kelime: '' } }],
}
const OGE3: KuyrukOgesi = {
  ...OGE1, id: 'o3', belge_id: 'b3', numara: 'ABC2026000000003', tutarli: false,
  kontroller: [{ kod: 'borc_alacak', sonuc: 'hata', ayrinti: {} }, { kod: 'belge_dogrulamasi', sonuc: 'hata', ayrinti: {} }],
}
const SAYILAR: OnaySayilari = {
  bekleyen: 3, bekleyen_yuksek: 1, bekleyen_orta: 0, bekleyen_dusuk: 2, ertelenen: 0, uygulanamaz: 0, onaylanan: 4, duzeltilen: 1, bugun_onaylanan: 2, bugun_duzeltilen: 1,
  kalibrasyon: { yuksek: { karar: 3, onay: 3 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 2, onay: 1 } },
}
const KARAR = (karar: 'onay' | 'duzeltme'): KararSonucu => ({
  kayit_id: 'k1', durum: karar === 'onay' ? 'onaylandi' : 'duzeltildi', karar,
  ogrenilen: { kural_id: 'r1', kural: '770', kural_durumu: 'golge', cari: '320.30.001', geri_bildirim: [] },
  sayilar: { ...SAYILAR, bekleyen: 2, bekleyen_dusuk: 1 },
})
const kurallar = (ek: FetchKurali[] = []): FetchKurali[] => [
  ...ek,
  { yol: '/api/onay/kuyruk', govde: { oneriler: [OGE1, OGE2, OGE3], sayilar: SAYILAR } },
  { yontem: 'POST', yol: '/api/onay/o1/onayla', govde: KARAR('onay') },
  { yontem: 'POST', yol: '/api/onay/o1/duzelt', govde: KARAR('duzeltme') },
  { yontem: 'POST', yol: '/api/onay/o1/ertele', govde: { ...OGE1, ertelendi: '2026-11-04T12:00:00Z' } },
]
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<OnayKuyrugu />, oturum, '/onay', '/onay')
const liste = () => within(screen.getByRole('list', { name: 'Onay kuyruğu' }))

describe('onay kuyruğu', () => {
  it('kuyruğu listeler, ilkini açar: satırlar, nedenler, kontroller, ölçüm', async () => {
    sahteFetch(kurallar())
    ciz()
    expect(await screen.findByText('3 belge bekliyor')).toBeInTheDocument()
    expect(liste().getAllByRole('button')).toHaveLength(3)
    expect(screen.getByRole('heading', { level: 2, name: 'Yıldız Yem San. A.Ş.' })).toBeInTheDocument()
    const panel = within(screen.getByRole('heading', { level: 2, name: 'Yıldız Yem San. A.Ş.' }).closest('section')!)
    expect(panel.getByText('Kontrol gerekli')).toBeInTheDocument()  // T-47: düşük güven → "Kontrol gerekli", yüzde yok
    expect(liste().getByText('Hazır')).toBeInTheDocument()  // yüksek güvenli öğe listede "Hazır"
    expect(screen.queryByText(/Güven %|%25|Düşük|Yüksek/)).toBeNull()
    expect(screen.getByText('"Piliç yemi" için kelime yok; varsayılan hesap 770 GENEL YÖNETİM GİDERLERİ')).toBeInTheDocument()
    expect(screen.getByText('Borç = alacak')).toBeInTheDocument()
    expect(screen.getByText('Bugün onaylanan')).toBeInTheDocument()
    expect(screen.queryByText(/Kalibrasyon/)).toBeNull()  // T-47: güven seviyesine göre kalibrasyon yalnız Ölçüm sayfasında
  })

  it('T-54: adreste ?oneri= varsa o öneri seçili açılır (Bugün panosunun "Onay kuyruğunda aç"ı); kuyrukta yoksa ilki', async () => {
    sahteFetch(kurallar())
    const { unmount } = oturumluCiz(<OnayKuyrugu />, YONETICI_OTURUMU, '/onay?oneri=o2', '/onay')
    await screen.findByText('3 belge bekliyor')
    const secili = () => liste().getAllByRole('button').find((d) => d.getAttribute('aria-current') === 'true')
    expect(secili()).toHaveTextContent('Müşteri A.Ş.')
    expect(screen.getByRole('heading', { level: 2, name: 'Müşteri A.Ş.' })).toBeInTheDocument()
    unmount()
    oturumluCiz(<OnayKuyrugu />, YONETICI_OTURUMU, '/onay?oneri=karara-baglanmis', '/onay')
    await screen.findByText('3 belge bekliyor')
    expect(secili()).toHaveTextContent('Yıldız Yem San. A.Ş.')
  })

  it('onayla sunucuya gider; öğe çıkar, sıradaki açılır, öğrenilen söylenir', async () => {
    const f = sahteFetch(kurallar())
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    expect(await screen.findByText('Kayıt onaylandı. Kural adayı: 770 (gölgede). Cari öğrenildi: 320.30.001.')).toBeInTheDocument()
    expect(f.mock.calls.some(([u, i]) => String(u).includes('/api/onay/o1/onayla') && i?.method === 'POST')).toBe(true)
    expect(screen.getByText('2 belge bekliyor')).toBeInTheDocument()
    // Çıkış animasyonu bitince öğe DOM'dan gider (framer-motion AnimatePresence)
    await waitFor(() => expect(liste().getAllByRole('button')).toHaveLength(2), { timeout: 2000 })
    expect(screen.getByRole('heading', { level: 2, name: 'Müşteri A.Ş.' })).toBeInTheDocument()
  })

  const TEVKIFATLI: KararSonucu = {
    ...KARAR('duzeltme'), ogrenilen: { kural_id: null, kural: null, kural_durumu: null, cari: null, geri_bildirim: [] }, yenilenen_oneri: 1,
    tevkifat: [{ rol: 'kesinti', anahtar: '30', hesap_kodu: '360.01.005', hesap_adi: '' }, { rol: 'sorumlu', anahtar: '20', hesap_kodu: '191.02.020', hesap_adi: '' }],
  }
  const YENILENMIS = { ...OGE2, nedenler: [{ kod: 'tevkifat_onaydan', etki: '0', ayrinti: { hesap: '191.02.020,360.01.005' } }] }

  it('T-26 b: tevkifat öğrenilince öğrenilen söylenir, bekleyen öneriler sunucudan tazelenir', async () => {
    let cagri = 0
    sahteFetch(kurallar([
      { yol: '/api/onay/kuyruk', govde: () => (++cagri === 1 ? { oneriler: [OGE1, OGE2, OGE3], sayilar: SAYILAR } : { oneriler: [YENILENMIS, OGE3], sayilar: { ...SAYILAR, bekleyen: 2 } }) },
      { yontem: 'POST', yol: '/api/onay/o1/onayla', govde: TEVKIFATLI },
    ]))
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    expect(await screen.findByText('Düzeltme kaydedildi. Tevkifat hesapları öğrenildi: 360.01.005, 191.02.020. Bekleyen 1 öneri buna göre yenilendi.')).toBeInTheDocument()
    expect(cagri).toBe(2)
    expect(await screen.findByText('Tevkifat hesapları onayınızdan öğrenildi: 191.02.020,360.01.005')).toBeInTheDocument()
  })

  it('T-27 b: öğrenilen KDV dışı vergi hesabı söylenir, "ana satıra" öğrenilen söylenmez', async () => {
    const VERGILI: KararSonucu = {
      ...TEVKIFATLI, tevkifat: undefined,
      vergi: [{ rol: 'vergi', anahtar: '4071', hesap_kodu: '770.01.007', hesap_adi: '' }, { rol: 'vergi', anahtar: '8006', hesap_kodu: '', hesap_adi: '' }],
    }
    let cagri = 0
    sahteFetch(kurallar([
      { yol: '/api/onay/kuyruk', govde: () => (++cagri === 1 ? { oneriler: [OGE1, OGE2, OGE3], sayilar: SAYILAR } : { oneriler: [OGE2, OGE3], sayilar: { ...SAYILAR, bekleyen: 2 } }) },
      { yontem: 'POST', yol: '/api/onay/o1/onayla', govde: VERGILI },
    ]))
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    expect(await screen.findByText('Düzeltme kaydedildi. KDV dışı vergi hesabı öğrenildi: 770.01.007. Bekleyen 1 öneri buna göre yenilendi.')).toBeInTheDocument()
    expect(cagri).toBe(2)
  })

  it('T-26 b: liste tazelenemezse söylenir, kuyruk eldekiyle sürer', async () => {
    let cagri = 0
    sahteFetch(kurallar([
      // sahteFetch önce gövdeyi sonra durumu sorar: sayaç gövdede artar
      { yol: '/api/onay/kuyruk', govde: () => (++cagri === 1 ? { oneriler: [OGE1, OGE2, OGE3], sayilar: SAYILAR } : { kod: 'sunucu_hatasi', mesaj: '' }), durum: () => (cagri === 1 ? 200 : 500) },
      { yontem: 'POST', yol: '/api/onay/o1/onayla', govde: TEVKIFATLI },
    ]))
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    expect(await screen.findByText(/Liste tazelenemedi; sayfayı yenileyin\./)).toBeInTheDocument()
    expect(screen.getByText('2 belge bekliyor')).toBeInTheDocument()
  })

  it('düzelt: hesap kodu değişir, kaydet düzeltilmiş satırları gönderir', async () => {
    let govde: { satirlar: { hesap_kodu: string; borc: string; alacak: string }[] } | null = null
    sahteFetch(kurallar([{ yontem: 'POST', yol: '/api/onay/o1/duzelt', govde: (init: RequestInit | undefined) => { govde = JSON.parse(String(init?.body)); return KARAR('duzeltme') } }]))
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(screen.getByRole('button', { name: 'Düzelt' }))
    const kod = screen.getByLabelText('Hesap 1')
    await userEvent.clear(kod)
    await userEvent.type(kod, '153.01.001')
    await userEvent.click(screen.getByRole('button', { name: 'Düzeltmeyi kaydet' }))
    expect(await screen.findByText(/Düzeltme kaydedildi\./)).toBeInTheDocument()
    expect(govde!.satirlar[0]).toMatchObject({ hesap_kodu: '153.01.001', borc: '12860.00', alacak: '0.00' })
    expect(govde!.satirlar).toHaveLength(3)
  })

  it('dengesiz düzeltme gönderilemez: kaydet kapalı, fark yazılır', async () => {
    const f = sahteFetch(kurallar())
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(screen.getByRole('button', { name: 'Düzelt' }))
    const borc = screen.getByLabelText('Borç 1')
    await userEvent.clear(borc)
    await userEvent.type(borc, '12.859,99')
    expect(screen.getByText('Borç ve alacak eşit değil: fark 0,01')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Düzeltmeyi kaydet' })).toBeDisabled()
    expect(f.mock.calls.some(([u]) => String(u).includes('/duzelt'))).toBe(false)
  })

  it('sonra: öğe kuyruğun sonuna gider, ertelendi işareti alır, sıradaki açılır', async () => {
    sahteFetch(kurallar())
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(screen.getByRole('button', { name: 'Sonra' }))
    expect(await screen.findByText('Belge kuyruğun sonuna alındı.')).toBeInTheDocument()
    const dugmeler = liste().getAllByRole('button')
    expect(dugmeler[2]).toHaveTextContent('ABC2026000000001')
    expect(dugmeler[2]).toHaveTextContent('Ertelendi')
    expect(screen.getByRole('heading', { level: 2, name: 'Müşteri A.Ş.' })).toBeInTheDocument()
    expect(screen.getByText('3 belge bekliyor · 1 ertelendi')).toBeInTheDocument()
  })

  it('tutmayan belge olduğu gibi onaylanamaz', async () => {
    sahteFetch(kurallar())
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(liste().getAllByRole('button')[2]!)
    expect(await screen.findByText('Belge tutmuyor; kayıt olduğu gibi onaylanamaz. Düzelt.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Onayla' })).toBeDisabled()
  })

  it('durum süzgeci listeyi daraltır (T-47: Kontrol gerekli = orta + düşük, Hazır = yüksek)', async () => {
    sahteFetch(kurallar())
    ciz()
    await screen.findByText('3 belge bekliyor')
    expect(screen.queryByRole('button', { name: /Yüksek|Orta|Düşük/ })).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Hazır · 1' }))
    await waitFor(() => expect(liste().getAllByRole('button')).toHaveLength(1), { timeout: 2000 })
    expect(screen.getByRole('heading', { level: 2, name: 'Müşteri A.Ş.' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Kontrol gerekli · 2' }))
    await waitFor(() => expect(liste().getAllByRole('button')).toHaveLength(2), { timeout: 2000 })
    expect(liste().queryByText('Hazır')).toBeNull()
  })

  it('belgeyi göster ayrıntıyı sunucudan çeker', async () => {
    const f = sahteFetch(kurallar())
    ciz()
    await screen.findByText('3 belge bekliyor')
    await userEvent.click(screen.getByRole('button', { name: 'Belgeyi göster' }))
    expect(f.mock.calls.some(([u]) => String(u).includes('/api/mukellefler/m1/belgeler/b1'))).toBe(true)
  })

  it('özellik kapalıyken sayfa kapalı durumu gösterir ve rayda düğme yok; açıkken düğme var', () => {
    const kapali = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, onay_kuyrugu: false } }
    sahteFetch([])
    const sayfa = ciz(kapali)
    expect(screen.getByText('Onay kuyruğu kapalı')).toBeInTheDocument()
    sayfa.unmount()
    const kapaliRay = oturumluCiz(<Kabuk />, kapali)
    expect(screen.queryByRole('link', { name: 'Onay kuyruğu' })).toBeNull()
    expect(screen.getByRole('link', { name: 'Mükellefler' })).toBeInTheDocument()
    kapaliRay.unmount()
    oturumluCiz(<Kabuk />)
    expect(screen.getByRole('link', { name: 'Onay kuyruğu' })).toBeInTheDocument()
  })

  it('T-34: ?mukellef= ile yalnız o mükellefin önerileri; sayılar listeden; "Bütün mükellefler" geri götürür; boşsa söylenir', async () => {
    // Kırılırsa: Bugün'deki "2 belge onay bekliyor" bütün büronun kuyruğunu açar ya da süzgeç sayıları başka mükelleflerinkini gösterir
    const adresler: string[] = []
    sahteFetch([{ yol: '/api/onay/kuyruk', govde: (_init: RequestInit | undefined, url: string) => {
      adresler.push(url)
      return { oneriler: [OGE1, OGE3], sayilar: SAYILAR }
    } }])
    const ilk = oturumluCiz(<OnayKuyrugu />, YONETICI_OTURUMU, '/onay?mukellef=m1', '/onay')
    expect(await screen.findByText('Yalnız Örnek Gıda Ltd.')).toBeInTheDocument()
    expect(adresler[0]).toContain('mukellef_id=m1')
    expect(screen.getByRole('button', { name: 'Hepsi · 2' })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Kontrol gerekli · 2' })).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Hazır · 0' }))
    expect(screen.getByText('Bu süzgeçte bekleyen belge yok.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Hepsi · 2' }))
    expect(screen.getByRole('link', { name: 'Bütün mükellefler' })).toHaveAttribute('href', '/onay')
    ilk.unmount()
    sahteFetch([{ yol: '/api/onay/kuyruk', govde: { oneriler: [], sayilar: SAYILAR } }])
    oturumluCiz(<OnayKuyrugu />, YONETICI_OTURUMU, '/onay?mukellef=m9', '/onay')
    expect(await screen.findByText('Bu mükellefin onay bekleyen belgesi yok.')).toBeInTheDocument()
    expect(screen.getByText('Yalnız seçilen mükellef')).toBeInTheDocument()
  })
})
