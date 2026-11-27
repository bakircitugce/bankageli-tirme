/**
 * Bugün panosunun sıradaki belgesi (T-54; K-86 f): onay kuyruğunun ilk öğesi — durum (Hazır / Kontrol gerekli), belgenin açıklaması
 * (defter görünümleriyle aynı: "Alış faturası … · karşı taraf", "Z 42", banka fişi), mükellef ve tarih, tutar, KDV, vade, önerilen
 * satırlar, borç = alacak. Onaylanmaz: "Onay kuyruğunda aç" belgeyi onay ekranında seçili açar (fiş tarihi, KDV dönemi ve kontroller
 * orada, belge yanında). Bekleyen yoksa boş durum.
 */
import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router'
import type { SiradakiBelge as Belge } from '../../api/pano'
import { paraYaz, tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { DengeSatiri } from '../onay/IslemeParcalari'
import { GuvenRozeti, OneriSatirlari } from '../oneri/OneriParcalari'
import { BolumBasligi } from '../ortak'
import { fisAciklamasi, type FisOzeti } from '../rapor/fisAciklamasi'

export default function SiradakiBelge({ belge }: { belge: Belge | null }) {
  const { t, dil } = useCeviri()
  if (!belge) {
    return (
      <section className="kart p-6">
        <BolumBasligi>{t('pano.siradaki.baslik')}</BolumBasligi>
        <p className="text-sm text-slate-500">{t('pano.siradaki.bos')}</p>
      </section>
    )
  }
  const bilgi: FisOzeti = { tur: 'olagan', belge_turu: belge.tur, yon: belge.yon, numara: belge.numara, karsi_taraf: belge.karsi_taraf_unvan }
  const kutular: [string, string][] = [
    [t('pano.siradaki.tutar'), paraYaz(belge.odenecek, belge.para_birimi, dil)],
    [t('pano.siradaki.kdv'), paraYaz(belge.kdv, belge.para_birimi, dil)],
    [t('pano.siradaki.vade'), belge.vade ? tarihYaz(belge.vade, dil) : t('pano.siradaki.vadeYok')],
  ]
  return (
    <section className="kart flex flex-col p-6" aria-label={t('pano.siradaki.baslik')}>
      <BolumBasligi sag={<GuvenRozeti seviye={belge.seviye} />}>{t('pano.siradaki.baslik')}</BolumBasligi>
      <div className="text-sm font-medium text-slate-800">{fisAciklamasi(bilgi, t)}</div>
      <div className="mt-0.5 text-xs text-slate-500">{belge.mukellef_unvan} · {tarihYaz(belge.tarih, dil)}</div>
      <dl className="mt-3 grid grid-cols-3 gap-3">
        {kutular.map(([etiket, deger]) => (
          <div key={etiket}>
            <dt className="text-xs text-slate-500">{etiket}</dt>
            <dd className="text-sm font-medium tabular-nums text-slate-800">{deger}</dd>
          </div>
        ))}
      </dl>
      <OneriSatirlari satirlar={belge.satirlar} />
      <DengeSatiri satirlar={belge.satirlar} />
      <div className="mt-auto flex flex-wrap items-center justify-between gap-3 pt-4">
        <p className="max-w-sm text-xs text-slate-500">{t('pano.siradaki.not')}</p>
        <Link to={`/onay?oneri=${belge.id}`} className="dugme-ana inline-flex items-center gap-1.5">
          {t('pano.siradaki.ac')}
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </div>
    </section>
  )
}
