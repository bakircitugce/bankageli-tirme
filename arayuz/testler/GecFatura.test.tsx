/**
 * Geç gelen fatura, ekran (T-17 b; K-39): önizleme yalnız tarihler sorunsuz ve kayıt belgenin yılından sonraya düşünce istenir; KDV
 * süresi belge yılını izleyen yılın aralığında biter; indirilecek KDV borcu hem öneri hem düzeltme yazımında görülür. Onay ekranında
 * tarih seçilince satırlar sunucunun kuralıyla düzeltme tablosuna konur, nedenler yazılır, kaydet o satırları tarihlerle gönderir;
 * müşavir elle düzeltiyorsa üstüne yazılmaz, "kurala göre yeniden kur" düğmesi çıkar; aynı yıla dönülünce kuralın satırları kalkar;
 * süresi geçmiş KDV 191'de duruyorsa açık uyarı; özellik kapalıyken önizleme istenmez.
 * Kırılırsa: önceki yılın gideri bu yılın giderine ya da süresi geçmiş KDV indirime girer, müşavirin elle düzeltmesi sessizce silinir.
 */
import { fireEvent, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { GecFaturaOnizleme, KararSonucu, KuyrukOgesi, OnaySayilari } from '../src/api/onay'
import type { OneriSatiri } from '../src/api/oneriler'
import { indirilecekKdvVar, kdvSuresiGecti, onizlemeGerekli } from '../src/onay/gecFatura'
import OnayKuyrugu from '../src/sayfalar/OnayKuyrugu'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const SATIRLAR: OneriSatiri[] = [
  { hesap_kodu: '770.01.001', hesap_adi: 'AKARYAKIT GİD.', borc: '1000.00', alacak: '0.00', aciklama: 'Akaryakıt', yeni_hesap: false },
  { hesap_kodu: '191.01.020', hesap_adi: '%20 İNDİRİLECEK KDV', borc: '200.00', alacak: '0.00', aciklama: 'KDV %20', yeni_hesap: false },
  { hesap_kodu: '320.01.004', hesap_adi: 'YILDIZ PETROL A.Ş.', borc: '0.00', alacak: '1200.00', aciklama: 'Yıldız Petrol A.Ş.', yeni_hesap: false },
]
const OGE: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.800', seviye: 'orta', kaynak: 'kelime',
  satirlar: SATIRLAR, nedenler: [], kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }],
  kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'v1', olusturuldu: '2026-01-04T10:00:00Z',
  numara: 'YLD2025000000099', yon: 'gelen', tur: 'efatura', tarih: '2025-12-20', karsi_taraf_unvan: 'Yıldız Petrol A.Ş.', karsi_taraf_kimlik: '1234567890',
  odenecek: '1200.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null, kapanmis_ay: null,
}
const SAYILAR: OnaySayilari = {
  bekleyen: 1, bekleyen_yuksek: 0, bekleyen_orta: 1, bekleyen_dusuk: 0, ertelenen: 0, uygulanamaz: 0, onaylanan: 0, duzeltilen: 0, bugun_onaylanan: 0, bugun_duzeltilen: 0,
  kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } },
}
const KARAR: KararSonucu = { kayit_id: 'k1', durum: 'duzeltildi', karar: 'duzeltme', ogrenilen: { kural_id: null, kural: null, kural_durumu: null, cari: null, geri_bildirim: [] }, sayilar: SAYILAR,
  uyarilar: ['onceki_yil_faturasi'] }
const KURULMUS: GecFaturaOnizleme = {
  uygulanir: true,
  satirlar: [{ ...SATIRLAR[0]!, hesap_kodu: '689.01.002', hesap_adi: 'DİĞER OLAĞANDIŞI GİDER VE ZARARLAR' }, SATIRLAR[1]!, SATIRLAR[2]!],
  nedenler: [{ kod: 'gec_fatura_gider', yil: 2025, hesap: '689.01.002' }, { kod: 'gec_fatura_kdv_kalir', son_donem: '2026-12' }],
}
const ACIK = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, gec_fatura: true } }

function kur(oturum = ACIK, onizleme: GecFaturaOnizleme = KURULMUS) {
  const istekler: { yol: string; govde: unknown }[] = []
  sahteFetch([{ yol: '/api/onay/kuyruk', govde: { oneriler: [OGE], sayilar: SAYILAR } },
    { yontem: 'POST', yol: '/api/onay/o1/gec-fatura', govde: (init: RequestInit | undefined) => { istekler.push({ yol: 'gec', govde: JSON.parse(String(init?.body)) }); return onizleme } },
    { yontem: 'POST', yol: '/api/onay/o1/duzelt', govde: (init: RequestInit | undefined) => { istekler.push({ yol: 'duzelt', govde: JSON.parse(String(init?.body)) }); return KARAR } }])
  oturumluCiz(<OnayKuyrugu />, oturum, '/onay', '/onay')
  return istekler
}
const tarih = (etiket: string, deger: string) => fireEvent.change(screen.getByLabelText(etiket), { target: { value: deger } })

