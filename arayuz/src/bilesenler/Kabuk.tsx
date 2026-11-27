/**
 * Kabuk — sol beyaz ray (T-39: Mehmet beyaz menüyü seçti, siyaha yakın lacivert kalktı; seçili öğe açık mavi zemin + mavi yazı; işaret, gruplu gezinme, altta büro ve sürüm, en altta telif satırı — T-31 (3)), üst çubuk (bugünün tarihi, sunucu durumu, dil,
 * kullanıcı çipi + çıkış), içerik (Outlet). Gezinme: Çalışma (Bugün, Onay kuyruğu, Mükellefler, KDV durumu [T-38], Ölçüm); Yönetim (Kullanıcılar, Yedekler,
 * Lisans; yalnız yönetici). T-31 2. parça: Lisans öğesi yalnız lisans zorunluyken (oturumda lisans alanı varsa); bitiş yaklaşınca
 * içeriğin üstünde uyarı (LisansUyarisi; eşik sunucudan, anahtarın süresine göre — aylıkta 7, yıllıkta 30 gün, K-54).
 * Ayarlar ve bankalar ekranları görevleriyle gelir; ölü bağlantı konmaz. Tarih effect'te okunur (render'da Date yok).
 * T-53 (K-86; ozellikler.pano): "Onay kuyruğu"nun yanında bekleyen belge sayısı (Tuğçe'nin taslağındaki rozet) — sayfa değişince,
 * dakikada bir ve onay sayfası karar verdiğini duyurunca (sayilarOlayi.ts) yeniden alınır; alınamazsa rozet çizilmez.
 * T-55 (K-86; ozellikler.pano): üst çubukta tarihin yanında genel arama (ust/GenelArama.tsx), sağda bildirim zili (ust/BildirimZili.tsx).
 */
import { Building2, DatabaseBackup, Gauge, Inbox, KeyRound, Percent, Sun, UserCog, Users } from 'lucide-react'
import { useEffect, useState } from 'react'
import { NavLink, Outlet, useLocation } from 'react-router'
import { onaySayilari } from '../api/onay'
import { tarihUzunYaz } from '../bicim/takvim'
import { useCeviri } from '../i18n/DilSaglayici'
import { ONAY_SAYILARI_DEGISTI } from '../onay/sayilarOlayi'
import { useOturum } from '../oturum/OturumSaglayici'
import DilSecici from './DilSecici'
import KullaniciCipi from './KullaniciCipi'
import LisansUyarisi from './lisans/LisansUyarisi'
import { LogoIsareti } from './Logo'
import SunucuDurumu from './SunucuDurumu'
import BildirimZili from './ust/BildirimZili'
import GenelArama from './ust/GenelArama'

/** Rayın öğeleri; ozellik verilen öğe yalnız o özellik oturumda açıksa çizilir (kural 8: kapalı özelliğin düğmesi yok); lisansli öğe yalnız
 * oturumda lisans alanı varsa (lisans zorunlu) */
const GRUPLAR = [
  {
    anahtar: 'kabuk.calisma',
    rol: null,
    ogeler: [
      { yol: '/', anahtar: 'kabuk.bugun', Simge: Sun, ozellik: null },
      { yol: '/onay', anahtar: 'kabuk.onay', Simge: Inbox, ozellik: 'onay_kuyrugu' },
      { yol: '/mukellefler', anahtar: 'kabuk.mukellefler', Simge: Users, ozellik: null },
      { yol: '/kdv', anahtar: 'kabuk.kdv', Simge: Percent, ozellik: 'kdv_durumu' }, // T-38
      { yol: '/olcum', anahtar: 'kabuk.olcum', Simge: Gauge, ozellik: 'olcum_panosu' }, // T-11
    ],
  },
  {
    anahtar: 'kabuk.yonetim',
    rol: 'yonetici',
    ogeler: [
      { yol: '/kullanicilar', anahtar: 'kabuk.kullanicilar', Simge: UserCog, ozellik: null },
      { yol: '/yedekler', anahtar: 'kabuk.yedekler', Simge: DatabaseBackup, ozellik: 'yedekler' }, // T-12 c
      { yol: '/lisans', anahtar: 'kabuk.lisans', Simge: KeyRound, ozellik: null, lisansli: true }, // T-31 2. parça
    ],
  },
] as const

