/**
 * Kullanıcılar listesinde bir satır — baş harfler, ad, kullanıcı adı, rol ve durum rozetleri; yöneticinin işlemleri:
 * hesabı kapatma (iki adım: sor → onayla) ve şifre sıfırlama (satır içi form). Kendi hesabında işlem düğmesi yok.
 */
import { useState, type FormEvent } from 'react'
import { alanHataMetni, genelHataMi, hataAnahtari } from '../../api/hataMesaji'
import type { Kullanici } from '../../api/kullanicilar'
import { basHarfler } from '../../bicim/ad'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Rozet } from '../ortak'

type Mod = 'yok' | 'kapat' | 'sifre'

interface Ozellikler {
  k: Kullanici
  benMi: boolean
  kapat: (k: Kullanici) => Promise<void>
  sifirla: (k: Kullanici, yeniSifre: string) => Promise<void>
}

export default function KullaniciSatiri({ k, benMi, kapat, sifirla }: Ozellikler) {
  const { t } = useCeviri()
  const [mod, modAyarla] = useState<Mod>('yok')
  const [yeniSifre, yeniSifreAyarla] = useState('')
  const [hata, hataAyarla] = useState<unknown>(null)
  const [calisiyor, calisiyorAyarla] = useState(false)

  function vazgec() {
    modAyarla('yok')
    yeniSifreAyarla('')
    hataAyarla(null)
  }

  async function kapatOnayla() {
    calisiyorAyarla(true)
    try {
      await kapat(k)
      vazgec()
    } finally {
      calisiyorAyarla(false)
    }
  }

  async function sifreGonder(olay: FormEvent) {
    olay.preventDefault()
    hataAyarla(null)
    calisiyorAyarla(true)
    try {
      await sifirla(k, yeniSifre)
      vazgec()
    } catch (h) {
      hataAyarla(h)
    } finally {
      calisiyorAyarla(false)
    }
  }

  const sifreHatasi = alanHataMetni(t, hata, 'yeni_sifre')
  return (
    <li className="px-5 py-3.5">
      <div className="grid grid-cols-[1fr_auto_auto_auto] items-center gap-4">
        <div className="flex min-w-0 items-center gap-3">
          <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-ana-yumusak text-xs font-semibold text-ana" aria-hidden="true">
            {basHarfler(k.ad_soyad)}
          </span>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className={`truncate text-sm font-medium ${k.etkin ? 'text-slate-900' : 'text-slate-400 line-through'}`}>{k.ad_soyad}</span>
              {benMi && <Rozet ton="bilgi">{t('kullanici.siz')}</Rozet>}
            </div>
            <div className="kod">{k.kullanici_adi}</div>
          </div>
        </div>
        <div className="w-24"><Rozet ton={k.rol === 'yonetici' ? 'vurgu' : 'notr'}>{t(`kullanici.rolAd.${k.rol}`)}</Rozet></div>
        <div className="w-20"><Rozet ton={k.etkin ? 'basari' : 'notr'} nokta>{k.etkin ? t('kullanici.etkin') : t('kullanici.kapali')}</Rozet></div>
        <div className="flex w-52 justify-end gap-2">
          {k.etkin && !benMi && mod === 'yok' && (
            <>
              <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={() => modAyarla('sifre')}>
                {t('kullanici.sifreSifirla')}
              </button>
              <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={() => modAyarla('kapat')}>
                {t('kullanici.kapat')}
              </button>
            </>
          )}
        </div>
      </div>
      {mod === 'kapat' && (
        <div className="mt-3 flex flex-wrap items-center justify-end gap-2 rounded-xl bg-hata-yumusak/60 px-4 py-3 text-sm text-slate-700">
          <span>{t('kullanici.kapatSor')}</span>
          <button type="button" className="dugme-tehlike px-3 py-1.5 text-xs" onClick={kapatOnayla} disabled={calisiyor}>
            {t('kullanici.kapatOnayla')}
          </button>
          <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={vazgec}>
            {t('genel.iptal')}
          </button>
        </div>
      )}
      {mod === 'sifre' && (
        <form onSubmit={sifreGonder} className="mt-3 flex flex-wrap items-start justify-end gap-3 rounded-xl bg-slate-50 px-4 py-3" aria-label={t('kullanici.sifreSifirla')}>
          <div className="w-full sm:w-72">
            <label className="etiket" htmlFor={`sifre-${k.id}`}>{t('kullanici.yeniSifre')}</label>
            <input id={`sifre-${k.id}`} type="password" className="alan" value={yeniSifre} onChange={(o) => yeniSifreAyarla(o.target.value)} autoComplete="new-password" required minLength={8} />
            <div className="mt-1 text-xs text-slate-400">{t('kullanici.sifreSifirlaNot')}</div>
            {sifreHatasi && <div className="mt-1 text-xs text-hata">{sifreHatasi}</div>}
            {genelHataMi(hata) && <div className="mt-1 text-xs text-hata">{t(hataAnahtari(hata))}</div>}
          </div>
          <div className="flex gap-2 pt-6">
            <button type="submit" className="dugme-ana px-3 py-1.5 text-xs" disabled={calisiyor}>{t('genel.kaydet')}</button>
            <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={vazgec}>{t('genel.iptal')}</button>
          </div>
        </form>
      )}
    </li>
  )
}
