/** Dil seçici — üst çubukta ve giriş sayfasında aynı parça; seçim DilSaglayici'da saklanır. */
import { DILLER, type Dil } from '../i18n/ceviri'
import { useCeviri } from '../i18n/DilSaglayici'

export default function DilSecici() {
  const { t, dil, dilDegistir } = useCeviri()
  return (
    <label className="flex items-center gap-2 text-xs text-slate-500">
      <span>{t('genel.dil')}</span>
      <select
        className="h-8 rounded-lg border border-slate-200 bg-white px-2 text-xs font-medium text-slate-700 shadow-kart transition-colors hover:border-slate-300 focus:border-vurgu focus:outline-none focus:ring-[3px] focus:ring-vurgu/20"
        value={dil}
        onChange={(olay) => dilDegistir(olay.target.value as Dil)}
      >
        {DILLER.map((d) => (
          <option key={d} value={d}>
            {d.toUpperCase()}
          </option>
        ))}
      </select>
    </label>
  )
}
