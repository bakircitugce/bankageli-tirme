/**
 * T-34 deneme: Bugün sayfasının yapılacaklar listesi. Bayrak açıkken mükellef özetinin yerinde "Yapılacaklar": satır başına bekleyen
 * işler, her etiket işin yerine götürür (onay → kuyruk bu mükellefe süzülmüş, banka → Banka, Luca → Kayıtlar, mizan → Ayarlar); sunucunun
 * sırası korunur; işi olmayan sayılır; hiç iş yoksa "Bugün bekleyen iş yok"; alınamazsa hata (iş yok denmez). Bayrak kapalıyken eskisi gibi.
 * Kırılırsa: müşavir hangi mükellefte ne beklediğini göremez, etiket yanlış yere götürür ya da sayılar alınamadığında "iş yok" sanılır.
 */
import { screen, within } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { Yapilacaklar } from '../src/api/bugun'
import Bugun from '../src/sayfalar/Bugun'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const ACIK = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, bugun_yapilacaklar: true } }
const LISTE: Yapilacaklar = {
  isi_olmayan: 3,
  mukellefler: [
    { id: 'm2', unvan: 'Beta İnşaat A.Ş.', onay: 2, banka: 4, aktarim: 1, mizan: 'guncel' },
    { id: 'm1', unvan: 'Alfa Gıda Ltd.', onay: 0, banka: 0, aktarim: 0, mizan: 'yok' },
    { id: 'm3', unvan: 'Can Yapı Ltd.', onay: 1, banka: 0, aktarim: 0, mizan: 'eski' },
  ],
}
const kart = () => within(screen.getByRole('heading', { name: 'Yapılacaklar' }).closest('section') as HTMLElement)

describe('bugün: yapılacaklar', () => {
  it('mükellef başına işler; etiket işin yerine götürür; sıra sunucudan; işi olmayan sayılır', async () => {
    const sahte = sahteFetch([{ yol: '/api/bugun', govde: LISTE }, { yol: '/api/onay/sayilar', govde: { bekleyen: 3, bekleyen_yuksek: 0, bekleyen_orta: 0,
      bekleyen_dusuk: 3, ertelenen: 0, uygulanamaz: 0, onaylanan: 0, duzeltilen: 0, bugun_onaylanan: 0, bugun_duzeltilen: 0,
      kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } } } }])
    oturumluCiz(<Bugun />, ACIK)
    expect(await kart().findByRole('link', { name: '2 belge onay bekliyor' })).toHaveAttribute('href', '/onay?mukellef=m2')
    expect(kart().getByRole('link', { name: '4 banka hareketi bekliyor' })).toHaveAttribute('href', '/mukellefler/m2/banka')
    expect(kart().getByRole('link', { name: "1 kayıt Luca'ya aktarılacak" })).toHaveAttribute('href', '/mukellefler/m2/kayitlar')
    expect(kart().getByRole('link', { name: 'Mizan yüklenmedi' })).toHaveAttribute('href', '/mukellefler/m1/ayarlar')
    expect(kart().getByRole('link', { name: 'Mizan eski: yenisini yükleyin' })).toHaveAttribute('href', '/mukellefler/m3/ayarlar')
    expect(kart().queryByText(/^0 /)).not.toBeInTheDocument()
    expect(kart().getAllByRole('listitem').map((l) => within(l).getByText(/A\.Ş\.|Ltd\./).textContent)).toEqual(
      ['Beta İnşaat A.Ş.', 'Alfa Gıda Ltd.', 'Can Yapı Ltd.'])
    expect(kart().getByText('Bekleyen işi olmayan 3 mükellef')).toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u) === '/api/mukellefler')).toBe(false)
  })

  it('hiç iş yoksa söylenir; alınamazsa hata, "iş yok" denmez', async () => {
    sahteFetch([{ yol: '/api/bugun', govde: { isi_olmayan: 2, mukellefler: [] } }, { yol: '/api/onay/sayilar', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }])
    const ilk = oturumluCiz(<Bugun />, ACIK)
    expect(await screen.findByText('Bugün bekleyen iş yok.')).toBeInTheDocument()
    ilk.unmount()
    sahteFetch([{ yol: '/api/bugun', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }, { yol: '/api/onay/sayilar', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }])
    oturumluCiz(<Bugun />, ACIK)
    await screen.findByRole('heading', { name: 'Yapılacaklar' })
    expect(await kart().findByText('Sunucuda beklenmeyen bir hata oluştu.')).toBeInTheDocument()
    expect(kart().queryByText('Bugün bekleyen iş yok.')).not.toBeInTheDocument()
  })

  it('bayrak kapalıyken eskisi gibi: mükellef özeti, yapılacaklar istenmez', async () => {
    const sahte = sahteFetch([{ yol: '/api/mukellefler', govde: { mukellefler: [] } }, { yol: '/api/onay/sayilar', durum: 500, govde: { kod: 'ic_hata', mesaj: '' } }])
    oturumluCiz(<Bugun />)
    expect(await screen.findByText('Henüz mükellef yok.')).toBeInTheDocument()
    expect(screen.queryByRole('heading', { name: 'Yapılacaklar' })).not.toBeInTheDocument()
    expect(sahte.mock.calls.some(([u]) => String(u).startsWith('/api/bugun'))).toBe(false)
  })
})
