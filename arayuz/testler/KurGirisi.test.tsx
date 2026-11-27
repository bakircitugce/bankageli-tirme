/**
 * Kur girişi ve K-37 nedenleri (T-16 b, T-16 c): faturada kur yoksa öneri panelinde kur kutusu; "35,1234" noktalı metin olarak gider,
 * gelen öneri satırlarıyla görünür, kutu kalkar; anlaşılmayan kur gönderilmez; eski yolun nedeni engeliyle ekran dilinde.
 * Kırılırsa: kursuz dövizli fatura hiç önerilemez, kur virgüllü yazılınca sunucuya yanlış gider ya da neden ham kodla görünür.
 */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { Oneri } from '../src/api/oneriler'
import { kurMetni } from '../src/bilesenler/oneri/KurGirisi'
import OnerilenKayit from '../src/bilesenler/oneri/OnerilenKayit'
import { yerTutucular } from '../src/bilesenler/oneri/OneriParcalari'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'
import { oturumluCiz, sahteFetch } from './yardimci'

const BOS: Oneri = {
  id: 'o1', belge_id: 'b1', durum: 'uygulanamaz', uygulanabilir: false, guven: '0.000', seviye: 'dusuk', kaynak: 'yok', satirlar: [],
  nedenler: [{ kod: 'doviz_kur_yok', etki: '-1', ayrinti: { para_birimi: 'USD' } }], kontroller: [], kural_id: null, golge_kural_id: null,
  golge_hesap: '', motor_surumu: 'v1', olusturuldu: '2026-11-21T10:00:00Z', numara: 'USD2026000000001', yon: 'gelen', tur: 'efatura', tarih: '2026-10-05',
  karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', karsi_taraf_kimlik: '1234567890', odenecek: '4445.65', tutarli: true,
}
const DOLU: Oneri = {
  ...BOS, durum: 'bekliyor', uygulanabilir: true, guven: '0.700', seviye: 'orta', kaynak: 'kelime',
  satirlar: [{ hesap_kodu: '770', hesap_adi: 'GENEL YÖNETİM GİDERLERİ', borc: '128063.00', alacak: '0.00', aciklama: 'Yazılım', yeni_hesap: true },
    { hesap_kodu: '191', hesap_adi: 'İndirilecek KDV', borc: '25612.60', alacak: '0.00', aciklama: 'KDV %20', yeni_hesap: true },
    { hesap_kodu: '320', hesap_adi: 'Satıcılar', borc: '0.00', alacak: '153675.60', aciklama: 'Yıldız Yem', yeni_hesap: true }],
  nedenler: [{ kod: 'doviz_kur', etki: '-0.10', ayrinti: { para_birimi: 'USD', kur: '34.5678', tarih: '2026-10-04', doviz_tutar: '4445.65', tutar: '153675.60' } },
    { kod: 'doviz_kur_elle', etki: '-0.05', ayrinti: { para_birimi: 'USD', kur: '34.5678', tarih: '2026-10-04' } }, { kod: 'doviz_geriye', etki: '0', ayrinti: {} }],
}

describe('kur girişi', () => {
  it('kur metni: virgül ya da nokta, en çok altı ondalık, sıfırdan büyük', () => {
    expect(kurMetni('35,1234')).toBe('35.1234')
    expect(kurMetni(' 35.5 ')).toBe('35.5')
    expect(kurMetni('0')).toBeNull()
    expect(kurMetni('1.234,56')).toBeNull()
    expect(kurMetni('35,1234567')).toBeNull()
    expect(kurMetni('otuz')).toBeNull()
  })

  it('faturada kur yoksa kutu çıkar; girilen kur noktalı gider, öneri gelir, kutu kalkar', async () => {
    let govde: unknown = null
    sahteFetch([{ yontem: 'POST', yol: '/api/mukellefler/m1/belgeler/b1/kur', govde: (init: RequestInit | undefined) => { govde = JSON.parse(String(init?.body)); return DOLU } },
      { yol: '/api/mukellefler/m1/belgeler/b1/oneri', govde: BOS }])
    oturumluCiz(<OnerilenKayit mukellefId="m1" belgeId="b1" />)
    expect(await screen.findByText('Faturada kur yok: kuru siz yazın')).toBeInTheDocument()
    const kaydet = screen.getByRole('button', { name: 'Kurla öneri üret' })
    expect(kaydet).toBeDisabled()
    await userEvent.type(screen.getByLabelText('1 USD = ? TL'), '34,5678')
    await userEvent.type(screen.getByLabelText('Kurun tarihi (isteğe bağlı)'), '2026-10-04')
    await userEvent.click(kaydet)
    expect(await screen.findByText('Faturada kur yoktu; müşavirin girdiği kur kullanıldı: 1 USD = 34,5678 TL')).toBeInTheDocument()  // kur Türkçe ekranda virgüllü, bütün haneleriyle
    expect(govde).toEqual({ oran: '34.5678', tarih: '2026-10-04' })
    expect(screen.getByText('GENEL YÖNETİM GİDERLERİ')).toBeInTheDocument()
    expect(screen.queryByText('Faturada kur yok: kuru siz yazın')).not.toBeInTheDocument()
  })

  it('eski yolun nedeni engeliyle iki dilde', () => {
    const a = { engel: 'cok_oran' }
    expect(cevir(tr, 'oneri.neden.doviz_tutar_tutar', yerTutucular(a, 'tr'))).toBe('Faturada birden çok KDV oranı var: tutarlar ayrı ayrı kurla çevrildi, matrah farktan (ödenecekten geriye hesap bu faturaya uymuyor)')
    expect(cevir(en, 'oneri.neden.doviz_tutar_tutar', yerTutucular(a, 'en'))).toMatch(/^The invoice has more than one VAT rate: /)
  })
})
