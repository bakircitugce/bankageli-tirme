/**
 * T-50 toplu fatura yükleme (K-83) — saf kurallar ve sıralı çalıştırıcılar (yukleme/toplu.ts): dosyalar sırayla gider; sunucu sonuçları tek
 * özette toplanır (paketin içindeki dosya "paket.zip › ad"); bu mükellefin olmayan fatura ile okunamayan dosya ayrı sayılır; dosyaya özgü
 * ret (400 / 413) özete yazılır, sıradakine geçilir; oturum, ağ, lisans ya da sunucu hatası yüklemeyi durdurur, kalan dosyalar adlarıyla
 * söylenir. Üst kutuda her dosyaya bakılır, faturalar ötekilerden ayrılır; bakılamayan dosya ötekilere düşer.
 * Kırılırsa: dosya sessizce düşer, sayılar yanlış söylenir, tek dosyanın hatası bütün yüklemeyi durdurur ya da ağ kopunca yükleme bitti
 * sanılır, fatura olmayan dosya fatura diye yüklenir.
 */
import { describe, expect, it } from 'vitest'
import type { YuklemeSonucu } from '../src/api/belgeler'
import { ApiHatasi } from '../src/api/istemci'
import type { Tanima } from '../src/api/yukleme'
import { bosOzet, dosyayaOzgu, ekle, faturalariTani, faturalariYukle, ozetTonu, reddet, tanimaToplami } from '../src/yukleme/toplu'
import { sahteFetch } from './yardimci'

const sonuc = (s: Partial<YuklemeSonucu>): YuklemeSonucu =>
  ({ okunan: 0, eklenen: 0, mukerrer: 0, hatali: 0, atlanan: 0, belgeler: [], hatalar: [], atlananlar: [], ...s })
const dosya = (ad: string) => new File([new Uint8Array([1])], ad)
const adi = (init: RequestInit | undefined) => decodeURIComponent(new Headers(init?.headers).get('X-Dosya-Adi') ?? '')
const fatura = (fatura: number, gelen: number, giden: number): Tanima =>
  ({ sonuc: 'tanindi', bicim: 'xml', tur: 'efatura', adaylar: [], neden: null, ozet: { fatura, gelen, giden, ilgisiz: 0, okunamayan: 0 } })

describe('toplu fatura yükleme kuralları', () => {
  it('sunucu sonuçları tek özette; paketin içindeki dosya paketin adıyla; bu mükellefin olmayan ile okunamayan ayrı', () => {
    let o = ekle(bosOzet(), 'a.xml', sonuc({ okunan: 1, eklenen: 1 }))
    expect(ozetTonu(o)).toBe('basari')
    o = ekle(o, 'paket.zip', sonuc({ okunan: 3, eklenen: 1, mukerrer: 1, hatali: 2, atlanan: 1, atlananlar: ['not.txt'],
      hatalar: [{ dosya: 'f2.xml', kod: 'ilgisiz_belge', mesaj: 'X' }, { dosya: 'f3.xml', kod: 'belge_okunamadi', mesaj: 'Y' }] }))
    expect(o).toMatchObject({ dosya: 2, okunan: 4, eklenen: 2, mukerrer: 1, ilgisiz: 1, okunamayan: 1, atlanan: 1, atlananlar: ['paket.zip › not.txt'] })
    expect(o.sorunlar).toEqual([{ dosya: 'paket.zip › f2.xml', kod: 'ilgisiz_belge', mesaj: 'X' }, { dosya: 'paket.zip › f3.xml', kod: 'belge_okunamadi', mesaj: 'Y' }])
    expect(ozetTonu(o)).toBe('uyari')
  })

  it('tek dosyanın reddi: faturası bu mükellefin değilse okunmuş ve ayrı sayılır, değilse okunamayan dosya', () => {
    let o = reddet(bosOzet(), 'b.xml', new ApiHatasi(400, 'ilgisiz_belge', 'satıcı …'))
    o = reddet(o, 'c.xml', new ApiHatasi(400, 'belge_okunamadi', 'XML değil'))
    o = reddet(o, 'd.zip', new ApiHatasi(413, 'cok_buyuk', '20 MB'))
    expect(o).toMatchObject({ dosya: 3, okunan: 1, ilgisiz: 1, okunamayan: 2 })
    expect(o.sorunlar.map((s) => [s.dosya, s.kod, s.mesaj])).toEqual([['b.xml', 'ilgisiz_belge', 'satıcı …'], ['c.xml', 'belge_okunamadi', 'XML değil'], ['d.zip', 'cok_buyuk', '20 MB']])
  })

  it('dosyaya özgü ret yalnız 400 / 413; oturum, ağ, lisans ve sunucu hatası durdurur', () => {
    expect(dosyayaOzgu(new ApiHatasi(400, 'belge_okunamadi'))).toBe(true)
    expect(dosyayaOzgu(new ApiHatasi(413, 'cok_buyuk'))).toBe(true)
    for (const h of [new ApiHatasi(401, 'oturum_yok'), new ApiHatasi(0, 'sunucuya_ulasilamadi'), new ApiHatasi(500, 'sunucuya_ulasilamadi'),
      new ApiHatasi(403, 'lisans_gecersiz'), new Error('beklenmeyen')]) expect(dosyayaOzgu(h)).toBe(false)
  })
})

