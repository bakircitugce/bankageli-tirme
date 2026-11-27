/**
 * Giriş sayfası — kabuğun dışında, tam ekran: solda lacivert panel (işaret, serif slogan, üç ilke), sağda form kartı.
 * Oturum varsa gelinen sayfaya. Hatalar sözlükten: yanlış şifre ile var olmayan kullanıcı aynı mesajı alır (sunucu da ayırmaz);
 * kilitte kalan dakika söylenir. Oturum düştüyse ya da çıkış yapıldıysa nedeni burada; sunucuya ulaşılamadıysa da (yeniden dene).
 * Altta telif satırı (T-31 (3); her ekran boyunda görünür — sol panel küçük ekranda gizli) ve açık kaynak satırı (T-42: LGPL-3.0 md. 4(c)).
 */
import { motion } from 'framer-motion'
import { CheckCircle2 } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Navigate, useLocation } from 'react-router'
import { hataAnahtari } from '../api/hataMesaji'
import { ApiHatasi } from '../api/istemci'
import DilSecici from '../bilesenler/DilSecici'
import { LogoIsareti } from '../bilesenler/Logo'
import { Bildirim } from '../bilesenler/ortak'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'

const ILKELER = ['giris.ilke1', 'giris.ilke2', 'giris.ilke3'] as const

export default function Giris() {
  const { t } = useCeviri()
  const { durum, giris, yenidenBak } = useOturum()
  const konum = useLocation()
  const [kullaniciAdi, kullaniciAdiAyarla] = useState('')
  const [sifre, sifreAyarla] = useState('')
  const [hata, hataAyarla] = useState<unknown>(null)
  const [gonderiliyor, gonderiliyorAyarla] = useState(false)

  if (durum.tur === 'var') {
    const gelinen = (konum.state as { gelinen?: string } | null)?.gelinen
    return <Navigate to={gelinen && gelinen !== '/giris' ? gelinen : '/'} replace />
  }

  async function gonder(olay: FormEvent) {
    olay.preventDefault()
    hataAyarla(null)
    gonderiliyorAyarla(true)
    try {
      await giris(kullaniciAdi.trim(), sifre)
    } catch (h) {
      hataAyarla(h)
      sifreAyarla('')
    } finally {
      gonderiliyorAyarla(false)
    }
  }

  const kalanDk = hata instanceof ApiHatasi && hata.kod === 'hesap_kilitli' ? Number(hata.ek.kalan_dk ?? 0) : 0
  const baslangicHatasi = durum.tur === 'yok' ? durum.hata : undefined

  return (
    <div className="flex min-h-screen bg-zemin">
      <aside className="giris-zemin hidden w-[44%] flex-col justify-between p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <LogoIsareti className="h-9 w-9" />
          <span className="text-lg font-semibold tracking-tight">{t('genel.urun')}</span>
        </div>
        <div>
          <h2 className="font-serif text-[3.25rem] leading-[1.05] tracking-tight text-white">{t('genel.slogan')}</h2>
          <p className="mt-4 max-w-md text-[15px] leading-relaxed text-white/80">{t('genel.aciklama')}</p>
          <ul className="mt-10 space-y-3 text-[14px] text-white/80">
            {ILKELER.map((anahtar) => (
              <li key={anahtar} className="flex items-start gap-3">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-teal-200" aria-hidden="true" />
                <span>{t(anahtar)}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="text-[11px] text-white/60">{t('genel.surum', { surum: __SURUM__ })}</div>
      </aside>
      <main className="flex flex-1 flex-col">
        <div className="flex items-center justify-between px-8 pt-6">
          <div className="flex items-center gap-2 lg:invisible">
            <LogoIsareti className="h-7 w-7" />
            <span className="text-base font-semibold tracking-tight text-slate-900">{t('genel.urun')}</span>
          </div>
          <DilSecici />
        </div>
        <div className="flex flex-1 items-center justify-center px-6 pb-20">
          <motion.form
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.25, ease: 'easeOut' }}
            onSubmit={gonder}
            className="kart w-full max-w-[400px] p-8"
            aria-label={t('giris.baslik')}
          >
            <h1 className="text-2xl font-semibold text-slate-900">{t('giris.baslik')}</h1>
            <p className="mt-1.5 text-sm text-slate-500">{t('giris.altBaslik')}</p>
            {durum.tur === 'yok' && durum.neden === 'dustu' && (
              <div className="mt-5">
                <Bildirim ton="uyari">{t('giris.oturumDustu')}</Bildirim>
              </div>
            )}
            {durum.tur === 'yok' && durum.neden === 'cikis' && (
              <div className="mt-5">
                <Bildirim ton="bilgi">{t('giris.cikisYapildi')}</Bildirim>
              </div>
            )}
            {baslangicHatasi !== undefined && (
              <div className="mt-5">
                <Bildirim ton="hata">
                  {t(hataAnahtari(baslangicHatasi))}{' '}
                  <button type="button" className="font-medium underline underline-offset-2" onClick={yenidenBak}>
                    {t('genel.yenidenDene')}
                  </button>
                </Bildirim>
              </div>
            )}
            <div className="mt-6 space-y-4">
              <div>
                <label className="etiket" htmlFor="kullanici-adi">{t('giris.kullaniciAdi')}</label>
                <input id="kullanici-adi" className="alan" value={kullaniciAdi} onChange={(o) => kullaniciAdiAyarla(o.target.value)} autoComplete="username" autoFocus required />
              </div>
              <div>
                <label className="etiket" htmlFor="sifre">{t('giris.sifre')}</label>
                <input id="sifre" type="password" className="alan" value={sifre} onChange={(o) => sifreAyarla(o.target.value)} autoComplete="current-password" required />
              </div>
            </div>
            {hata !== null && (
              <div className="mt-4">
                <Bildirim ton="hata">
                  {t(hataAnahtari(hata))}
                  {kalanDk > 0 && ` ${t('giris.kalanDakika', { dk: kalanDk })}`}
                </Bildirim>
              </div>
            )}
            <button type="submit" className="dugme-ana mt-6 w-full py-2.5" disabled={gonderiliyor}>
              {gonderiliyor ? t('giris.giriliyor') : t('giris.gir')}
            </button>
          </motion.form>
        </div>
        <div className="px-6 pb-6 text-center text-[11px] text-slate-400">
          <p>{t('genel.telif', { sahip: __SAHIP__ })}</p>
          <p className="mt-0.5 text-[10px]">{t('genel.acikKaynak')}</p>
        </div>
      </main>
    </div>
  )
}
