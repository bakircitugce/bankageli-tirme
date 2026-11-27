/**
 * Sabit kıymet soruları (T-29; K-49 d): üç cevaptan hesap türü (saf kural), kalemin satırının taşınması ve onay ekranında akış — sorular
 * görünür, cevaba göre hesap söylenir, "Bu hesapla düzelt" düzeltme tablosunu o hesapla açar, kaydet o satırı gönderir.
 * Kırılırsa: bir yıldan kısa kullanılacak ya da bakım olan alış sabit kıymete yazılır; kullanıma hazır olmayan varlık doğrudan
 * sabit kıymete gider; ya da müşavirin cevabı kayda yansımaz.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { KararSonucu, KuyrukOgesi, OnaySayilari } from '../src/api/onay'
import type { OneriSatiri } from '../src/api/oneriler'
import { satirlariDegistir, sonuc, type SabitKiymetNedeni } from '../src/onay/sabitKiymet'
import OnayKuyrugu from '../src/sayfalar/OnayKuyrugu'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const NEDEN: SabitKiymetNedeni & Record<string, unknown> = {
  kalem: 'Dizüstü bilgisayar', hesap: '255.01.001', ad: 'BÜRO DEMİRBAŞLARI', tur: 'demirbas', tutar: '30000.00', birim: '30000.00', yil: 2026,
  sinir: '12000', liste_no: '4.1', omur: 4, oran: '25,00', sorular: ['kullanim_suresi', 'varlik_turu', 'kullanima_hazir'],
  alternatifler: {
    sabit: { kod: '255.01.001', ad: 'BÜRO DEMİRBAŞLARI', yeni: false }, gider: { kod: '770.01.004', ad: 'GİDER YAZILABİLEN KÜÇÜK DEMİRBAŞLAR', yeni: false },
    bakim: { kod: '770.01.003', ad: 'BAKIM ONARIM GİDERLERİ', yeni: false }, yatirim: { kod: '258', ad: 'Yapılmakta Olan Yatırımlar', yeni: true },
  },
}
const SATIRLAR: OneriSatiri[] = [
  { hesap_kodu: '255.01.001', hesap_adi: 'BÜRO DEMİRBAŞLARI', borc: '30000.00', alacak: '0.00', aciklama: 'Dizüstü bilgisayar', yeni_hesap: false },
  { hesap_kodu: '191.01.020', hesap_adi: '%20 İNDİRİLECEK KDV', borc: '6000.00', alacak: '0.00', aciklama: 'KDV %20', yeni_hesap: false },
  { hesap_kodu: '320.01.004', hesap_adi: 'YILDIZ YEM SAN. A.Ş.', borc: '0.00', alacak: '36000.00', aciklama: 'Yıldız Yem San. A.Ş.', yeni_hesap: false },
]
const OGE: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.800', seviye: 'orta', kaynak: 'kelime',
  satirlar: SATIRLAR,
  nedenler: [{ kod: 'hesap_kelime', etki: '-0.05', ayrinti: { hesap: '255.01.001', ad: 'BÜRO DEMİRBAŞLARI', kategori: 'demirbas', kalem: 'Dizüstü bilgisayar' } },
    { kod: 'sabit_kiymet', etki: '-0.15', ayrinti: NEDEN }],
  kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }],
  kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'v1', olusturuldu: '2026-11-04T10:00:00Z',
  numara: 'BLG2026000000028', yon: 'gelen', tur: 'efatura', tarih: '2026-10-05', karsi_taraf_unvan: 'Yıldız Yem San. A.Ş.', karsi_taraf_kimlik: '1234567890',
  odenecek: '36000.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null,
}
const SAYILAR: OnaySayilari = {
  bekleyen: 1, bekleyen_yuksek: 0, bekleyen_orta: 1, bekleyen_dusuk: 0, ertelenen: 0, uygulanamaz: 0, onaylanan: 0, duzeltilen: 0, bugun_onaylanan: 0, bugun_duzeltilen: 0,
  kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } },
}
const KARAR: KararSonucu = { kayit_id: 'k1', durum: 'duzeltildi', karar: 'duzeltme', ogrenilen: { kural_id: null, kural: null, kural_durumu: null, cari: null, geri_bildirim: [] }, sayilar: SAYILAR }

describe('sabit kıymet soruları', () => {
  it('cevaplardan hesap türü: kısa kullanım gider, bakım gider, değer artırıcı ve hazır varlık sabit, hazır olmayan yatırım', () => {
    expect(sonuc({})).toBeNull()
    expect(sonuc({ kullanim_suresi: 'kisa' })).toBe('gider')
    expect(sonuc({ varlik_turu: 'bakim' })).toBe('bakim')
    expect(sonuc({ kullanim_suresi: 'uzun' })).toBeNull()
    expect(sonuc({ kullanim_suresi: 'uzun', varlik_turu: 'deger' })).toBe('sabit')
    expect(sonuc({ kullanim_suresi: 'uzun', varlik_turu: 'ayri' })).toBeNull()
    expect(sonuc({ kullanim_suresi: 'uzun', varlik_turu: 'ayri', kullanima_hazir: 'hayir' })).toBe('yatirim')
    expect(sonuc({ kullanim_suresi: 'uzun', varlik_turu: 'ayri', kullanima_hazir: 'evet' })).toBe('sabit')
  })

  it('yalnız kalemin satırı taşınır; açıklama tutmazsa o hesaptaki ilk borç satırı', () => {
    const yeni = satirlariDegistir(SATIRLAR, NEDEN, 'gider')
    expect(yeni.map((s) => s.hesap_kodu)).toEqual(['770.01.004', '191.01.020', '320.01.004'])
    const yatirim = satirlariDegistir([{ hesap_kodu: '255.01.001', hesap_adi: 'BÜRO DEMİRBAŞLARI', borc: '30000.00', alacak: '0.00', aciklama: 'Başka ad', yeni_hesap: false }, ...SATIRLAR.slice(1)], NEDEN, 'yatirim')[0]
    expect(yatirim).toMatchObject({ hesap_kodu: '258', yeni_hesap: true, borc: '30000.00' })
  })

  it('onay ekranında sorular; kullanıma hazır değilse yatırım hesabıyla düzeltilir ve gönderilir', async () => {
    let govde: { satirlar: { hesap_kodu: string; borc: string }[] } | null = null
    sahteFetch([{ yol: '/api/onay/kuyruk', govde: { oneriler: [OGE], sayilar: SAYILAR } },
      { yontem: 'POST', yol: '/api/onay/o1/duzelt', govde: (init: RequestInit | undefined) => { govde = JSON.parse(String(init?.body)); return KARAR } }])
    oturumluCiz(<OnayKuyrugu />, YONETICI_OTURUMU, '/onay', '/onay')
    expect(await screen.findByText('"Dizüstü bilgisayar" sabit kıymet mi? Program bunları faturadan bilemez')).toBeInTheDocument()
    expect(screen.getByText('Resmî faydalı ömür listesinde 4.1: 4 yıl, amortisman oranı %25,00')).toBeInTheDocument()
    expect(screen.getByText(/"Dizüstü bilgisayar" sabit kıymet olarak önerildi → 255.01.001 BÜRO DEMİRBAŞLARI/)).toBeInTheDocument()
    const grup = (ad: string) => within(screen.getByRole('group', { name: ad }))
    await userEvent.click(grup('Bir yıldan uzun kullanılacak mı?').getByLabelText('Evet'))
    await userEvent.click(grup('Bu alış ne?').getByLabelText('Ayrı bir varlık'))
    await userEvent.click(grup('Kullanıma hazır mı?').getByLabelText('Evet'))
    expect(screen.getByText('Önerildiği gibi sabit kıymet: 255.01.001 BÜRO DEMİRBAŞLARI')).toBeInTheDocument()
    expect(screen.queryByRole('button', { name: 'Bu hesapla düzelt' })).not.toBeInTheDocument()
    await userEvent.click(grup('Kullanıma hazır mı?').getByLabelText('Hayır, henüz değil'))
    expect(screen.getByText('Yapılmakta olan yatırım: 258 Yapılmakta Olan Yatırımlar (hesap planında yok: açılmalı)')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Bu hesapla düzelt' }))
    expect(screen.getByLabelText('Hesap 1')).toHaveValue('258')
    await userEvent.click(screen.getByRole('button', { name: 'Düzeltmeyi kaydet' }))
    expect(await screen.findByText(/Düzeltme kaydedildi\./)).toBeInTheDocument()
    expect(govde!.satirlar[0]).toMatchObject({ hesap_kodu: '258', borc: '30000.00' })
  })
})