describe('geç gelen fatura', () => {
  it('önizleme koşulu, KDV süresi ve indirilecek KDV borcu', () => {
    expect(onizlemeGerekli('2025-12-20', { fis_tarihi: '2025-12-31', kdv_donemi: '2025-12' }, null)).toBe(false)
    expect(onizlemeGerekli('2025-12-20', { fis_tarihi: '2026-01-10', kdv_donemi: '2026-01' }, null)).toBe(true)
    expect(onizlemeGerekli('2025-12-20', { fis_tarihi: '2026-01-10', kdv_donemi: '' }, null)).toBe(false)
    expect(onizlemeGerekli('2025-12-20', { fis_tarihi: '2026-01-10', kdv_donemi: '2026-01' }, '2026-01')).toBe(false)
    expect([kdvSuresiGecti('2025-12-20', '2026-12'), kdvSuresiGecti('2025-12-20', '2027-01'), kdvSuresiGecti('2025-12-20', '')]).toEqual([false, true, false])
    expect(indirilecekKdvVar(SATIRLAR)).toBe(true)
    expect(indirilecekKdvVar([{ hesap_kodu: '191.01.020', borc: '2.572,00' }])).toBe(true)
    expect(indirilecekKdvVar([{ hesap_kodu: '191.01.020', borc: '' }, { hesap_kodu: '689.01.002', borc: '200.00' }])).toBe(false)
  })

  it('tarih sonraki yıla düşünce satırlar kuralla kurulur, nedenler yazılır, kaydet tarihlerle gönderir; aynı yıla dönünce kalkar', async () => {
    const istekler = kur()
    await screen.findByText('Yıldız Petrol A.Ş.', { selector: 'h2' })
    tarih('Fiş tarihi', '2026-01-10')
    expect(await screen.findByText(/satırlar geç gelen fatura kuralına göre yeniden kuruldu/)).toBeInTheDocument()
    expect(screen.getByLabelText('Hesap 1')).toHaveValue('689.01.002')
    expect(screen.getByText('2025 yılının gideri bu yılın gideri olamaz: 689.01.002 hesabına alındı.')).toBeInTheDocument()
    expect(screen.getByText('KDV indirilecek hesapta kaldı; en geç Aralık 2026 döneminde indirilebilir.')).toBeInTheDocument()
    expect(istekler[0]).toEqual({ yol: 'gec', govde: { fis_tarihi: '2026-01-10', kdv_donemi: '2025-12' } })
    tarih('Fiş tarihi', '2025-12-31')
    expect(screen.queryByLabelText('Hesap 1')).not.toBeInTheDocument()
    expect(screen.queryByText(/yeniden kuruldu/)).not.toBeInTheDocument()
    tarih('Fiş tarihi', '2026-01-10')
    expect(await screen.findByLabelText('Hesap 1')).toHaveValue('689.01.002')
    await userEvent.click(screen.getByRole('button', { name: 'Düzeltmeyi kaydet' }))
    expect(await screen.findByText(/Düzeltme kaydedildi\./)).toBeInTheDocument()
    const kayit = istekler.find((i) => i.yol === 'duzelt')!.govde as { satirlar: { hesap_kodu: string }[]; fis_tarihi: string; kdv_donemi: string }
    expect([kayit.satirlar[0]!.hesap_kodu, kayit.fis_tarihi, kayit.kdv_donemi]).toEqual(['689.01.002', '2026-01-10', '2025-12'])
  })

  it('müşavir elle düzeltiyorsa üstüne yazılmaz; düğmeyle yeniden kurulur', async () => {
    const istekler = kur()
    await screen.findByText('Yıldız Petrol A.Ş.', { selector: 'h2' })
    await userEvent.click(screen.getByRole('button', { name: 'Düzelt' }))
    fireEvent.change(screen.getByLabelText('Hesap 1'), { target: { value: '760.01.001' } })
    tarih('Fiş tarihi', '2026-01-10')
    expect(screen.getByLabelText('Hesap 1')).toHaveValue('760.01.001')
    expect(istekler).toEqual([])
    await userEvent.click(screen.getByRole('button', { name: 'Kurala göre yeniden kur' }))
    expect(await screen.findByText(/yeniden kuruldu/)).toBeInTheDocument()
    expect(screen.getByLabelText('Hesap 1')).toHaveValue('689.01.002')
  })

  it('süresi geçmiş KDV indirilecek hesapta duruyorsa açık uyarı', async () => {
    kur(ACIK, { uygulanir: false, satirlar: SATIRLAR, nedenler: [] })
    await screen.findByText('Yıldız Petrol A.Ş.', { selector: 'h2' })
    tarih('KDV dönemi', '2027-01')
    tarih('Fiş tarihi', '2027-01-10')
    expect(await screen.findByText(/KDV’nin indirim süresi geçti ama KDV hâlâ indirilecek hesapta/)).toBeInTheDocument()
  })

  it('özellik kapalıyken önizleme istenmez, uyarı yok', async () => {
    const istekler = kur(YONETICI_OTURUMU)
    await screen.findByText('Yıldız Petrol A.Ş.', { selector: 'h2' })
    tarih('KDV dönemi', '2027-01')
    tarih('Fiş tarihi', '2027-01-10')
    expect(istekler).toEqual([])
    expect(screen.queryByText(/KDV’nin indirim süresi geçti/)).not.toBeInTheDocument()
    expect(screen.queryByLabelText('Hesap 1')).not.toBeInTheDocument()
  })
})
