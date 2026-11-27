/**
 * Üst yükleme kutusuna birden çok dosya bırakılınca ne okunduğu (T-50, K-83 "Faturalar birlikte"): faturalar birlikte sunulur ("Bu 12
 * dosyayı e-fatura olarak okudum: 48 fatura (30 alış, 18 satış)."); bu mükellefin olmayan ve okunamayan faturalar söylenir; fatura
 * olmayan dosyalar adlarıyla (tanındıysa türüyle) listelenir, bu yüklemeye girmez — tek tek yüklenir. "Yükle"ye basılmadan hiçbir şey
 * kaydedilmez; faturaların hiçbiri bu mükellefin değilse "Yükle" yok.
 */
import { CheckCircle2 } from 'lucide-react'
import { useCeviri } from '../../i18n/DilSaglayici'
import { tanimaToplami, type DigerDosya, type FaturaDosyasi } from '../../yukleme/toplu'

export default function TopluTanima({ faturalar, digerleri, yukle, vazgec }:
  { faturalar: FaturaDosyasi[]; digerleri: DigerDosya[]; yukle: () => void; vazgec: () => void }) {
  const { t } = useCeviri()
  const top = tanimaToplami(faturalar)
  const yuklenebilir = top.gelen + top.giden > 0
  return (
    <div>
      <div className="flex items-start gap-3">
        <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-basari" aria-hidden="true" />
        <div className="min-w-0 flex-1 text-sm">
          <p className="font-medium text-slate-900">{t('toplu.tanindi', { dosya: faturalar.length, fatura: top.fatura, gelen: top.gelen, giden: top.giden })}</p>
          {top.ilgisiz > 0 && <p className="text-slate-600">{yuklenebilir ? t('yukleme.ilgisiz', { ilgisiz: top.ilgisiz }) : t('yukleme.hepsiIlgisiz')}</p>}
          {top.okunamayan > 0 && <p className="text-slate-600">{t('yukleme.okunamayan', { okunamayan: top.okunamayan })}</p>}
          {digerleri.length > 0 && (
            <div className="mt-2">
              <p className="text-uyari">{t('toplu.digerleri', { adet: digerleri.length })}</p>
              <ul aria-label={t('toplu.digerleriListe')} className="mt-1 max-h-32 space-y-0.5 overflow-y-auto text-xs text-slate-600">
                {digerleri.map((d, i) => (
                  <li key={`${d.dosya.name}-${i}`}>
                    <span className="kod">{d.dosya.name}</span>{d.tanima?.sonuc === 'tanindi' ? ` · ${t(`yukleme.tur.${d.tanima.tur}`)}` : ''}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {yuklenebilir && <button type="button" className="dugme-ana" onClick={yukle}>{t('toplu.yukle', { adet: faturalar.length })}</button>}
        <button type="button" className="dugme-yumusak" onClick={vazgec}>{t('yukleme.vazgec')}</button>
      </div>
    </div>
  )
}