describe('sıralı çalıştırıcılar', () => {
  it('dosyalar sırayla gider; okunamayan dosya özete yazılır, sıradakine geçilir', async () => {
    const sahte = sahteFetch([{ yontem: 'POST', yol: '/api/mukellefler/m1/belgeler', durum: (init) => (adi(init) === 'bozuk.xml' ? 400 : 200),
      govde: (init: RequestInit | undefined) => (adi(init) === 'bozuk.xml' ? { kod: 'belge_okunamadi', mesaj: 'XML değil' } : sonuc({ okunan: 1, eklenen: 1 })) }])
    const ilerleme: string[] = []
    const o = await faturalariYukle('m1', ['a.xml', 'bozuk.xml', 'b.xml'].map(dosya), (sira, d) => { ilerleme.push(`${sira}:${d.name}`) })
    expect(sahte.mock.calls.map(([, init]) => adi(init))).toEqual(['a.xml', 'bozuk.xml', 'b.xml'])
    expect(ilerleme).toEqual(['1:a.xml', '2:bozuk.xml', '3:b.xml'])
    expect(o).toMatchObject({ dosya: 3, okunan: 2, eklenen: 2, okunamayan: 1, durduran: null, yuklenmeyen: [] })
  })

  it('sunucu ya da ağ hatası yüklemeyi durdurur; kalan dosyalar adlarıyla söylenir, sonrası gönderilmez', async () => {
    const sahte = sahteFetch([{ yontem: 'POST', yol: '/api/mukellefler/m1/belgeler', durum: (init) => (adi(init) === 'b.xml' ? 500 : 200),
      govde: (init: RequestInit | undefined) => (adi(init) === 'b.xml' ? {} : sonuc({ okunan: 1, eklenen: 1 })) }])
    const o = await faturalariYukle('m1', ['a.xml', 'b.xml', 'c.xml'].map(dosya), () => {})
    expect(o).toMatchObject({ dosya: 1, eklenen: 1, yuklenmeyen: ['b.xml', 'c.xml'] })
    expect(o.durduran).toBeInstanceOf(ApiHatasi)
    expect(ozetTonu(o)).toBe('hata')
    expect(sahte.mock.calls.map(([, init]) => adi(init))).toEqual(['a.xml', 'b.xml'])
  })

  it('üst kutu: her dosyaya bakılır, faturalar ötekilerden ayrılır; bakılamayan dosya ötekilere düşer, ağ hatası durdurur', async () => {
    const TANIMA: Record<string, Tanima> = { 'a.xml': fatura(1, 1, 0), 'paket.zip': fatura(3, 1, 2),
      'ekim.xlsx': { sonuc: 'tanindi', bicim: 'xlsx', tur: 'mizan', adaylar: [], neden: null, ozet: { hesap: 9, isletme: '', bitis: null } } }
    sahteFetch([{ yontem: 'POST', yol: '/api/mukellefler/m1/dosya-tani', durum: (init) => (adi(init) === 'koca.zip' ? 413 : 200),
      govde: (init: RequestInit | undefined) => TANIMA[adi(init)] ?? { kod: 'cok_buyuk', mesaj: '' } }])
    const s = await faturalariTani('m1', ['a.xml', 'ekim.xlsx', 'koca.zip', 'paket.zip'].map(dosya), () => {})
    expect(s.faturalar.map((f) => f.dosya.name)).toEqual(['a.xml', 'paket.zip'])
    expect(s.digerleri.map((d) => [d.dosya.name, d.tanima?.sonuc ?? d.hata?.kod])).toEqual([['ekim.xlsx', 'tanindi'], ['koca.zip', 'cok_buyuk']])
    expect(s.durduran).toBeNull()
    expect(tanimaToplami(s.faturalar)).toEqual({ fatura: 4, gelen: 2, giden: 2, ilgisiz: 0, okunamayan: 0 })
    sahteFetch([{ yontem: 'POST', yol: '/api/mukellefler/m1/dosya-tani', durum: 401, govde: { kod: 'oturum_yok', mesaj: '' } }])
    const duran = await faturalariTani('m1', ['a.xml', 'b.xml'].map(dosya), () => {})
    expect((duran.durduran as ApiHatasi).kod).toBe('oturum_yok')
    expect(duran.faturalar).toHaveLength(0)
  })
})
