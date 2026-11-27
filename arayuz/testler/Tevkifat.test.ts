/**
 * Tevkifat nedenleri (T-26): tabloda karşılığı olmayan parçalar sunucudan kod olarak gelir ("kesinti,sorumlu"), ekran dilinde okunur
 * cümleye döner; tablo kullanılınca oran ve kod cümlede. Kırılırsa: müşavir "kesinti,sorumlu" gibi iç kodlar görür ya da İngilizce ekranda
 * Türkçe parça adı çıkar.
 */
import { describe, expect, it } from 'vitest'
import { yerTutucular } from '../src/bilesenler/oneri/OneriParcalari'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'

describe('tevkifat nedenleri', () => {
  it('eksik parçalar ekran dilinde, oran ve kod cümlede', () => {
    const ayrinti = { oran: '7/10', kod: '601', eksik: 'kesinti,sorumlu' }
    expect(cevir(tr, 'oneri.neden.tevkifat_tablo_yok', yerTutucular(ayrinti, 'tr'))).toBe(
      'Tevkifat 7/10 (kod 601) için planda bulunamadı: 360 kırılımı, "sorumlu sıfatıyla" KDV hesabı. Bu kısım eski yolla yazıldı; kontrol et')
    expect(cevir(en, 'oneri.neden.tevkifat_tablo_yok', yerTutucular(ayrinti, 'en'))).toBe(
      'Not found in the chart of accounts for withholding 7/10 (code 601): 360 sub-account, "responsible party" VAT account. That part was posted the old way; check it')
    expect(cevir(tr, 'oneri.neden.tevkifat_tablo', yerTutucular({ oran: '5/10', kod: '627' }, 'tr'))).toBe(
      'Tevkifat 5/10 (kod 627) mükellefin tevkifat hesaplarıyla yazıldı: KDV iki satır, 360 kırılımı orana göre')
    expect(cevir(tr, 'oneri.kaynakAd.tevkifat')).toBe('Tevkifat tablosundan')
  })

  it('T-26 b: öğrenilen hesabın kaynağı iki dilde (onay, defter)', () => {
    const ayrinti = yerTutucular({ hesap: '191.02.020,360.01.005' }, 'tr')
    expect(cevir(tr, 'oneri.neden.tevkifat_onaydan', ayrinti)).toBe('Tevkifat hesapları onayınızdan öğrenildi: 191.02.020,360.01.005')
    expect(cevir(tr, 'oneri.neden.tevkifat_defterden', ayrinti)).toBe('Tevkifat hesapları geçmiş defterden öğrenildi: 191.02.020,360.01.005')
    expect(cevir(en, 'oneri.neden.tevkifat_onaydan', yerTutucular({ hesap: '360.01.005' }, 'en'))).toBe('Withholding accounts learned from your approvals: 360.01.005')
  })

  it('sunucunun bütün eksik kodlarının iki dilde karşılığı var', () => {
    // tevkifat_oneri.py: alış kesinti / kdv_orani / sorumlu; satış oran / satis / hesaplanan / izleme
    for (const kod of ['kesinti', 'kdv_orani', 'sorumlu', 'oran', 'satis', 'hesaplanan', 'izleme']) {
      expect(kod in tr.oneri.tevkifatEksik, kod).toBe(true)
      expect(kod in en.oneri.tevkifatEksik, kod).toBe(true)
    }
  })
})