export default function Kabuk() {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const [bugun, bugunAyarla] = useState<Date | null>(null)
  useEffect(() => {
    bugunAyarla(new Date())
  }, [])
  const pano = kullanici?.ozellikler?.pano ?? false
  const sayiAcik = pano && (kullanici?.ozellikler?.onay_kuyrugu ?? false)
  const { pathname } = useLocation()
  const [bekleyen, bekleyenAyarla] = useState<number | null>(null)
  useEffect(() => {
    if (!sayiAcik) return
    let gecerli = true
    const getir = () => {
      onaySayilari().then((s) => { if (gecerli) bekleyenAyarla(s.bekleyen) }, () => { if (gecerli) bekleyenAyarla(null) })
    }
    getir()
    const zamanlayici = window.setInterval(getir, 60_000)
    window.addEventListener(ONAY_SAYILARI_DEGISTI, getir)
    return () => {
      gecerli = false
      window.clearInterval(zamanlayici)
      window.removeEventListener(ONAY_SAYILARI_DEGISTI, getir)
    }
  }, [sayiAcik, pathname])
  const gruplar = GRUPLAR.filter((g) => g.rol === null || g.rol === kullanici?.rol).map((g) => ({
    ...g,
    ogeler: g.ogeler.filter((o) => (o.ozellik === null || (kullanici?.ozellikler?.[o.ozellik] ?? false))
      && (!('lisansli' in o) || kullanici?.lisans !== undefined)),
  }))

  return (
    <div className="flex min-h-screen">
      <aside className="flex w-64 shrink-0 flex-col border-r border-cizgi bg-white text-slate-800" aria-label={t('kabuk.menu')}>
        <div className="flex items-center gap-3 px-5 pb-5 pt-6">
          <LogoIsareti className="h-9 w-9 shrink-0" />
          <div className="min-w-0">
            <div className="text-[17px] font-semibold leading-tight tracking-tight">{t('genel.urun')}</div>
            <div className="text-[11px] text-slate-500">{t('genel.slogan')}</div>
          </div>
        </div>
        <nav className="flex flex-col px-3">
          {gruplar.map((grup) => (
            <div key={grup.anahtar}>
              <div className="px-3 pb-1.5 pt-4 text-[11px] font-semibold uppercase tracking-[0.12em] text-slate-400">{t(grup.anahtar)}</div>
              <div className="flex flex-col gap-0.5">
                {grup.ogeler.map(({ yol, anahtar, Simge }) => (
                  <NavLink
                    key={yol}
                    to={yol}
                    end={yol === '/'}
                    className={({ isActive }) =>
                      `relative flex items-center gap-3 rounded-xl px-3 py-2 text-[13.5px] transition-colors duration-150 ${isActive ? 'bg-vurgu-yumusak font-medium text-vurgu' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'}`
                    }
                  >
                    {({ isActive }) => (
                      <>
                        <span className={`absolute left-0 top-1/2 h-5 w-0.5 -translate-y-1/2 rounded-r bg-vurgu transition-opacity ${isActive ? 'opacity-100' : 'opacity-0'}`} aria-hidden="true" />
                        <Simge className="h-4 w-4 shrink-0" aria-hidden="true" />
                        <span>{t(anahtar)}</span>
                        {yol === '/onay' && sayiAcik && bekleyen !== null && bekleyen > 0 && (
                          <span className="ml-auto rounded-full bg-ana px-1.5 text-[11px] font-semibold leading-[18px] tabular-nums text-white"
                            aria-label={t('kabuk.onayBekleyen', { sayi: String(bekleyen) })}>{bekleyen > 99 ? '99+' : bekleyen}</span>
                        )}
                      </>
                    )}
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>
        <div className="mt-auto px-3 pb-4">
          <div className="flex items-center gap-2.5 rounded-xl bg-slate-50 px-3 py-2.5">
            <Building2 className="h-4 w-4 shrink-0 text-slate-400" aria-hidden="true" />
            <div className="min-w-0">
              <div className="truncate text-[13px] font-medium text-slate-800">{kullanici?.buro.ad}</div>
              <div className="text-[11px] text-slate-500">{t('genel.surum', { surum: __SURUM__ })}</div>
            </div>
          </div>
          <p className="mt-2 px-1 text-[10.5px] leading-snug text-slate-400">{t('genel.telif', { sahip: __SAHIP__ })}</p>
          <p className="mt-1 px-1 text-[10px] leading-snug text-slate-400">{t('genel.acikKaynak')}</p>
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-10 flex h-14 items-center justify-between gap-4 border-b border-cizgi bg-white/80 px-8 backdrop-blur">
          <div className="flex min-w-0 flex-1 items-center gap-4">
            <div className="shrink-0 text-[13px] text-slate-500">{bugun ? tarihUzunYaz(bugun, dil) : ''}</div>
            {pano && <GenelArama />}
          </div>
          <div className="flex items-center gap-3">
            <SunucuDurumu />
            <DilSecici />
            {pano && <BildirimZili />}
            <KullaniciCipi />
          </div>
        </header>
        <main className="flex-1 px-8 py-8">
          <LisansUyarisi />
          <Outlet />
        </main>
      </div>
    </div>
  )
}
