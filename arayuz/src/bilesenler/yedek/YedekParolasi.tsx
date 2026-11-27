/**
 * Yedek parolası (T-12 c; K-24) — parola yoksa belirleme formu (iki kez); belirlenince kurtarma kodu BİR KEZ gösterilir: "elle bir kâğıda
 * yaz, bilgisayardan ayrı sakla"; "yazdım" işaretlenince kutu kapanır (kod bir daha gelmez). Parola varsa "unuttum: kurtarma koduyla yeni
 * parola" formu. Parola ve kod ekranda tutulmaz, istekten sonra alanlar boşalır. İkisi birden kaybolursa yedek açılamaz — açıkça yazılır.
 */
import { KeyRound } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { yedekParolasiBelirle, yedekParolasiYenile } from '../../api/yedekler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'

export default function YedekParolasi({ parolaVar, degisti }: { parolaVar: boolean; degisti: () => void }) {
  const { t } = useCeviri()
  const [parola, parolaAyarla] = useState('')
  const [tekrar, tekrarAyarla] = useState('')
  const [kod, kodAyarla] = useState('')
  const [kurtarma, kurtarmaAyarla] = useState<string | null>(null)
  const [yazdim, yazdimAyarla] = useState(false)
  const [unuttum, unuttumAyarla] = useState(false)
  const [mesaj, mesajAyarla] = useState<{ ton: 'basari' | 'hata'; metin: string } | null>(null)
  const [mesgul, mesgulAyarla] = useState(false)

  async function gonder(olay: FormEvent) {
    olay.preventDefault()
    mesgulAyarla(true)
    mesajAyarla(null)
    try {
      if (parolaVar) {
        await yedekParolasiYenile(kod, parola, tekrar)
        mesajAyarla({ ton: 'basari', metin: t('yedekler.parola.yenilendi') })
        unuttumAyarla(false)
      } else {
        kurtarmaAyarla((await yedekParolasiBelirle(parola, tekrar)).kurtarma_kodu)
      }
      parolaAyarla('')
      tekrarAyarla('')
      kodAyarla('')
      degisti()
    } catch (hata) {
      mesajAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      mesgulAyarla(false)
    }
  }

  if (kurtarma && !yazdim) {
    return (
      <div className="flex flex-col gap-3" aria-label={t('yedekler.parola.kodBaslik')}>
        <Bildirim ton="uyari">
          <p className="font-medium">{t('yedekler.parola.kodBaslik')}</p>
          <p className="mt-1">{t('yedekler.parola.kodAciklama')}</p>
        </Bildirim>
        <p className="kod select-all rounded-xl border border-cizgi bg-slate-50 p-4 text-center text-lg tracking-widest" data-testid="kurtarma-kodu">{kurtarma}</p>
        <label className="flex items-center gap-2 text-sm text-slate-700">
          <input type="checkbox" checked={yazdim} onChange={(o) => yazdimAyarla(o.target.checked)} />
          {t('yedekler.parola.yazdim')}
        </label>
      </div>
    )
  }

  const formAcik = !parolaVar || unuttum
  return (
    <div className="flex flex-col gap-3">
      {parolaVar && <p className="text-sm text-slate-600">{t('yedekler.parola.belirlendi')}</p>}
      {!parolaVar && <p className="text-sm text-slate-600">{t('yedekler.parola.aciklama')}</p>}
      {parolaVar && !unuttum && (
        <button type="button" className="dugme-yumusak self-start px-2 py-1 text-xs" onClick={() => unuttumAyarla(true)}>
          <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
          {t('yedekler.parola.unuttum')}
        </button>
      )}
      {formAcik && (
        <form className="grid gap-3 sm:grid-cols-2" onSubmit={(o) => void gonder(o)}>
          {parolaVar && (
            <label className="etiket sm:col-span-2">
              {t('yedekler.parola.kod')}
              <input className="alan kod mt-1" value={kod} onChange={(o) => kodAyarla(o.target.value)} autoComplete="off" />
            </label>
          )}
          <label className="etiket">
            {t(parolaVar ? 'yedekler.parola.yeni' : 'yedekler.parola.parola')}
            <input type="password" className="alan mt-1" value={parola} onChange={(o) => parolaAyarla(o.target.value)} autoComplete="new-password" />
          </label>
          <label className="etiket">
            {t('yedekler.parola.tekrar')}
            <input type="password" className="alan mt-1" value={tekrar} onChange={(o) => tekrarAyarla(o.target.value)} autoComplete="new-password" />
          </label>
          <p className="text-xs text-slate-500 sm:col-span-2">{t('yedekler.parola.kural')}</p>
          <button type="submit" className="dugme-ana self-start" disabled={mesgul || !parola || !tekrar || (parolaVar && !kod)}>
            {t(parolaVar ? 'yedekler.parola.yenile' : 'yedekler.parola.belirle')}
          </button>
        </form>
      )}
      {mesaj && <Bildirim ton={mesaj.ton}>{mesaj.metin}</Bildirim>}
    </div>
  )
}
