/**
 * İşleme merkezi (T-51; K-84; ozellikler.isleme_merkezi): onay kuyruğu iki sütun — üstte sayı kartları, gezinme çubuğu (önceki / sonraki,
 * süzgeç), solda belge hep açık, sağda fiş ve karar (borç = alacak satırı; "Belgeyi göster" yok). Belgede iki düğme: Standart görünüm
 * (programın okuduğu bilgiler) ve GİB görünümü (faturanın kendi şablonu, çerçevede); seçim hatırlanır ve sonraki faturada da kullanılır,
 * GİB görünümü olmayan faturada düğme kapalı ve nedeni yazılı; sunucu görünüm yerine hata verirse sözlükten söylenir. Z raporunda düğme
 * yok (fotoğraf). Bayrak kapalıyken eski ekran (liste + "Belgeyi göster").
 * Kırılırsa: müşavir faturayı göremeden onaylar, seçtiği görünüm her faturada sıfırlanır, var olmayan GİB görünümü boş çerçeve açar ya da
 * eski ekran bayrak kapalıyken değişir.
 */
import { fireEvent, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { beforeEach, describe, expect, it } from 'vitest'
import type { Fatura } from '../src/api/belgeler'
import type { KuyrukOgesi, OnaySayilari } from '../src/api/onay'
import type { ZRaporu } from '../src/api/zraporlari'
import OnayKuyrugu from '../src/sayfalar/OnayKuyrugu'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const TARAF = { kimlik: '1234567890', kimlik_turu: 'vkn' as const, unvan: 'Yıldız Yem San. A.Ş.', vergi_dairesi: 'Ceyhan', il: 'Adana', ilce: 'Ceyhan', adres: 'Sanayi Cad. No 5' }
const fatura = (numara: string, satici: string): Fatura => ({
  belge_turu: 'efatura', profil: 'TEMELFATURA', tur: 'SATIS', ettn: `e-${numara}`, numara, tarih: '2026-11-03', saat: '10:15:00', para_birimi: 'TRY',
  satici: { ...TARAF, unvan: satici }, alici: { ...TARAF, kimlik: '3850123456', unvan: 'Örnek Gıda Ltd.' },
  kalemler: [{ sira: '1', ad: 'Piliç yemi', aciklama: '', miktar: '1200', birim: 'KGM', birim_adi: 'Kilogram', birim_fiyat: '10.30', iskonto: '0.00', tutar: '12360.00',
    kdv_orani: '20', kdv_tutari: '2472.00', diger_vergi: '0.00', tevkifat_orani: null, satici_kodu: '' }],
  vergiler: [], tevkifatlar: [],
  toplamlar: { mal_hizmet: '12360.00', iskonto: '0.00', ek_ucret: '0.00', vergiler_haric: '12360.00', vergi: '2472.00', kdv: '2472.00', vergiler_dahil: '14832.00',
    tevkifat: '0.00', yuvarlama: '0.00', odenecek: '14832.00' },
  odeme: null, notlar: ['Ödeme 30 gün içinde.'], kaynak_dosya: 'a.xml', uyarilar: [], tutarli: true,
})
const OGE1: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.250', seviye: 'dusuk', kaynak: 'kelime',
  satirlar: [
    { hesap_kodu: '770', hesap_adi: 'GENEL YÖNETİM GİDERLERİ', borc: '12360.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '191.01.020', hesap_adi: '%20 İNDİRİLECEK KDV', borc: '2472.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '320.30.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.', borc: '0.00', alacak: '14832.00', aciklama: '', yeni_hesap: false },
  ],
  nedenler: [{ kod: 'hesap_varsayilan', etki: '-0.25', ayrinti: { hesap: '770', ad: 'GENEL YÖNETİM GİDERLERİ', kalem: 'Piliç yemi' } }],
  kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }],
  kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'v1', olusturuldu: '2026-11-04T10:00:00Z',
  numara: 'YLD2026000000001', yon: 'gelen', tur: 'efatura', tarih: '2026-11-03', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', karsi_taraf_kimlik: '1234567890',
  odenecek: '14832.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null,
}
const OGE2: KuyrukOgesi = { ...OGE1, id: 'o2', belge_id: 'b2', numara: 'KKT2026000000002', karsi_taraf_unvan: 'Kuzey Kırtasiye Ltd. Şti.', seviye: 'yuksek' }
const OGE_Z: KuyrukOgesi = { ...OGE1, id: 'oz', belge_id: 'bz', tur: 'z_raporu', numara: '42', z_raporu_id: 'z1', karsi_taraf_unvan: '' }
const SAYILAR: OnaySayilari = {
  bekleyen: 2, bekleyen_yuksek: 1, bekleyen_orta: 0, bekleyen_dusuk: 1, ertelenen: 0, uygulanamaz: 0, onaylanan: 4, duzeltilen: 1, bugun_onaylanan: 3, bugun_duzeltilen: 1,
  kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } },
}
const Z: ZRaporu = {
  id: 'z1', durum: 'tutarli', dosya_adi: 'z.jpg', gorsel_turu: 'image/jpeg', belge_id: 'bz', kayit_id: null, yukleyen: 'tugce',
  yuklendi: '2026-11-03T21:50:00Z', guncellendi: '2026-11-03T21:50:00Z', kontroller: [{ kod: 'vkn', sonuc: 'gecti', ayrinti: {} }],
  alanlar: { tarih: '2026-11-03', saat: '21:45', z_no: '42', fis_no: '7', cihaz_no: 'AB1234567890', vkn: '3850123456', toplam: '1301.00', topkdv: '201.00',
    kdv_dagilimi: [{ oran: 20, brut: '1301.00', kdv: '201.00' }], odemeler: { nakit: '301.00', kredi_karti: '1000.00' }, kumulatif_toplam: null,
    kumulatif_kdv: null, mali_fis_sayisi: 35 },
}
const ACIK = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, isleme_merkezi: true } }
const kurallar = (ogeler: KuyrukOgesi[] = [OGE1, OGE2]): FetchKurali[] => [
  { yol: '/api/onay/kuyruk', govde: { oneriler: ogeler, sayilar: SAYILAR } },
  { yol: '/api/mukellefler/m1/belgeler/b1', govde: { id: 'b1', icerik: fatura('YLD2026000000001', 'Yıldız Yem San. A.Ş.'), gib_gorunumu: true } },
  { yol: '/api/mukellefler/m1/belgeler/b2', govde: { id: 'b2', icerik: fatura('KKT2026000000002', 'Kuzey Kırtasiye Ltd. Şti.'), gib_gorunumu: false } },
  { yontem: 'POST', yol: '/api/onay/o1/onayla', govde: { kayit_id: 'k1', durum: 'onaylandi', karar: 'onay', ogrenilen: { kural_id: null, kural: null, kural_durumu: null, cari: null, geri_bildirim: [] },
    sayilar: { ...SAYILAR, bekleyen: 1 } } },
]
const ciz = (oturum = ACIK) => oturumluCiz(<OnayKuyrugu />, oturum, '/onay', '/onay')
const belgeBolmesi = () => within(screen.getByRole('region', { name: 'Belge görünümü' }))
const bolmeyiBekle = async () => within(await screen.findByRole('region', { name: 'Belge görünümü' }))
const gezinme = () => within(screen.getByRole('navigation', { name: 'Belgeler arasında gezinme' }))

