/** Araç kartları — liste ve ekleme (plaka, binek/ticari). Plaka sınıfı söylemez; bir kez sorulur, hatırlanır (vizyon düzeltmesi). */
import { Car, Plus } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { aracEkle, type Arac } from '../../api/mukellefler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim, BolumBasligi, Rozet } from '../ortak'

export default function AracKarti({ mukellefId, araclar, eklendi }: { mukellefId: string; araclar: Arac[]; eklendi: (a: Arac) => void }) {
  const { t } = useCeviri()
  const [acik, acikAyarla] = useState(false)
  const [plaka, plakaAyarla] = useState('')
  const [tur, turAyarla] = useState<'binek' | 'ticari'>('binek')
  const [hata, hataAyarla] = useState<unknown>(null)
  const [mesaj, mesajAyarla] = useState<string | null>(null)

  async function gonder(olay: FormEvent) {
    olay.preventDefault()
    hataAyarla(null)
    try {
      const a = await aracEkle(mukellefId, { plaka, tur })
      eklendi(a)
      plakaAyarla('')
      acikAyarla(false)
      mesajAyarla(t('mukellef.aracEklendi'))
    } catch (h) {
      hataAyarla(h)
    }
  }

  return (
    <div>
      <BolumBasligi
        sag={
          <button type="button" className="dugme-ikincil py-1" onClick={() => acikAyarla((a) => !a)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            {t('mukellef.aracEkle')}
          </button>
        }
      >
        {t('mukellef.araclar')}
      </BolumBasligi>
      {mesaj && <div className="mb-3"><Bildirim ton="basari">{mesaj}</Bildirim></div>}
      {acik && (
        <form onSubmit={gonder} className="mb-3 flex flex-wrap items-end gap-3 rounded-xl border border-cizgi bg-slate-50 p-4" aria-label={t('mukellef.aracEkle')}>
          <div>
            <label className="etiket" htmlFor="plaka">{t('mukellef.plaka')}</label>
            <input id="plaka" className="alan font-mono uppercase" value={plaka} onChange={(o) => plakaAyarla(o.target.value)} required />
          </div>
          <div>
            <label className="etiket" htmlFor="arac-turu">{t('mukellef.aracTuru')}</label>
            <select id="arac-turu" className="alan" value={tur} onChange={(o) => turAyarla(o.target.value as 'binek' | 'ticari')}>
              <option value="binek">{t('mukellef.arac.binek')}</option>
              <option value="ticari">{t('mukellef.arac.ticari')}</option>
            </select>
          </div>
          <button type="submit" className="dugme-ana">{t('genel.kaydet')}</button>
          {hata !== null && <div className="w-full text-xs text-hata">{t(hataAnahtari(hata))}{hata instanceof ApiHatasi && hata.alan ? ` (${hata.alan})` : ''}</div>}
        </form>
      )}
      {araclar.length === 0 ? (
        <p className="text-sm text-slate-500">{t('mukellef.aracYok')}</p>
      ) : (
        <ul className="flex flex-wrap gap-2">
          {araclar.map((a) => (
            <li key={a.id} className="flex items-center gap-2 rounded-xl border border-cizgi bg-white px-3 py-2 text-sm shadow-kart">
              <Car className="h-4 w-4 text-slate-400" aria-hidden="true" />
              <span className="kod text-slate-800">{a.plaka}</span>
              <Rozet ton={a.tur === 'binek' ? 'uyari' : 'notr'}>{t(`mukellef.arac.${a.tur}`)}</Rozet>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
