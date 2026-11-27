/**
 * Defterler (T-19, mükellef kartı; Tuğçe'nin "canlı mizan" ve "onaylı yevmiye fişleri" fikri, K-23) — Constat'ta onaylanan kayıtlardan
 * Yevmiye · Mizan · Muavin sekmeleri, ortak dönem (başlangıç: yılın başı, bitiş: bugün; değiştirilebilir). Mizanda bir hesaba basınca o
 * hesabın muavini açılır. Dönem ya da seçilen hesap değişince tablo key ile yeniden kurulur (effect içinde sıfırlama yok). Yalnız
 * ozellikler.defter_raporlari açıkken çizilir. T-55: adreste ?hesap= varsa (üst çubuktaki aramanın hesap sonucu) o hesabın muavini açık
 * gelir.
 */
import { useState } from 'react'
import { useSearchParams } from 'react-router'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { BolumBasligi, Segment } from '../ortak'
import Bilanco from './Bilanco'
import GelirTablosu from './GelirTablosu'
import MizanTablosu from './MizanTablosu'
import MuavinTablosu from './MuavinTablosu'
import YevmiyeTablosu from './YevmiyeTablosu'

type Sekme = 'yevmiye' | 'mizan' | 'muavin' | 'gelir' | 'bilanco'

function bugunMetni(): string {
  const g = new Date()
  return `${g.getFullYear()}-${String(g.getMonth() + 1).padStart(2, '0')}-${String(g.getDate()).padStart(2, '0')}`
}

export default function DefterRaporlari({ mukellefId }: { mukellefId: string }) {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  const gelirAcik = kullanici?.ozellikler?.gelir_tablosu ?? false  // T-58
  const bilancoAcik = kullanici?.ozellikler?.bilanco ?? false  // T-59
  const SEKMELER: Sekme[] = ['yevmiye', 'mizan', 'muavin']
  if (gelirAcik) SEKMELER.push('gelir')
  if (bilancoAcik) SEKMELER.push('bilanco')
  const [adres] = useSearchParams()
  const istenenHesap = adres.get('hesap') ?? ''  // T-55
  const [sekme, sekmeAyarla] = useState<Sekme>(istenenHesap ? 'muavin' : 'yevmiye')
  const [bas, basAyarla] = useState(() => `${bugunMetni().slice(0, 4)}-01-01`)
  const [bit, bitAyarla] = useState(bugunMetni)
  const [hesap, hesapAyarla] = useState(istenenHesap)
  const donemAnahtari = `${bas}|${bit}`

  return (
    <>
      <BolumBasligi>{t('rapor.baslik')}</BolumBasligi>
      <p className="max-w-3xl text-xs text-slate-500">{t('rapor.aciklama')}</p>
      <div className="mt-3 flex flex-wrap items-end gap-3">
        <label className="text-xs text-slate-500">
          {t('rapor.bas')}
          <input type="date" className="alan mt-1" value={bas} max={bit || undefined} onChange={(o) => basAyarla(o.target.value)} />
        </label>
        <label className="text-xs text-slate-500">
          {t('rapor.bit')}
          <input type="date" className="alan mt-1" value={bit} min={bas || undefined} onChange={(o) => bitAyarla(o.target.value)} />
        </label>
        <Segment kip="sekme" secenekler={SEKMELER} deger={sekme} sec={sekmeAyarla} etiket={t('rapor.baslik')}
          adlandir={(s) => t(`rapor.sekme.${s}`)} />
      </div>
      <div className="mt-4" role="tabpanel">
        {sekme === 'yevmiye' && <YevmiyeTablosu key={donemAnahtari} mukellefId={mukellefId} bas={bas} bit={bit} />}
        {sekme === 'mizan' && (
          <MizanTablosu key={donemAnahtari} mukellefId={mukellefId} bas={bas} bit={bit} hesapSec={(kod) => { hesapAyarla(kod); sekmeAyarla('muavin') }} />
        )}
        {sekme === 'muavin' && <MuavinTablosu key={`${donemAnahtari}|${hesap}`} mukellefId={mukellefId} bas={bas} bit={bit} baslangicHesabi={hesap} />}
        {sekme === 'gelir' && <GelirTablosu key={donemAnahtari} mukellefId={mukellefId} bas={bas} bit={bit} />}
        {sekme === 'bilanco' && <Bilanco key={mukellefId} mukellefId={mukellefId} />}
      </div>
    </>
  )
}
