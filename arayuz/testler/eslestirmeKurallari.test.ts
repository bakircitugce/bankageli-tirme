/**
 * Banka eşleştirmenin saf kuralları: sekme, ilk dolu sekme, hareketin yönü, kilitli belge (hareketin kendi bağı hariç), aday
 * süzgeci ve sırası, seçim toplamı (kuruş); neden metni (tutar ekran dilinde, liste virgüllü, "elle"nin beş hâli); elle carinin olağan
 * kökü ve cari araması (K-28 a).
 * Kırılırsa: reddedilen hareket kaybolur, başka harekete bağlı fatura aday görünür ya da "tutuyor" yanlış söylenir.
 */
import { describe, expect, it } from 'vitest'
import type { BelgeOzeti } from '../src/api/belgeler'
import type { BankaCarisi, Eslesme } from '../src/api/eslesmeler'
import { nedenAnahtari, nedenMetni } from '../src/bilesenler/eslestirme/nedenMetni'
import { adayBelgeler, adaylariSirala, cariAdaylari, cariKoku, gosterilenSekme, gruplandir, hareketYonu, karsiHesapAdaylari, kilitliBelgeler, mutlak, secimToplami, sekmesi } from '../src/eslestirme/kurallar'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'

const e = (id: string, durum: Eslesme['durum'], tur: Eslesme['tur'], belge_ids: string[] = []): Eslesme => ({
  id, hareket_id: `h-${id}`, tur, belge_ids, guven: '0.950', seviye: 'yuksek', nedenler: [], durum, karar_veren: '', karar_zamani: null,
  islem_tarihi: '2026-10-07', aciklama: id, referans: '', tutar: '-100.00', banka: '', hesap_kodu: '', iban: '', belgeler: [],
})
const b = (id: string, yon: BelgeOzeti['yon'], odenecek: string, unvan = 'Yıldız Yem', tarih = '2026-10-05'): BelgeOzeti => ({
  id, tur: 'efatura', yon, ettn: id, numara: `F-${id}`, fatura_turu: 'SATIS', tarih, karsi_taraf_kimlik: '1234567890', karsi_taraf_unvan: unvan,
  para_birimi: 'TRY', odenecek, kdv: '0.00', tutarli: true, uyari_sayisi: 0, kaynak_dosya: '', yuklendi: '',
})
const t = (anahtar: Parameters<typeof cevir>[1], degerler?: Record<string, string | number>) => cevir(tr, anahtar, degerler)