beforeEach(() => localStorage.clear())

describe('işleme merkezi', () => {
  it('bayrak kapalıyken eski ekran: liste ve "Belgeyi göster"; görünüm düğmeleri ve gezinme yok', async () => {
    sahteFetch(kurallar())
    ciz(YONETICI_OTURUMU)
    expect(await screen.findByText('2 belge bekliyor')).toBeInTheDocument()
    expect(within(screen.getByRole('list', { name: 'Onay kuyruğu' })).getAllByRole('button')).toHaveLength(2)
    expect(screen.getByRole('button', { name: 'Belgeyi göster' })).toBeInTheDocument()
    expect(screen.queryByRole('navigation', { name: 'Belgeler arasında gezinme' })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Standart görünüm' })).not.toBeInTheDocument()
  })

  it('bayrak açıkken iki sütun: sayı kartları, gezinme, belge hep açık, fiş ve borç = alacak; önceki / sonraki', async () => {
    sahteFetch(kurallar())
    ciz()
    expect(await screen.findByText('Onay bekleyen')).toBeInTheDocument()
    for (const kart of ['Kontrol gerekli', 'Hazır', 'Bugün onaylanan']) expect(screen.getAllByText(kart).length).toBeGreaterThan(0)
    expect(screen.getByText('4')).toBeInTheDocument() // bugün onaylanan 3 + düzeltilen 1
    expect(gezinme().getByText('1 / 2')).toBeInTheDocument()
    expect(gezinme().getByRole('button', { name: 'Önceki' })).toBeDisabled()
    expect(await belgeBolmesi().findByText('Yıldız Yem San. A.Ş.')).toBeInTheDocument()
    expect(belgeBolmesi().getByText('Ödeme 30 gün içinde.')).toBeInTheDocument()
    expect(belgeBolmesi().getByRole('button', { name: 'Standart görünüm' })).toHaveAttribute('aria-pressed', 'true')
    expect(screen.getByText('Borç 14.832,00 = Alacak 14.832,00')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Belgeyi göster' })).not.toBeInTheDocument()
    expect(screen.queryByRole('list', { name: 'Onay kuyruğu' })).not.toBeInTheDocument()
    await userEvent.click(gezinme().getByRole('button', { name: 'Sonraki' }))
    expect(gezinme().getByText('2 / 2')).toBeInTheDocument()
    expect(await belgeBolmesi().findByText('Kuzey Kırtasiye Ltd. Şti.')).toBeInTheDocument()
    expect(gezinme().getByRole('button', { name: 'Sonraki' })).toBeDisabled()
  })

  it('GİB görünümü: çerçeve faturanın adresini açar; seçim hatırlanır; görünümü olmayan faturada düğme kapalı, neden yazılı', async () => {
    sahteFetch(kurallar())
    ciz()
    await (await bolmeyiBekle()).findByText('Yıldız Yem San. A.Ş.')
    await userEvent.click(belgeBolmesi().getByRole('button', { name: 'GİB görünümü' }))
    expect(belgeBolmesi().getByTitle('GİB görünümü')).toHaveAttribute('src', '/api/mukellefler/m1/belgeler/b1/gib-gorunumu')
    expect(belgeBolmesi().getByTitle('GİB görünümü')).toHaveAttribute('sandbox', 'allow-same-origin') // betik çalışmaz
    expect(localStorage.getItem('constat.belgeGorunumu')).toBe('gib')
    await userEvent.click(gezinme().getByRole('button', { name: 'Sonraki' }))
    expect(await belgeBolmesi().findByText('Kuzey Kırtasiye Ltd. Şti.')).toBeInTheDocument()
    expect(belgeBolmesi().getByRole('button', { name: 'GİB görünümü' })).toBeDisabled()
    expect(belgeBolmesi().getByText(/Bu faturanın GİB görünümü yok/)).toBeInTheDocument()
    expect(belgeBolmesi().queryByTitle('GİB görünümü')).not.toBeInTheDocument()
    await userEvent.click(gezinme().getByRole('button', { name: 'Önceki' }))
    expect(await belgeBolmesi().findByTitle('GİB görünümü')).toBeInTheDocument() // seçim sıfırlanmadı
  })

  it('GİB görünümü yerine sunucu hata verirse çerçeve kalkar, hata sözlükten söylenir', async () => {
    localStorage.setItem('constat.belgeGorunumu', 'gib')
    sahteFetch(kurallar())
    ciz()
    const cerceve = await (await bolmeyiBekle()).findByTitle('GİB görünümü')
    Object.defineProperty(cerceve, 'contentDocument', { value: { contentType: 'application/json', body: { textContent: '{"kod":"gib_gorunumu_uretilemedi","mesaj":"x"}' } } })
    fireEvent.load(cerceve)
    expect(await belgeBolmesi().findByText('Faturanın görünüm şablonu uygulanamadı; Standart görünümü kullanın.')).toBeInTheDocument()
    expect(belgeBolmesi().queryByTitle('GİB görünümü')).not.toBeInTheDocument()
  })

  it('onay sağdaki panelden gider; öğe çıkar, sıradaki açılır', async () => {
    const sahte = sahteFetch(kurallar())
    ciz()
    await (await bolmeyiBekle()).findByText('Yıldız Yem San. A.Ş.')
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    await waitFor(() => expect(sahte.mock.calls.some(([u, i]) => String(u) === '/api/onay/o1/onayla' && i?.method === 'POST')).toBe(true))
    expect(await belgeBolmesi().findByText('Kuzey Kırtasiye Ltd. Şti.')).toBeInTheDocument()
    expect(gezinme().getByText('1 / 1')).toBeInTheDocument()
  })

  it('Z raporunda görünüm düğmesi yok: fotoğraf ve alanlar', async () => {
    const sahte = sahteFetch([{ yol: '/api/mukellefler/m1/zraporlari/z1/gorsel', govde: { gorsel: 'jpeg' } },
      { yol: '/api/mukellefler/m1/zraporlari/z1', govde: Z }, ...kurallar([OGE_Z])])
    ciz()
    const bolme = await bolmeyiBekle()
    expect(await bolme.findByText(/AB1234567890/)).toBeInTheDocument() // okunan alanların salt okunur özeti (cihaz no)
    expect(bolme.queryByRole('button', { name: 'Standart görünüm' })).not.toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).includes('/belgeler/bz'))).toBe(false)
  })
})
