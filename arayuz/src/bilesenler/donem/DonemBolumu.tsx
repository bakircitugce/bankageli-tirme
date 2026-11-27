/**
 * Dönem kilidi (T-17, mükellef kartı) — KDV'si beyan edilmiş son ay: o ay ve öncesine kayıt yazılmaz. "Ayı kapat": ay seçilir
 * (varsayılan kapanmış aydan sonraki ay); o aylara düşen onay bekleyen belge varsa sunucu sorar (409 donemde_bekleyen_var) ve
 * ekran sayıyla "yine de kapat" onayı ister. "Son kapanan ayı aç": yalnız yönetici, gerekçeyle. Sayılar: kapanmış aya düşen
 * bekleyen belge, ters kayıt, KDV düzeltmesi bekleyen. Son olaylar (kim, ne zaman, gerekçe). Yalnız ozellikler.kayit_donemi açıkken.
 */
import { Lock, LockOpen } from 'lucide-react'
import { useEffect, useState } from 'react'
import { donemAc, donemGetir, donemKapat, type DonemDurumu } from '../../api/donem'
import { hataAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { ayYaz } from '../../bicim/takvim'
import { tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { sonrakiAy } from '../../onay/donem'
import { useOturum } from '../../oturum/OturumSaglayici'
import { IskeletListe } from '../durum'
import { Bildirim, BolumBasligi, type RozetTonu } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; donem: DonemDurumu } | { tur: 'hata'; hata: unknown }

export default function DonemBolumu({ mukellefId, surum = 0, degisti }: { mukellefId: string; surum?: number; degisti?: () => void }) {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const yonetici = kullanici?.rol === 'yonetici'
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [ay, ayAyarla] = useState('')
  const [soru, soruAyarla] = useState<number | null>(null)
  const [gerekce, gerekceAyarla] = useState('')
  const [mesgul, mesgulAyarla] = useState(false)
  const [bildirim, bildirimAyarla] = useState<{ ton: RozetTonu; metin: string } | null>(null)

  function yerlestir(donem: DonemDurumu) {
    durumAyarla({ tur: 'hazir', donem })
    ayAyarla(donem.kapanmis_ay ? sonrakiAy(donem.kapanmis_ay) : '')
  }

  useEffect(() => {
    let gecerli = true
    donemGetir(mukellefId).then((d) => { if (gecerli) yerlestir(d) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [mukellefId, surum])

  async function yap(is: () => Promise<DonemDurumu>, basari: string) {
    mesgulAyarla(true)
    try {
      yerlestir(await is())
      soruAyarla(null)
      gerekceAyarla('')
      bildirimAyarla({ ton: 'basari', metin: basari })
      degisti?.()
    } catch (hata) {
      if (hata instanceof ApiHatasi && hata.kod === 'donemde_bekleyen_var') soruAyarla(Number(hata.ek.sayi ?? 0))
      else bildirimAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      mesgulAyarla(false)
    }
  }

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={1} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const { donem } = durum
  const kapat = (bekleyenle: boolean) => void yap(() => donemKapat(mukellefId, ay, bekleyenle), t('donem.kapatildi', { ay: ayYaz(ay, dil) }))
  const sayilar: [string, number][] = [[t('donem.kapaliAydaBekleyen'), donem.kapali_ayda_bekleyen], [t('donem.tersKayit'), donem.ters_kayit],
    [t('donem.kdvDuzeltmesi'), donem.kdv_duzeltmesi]]

  return (
    <>
      <BolumBasligi>{t('donem.baslik')}</BolumBasligi>
      <p className="text-sm text-slate-700">
        {donem.kapanmis_ay ? t('donem.kapanmisAy', { ay: ayYaz(donem.kapanmis_ay, dil) }) : t('donem.kapanmisYok')}
      </p>
      <p className="mt-1 max-w-3xl text-xs text-slate-500">{t('donem.aciklama')}</p>
      <dl className="mt-3 flex flex-wrap gap-x-6 gap-y-1 text-xs text-slate-500">
        {sayilar.map(([ad, sayi]) => <div key={ad}><dt className="inline">{ad}: </dt><dd className="inline font-semibold text-slate-800">{sayi}</dd></div>)}
      </dl>
      {bildirim && <div className="mt-3"><Bildirim ton={bildirim.ton}>{bildirim.metin}</Bildirim></div>}
      <div className="mt-4 flex flex-wrap items-end gap-2">
        <label className="text-xs text-slate-500">
          {t('donem.kapatilacakAy')}
          <input type="month" className="alan mt-1" value={ay} onChange={(o) => { ayAyarla(o.target.value); soruAyarla(null) }} />
        </label>
        <button type="button" className="dugme-ikincil" disabled={mesgul || !ay} onClick={() => kapat(false)}>
          <Lock className="h-4 w-4" aria-hidden="true" />
          {t('donem.ayiKapat')}
        </button>
      </div>
      {soru !== null && (
        <div className="mt-3 flex flex-col gap-2">
          <Bildirim ton="uyari">{t('donem.bekleyenSoru', { adet: soru, ay: ayYaz(ay, dil) })}</Bildirim>
          <div className="flex gap-2">
            <button type="button" className="dugme-ana" disabled={mesgul} onClick={() => kapat(true)}>{t('donem.yineDeKapat')}</button>
            <button type="button" className="dugme-ikincil" disabled={mesgul} onClick={() => soruAyarla(null)}>{t('onay.vazgec')}</button>
          </div>
        </div>
      )}
      {yonetici && donem.kapanmis_ay && (
        <div className="mt-4 flex flex-wrap items-end gap-2 border-t border-slate-100 pt-4">
          <label className="min-w-64 flex-1 text-xs text-slate-500">
            {t('donem.acmaGerekcesi')}
            <input className="alan mt-1" value={gerekce} maxLength={300} onChange={(o) => gerekceAyarla(o.target.value)} />
          </label>
          <button type="button" className="dugme-ikincil" disabled={mesgul || gerekce.trim().length < 5}
            onClick={() => void yap(() => donemAc(mukellefId, gerekce.trim()), t('donem.acildi', { ay: ayYaz(donem.kapanmis_ay, dil) }))}>
            <LockOpen className="h-4 w-4" aria-hidden="true" />
            {t('donem.sonAyiAc', { ay: ayYaz(donem.kapanmis_ay, dil) })}
          </button>
        </div>
      )}
      {donem.olaylar.length > 0 && (
        <ul className="mt-4 space-y-1 border-t border-slate-100 pt-3 text-xs text-slate-500">
          {donem.olaylar.map((o) => (
            <li key={`${o.zaman}-${o.islem}`}>
              {t(o.islem === 'kapat' ? 'donem.olayKapat' : 'donem.olayAc', { ay: ayYaz(o.islem === 'kapat' ? o.yeni_ay : o.onceki_ay, dil) })} · {o.kim} · {tarihYaz(o.zaman, dil)}
              {o.gerekce && ` · ${o.gerekce}`}
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
