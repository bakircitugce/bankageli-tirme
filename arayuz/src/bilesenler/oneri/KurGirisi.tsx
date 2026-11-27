/**
 * Kur girişi (T-16 c; K-41) — dövizli faturada kullanılabilir kur yoksa öneri üretilmez; müşavir burada kuru (fatura tarihinden bir gün
 * önceki Merkez Bankası döviz alış kuru) ve isterse tarihini yazar, sunucu kuru saklar, öneriyi o kurla yeniden üretir. İnternetten kur
 * çekilmez. Kur "35,1234" ya da "35.1234" yazılabilir; sunucuya noktalı gider (float yok, metin).
 */
import { useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { kurGir, type Oneri } from '../../api/oneriler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'

/** "35,1234" / "35.1234" → "35.1234"; anlaşılmazsa null (binlik ayraç kullanılmaz: kur küçük sayı). */
export function kurMetni(ham: string): string | null {
  const metin = ham.trim().replace(',', '.')
  return /^\d{1,6}(\.\d{1,6})?$/.test(metin) && Number(metin) > 0 ? metin : null
}

export default function KurGirisi({ mukellefId, belgeId, paraBirimi, uretildi }: {
  mukellefId: string
  belgeId: string
  paraBirimi: string
  uretildi: (oneri: Oneri) => void
}) {
  const { t } = useCeviri()
  const [oran, oranAyarla] = useState('')
  const [tarih, tarihAyarla] = useState('')
  const [bekliyor, bekliyorAyarla] = useState(false)
  const [hata, hataAyarla] = useState<string | null>(null)
  const gecerli = kurMetni(oran)

  async function gonder() {
    if (!gecerli) return hataAyarla(t('oneri.kur.gecersiz'))
    bekliyorAyarla(true)
    hataAyarla(null)
    try {
      uretildi(await kurGir(mukellefId, belgeId, gecerli, tarih || undefined))
    } catch (e) {
      hataAyarla(t(hataAnahtari(e)))
    } finally {
      bekliyorAyarla(false)
    }
  }

  return (
    <div className="mt-3 rounded-xl border border-cizgi bg-white p-3 text-sm">
      <div className="font-medium text-slate-900">{t('oneri.kur.baslik', { para_birimi: paraBirimi })}</div>
      <p className="mt-1 text-xs text-slate-500">{t('oneri.kur.ipucu')}</p>
      <div className="mt-2 flex flex-wrap items-end gap-3">
        <label className="flex flex-col gap-1">
          <span className="etiket">{t('oneri.kur.oran', { para_birimi: paraBirimi })}</span>
          <input className="alan w-36" inputMode="decimal" value={oran} onChange={(e) => oranAyarla(e.target.value)} />
        </label>
        <label className="flex flex-col gap-1">
          <span className="etiket">{t('oneri.kur.tarih')}</span>
          <input className="alan w-44" type="date" value={tarih} onChange={(e) => tarihAyarla(e.target.value)} />
        </label>
        <button type="button" className="dugme-ana" disabled={bekliyor || !gecerli} onClick={() => void gonder()}>{t('oneri.kur.kaydet')}</button>
      </div>
      {hata && <div className="mt-2"><Bildirim ton="hata">{hata}</Bildirim></div>}
    </div>
  )
}
