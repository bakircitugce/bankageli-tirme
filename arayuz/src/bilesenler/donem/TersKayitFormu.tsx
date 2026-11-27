/**
 * Ters kayıt formu (T-17, kayıt satırının altında) — fiş tarihi (boşsa sunucu bugünü alır; asıl ileri tarihliyse aslın günü),
 * gerekçe (zorunlu), isteğe bağlı "belgeyi yeniden onaya gönder" (yalnız ozellikler.kayit_onerisi açıkken). Onaylanan kayıt
 * silinmez, değiştirilmez: borç / alacağı ters yeni kayıt yazılır, aslına bağlanır (K-20). Sonuç üst bileşene gider.
 */
import { Undo2 } from 'lucide-react'
import { useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { tersKayit, type Kayit, type TersKayitSonucu } from '../../api/onay'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { Bildirim } from '../ortak'

export default function TersKayitFormu({ kayit, bitti, vazgec }: { kayit: Kayit; bitti: (sonuc: TersKayitSonucu) => void; vazgec: () => void }) {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  const oneriAcik = kullanici?.ozellikler?.kayit_onerisi ?? false
  const [fisTarihi, fisTarihiAyarla] = useState('')
  const [gerekce, gerekceAyarla] = useState('')
  const [yenidenOnaya, yenidenOnayaAyarla] = useState(oneriAcik)
  const [mesgul, mesgulAyarla] = useState(false)
  const [hata, hataAyarla] = useState<unknown>(null)

  async function gonder() {
    mesgulAyarla(true)
    hataAyarla(null)
    try {
      bitti(await tersKayit(kayit.id, { gerekce: gerekce.trim(), yeniden_onaya: oneriAcik && yenidenOnaya, ...(fisTarihi ? { fis_tarihi: fisTarihi } : {}) }))
    } catch (h) {
      hataAyarla(h)
    } finally {
      mesgulAyarla(false)
    }
  }

  return (
    <div className="rounded-xl border border-cizgi bg-slate-50 p-4">
      <p className="text-xs text-slate-600">{t('kayit.ters.aciklama')}</p>
      <div className="mt-3 grid gap-3 sm:grid-cols-[180px_1fr]">
        <label className="text-xs text-slate-500">
          {t('kayit.ters.fisTarihi')}
          <input type="date" className="alan mt-1" value={fisTarihi} min={(kayit.fis_tarihi ?? kayit.tarih).slice(0, 10)}
            onChange={(o) => fisTarihiAyarla(o.target.value)} />
          <span className="mt-1 block text-[11px]">{t('kayit.ters.bosBugun')}</span>
        </label>
        <label className="text-xs text-slate-500">
          {t('kayit.ters.gerekce')}
          <input className="alan mt-1" value={gerekce} maxLength={300} onChange={(o) => gerekceAyarla(o.target.value)} />
        </label>
      </div>
      {oneriAcik && (
        <label className="mt-3 flex items-center gap-2 text-xs text-slate-700">
          <input type="checkbox" checked={yenidenOnaya} onChange={(o) => yenidenOnayaAyarla(o.target.checked)} />
          {t('kayit.ters.yenidenOnaya')}
        </label>
      )}
      {hata !== null && <div className="mt-3"><Bildirim ton="hata">{t(hataAnahtari(hata))}</Bildirim></div>}
      <div className="mt-3 flex gap-2">
        <button type="button" className="dugme-tehlike" disabled={mesgul || gerekce.trim().length < 3} onClick={() => void gonder()}>
          <Undo2 className="h-4 w-4" aria-hidden="true" />
          {t('kayit.ters.yaz')}
        </button>
        <button type="button" className="dugme-ikincil" disabled={mesgul} onClick={vazgec}>{t('onay.vazgec')}</button>
      </div>
    </div>
  )
}
