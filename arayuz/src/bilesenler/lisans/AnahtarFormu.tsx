/**
 * Lisans anahtarı kutusu (T-31 2. parça; yalnız yönetici) — Geliştirici'nin gönderdiği anahtar olduğu gibi yapıştırılır (boşluk ve satır
 * sonları sunucuda atılır). Sunucu anahtarı reddederse nedeni söylenir (başka kuruluma ait, süresi dolmuş, geçersiz…); kaydedilince
 * üst bileşene yeni durum verilir.
 */
import { KeyRound } from 'lucide-react'
import { useId, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { kayitHatasiAnahtari, lisansKaydet, type LisansDurumu } from '../../api/lisans'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'

export default function AnahtarFormu({ kaydedildi }: { kaydedildi: (durum: LisansDurumu) => void | Promise<void> }) {
  const { t } = useCeviri()
  const kimlik = useId()
  const [anahtar, anahtarAyarla] = useState('')
  const [mesgul, mesgulAyarla] = useState(false)
  const [hata, hataAyarla] = useState<unknown>(null)

  async function kaydet() {
    mesgulAyarla(true)
    hataAyarla(null)
    try {
      const durum = await lisansKaydet(anahtar.trim())
      anahtarAyarla('')
      await kaydedildi(durum)
    } catch (h) {
      hataAyarla(h)
    } finally {
      mesgulAyarla(false)
    }
  }

  return (
    <form className="flex flex-col gap-2" onSubmit={(o) => { o.preventDefault(); void kaydet() }}>
      <label className="etiket" htmlFor={kimlik}>{t('lisans.anahtar')}</label>
      <textarea id={kimlik} className="alan min-h-24 font-mono text-xs" value={anahtar} spellCheck={false} autoComplete="off"
        placeholder={t('lisans.anahtarOrnek')} onChange={(o) => anahtarAyarla(o.target.value)} />
      <p className="text-xs text-slate-500">{t('lisans.anahtarIpucu')}</p>
      {hata !== null && <Bildirim ton="hata">{t(kayitHatasiAnahtari(hata, hataAnahtari))}</Bildirim>}
      <div>
        <button type="submit" className="dugme-ana" disabled={mesgul || !anahtar.trim()}>
          <KeyRound className="h-4 w-4" aria-hidden="true" />
          {t('lisans.kaydet')}
        </button>
      </div>
    </form>
  )
}
