/**
 * Düzeltme tablosu — hesap kodu, hesap adı, borç, alacak girişleri; satır ekle / sil; canlı toplam ve denge uyarısı.
 * Tutarlar metin; TR biçimi ("1.234,56") kabul edilir, kayıt öncesi API biçimine çevrilir (onay/kuyruk.ts). Float yok.
 */
import { Plus, X } from 'lucide-react'
import { tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { fark, kayitHazirla, satirDegistir, satirEkle, satirSil, type DuzenlemeSatiri } from '../../onay/kuyruk'

export default function KayitDuzenleyici({ satirlar, degistir }: { satirlar: DuzenlemeSatiri[]; degistir: (s: DuzenlemeSatiri[]) => void }) {
  const { t, dil } = useCeviri()
  const hazir = kayitHazirla(satirlar)
  const girdi = 'alan w-full px-2 py-1 text-sm'
  return (
    <div className="mt-3">
      <table className="w-full text-sm">
        <thead className="text-xs text-slate-500">
          <tr>
            <th className="w-36 py-1.5 text-left font-medium">{t('onay.hesap')}</th>
            <th className="py-1.5 text-left font-medium">{t('onay.hesapAdi')}</th>
            <th className="w-32 py-1.5 text-right font-medium">{t('onay.borc')}</th>
            <th className="w-32 py-1.5 text-right font-medium">{t('onay.alacak')}</th>
            <th className="w-8" />
          </tr>
        </thead>
        <tbody>
          {satirlar.map((s, i) => (
            <tr key={i} className="border-t border-slate-200/70">
              <td className="py-1 pr-2">
                <input className={`${girdi} kod`} value={s.hesap_kodu} aria-label={`${t('onay.hesap')} ${i + 1}`} onChange={(o) => degistir(satirDegistir(satirlar, i, 'hesap_kodu', o.target.value))} />
              </td>
              <td className="py-1 pr-2">
                <input className={girdi} value={s.hesap_adi} aria-label={`${t('onay.hesapAdi')} ${i + 1}`} onChange={(o) => degistir(satirDegistir(satirlar, i, 'hesap_adi', o.target.value))} />
              </td>
              <td className="py-1 pr-2">
                <input className={`${girdi} text-right tabular-nums`} inputMode="decimal" value={s.borc} aria-label={`${t('onay.borc')} ${i + 1}`} onChange={(o) => degistir(satirDegistir(satirlar, i, 'borc', o.target.value))} />
              </td>
              <td className="py-1 pr-2">
                <input className={`${girdi} text-right tabular-nums`} inputMode="decimal" value={s.alacak} aria-label={`${t('onay.alacak')} ${i + 1}`} onChange={(o) => degistir(satirDegistir(satirlar, i, 'alacak', o.target.value))} />
              </td>
              <td className="py-1 text-right">
                <button type="button" className="dugme-yumusak p-1" aria-label={`${t('onay.satirSil')} ${i + 1}`} onClick={() => degistir(satirSil(satirlar, i))}>
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="border-t border-slate-200 font-semibold text-slate-900">
            <td className="py-2" colSpan={2}>{t('onay.toplam')}</td>
            <td className="py-2 text-right tabular-nums">{hazir.toplam ? tutarYaz(hazir.toplam.borc, dil) : '—'}</td>
            <td className="py-2 text-right tabular-nums">{hazir.toplam ? tutarYaz(hazir.toplam.alacak, dil) : '—'}</td>
            <td />
          </tr>
        </tfoot>
      </table>
      <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-xs">
        <button type="button" className="dugme-yumusak px-2 py-1" onClick={() => degistir(satirEkle(satirlar))}>
          <Plus className="h-3.5 w-3.5" aria-hidden="true" />
          {t('onay.satirEkle')}
        </button>
        {hazir.sorun === null && <span className="text-basari">{t('onay.dengeli')}</span>}
        {hazir.sorun === 'dengesiz' && hazir.toplam && <span className="text-hata">{t('onay.dengesiz', { fark: tutarYaz(fark(hazir.toplam), dil) })}</span>}
        {hazir.sorun !== null && hazir.sorun !== 'dengesiz' && <span className="text-hata">{t(`onay.sorun.${hazir.sorun}`)}</span>}
      </div>
    </div>
  )
}
