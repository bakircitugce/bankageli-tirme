/** Test yardımcıları: dil sağlayıcısı + bellek içi yönlendirici ile sayfa çizme (oturumlu ya da oturumsuz), kurala dayalı sahte fetch. */
import { render } from '@testing-library/react'
import type { ReactElement } from 'react'
import { MemoryRouter, Route, Routes } from 'react-router'
import { vi } from 'vitest'
import type { Oturum } from '../src/api/oturum'
import { DilSaglayici } from '../src/i18n/DilSaglayici'
import { OturumSaglayici } from '../src/oturum/OturumSaglayici'

export const YONETICI_OTURUMU: Oturum = {
  kullanici_adi: 'tugce', ad_soyad: 'Tuğçe Örnek', rol: 'yonetici', buro: { id: 'b1', ad: 'Örnek Mali Müşavirlik' },
  ozellikler: { mizan_ice_aktarma: true, efatura_okuma: true, kayit_onerisi: true, onay_kuyrugu: true, ekstre_okuma: true, ekstre_pdf: false, banka_eslestirme: true, defter_ice_aktarma: true, kayit_donemi: true, luca_aktarim: true, z_raporu_okuma: true, defter_raporlari: true, gelir_tablosu: true, bilanco: true, alis_hesap_gecmisi: true, dovizli_oneri: true, banka_cari_eslestirme: true, banka_elle_cari: false, banka_karsi_hesap: false, banka_kesinti_hesabi: false, olcum_panosu: true, hesap_plani_defterden: true, sektor_siniflandirma: true, banka_fisi: true, tevkifat_ogrenme: false, vergi_ogrenme: false, gec_fatura: false, yedekler: false, tek_yukleme: false, toplu_yukleme: false, isleme_merkezi: false, toplu_onay: false, pano: false, bugun_yapilacaklar: false, ogrenilenler: false, kdv_durumu: false },
}
export const PERSONEL_OTURUMU: Oturum = { ...YONETICI_OTURUMU, kullanici_adi: 'ayse', ad_soyad: 'Ayşe Örnek', rol: 'personel' }

export function sayfaCiz(ui: ReactElement, yol = '/', desen = '*') {
  return render(
    <DilSaglayici>
      <MemoryRouter initialEntries={[yol]}>
        <Routes>
          <Route path={desen} element={ui} />
        </Routes>
      </MemoryRouter>
    </DilSaglayici>,
  )
}

/** Hazır oturumla çizer (sunucuya "kim var?" sorulmaz); oturuma bakan sayfalar için. */
export function oturumluCiz(ui: ReactElement, oturum: Oturum = YONETICI_OTURUMU, yol = '/', desen = '*') {
  return render(
    <DilSaglayici>
      <OturumSaglayici baslangic={oturum}>
        <MemoryRouter initialEntries={[yol]}>
          <Routes>
            <Route path={desen} element={ui} />
          </Routes>
        </MemoryRouter>
      </OturumSaglayici>
    </DilSaglayici>,
  )
}

export interface FetchKurali {
  yontem?: string
  yol: string | RegExp
  durum?: number | ((init: RequestInit | undefined, url: string) => number) // işlev: aynı uçta isteğe göre farklı durum (T-17 "yine de kapat")
  govde: unknown | ((init: RequestInit | undefined, url: string) => unknown)
}

/** Eşleşmesi olmayan mükellef: kartı çizen her test bunu kurallarına koyar (bölüm açıkken liste istenir) */
export const BOS_ESLESMELER = {
  eslesmeler: [],
  sayilar: {
    bekleyen_hareket: 0, hareket: 0, oneri: 0, onaylanan: 0, reddedilen: 0, elle: 0, fatura: 0, pos: 0, banka_gideri: 0, transfer: 0, yok: 0,
    kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } },
  },
}
export const ESLESME_KURALI: FetchKurali = { yol: '/api/mukellefler/m1/eslesmeler', govde: BOS_ESLESMELER }
/** T-17: kapanmış ayı olmayan mükellef ve boş kayıt listesi; dönem bölümü açık kartı çizen her test bunları catch-all kart kuralından önce koyar */
export const BOS_DONEM = { kapanmis_ay: null, olaylar: [], kapali_ayda_bekleyen: 0, ters_kayit: 0, kdv_duzeltmesi: 0 }
export const BOS_AKTARIM = { bekleyen: 0, tarihsiz: 0, aktarimlar: [] }
export const BOS_YEVMIYE = { bas: null, bit: null, tarihsiz: 0, maddeler: [], toplam_borc: '0.00', toplam_alacak: '0.00', dengeli: true }
export const DONEM_KURALLARI: FetchKurali[] = [{ yol: '/api/mukellefler/m1/donem', govde: BOS_DONEM }, { yol: '/api/onay/kayitlar', govde: { kayitlar: [] } },
  { yol: '/api/mukellefler/m1/aktarim', govde: BOS_AKTARIM }, // T-8 Luca'ya aktarım bölümü de kartta (aynı nedenle catch-all'dan önce)
  { yol: '/api/mukellefler/m1/zraporlari', govde: { z_raporlari: [] } }, // iş listesi 6: Z raporları bölümü de kartta
  { yol: '/api/mukellefler/m1/raporlar/yevmiye', govde: BOS_YEVMIYE }] // T-19: Defterler bölümü yevmiyeyle açılır

export function jsonCevap(durum: number, govde: unknown): Response {
  return new Response(JSON.stringify(govde), { status: durum, headers: { 'content-type': 'application/json' } })
}

/** Kurallar sırayla denenir; eşleşen ilk kural cevabı verir. Eşleşme yoksa 404 bulunamadi. Başlıklar tarayıcıdaki gibi denetlenir (T-46):
 * değerde ISO-8859-1 dışı harf (ı, İ, ş, ğ) varsa istek gitmez, TypeError — ham Türkçe dosya adı testte de düşer, yalnız tarayıcıda değil. */
export function sahteFetch(kurallar: FetchKurali[]) {
  const sahte = vi.fn(async (girdi: RequestInfo | URL, init?: RequestInit) => {
    new Headers(init?.headers)
    const url = typeof girdi === 'string' ? girdi : girdi instanceof URL ? girdi.toString() : girdi.url
    const yontem = (init?.method ?? 'GET').toUpperCase()
    for (const k of kurallar) {
      const yontemUyar = (k.yontem ?? 'GET').toUpperCase() === yontem
      const yolUyar = typeof k.yol === 'string' ? url.startsWith(k.yol) : k.yol.test(url)
      if (yontemUyar && yolUyar) {
        const govde = typeof k.govde === 'function' ? (k.govde as (i: RequestInit | undefined, u: string) => unknown)(init, url) : k.govde
        return jsonCevap((typeof k.durum === 'function' ? k.durum(init, url) : k.durum) ?? 200, govde)
      }
    }
    return jsonCevap(404, { kod: 'bulunamadi', mesaj: '' })
  })
  vi.stubGlobal('fetch', sahte)
  return sahte
}
