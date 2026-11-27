/**
 * Onay panelinde dönem (T-17): açık ayda fiş tarihi ve KDV dönemi belgeden gelir ve kararla gider; belge kapanmış aya düşüyorsa
 * alanlar boş, uyarı görünür, seçilmeden Onayla kapalı; seçilince seçilen tarihler gider; önceki yıl faturası hatırlatılır ve
 * sunucunun uyarısı bildirime yazılır; özellik kapalıyken seçici yok, istek gövdesiz.
 * Kırılırsa: kayıt müşavirin görmediği bir tarihle yazılır ya da kapanmış aya onay düğmesi açılır.
 */
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { KararSonucu, KuyrukOgesi, OnaySayilari } from '../src/api/onay'
import OnayKuyrugu from '../src/sayfalar/OnayKuyrugu'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const OGE: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.950', seviye: 'yuksek', kaynak: 'kural',
  satirlar: [
    { hesap_kodu: '153.01.001', hesap_adi: 'TİCARİ MAL A', borc: '1000.00', alacak: '0.00', aciklama: '', yeni_hesap: false },
    { hesap_kodu: '320.01.001', hesap_adi: 'ARI YEM SAN. LTD.', borc: '0.00', alacak: '1000.00', aciklama: '', yeni_hesap: false },
  ],
  nedenler: [], kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }],
  kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'v1', olusturuldu: '2026-11-04T10:00:00Z',
  numara: 'ABC2026000000001', yon: 'gelen', tur: 'efatura', tarih: '2026-08-12', karsi_taraf_unvan: 'Arı Yem Ltd.', karsi_taraf_kimlik: '1234567890',
  odenecek: '1000.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null, kapanmis_ay: null,
}
const SAYILAR: OnaySayilari = {
  bekleyen: 1, bekleyen_yuksek: 1, bekleyen_orta: 0, bekleyen_dusuk: 0, ertelenen: 0, uygulanamaz: 0, onaylanan: 0, duzeltilen: 0, bugun_onaylanan: 0, bugun_duzeltilen: 0,
  kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } },
}
const KARAR = (ek: Partial<KararSonucu> = {}): KararSonucu => ({
  kayit_id: 'k1', durum: 'onaylandi', karar: 'onay', ogrenilen: { kural_id: null, kural: null, kural_durumu: null, cari: null, geri_bildirim: [] },
  sayilar: { ...SAYILAR, bekleyen: 0 }, ...ek,
})

function kur(oge: KuyrukOgesi, karar: KararSonucu = KARAR()) {
  const govdeler: unknown[] = []
  sahteFetch([
    { yol: '/api/onay/kuyruk', govde: { oneriler: [oge], sayilar: SAYILAR } },
    { yontem: 'POST', yol: '/api/onay/o1/onayla', govde: (init: RequestInit | undefined) => { govdeler.push(init?.body ? JSON.parse(String(init.body)) : null); return karar } },
  ])
  return govdeler
}
const ciz = (oturum = YONETICI_OTURUMU) => oturumluCiz(<OnayKuyrugu />, oturum, '/onay', '/onay')

describe('onay panelinde dönem', () => {
  it('açık ayda tarihler belgeden gelir ve kararla gider', async () => {
    const govdeler = kur(OGE)
    ciz()
    expect(await screen.findByLabelText('Fiş tarihi')).toHaveValue('2026-08-12')
    expect(screen.getByLabelText('KDV dönemi')).toHaveValue('2026-08')
    expect(screen.getByText('Kapanmış ay yok.')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    await waitFor(() => expect(govdeler).toEqual([{ fis_tarihi: '2026-08-12', kdv_donemi: '2026-08' }]))
  })

  it('kapanmış ayda alanlar boş, seçilmeden onay yok; seçilince seçilen gider', async () => {
    const govdeler = kur({ ...OGE, kapanmis_ay: '2026-08' })
    ciz()
    expect(await screen.findByText('Belge tarihi kapanmış aya düşüyor (Ağustos 2026 kapalı). Fiş tarihini ve KDV dönemini açık bir aydan seç.')).toBeInTheDocument()
    expect(screen.getByLabelText('Fiş tarihi')).toHaveValue('')
    expect(screen.getByRole('button', { name: 'Onayla' })).toBeDisabled()
    const fis = screen.getByLabelText('Fiş tarihi')
    await userEvent.type(fis, '2026-08-20')
    expect(screen.queryByText('Fiş tarihini ve KDV dönemini seç.')).toBeNull() // kapanmış ayda üstteki uyarı zaten bunu söylüyor
    expect(screen.getByRole('button', { name: 'Onayla' })).toBeDisabled()
    await userEvent.type(screen.getByLabelText('KDV dönemi'), '2026-09')
    expect(await screen.findByText('Fiş tarihi kapanmış aya düşüyor.')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Onayla' })).toBeDisabled()
    await userEvent.clear(fis)
    await userEvent.type(fis, '2026-09-03')
    await waitFor(() => expect(screen.getByRole('button', { name: 'Onayla' })).toBeEnabled())
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    await waitFor(() => expect(govdeler).toEqual([{ fis_tarihi: '2026-09-03', kdv_donemi: '2026-09' }]))
  })

  it('önceki yıl faturası hatırlatılır, sunucunun uyarısı bildirime yazılır', async () => {
    kur({ ...OGE, tarih: '2025-12-20', kapanmis_ay: '2025-12' }, KARAR({ uyarilar: ['onceki_yil_faturasi'], fis_tarihi: '2026-01-05', kdv_donemi: '2026-01' }))
    ciz()
    await userEvent.type(await screen.findByLabelText('Fiş tarihi'), '2026-01-05')
    await userEvent.type(screen.getByLabelText('KDV dönemi'), '2026-01')
    const uyari = 'Belge önceki yıla ait: maliyet hesabını (681 / 689) ve KDV indirim süresini kontrol et.'
    expect(await screen.findByText(uyari)).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Onayla' }))
    expect(await screen.findByText(`Kayıt onaylandı. ${uyari}`)).toBeInTheDocument()
  })

  it('özellik kapalıyken seçici yok, istek gövdesiz', async () => {
    const govdeler = kur(OGE)
    ciz({ ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, kayit_donemi: false } })
    await userEvent.click(await screen.findByRole('button', { name: 'Onayla' }))
    await waitFor(() => expect(govdeler).toEqual([null]))
    expect(screen.queryByLabelText('Fiş tarihi')).toBeNull()
  })
})
