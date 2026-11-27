/**
 * Yeni cari kodu uyarıları (T-25): "kod dolu olabilir" nedeni mizan eksikse ve mizan eskiyse ayrı cümleyle, iki dilde; onayda
 * reddedilen kodun hata metni sözlükten. T-45: mizan hiç yoksa ayrı cümle; onayda reddedilen kodun hata metni kodun kime verildiğini
 * ve sıradaki boş kodu söyler (sunucu siradaki göndermediyse sözlükteki genel metin).
 * Kırılırsa: müşavir uyarıyı "Neden" ya da "beklenmeyen hata" diye görür ve kodu muhasebe programında kontrol etmeden onaylar; ya da
 * reddedilen kodun yerine hangi kodu yazacağını bilemez.
 */
import { describe, expect, it } from 'vitest'
import { hataAnahtari, kararHataMetni } from '../src/api/hataMesaji'
import { ApiHatasi } from '../src/api/istemci'
import { nedenAnahtari, yerTutucular } from '../src/bilesenler/oneri/OneriParcalari'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'

describe('yeni cari kodu uyarıları', () => {
  it('mizan eksikse ve mizan eskiyse ayrı cümle, iki dilde', () => {
    const eksik = { neden: 'mizan_eksik', hesap: '120.01.004' }
    const eski = { neden: 'mizan_eski', hesap: '120.01.004', gun: 50 }
    expect(nedenAnahtari('cari_kodu_belirsiz', eksik)).toBe('oneri.neden.cari_kodu_belirsiz')
    expect(nedenAnahtari('cari_kodu_belirsiz', eski)).toBe('oneri.neden.cari_kodu_belirsiz_eski')
    expect(cevir(tr, nedenAnahtari('cari_kodu_belirsiz', eksik), yerTutucular(eksik, 'tr'))).toBe(
      'Bu yeni cari kodu (120.01.004) muhasebe programında dolu olabilir: mizanda yalnız bakiyesi olan hesaplar var. Programda kontrol et.',
    )
    expect(cevir(tr, nedenAnahtari('cari_kodu_belirsiz', eski), yerTutucular(eski, 'tr'))).toBe(
      'Bu yeni cari kodu (120.01.004) muhasebe programında dolu olabilir: mizan 50 gün önce yüklendi, sonradan açılan cariler bilinmiyor. Programda kontrol et.',
    )
    expect(cevir(en, nedenAnahtari('cari_kodu_belirsiz', eksik), yerTutucular(eksik, 'en'))).toContain('(120.01.004) may already be in use')
    expect(cevir(en, nedenAnahtari('cari_kodu_belirsiz', eski), yerTutucular(eski, 'en'))).toContain('uploaded 50 days ago')
  })

  it('onayda reddedilen kodun hata metni sözlükten', () => {
    const hata = new ApiHatasi(409, 'cari_kodu_baskasinda', '', '', { hesap_kodu: '320.30.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.' })
    expect(hataAnahtari(hata)).toBe('hata.cari_kodu_baskasinda')
    expect(cevir(tr, hataAnahtari(hata))).toBe('Bu yeni cari kodu başka bir firmaya verilmiş; kayıt yazılmadı. Cari satırına başka bir kod yaz.')
    expect(cevir(en, hataAnahtari(hata))).toContain('already assigned to another counterparty')
  })

  it('mizan hiç yoksa ayrı cümle, iki dilde (T-45)', () => {
    const yeni = { hesap: '320.01.002', ad: 'YAMAN TARIM LTD.', grup_yeni: false, mizansiz: true }
    expect(nedenAnahtari('cari_yeni', yeni)).toBe('oneri.neden.cari_yeni_mizansiz')  // "mükellefin düzeniyle" denmez: düzen yok
    expect(cevir(tr, nedenAnahtari('cari_yeni', yeni), yerTutucular(yeni, 'tr'))).toBe(
      'Karşı taraf için yeni cari kodu önerildi: 320.01.002 (mizan olmadığından bilinen kodların sıradakisi)',
    )
    expect(nedenAnahtari('cari_yeni', { ...yeni, mizansiz: undefined })).toBe('oneri.neden.cari_yeni')
    const mizansiz = { neden: 'mizan_yok', hesap: '320.01.002' }
    expect(nedenAnahtari('cari_kodu_belirsiz', mizansiz)).toBe('oneri.neden.cari_kodu_belirsiz_mizansiz')
    expect(cevir(tr, nedenAnahtari('cari_kodu_belirsiz', mizansiz), yerTutucular(mizansiz, 'tr'))).toBe(
      'Mizan yüklenmediği için bu yeni cari kodu (320.01.002) hesap planıyla karşılaştırılamadı; muhasebe programında dolu olabilir. Mizanı yükle ya da kodu programda kontrol et.',
    )
    expect(cevir(en, nedenAnahtari('cari_kodu_belirsiz', mizansiz), yerTutucular(mizansiz, 'en'))).toContain('No trial balance has been uploaded, so this new account code (320.01.002)')
  })

  it('onayda reddedilen kodun metni kimin olduğunu ve sıradaki boş kodu söyler (T-45)', () => {
    const tTr = (a: Parameters<typeof cevir>[1], d?: Record<string, string | number>) => cevir(tr, a, d)
    const tEn = (a: Parameters<typeof cevir>[1], d?: Record<string, string | number>) => cevir(en, a, d)
    const hata = new ApiHatasi(409, 'cari_kodu_baskasinda', '', '', { hesap_kodu: '320.01.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.', siradaki: '320.01.003' })
    expect(kararHataMetni(tTr, hata)).toBe('320.01.001 kodu YILDIZ YEM SAN. A.Ş. carisine verilmiş; kayıt yazılmadı. Sıradaki boş kod: 320.01.003. Cari satırına bunu yazabilirsin.')
    expect(kararHataMetni(tEn, hata)).toBe('Code 320.01.001 already belongs to YILDIZ YEM SAN. A.Ş.; the entry was not saved. Next free code: 320.01.003. You can use it on the counterparty line.')
    const eski = new ApiHatasi(409, 'cari_kodu_baskasinda', '', '', { hesap_kodu: '320.01.001', hesap_adi: 'YILDIZ YEM SAN. A.Ş.' })
    expect(kararHataMetni(tTr, eski)).toBe(cevir(tr, 'hata.cari_kodu_baskasinda'))  // eski sunucu: genel metin
    expect(kararHataMetni(tTr, new ApiHatasi(409, 'karar_verilmis'))).toBe(cevir(tr, 'hata.karar_verilmis'))
  })
})
