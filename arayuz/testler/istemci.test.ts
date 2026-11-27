/**
 * Tek kapı: sunucunun {kod} gövdesi ApiHatasi.kod olur, ek alanlar taşınır, ağ hatası "ulaşılamadı", bozuk JSON "beklenmeyen cevap",
 * her istek kaynak başlığı taşır; yalnız 401 oturum_yok oturum dinleyicilerine haber verir (girişin 401'i vermez).
 * Kırılırsa: ekran hata kodunu çözemez, sunucu arayüzün isteğini tanımaz ya da yanlış şifre bütün oturumu düşürür.
 */
import { describe, expect, it, vi } from 'vitest'
import { ApiHatasi, BEKLENMEYEN, istek, KAYNAK_BASLIGI, KAYNAK_DEGERI, oturumDustuguneDinle, ULASILAMADI } from '../src/api/istemci'

async function hatayiYakala(soz: Promise<unknown>): Promise<ApiHatasi> {
  try {
    await soz
  } catch (hata) {
    if (hata instanceof ApiHatasi) return hata
    throw hata
  }
  throw new Error('hata bekleniyordu')
}

function sunucuCevabi(durum: number, govde: unknown) {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(JSON.stringify(govde), { status: durum, headers: { 'content-type': 'application/json' } })))
}

describe('istemci', () => {
  it('sunucunun kodunu ve ek alanlarını taşır', async () => {
    sunucuCevabi(503, { kod: 'veritabani_yok', mesaj: 'x' })
    const hata = await hatayiYakala(istek('/api/saglik'))
    expect(hata.kod).toBe('veritabani_yok')
    expect(hata.durum).toBe(503)
    expect(hata.ayrinti).toBe('x')
    expect(hata.ek).toEqual({})
    sunucuCevabi(429, { kod: 'hesap_kilitli', mesaj: 'x', kalan_dk: 7 })
    expect((await hatayiYakala(istek('/api/x'))).ek).toEqual({ kalan_dk: 7 })
    sunucuCevabi(400, { kod: 'sifre_zayif', mesaj: 'x', alan: 'sifre', neden: 'kisa' })
    const zayif = await hatayiYakala(istek('/api/x'))
    expect(zayif.alan).toBe('sifre')
    expect(zayif.ek).toEqual({ neden: 'kisa' })
  })

  it('kodsuz 5xx ulaşılamadı sayılır, kodsuz 4xx bilinmeyen', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('Bad Gateway', { status: 502 })))
    expect((await hatayiYakala(istek('/api/x'))).kod).toBe(ULASILAMADI)
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('nope', { status: 418 })))
    expect((await hatayiYakala(istek('/api/x'))).kod).toBe('bilinmeyen')
  })

  it('ağ hatası ulaşılamadı olur', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))
    const hata = await hatayiYakala(istek('/api/x'))
    expect(hata.kod).toBe(ULASILAMADI)
    expect(hata.durum).toBe(0)
  })

  it('bozuk JSON beklenmeyen cevap olur', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('<html>', { status: 200, headers: { 'content-type': 'text/html' } })))
    expect((await hatayiYakala(istek('/api/x'))).kod).toBe(BEKLENMEYEN)
  })

  it('her istek kaynak başlığı taşır ve gövdeyi JSON gönderir', async () => {
    const fetchSahte = vi.fn().mockResolvedValue(new Response('{"tamam":true}', { status: 200, headers: { 'content-type': 'application/json' } }))
    vi.stubGlobal('fetch', fetchSahte)
    await expect(istek<{ tamam: boolean }>('/api/x', { yontem: 'POST', govde: { a: 1 } })).resolves.toEqual({ tamam: true })
    const [, ayar] = fetchSahte.mock.calls[0] as [string, RequestInit]
    expect((ayar.headers as Record<string, string>)[KAYNAK_BASLIGI]).toBe(KAYNAK_DEGERI)
    expect(ayar.method).toBe('POST')
    expect(ayar.body).toBe('{"a":1}')
  })

  it('yalnız 401 oturum_yok oturum dinleyicisine haber verir', async () => {
    const dinleyici = vi.fn()
    const birak = oturumDustuguneDinle(dinleyici)
    try {
      sunucuCevabi(401, { kod: 'giris_hatali', mesaj: 'x' })
      await hatayiYakala(istek('/api/oturum/giris', { yontem: 'POST', govde: {} }))
      expect(dinleyici).not.toHaveBeenCalled()
      sunucuCevabi(403, { kod: 'yetki_yok', mesaj: 'x' })
      await hatayiYakala(istek('/api/kullanicilar'))
      expect(dinleyici).not.toHaveBeenCalled()
      sunucuCevabi(401, { kod: 'oturum_yok', mesaj: 'x' })
      await hatayiYakala(istek('/api/mukellefler'))
      expect(dinleyici).toHaveBeenCalledTimes(1)
    } finally {
      birak()
    }
    sunucuCevabi(401, { kod: 'oturum_yok', mesaj: 'x' })
    await hatayiYakala(istek('/api/mukellefler'))
    expect(dinleyici).toHaveBeenCalledTimes(1)
  })
})