describe('eşleştirme kuralları', () => {
  it('sekme: öneri, eşleşmeyen (yok ya da reddedilen), karar (onaylanan, elle)', () => {
    expect(sekmesi(e('a', 'oneri', 'fatura'))).toBe('oneri')
    expect(sekmesi(e('a', 'oneri', 'pos'))).toBe('oneri')
    expect(sekmesi(e('a', 'oneri', 'yok'))).toBe('eslesmeyen')
    expect(sekmesi(e('a', 'reddedildi', 'fatura'))).toBe('eslesmeyen')
    expect(sekmesi(e('a', 'onaylandi', 'fatura'))).toBe('karar')
    expect(sekmesi(e('a', 'elle', 'yok'))).toBe('karar')
    const gruplar = gruplandir([e('1', 'oneri', 'yok'), e('2', 'elle', 'fatura'), e('3', 'reddedildi', 'pos')])
    expect([gruplar.oneri.length, gruplar.eslesmeyen.length, gruplar.karar.length]).toEqual([0, 2, 1])
    expect(gosterilenSekme(null, gruplar)).toBe('eslesmeyen')
    expect(gosterilenSekme('oneri', gruplar)).toBe('oneri')
    expect(gosterilenSekme(null, gruplandir([]))).toBe('oneri')
  })

  it('yön ve mutlak: çıkış alış faturasına, giriş satış faturasına bakar', () => {
    expect(hareketYonu('-15432.00')).toBe('gelen')
    expect(hareketYonu('1200.00')).toBe('giden')
    expect(mutlak('-15432.00')).toBe('15432.00')
    expect(mutlak('1200.00')).toBe('1200.00')
  })

  it('kilitli belge: başka hareketin onaylı ya da elle bağı; öneri ve hareketin kendi bağı kilitlemez', () => {
    const liste = [e('1', 'onaylandi', 'fatura', ['b1']), e('2', 'elle', 'fatura', ['b2', 'b3']), e('3', 'oneri', 'fatura', ['b4']), e('4', 'reddedildi', 'fatura', ['b5'])]
    expect([...kilitliBelgeler(liste, 'h-9')].sort()).toEqual(['b1', 'b2', 'b3'])
    expect([...kilitliBelgeler(liste, 'h-2')]).toEqual(['b1'])
  })

  it('adaylar: yön ve kilit süzer, arama numara ve unvanda; sıra motor adayı, sonra en yakın tutar', () => {
    const belgeler = [b('1', 'gelen', '900.00'), b('2', 'gelen', '5000.00'), b('3', 'giden', '1000.00'), b('4', 'gelen', '1001.00', 'İnci Gıda'), b('5', 'gelen', '1000.00')]
    const aday = adayBelgeler(belgeler, 'gelen', new Set(['5']))
    expect(aday.map((x) => x.id)).toEqual(['1', '2', '4'])
    expect(adayBelgeler(belgeler, 'gelen', new Set(), 'inci').map((x) => x.id)).toEqual(['4'])
    expect(adayBelgeler(belgeler, 'gelen', new Set(), 'f-2').map((x) => x.id)).toEqual(['2'])
    expect(adaylariSirala(aday, '-1000.00', new Set()).map((x) => x.id)).toEqual(['4', '1', '2'])
    expect(adaylariSirala(aday, '-1000.00', new Set(['2'])).map((x) => x.id)).toEqual(['2', '4', '1'])
  })

  it('seçim toplamı kuruşuna karşılaştırılır', () => {
    expect(secimToplami(['2000.00', '3000.00'], '-5000.00')).toEqual({ toplam: '5000.00', tutuyor: true })
    expect(secimToplami(['0.10', '0.20'], '0.30')).toEqual({ toplam: '0.30', tutuyor: true })
    expect(secimToplami(['15432.00'], '-999.00')).toEqual({ toplam: '15432.00', tutuyor: false })
    expect(secimToplami([], '-999.00')).toEqual({ toplam: '0.00', tutuyor: false })
  })

  it('neden metni: tutar ekran dilinde, liste virgüllü, yön sözlükten; "elle" üç hâl; bilinmeyen kod ham görünmez', () => {
    expect(nedenMetni({ kod: 'tutar_eslesti', ayrinti: { belge: 'F-001', tutar: '15432.00', hareket: '15432.00' } }, 'fatura', 'tr', t)).toBe('Tutar kuruşu kuruşuna tutuyor: F-001 (15.432,00)')
    expect(nedenMetni({ kod: 'toplu_odeme', ayrinti: { belgeler: ['F-002', 'F-003'], adet: 2, tutar: '5000.00' } }, 'fatura', 'tr', t)).toBe('2 faturanın toplamı tutuyor (5.000,00): F-002, F-003')
    expect(nedenMetni({ kod: 'aday_yok', ayrinti: { yon: 'gelen', tutar: '999.00' } }, 'yok', 'tr', t)).toBe('Bu tutarda (999,00) açık alış faturası yok')
    expect(nedenMetni({ kod: 'aday_yok', ayrinti: { yon: 'giden', tutar: '1250.50' } }, 'yok', 'en', (a, d) => cevir(en, a, d))).toBe('No open sales invoice with this amount (1,250.50)')
    expect(nedenMetni({ kod: 'tarih_disi', ayrinti: { belge: 'F-001', tarih: '2026-10-05', gun: 4, unvan: 'Yıldız Yem' } }, 'yok', 'tr', t))
      .toBe('Bu tutarda fatura var ama tarihi uymuyor: F-001 (Yıldız Yem, 05.10.2026). Avans ya da gecikmiş ödeme olabilir; elle bağlanabilir')
    expect(nedenAnahtari({ kod: 'elle', ayrinti: { tutar_tutuyor: true } }, 'fatura')).toBe('eslesmeNeden.elle')
    expect(nedenAnahtari({ kod: 'elle', ayrinti: { tutar_tutuyor: false } }, 'fatura')).toBe('eslesmeNeden.elle_tutmuyor')
    expect(nedenAnahtari({ kod: 'elle', ayrinti: { tutar_tutuyor: false } }, 'banka_gideri')).toBe('eslesmeNeden.elle_tur')
    expect(nedenMetni({ kod: 'elle', ayrinti: { hesap: '320.05.001', ad: 'DOĞAN KIRTASİYE', yeni: false } }, 'cari', 'tr', t)).toBe('Elle cariye bağlandı: 320.05.001 DOĞAN KIRTASİYE')
    expect(nedenMetni({ kod: 'elle', ayrinti: { hesap: '320.05.001', ad: 'DOĞAN KIRTASİYE', yeni: true } }, 'cari', 'tr', t))
      .toBe('Elle yeni cari açıldı: 320.05.001 DOĞAN KIRTASİYE — muhasebe programında da açılmalı')
    expect(nedenMetni({ kod: 'elle', ayrinti: { hesap: '770.02.001', ad: 'SGK İŞVEREN PAYI' } }, 'hesap', 'tr', t)).toBe('Elle karşı hesaba bağlandı: 770.02.001 SGK İŞVEREN PAYI')
    expect(nedenMetni({ kod: 'uydurma_kod', ayrinti: {} }, 'yok', 'tr', t)).toBe('Neden')
  })

  it('elle cari: olağan kök hareketin yönünden; arama kod ve adda (Türkçe harf), yöndeki kök önce, sonra kod sırası', () => {
    expect([cariKoku('-15.00'), cariKoku('15.00')]).toEqual(['320', '120'])
    const cariler: BankaCarisi[] = [
      { kod: '120.01.0001', ad: 'ALFA GIDA', kaynak: 'plan' }, { kod: '320.05.001', ad: 'DOĞAN KIRTASİYE', kaynak: 'banka' },
      { kod: '320.01.002', ad: 'ATLAS NAKLİYAT', kaynak: 'plan' }, { kod: '120.03.001', ad: 'İNCİ GIDA', kaynak: 'onayli' },
    ]
    expect(cariAdaylari(cariler, '', '320').map((c) => c.kod)).toEqual(['320.01.002', '320.05.001', '120.01.0001', '120.03.001'])
    expect(cariAdaylari(cariler, '', '120').map((c) => c.kod)).toEqual(['120.01.0001', '120.03.001', '320.01.002', '320.05.001'])
    expect(cariAdaylari(cariler, 'doğan', '320').map((c) => c.kod)).toEqual(['320.05.001'])
    expect(cariAdaylari(cariler, 'inci', '320').map((c) => c.kod)).toEqual(['120.03.001'])  // İ → i
    expect(cariAdaylari(cariler, '320.01', '120').map((c) => c.kod)).toEqual(['320.01.002'])
  })

  it('karşı hesap adayları: banka (102) ve cariler (120 / 320) dışarıda; arama kod ve adda (Türkçe harf); kod sırası', () => {
    const plan = [{ kod: '770.02.001', ad: 'SGK İŞVEREN PAYI' }, { kod: '102.01.001', ad: 'ZİRAAT' }, { kod: '100.01.001', ad: 'MERKEZ KASA' },
      { kod: '120.01.0001', ad: 'ALFA' }, { kod: '320.01.002', ad: 'ATLAS' }, { kod: '331.01.001', ad: 'İLKER ORTAK' }]
    expect(karsiHesapAdaylari(plan, '').map((h) => h.kod)).toEqual(['100.01.001', '331.01.001', '770.02.001'])
    expect(karsiHesapAdaylari(plan, 'ilker').map((h) => h.kod)).toEqual(['331.01.001'])
    expect(karsiHesapAdaylari(plan, '770').map((h) => h.kod)).toEqual(['770.02.001'])
  })
})
