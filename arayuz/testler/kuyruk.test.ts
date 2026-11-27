/**
 * Onay kuyruğunun saf kuralları: karar sonrası seçim, sona atma, tutar metni çevirisi, kayıt hazırlama (sorunlar ve
 * toplamlar), kuruş toplamı, güven eşikleri. Kırılırsa: onaydan sonra yanlış belge açılır, "1.234,56" yanlış okunur ya da
 * dengesiz kayıt sunucuya gönderilir.
 */
import { describe, expect, it } from 'vitest'
import { duzenlemeyeHazirla, fark, guvenSeviyesi, kayitHazirla, satirDegistir, satirEkle, satirSil, sonaAt, sonrakiSecim, toplamlar, tutarMetniDuzelt } from '../src/onay/kuyruk'

const L = [{ id: 'a' }, { id: 'b' }, { id: 'c' }]
const satir = (hesap_kodu: string, borc = '', alacak = '') => ({ hesap_kodu, hesap_adi: '', borc, alacak, aciklama: '' })

describe('kuyruk kuralları', () => {
  it('sonrakiSecim: çıkanın yerine aynı konumdaki gelir, sonda bir önceki, liste bitince null, seçili başkaysa o kalır', () => {
    expect(sonrakiSecim(L, 'a', 'a')).toBe('b')
    expect(sonrakiSecim(L, 'c', 'c')).toBe('b')
    expect(sonrakiSecim(L, 'b', 'a')).toBe('a')
    expect(sonrakiSecim([{ id: 'a' }], 'a', 'a')).toBeNull()
  })

  it('sonaAt: öğe sona gider, öteki sıra korunur; yoksa liste aynı', () => {
    expect(sonaAt(L, 'a').map((o) => o.id)).toEqual(['b', 'c', 'a'])
    expect(sonaAt(L, 'x')).toBe(L)
  })

  it('tutarMetniDuzelt: TR ve EN biçimleri API biçimine; bozuk metin boş; boş sıfır', () => {
    expect(tutarMetniDuzelt('1.234,56')).toBe('1234.56')
    expect(tutarMetniDuzelt('1234,5')).toBe('1234.50')
    expect(tutarMetniDuzelt('12860.00')).toBe('12860.00')
    expect(tutarMetniDuzelt('1.234')).toBe('1234.00')
    expect(tutarMetniDuzelt('12.5')).toBe('12.50')
    expect(tutarMetniDuzelt('1.234.567,8')).toBe('1234567.80')
    expect(tutarMetniDuzelt(' ')).toBe('0.00')
    expect(tutarMetniDuzelt('abc')).toBe('')
    expect(tutarMetniDuzelt('-5')).toBe('')
    expect(tutarMetniDuzelt('1.2345')).toBe('')
  })

  it('kayitHazirla: sorunlar; dengeli kayıt API biçiminde döner', () => {
    expect(kayitHazirla([]).sorun).toBe('bos')
    expect(kayitHazirla([satir('153', 'abc')]).sorun).toBe('tutar')
    expect(kayitHazirla([satir('', '10')]).sorun).toBe('hesap')
    expect(kayitHazirla([satir('153', '10', '10')]).sorun).toBe('ikiYon')
    expect(kayitHazirla([satir('153')]).sorun).toBe('tutarYok')
    const dengesiz = kayitHazirla([satir('153', '100'), satir('320', '', '99,99')])
    expect(dengesiz.sorun).toBe('dengesiz')
    expect(dengesiz.toplam && fark(dengesiz.toplam)).toBe('0.01')
    const iyi = kayitHazirla([satir(' 153.01.001 ', '1.234,56'), satir('320.01.001', '', '1234.56')])
    expect(iyi.sorun).toBeNull()
    expect(iyi.satirlar).toEqual([
      { hesap_kodu: '153.01.001', hesap_adi: '', borc: '1234.56', alacak: '0.00', aciklama: '' },
      { hesap_kodu: '320.01.001', hesap_adi: '', borc: '0.00', alacak: '1234.56', aciklama: '' },
    ])
    expect(iyi.toplam).toEqual({ borc: '1234.56', alacak: '1234.56', tutuyor: true })
  })

  it('düzenleme satırları: hazırla sıfırı boş gösterir; değiştir, ekle, sil', () => {
    const d = duzenlemeyeHazirla([{ hesap_kodu: '153', hesap_adi: 'Mal', borc: '10.00', alacak: '0.00', aciklama: 'x', yeni_hesap: false }])
    expect(d).toEqual([{ hesap_kodu: '153', hesap_adi: 'Mal', borc: '10.00', alacak: '', aciklama: 'x' }])
    expect(satirDegistir(d, 0, 'borc', '20')[0]!.borc).toBe('20')
    expect(satirEkle(d)).toHaveLength(2)
    expect(satirSil(satirEkle(d), 0)).toHaveLength(1)
  })

  it('toplamlar kuruş aritmetiğiyle (float yok)', () => {
    expect(toplamlar([{ borc: '0.10', alacak: '0.00' }, { borc: '0.20', alacak: '0.30' }])).toEqual({ borc: '0.30', alacak: '0.30', tutuyor: true })
  })

  it('güven seviyesi eşikleri', () => {
    expect(guvenSeviyesi(0.9)).toBe('yuksek')
    expect(guvenSeviyesi(0.89)).toBe('orta')
    expect(guvenSeviyesi(0.7)).toBe('orta')
    expect(guvenSeviyesi(0.69)).toBe('dusuk')
  })
})
