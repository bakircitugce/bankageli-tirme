/**
 * Bulgu listesi — kodlu bulgular sözlükten, seviyeye göre gruplu (hata, uyarı, bilgi). Beşten uzun grup katlanır
 * ("N tane daha göster"): 27 "sırada boşluk" bilgisinin önemli bulguları boğmaması için (DURUM §sıradaki iş 3).
 */
import { AlertTriangle, Info, XCircle } from 'lucide-react'
import { useState } from 'react'
import type { Bulgu } from '../../api/mukellefler'
import type { Anahtar } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { tr } from '../../i18n/tr'
import { Rozet, type RozetTonu } from '../ortak'

const SEVIYELER: Bulgu['seviye'][] = ['hata', 'uyari', 'bilgi']
const SEVIYE_TONU: Record<Bulgu['seviye'], RozetTonu> = { hata: 'hata', uyari: 'uyari', bilgi: 'bilgi' }
const SEVIYE_SIMGESI = { hata: XCircle, uyari: AlertTriangle, bilgi: Info }
const KATLAMA_ESIGI = 5

function bulguAnahtari(kod: string): Anahtar {
  return kod in tr.bulgu ? (`bulgu.${kod}` as Anahtar) : 'bulgu.bilinmeyen'
}

/** Bulgunun ayrıntısındaki düz değerler (oran, banka, genişlikler…) sözlük yer tutucularına girer; nesneler ve diziler girmez. */
function yerTutucular(ayrinti: Record<string, unknown>): Record<string, string | number> {
  const sonuc: Record<string, string | number> = {}
  for (const [ad, deger] of Object.entries(ayrinti)) {
    if (typeof deger === 'string' || typeof deger === 'number') sonuc[ad] = deger
  }
  return sonuc
}

function Grup({ seviye, bulgular }: { seviye: Bulgu['seviye']; bulgular: Bulgu[] }) {
  const { t } = useCeviri()
  const [acik, acikAyarla] = useState(false)
  const Simge = SEVIYE_SIMGESI[seviye]
  const gorunen = acik ? bulgular : bulgular.slice(0, KATLAMA_ESIGI)
  const gizli = bulgular.length - gorunen.length
  return (
    <div>
      <div className="mb-2 flex items-center gap-2">
        <Rozet ton={SEVIYE_TONU[seviye]}><Simge className="h-3.5 w-3.5" aria-hidden="true" />{t(`mizan.seviye.${seviye}`)}</Rozet>
        <span className="text-xs tabular-nums text-slate-500">{bulgular.length}</span>
      </div>
      <ul className="flex flex-col gap-1.5">
        {gorunen.map((b, i) => (
          // Aynı hesapta aynı koddan iki bulgu olabilir (600 altında %1 ve %20 ikili düzen); sıra numarası anahtarı tekilleştirir
          <li key={`${b.kod}-${b.hesap ?? ''}-${i}`} className="rounded-lg border border-cizgi px-3 py-2 text-sm text-slate-800">
            {t(bulguAnahtari(b.kod), { hesap: b.hesap ?? '', ...yerTutucular(b.ayrinti) })}
          </li>
        ))}
      </ul>
      {(gizli > 0 || acik) && bulgular.length > KATLAMA_ESIGI && (
        <button type="button" className="dugme-yumusak mt-1.5 px-2 py-1 text-xs" onClick={() => acikAyarla((a) => !a)}>
          {acik ? t('genel.dahaAz') : t('genel.dahaGoster', { adet: gizli })}
        </button>
      )}
    </div>
  )
}

export default function BulguListesi({ bulgular }: { bulgular: Bulgu[] }) {
  const { t } = useCeviri()
  if (bulgular.length === 0) return <p className="text-sm text-slate-500">{t('mizan.bulguYok')}</p>
  return (
    <div className="flex flex-col gap-4">
      {SEVIYELER.map((seviye) => {
        const grup = bulgular.filter((b) => b.seviye === seviye)
        return grup.length > 0 ? <Grup key={seviye} seviye={seviye} bulgular={grup} /> : null
      })}
    </div>
  )
}
