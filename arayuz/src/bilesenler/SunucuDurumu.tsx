/** Üst çubuktaki sunucu durumu: yeşil nokta + "Çalışıyor · şema N", hata varsa kırmızı nokta + sözlük mesajı ve yeniden dene. */
import { useCallback, useEffect, useState } from 'react'
import { hataAnahtari } from '../api/hataMesaji'
import { saglikAl, type Saglik } from '../api/saglik'
import { useCeviri } from '../i18n/DilSaglayici'

type Durum = { tur: 'bakiliyor' } | { tur: 'calisiyor'; saglik: Saglik } | { tur: 'hata'; hata: unknown }

export default function SunucuDurumu() {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'bakiliyor' })
  const yokla = useCallback(() => {
    durumAyarla({ tur: 'bakiliyor' })
    saglikAl().then(
      (saglik) => durumAyarla({ tur: 'calisiyor', saglik }),
      (hata: unknown) => durumAyarla({ tur: 'hata', hata }),
    )
  }, [])
  useEffect(() => {
    yokla()
  }, [yokla])

  const renk = durum.tur === 'calisiyor' ? 'bg-basari' : durum.tur === 'hata' ? 'bg-hata' : 'bg-slate-300 animate-pulse'
  return (
    <div className="flex items-center gap-2 rounded-full border border-cizgi bg-white px-3 py-1 text-xs text-slate-500 shadow-kart" aria-live="polite">
      <span className={`inline-block h-1.5 w-1.5 rounded-full ${renk}`} />
      {durum.tur === 'bakiliyor' && <span>{t('sunucu.bakiliyor')}</span>}
      {durum.tur === 'calisiyor' && (
        <span>
          {t('sunucu.calisiyor')} · {t('sunucu.sema', { sema: durum.saglik.sema })}
        </span>
      )}
      {durum.tur === 'hata' && (
        <button type="button" className="text-hata underline-offset-2 hover:underline" onClick={yokla}>
          {t(hataAnahtari(durum.hata))} · {t('sunucu.yenidenDene')}
        </button>
      )}
    </div>
  )
}
