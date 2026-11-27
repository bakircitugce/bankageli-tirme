/**
 * Z raporu özeti (iş listesi 6) — onay kuyruğunun dar karar panelinde: okunan değerler düz liste (tarih, Z no, cihaz no, TOPLAM, TOPKDV,
 * ödemeler, KDV dağılımı satır satır). Düzeltme mükellef kartındaki Z raporları bölümünde yapılır; burada yalnız bakılır.
 */
import { ODEME_TURLERI, type ZAlanlar } from '../../api/zraporlari'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'

export default function ZRaporuOzeti({ alanlar }: { alanlar: ZAlanlar }) {
  const { t, dil } = useCeviri()
  const tutar = (deger: string | null | undefined) => (deger ? `${tutarYaz(deger, dil)} ₺` : '—')
  const satirlar: [string, string][] = [
    [t('zraporu.alan.tarih'), alanlar.tarih ? `${tarihYaz(alanlar.tarih, dil)} ${alanlar.saat}`.trim() : '—'],
    [t('zraporu.alan.z_no'), alanlar.z_no || '—'],
    [t('zraporu.alan.cihaz_no'), alanlar.cihaz_no || '—'],
    [t('zraporu.alan.toplam'), tutar(alanlar.toplam)],
    [t('zraporu.alan.topkdv'), tutar(alanlar.topkdv)],
    ...ODEME_TURLERI.filter((tur) => alanlar.odemeler[tur]).map((tur): [string, string] => [t(`zraporu.odeme.${tur}`), tutar(alanlar.odemeler[tur])]),
    ...alanlar.kdv_dagilimi.map((s): [string, string] => [`${t('zraporu.kdvBaslik')} %${s.oran}`, `${tutar(s.brut)} · ${t('zraporu.kdvTutar')} ${tutar(s.kdv)}`]),
  ]
  return (
    <dl className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-4 gap-y-1.5 text-sm">
      {satirlar.map(([ad, deger]) => (
        <div key={ad} className="contents">
          <dt className="text-slate-500">{ad}</dt>
          <dd className="font-medium tabular-nums text-slate-800">{deger}</dd>
        </div>
      ))}
    </dl>
  )
}
