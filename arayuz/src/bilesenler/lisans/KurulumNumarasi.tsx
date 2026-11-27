/**
 * Kurulum numarası ve kopyala düğmesi (T-31 2. parça) — lisans anahtarı bu numaraya göre üretilir; büro numarayı Geliştirici'ye gönderir.
 * Pano yalnız güvenli bağlamda (https ya da bu bilgisayardan localhost) çalışır; yoksa ya da kopyalama başarısızsa numara seçilip elle
 * kopyalanır (numara tek tıkla bütünüyle seçilir).
 */
import { Check, Copy } from 'lucide-react'
import { useState } from 'react'
import { useCeviri } from '../../i18n/DilSaglayici'

export default function KurulumNumarasi({ numara }: { numara: string }) {
  const { t } = useCeviri()
  const [kopyalandi, kopyalandiAyarla] = useState<boolean | null>(null)
  const pano = typeof navigator !== 'undefined' && typeof navigator.clipboard?.writeText === 'function' ? navigator.clipboard : null

  async function kopyala() {
    if (!pano) return
    try {
      await pano.writeText(numara)
      kopyalandiAyarla(true)
    } catch {
      kopyalandiAyarla(false)
    }
  }

  return (
    <div>
      <div className="etiket">{t('lisans.kurulumNumarasi')}</div>
      <div className="flex flex-wrap items-center gap-2">
        <code className="select-all rounded-lg border border-cizgi bg-slate-50 px-3 py-1.5 font-mono text-[15px] font-semibold tracking-wider text-slate-900"
          data-testid="kurulum-numarasi">
          {numara}
        </code>
        {pano && (
          <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={() => void kopyala()}>
            {kopyalandi ? <Check className="h-3.5 w-3.5" aria-hidden="true" /> : <Copy className="h-3.5 w-3.5" aria-hidden="true" />}
            {t(kopyalandi ? 'lisans.kopyalandi' : 'lisans.kopyala')}
          </button>
        )}
      </div>
      {(!pano || kopyalandi === false) && <p className="mt-1.5 text-xs text-slate-500">{t('lisans.kopyalaElle')}</p>}
      <p className="mt-1.5 text-xs text-slate-500">{t('lisans.kurulumAciklama')}</p>
    </div>
  )
}
