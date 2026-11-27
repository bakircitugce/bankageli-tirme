/**
 * Belge bölmesinin araçları (T-53; K-86; ozellikler.pano; Tuğçe'nin 23.11 taslağındaki görüntüleyici): küçült / gerçek boyut / büyüt
 * (yalnız faturada: Z raporunun fotoğrafı ve banka fişi kendi düzeninde), tam ekran (tarayıcı izin veriyorsa), yazdır (yalnız belge
 * basılır; "indir" yok — yazdir.ts). Oran tam sayı yüzde (yakinlik.ts); durum üst bileşende, burası yalnız düğmeler.
 */
import { Maximize2, Minimize2, Minus, Plus, Printer } from 'lucide-react'
import { useCeviri } from '../../i18n/DilSaglayici'
import { buyut, EN_AZ, EN_COK, GERCEK, kucult } from '../../onay/yakinlik'
import { belgeyiYazdir } from '../../onay/yazdir'

const DUGME = 'inline-flex h-7 min-w-7 items-center justify-center rounded-lg border border-cizgi bg-white px-1.5 text-xs text-slate-600 transition-colors hover:border-slate-300 hover:text-slate-900 disabled:cursor-not-allowed disabled:opacity-40'

export default function BelgeAraclari({ yakinlik, yakinlikAyarla, buyutmeVar, tamEkran, tamEkranVar, tamEkranDegistir }: {
  yakinlik: number
  yakinlikAyarla: (yuzde: number) => void
  buyutmeVar: boolean
  tamEkran: boolean
  tamEkranVar: boolean
  tamEkranDegistir: () => void
}) {
  const { t } = useCeviri()
  return (
    <div className="ml-auto flex items-center gap-1" role="group" aria-label={t('islem.arac.baslik')}>
      {buyutmeVar && (
        <>
          <button type="button" className={DUGME} aria-label={t('islem.arac.kucult')} title={t('islem.arac.kucult')} disabled={yakinlik <= EN_AZ}
            onClick={() => yakinlikAyarla(kucult(yakinlik))}>
            <Minus className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
          <button type="button" className={`${DUGME} w-12 tabular-nums`} title={t('islem.arac.sifirla')} onClick={() => yakinlikAyarla(GERCEK)}>
            {t('islem.arac.yuzde', { yuzde: String(yakinlik) })}
          </button>
          <button type="button" className={DUGME} aria-label={t('islem.arac.buyut')} title={t('islem.arac.buyut')} disabled={yakinlik >= EN_COK}
            onClick={() => yakinlikAyarla(buyut(yakinlik))}>
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          </button>
        </>
      )}
      {tamEkranVar && (
        <button type="button" className={DUGME} aria-label={t(tamEkran ? 'islem.arac.tamEkrandanCik' : 'islem.arac.tamEkran')}
          title={t(tamEkran ? 'islem.arac.tamEkrandanCik' : 'islem.arac.tamEkran')} onClick={tamEkranDegistir}>
          {tamEkran ? <Minimize2 className="h-3.5 w-3.5" aria-hidden="true" /> : <Maximize2 className="h-3.5 w-3.5" aria-hidden="true" />}
        </button>
      )}
      <button type="button" className={DUGME} aria-label={t('islem.arac.yazdir')} title={t('islem.arac.yazdir')} onClick={belgeyiYazdir}>
        <Printer className="h-3.5 w-3.5" aria-hidden="true" />
      </button>
    </div>
  )
}
