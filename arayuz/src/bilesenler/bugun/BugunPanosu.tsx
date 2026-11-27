/**
 * Bugün panosu (T-54; K-86; ozellikler.pano): dönemin kartları, sıradaki belge ve son işlemler — tek istekle (/api/pano). Dönem
 * değişince yeniden istenir; yenisi gelene kadar eski sayılar görünür. Alınamazsa hata söylenir (rakam uydurulmaz, sıfır yazılmaz).
 * Onay kuyruğu kapalıysa sıradaki belge yok (sunucu alanı göndermez): son işlemler tek başına bütün genişlikte.
 */
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { panoGetir, type Pano, type PanoGunu } from '../../api/pano'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Iskelet } from '../durum'
import PanoKartlari from './PanoKartlari'
import SiradakiBelge from './SiradakiBelge'
import SonIslemler from './SonIslemler'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; pano: Pano } | { tur: 'hata'; hata: unknown }

export default function BugunPanosu({ gun }: { gun: PanoGunu }) {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  useEffect(() => {
    let gecerli = true
    panoGetir(gun).then((pano) => { if (gecerli) durumAyarla({ tur: 'hazir', pano }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [gun])

  if (durum.tur === 'yukleniyor') {
    return (
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4" role="status" aria-label={t('genel.yukleniyor')}>
        {[0, 1, 2, 3].map((i) => <Iskelet key={i} sinif="h-28 w-full" />)}
      </div>
    )
  }
  if (durum.tur === 'hata') return <p className="text-sm text-hata" role="alert">{t('pano.yuklenemedi')} {t(hataAnahtari(durum.hata))}</p>
  const { pano } = durum
  const siradakiVar = pano.sonraki !== undefined
  return (
    <>
      <PanoKartlari kartlar={pano.kartlar} gun={pano.gun} />
      <div className={`mt-8 grid gap-5 ${siradakiVar ? 'lg:grid-cols-[3fr_2fr]' : ''}`}>
        {siradakiVar && <SiradakiBelge belge={pano.sonraki ?? null} />}
        <SonIslemler islemler={pano.son_islemler} simdi={pano.simdi} />
      </div>
    </>
  )
}
