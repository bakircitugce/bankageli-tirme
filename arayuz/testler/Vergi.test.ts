/**
 * KDV dışı vergide öğrenilen hesap (T-27 b): neden cümlesi iki dilde, tutar ekran dilinde. Kırılırsa: müşavir "vergi_onaydan" gibi iç kod
 * görür ya da İngilizce ekranda Türkçe cümle çıkar.
 */
import { describe, expect, it } from 'vitest'
import { yerTutucular } from '../src/bilesenler/oneri/OneriParcalari'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'

describe('KDV dışı vergide öğrenilen hesap', () => {
  it('neden cümlesi iki dilde, tutar ekran dilinde', () => {
    const ayrinti = { vergi: '4071', ad: 'ELEKTRİK TÜKETİM VERGİSİ', tutar: '1250.50', hesap: '770.01.007', hesap_adi: 'MUHTELİF GİDERLER' }
    expect(cevir(tr, 'oneri.neden.vergi_onaydan', yerTutucular(ayrinti, 'tr'))).toBe(
      'ELEKTRİK TÜKETİM VERGİSİ (4071) 1.250,50 ayrı satırda, onayınızdan öğrenilen hesaba: 770.01.007 MUHTELİF GİDERLER')
    expect(cevir(en, 'oneri.neden.vergi_onaydan', yerTutucular(ayrinti, 'en'))).toBe(
      'ELEKTRİK TÜKETİM VERGİSİ (4071) 1,250.50 on a separate line, to the account learned from your approvals: 770.01.007 MUHTELİF GİDERLER')
  })
})
