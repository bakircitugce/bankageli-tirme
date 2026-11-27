/**
 * Lisans (T-31 2. parça, K-52): oturumda lisans geçerli değilse korumalı alanın yerine lisans kapısı çizilir — nedeni, kurulum numarası
 * (sunucudan), yöneticiye anahtar kutusu; kaydedilince oturum yeniden alınır ve sayfa açılır; reddedilen anahtarın nedeni söylenir;
 * personel anahtar giremez; herhangi bir istekte 403 lisans_gecersiz gelirse kapı açılır; lisans kapısı sözleşmeden önce gelir. Bitiş
 * yaklaşınca (eşik sunucudan, K-54) kabukta uyarı (yöneticiye yeni anahtar bağlantısı), Lisans menüsü yalnız lisans zorunluyken ve yöneticiye. Lisans sayfası
 * durumu gösterir ve yenilemeyi alır. Her lisans nedeninin iki dilde cümlesi var.
 * Kırılırsa: lisanssız kurulumda program açılır, ya da geçerli anahtarı olan büro kapıda kalır, ya da büro neden kapandığını bilemez.
 */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router'
import { describe, expect, it } from 'vitest'
import { istek } from '../src/api/istemci'
import { LISANS_NEDENLERI, type LisansDurumu } from '../src/api/lisans'
import Kabuk from '../src/bilesenler/Kabuk'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'
import Korumali from '../src/oturum/Korumali'
import Lisans from '../src/sayfalar/Lisans'
import { oturumluCiz, PERSONEL_OTURUMU, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const NUMARA = 'BPSV-19MT-ED4V-Q7F4-WEYM'
const GECERSIZ = { ...YONETICI_OTURUMU, lisans: { gecerli: false, neden: 'lisans_yok', kalan_gun: null, uyari: false } }
const GECERLI = { ...YONETICI_OTURUMU, lisans: { gecerli: true, neden: null, kalan_gun: 40, uyari: false } }
const YOK: LisansDurumu = { gecerli: false, neden: 'lisans_yok', kurulum: NUMARA, lisans: null, kalan_gun: null, uyari_gunu: 30 }
const VAR: LisansDurumu = { gecerli: true, neden: null, kurulum: NUMARA, kalan_gun: 40, uyari_gunu: 30,
  lisans: { no: 'L-20261121-44F8', buro: 'Deneme Bürosu', baslangic: '2026-11-21', bitis: '2026-12-31' } }
const alan = (
  <Routes>
    <Route element={<Korumali />}>
      <Route path="/" element={<p>Bugün sayfası</p>} />
    </Route>
  </Routes>
)

describe('lisans kapısı', () => {
  it('lisanssız kurulumda kapı: neden ve kurulum numarası; yönetici anahtarı girince sayfa açılır', async () => {
    let gonderilen: unknown = null
    sahteFetch([
      { yol: '/api/lisans', yontem: 'POST', govde: (init: RequestInit | undefined) => { gonderilen = JSON.parse(String(init?.body)); return VAR } },
      { yol: '/api/lisans', govde: YOK },
      { yol: '/api/oturum', govde: GECERLI },
    ])
    oturumluCiz(alan, GECERSIZ)
    expect(screen.getByText('Bu kurulum için henüz lisans anahtarı girilmedi.')).toBeInTheDocument()
    expect(await screen.findByTestId('kurulum-numarasi')).toHaveTextContent(NUMARA)
    expect(screen.queryByText('Bugün sayfası')).not.toBeInTheDocument()
    const kaydet = screen.getByRole('button', { name: 'Anahtarı kaydet' })
    expect(kaydet).toBeDisabled()
    await userEvent.type(screen.getByLabelText('Lisans anahtarı'), '  CONSTAT-LISANS-1.abc.def  ')
    await userEvent.click(kaydet)
    expect(await screen.findByText('Bugün sayfası')).toBeInTheDocument()
    expect(gonderilen).toEqual({ anahtar: 'CONSTAT-LISANS-1.abc.def' })
  })

  it('reddedilen anahtarın nedeni söylenir, kapı kalır', async () => {
    sahteFetch([
      { yol: '/api/lisans', yontem: 'POST', durum: 400, govde: { kod: 'lisans_reddedildi', mesaj: '', neden: 'baska_kurulum' } },
      { yol: '/api/lisans', govde: YOK },
    ])
    oturumluCiz(alan, GECERSIZ)
    await screen.findByTestId('kurulum-numarasi')
    await userEvent.type(screen.getByLabelText('Lisans anahtarı'), 'CONSTAT-LISANS-1.abc.def')
    await userEvent.click(screen.getByRole('button', { name: 'Anahtarı kaydet' }))
    expect(await screen.findByText(/Lisans anahtarı başka bir kuruluma ait\./)).toBeInTheDocument()
    expect(screen.queryByText('Bugün sayfası')).not.toBeInTheDocument()
  })

  it('personel anahtar giremez, yöneticisine yönlendirilir; çıkış yapabilir', async () => {
    let cikis = false
    sahteFetch([{ yol: '/api/oturum/cikis', yontem: 'POST', govde: () => { cikis = true; return { cikis: true } } }, { yol: '/api/lisans', govde: YOK }])
    oturumluCiz(alan, { ...PERSONEL_OTURUMU, lisans: { gecerli: false, neden: 'suresi_doldu', kalan_gun: -3, uyari: false } })
    expect(screen.getByText('Lisans süresi doldu. Geliştirici’den yeni anahtar isteyin.')).toBeInTheDocument()
    expect(await screen.findByText('Lisans anahtarını yalnız yönetici girebilir. Yöneticinize haber verin.')).toBeInTheDocument()
    expect(screen.queryByLabelText('Lisans anahtarı')).not.toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Çıkış yap' }))
    expect(cikis).toBe(true)
  })

  it('bir istek 403 lisans_gecersiz derse kapı açılır (nedeniyle); lisans kapısı sözleşmeden önce gelir', async () => {
    sahteFetch([{ yol: '/api/mukellefler', durum: 403, govde: { kod: 'lisans_gecersiz', mesaj: '', neden: 'saat_geri_alinmis' } }, { yol: '/api/lisans', govde: YOK }])
    oturumluCiz(alan, { ...GECERLI, sozlesme: { gerekli: true } })
    expect(screen.getByText('Kullanım sözleşmesi')).toBeInTheDocument()
    await istek('/api/mukellefler').catch(() => undefined)
    expect(await screen.findByText(/Bilgisayarın saati geri alınmış görünüyor\./)).toBeInTheDocument()
    expect(screen.queryByText('Kullanım sözleşmesi')).not.toBeInTheDocument()
  })

  it('lisans geçerliyse kapı yok', () => {
    sahteFetch([])
    oturumluCiz(alan, GECERLI)
    expect(screen.getByText('Bugün sayfası')).toBeInTheDocument()
  })
})

describe('bitiş uyarısı, menü ve Lisans sayfası', () => {
  it('sunucu bitiş uyarısı derse (eşik anahtarın süresine göre, K-54) uyarı: yöneticiye yeni anahtar bağlantısı, personele yöneticisine haber; menü yalnız lisans zorunluyken', () => {
    sahteFetch([])
    const uyari = { gecerli: true, neden: null, kalan_gun: 12, uyari: true }
    const ilk = oturumluCiz(<Kabuk />, { ...YONETICI_OTURUMU, lisans: uyari })
    expect(screen.getByText(/Lisansın bitmesine 12 gün kaldı\./)).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Yeni anahtar gir' })).toHaveAttribute('href', '/lisans')
    expect(screen.getByRole('link', { name: 'Lisans' })).toBeInTheDocument()
    ilk.unmount()
    const ikinci = oturumluCiz(<Kabuk />, { ...PERSONEL_OTURUMU, lisans: { ...uyari, kalan_gun: 0 } })
    expect(screen.getByText(/Lisans bugün bitiyor\. Yöneticinize haber verin\./)).toBeInTheDocument()
    expect(screen.queryByRole('link', { name: 'Lisans' })).not.toBeInTheDocument()
    ikinci.unmount()
    oturumluCiz(<Kabuk />, GECERLI)
    expect(screen.queryByText(/Lisansın bitmesine/)).not.toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Lisans' })).toBeInTheDocument()
  })

  it('lisans zorunlu değilse menüde Lisans yok, sayfa kapalı durumunu gösterir', () => {
    sahteFetch([])
    const ray = oturumluCiz(<Kabuk />, YONETICI_OTURUMU)
    expect(screen.queryByRole('link', { name: 'Lisans' })).not.toBeInTheDocument()
    ray.unmount()
    oturumluCiz(<Lisans />, YONETICI_OTURUMU)
    expect(screen.getByText('Lisans denetimi kapalı')).toBeInTheDocument()
  })

  it('Lisans sayfası durumu gösterir; yeni anahtar kaydedilince bildirim ve oturum yeniden alınır', async () => {
    let oturumIstendi = 0
    const YENI: LisansDurumu = { ...VAR, kalan_gun: 400, lisans: { ...VAR.lisans!, no: 'L-20261201-AAAA', bitis: '2027-12-31' } }
    sahteFetch([
      { yol: '/api/lisans', yontem: 'POST', govde: YENI },
      { yol: '/api/lisans', govde: VAR },
      { yol: '/api/oturum', govde: () => { oturumIstendi += 1; return GECERLI } },
    ])
    oturumluCiz(<Lisans />, GECERLI)
    expect(await screen.findByText('L-20261121-44F8')).toBeInTheDocument()
    expect(screen.getByText('Deneme Bürosu')).toBeInTheDocument()
    expect(screen.getByText('21.11.2026 – 31.12.2026')).toBeInTheDocument()
    expect(screen.getByText('40 gün')).toBeInTheDocument()
    expect(screen.getByText('Geçerli')).toBeInTheDocument()
    await userEvent.type(screen.getByLabelText('Lisans anahtarı'), 'CONSTAT-LISANS-1.yeni.imza')
    await userEvent.click(screen.getByRole('button', { name: 'Anahtarı kaydet' }))
    expect(await screen.findByText('Lisans anahtarı kaydedildi.')).toBeInTheDocument()
    expect(screen.getByText('L-20261201-AAAA')).toBeInTheDocument()
    expect(oturumIstendi).toBe(1)
  })

  it('her lisans nedeninin iki dilde cümlesi var', () => {
    for (const neden of LISANS_NEDENLERI) {
      expect(neden in tr.lisans.neden, neden).toBe(true)
      expect(neden in en.lisans.neden, neden).toBe(true)
    }
  })
})
