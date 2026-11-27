/**
 * Elle cari seçimi (T-9 c ikinci kısım; K-28 a) — banka hareketinin karşılığı olarak cari. "Listeden seç": Constat'ın bildiği cariler
 * (plan, geçmiş defter, onaylı ve onay bekleyen faturalar, banka kararları; plan dışı olanın kaynağı rozette), hareketin yönündeki kök
 * önce; seçili cari aramada kaybolmaz. "Yeni cari aç": ad + tür (alıcı / satıcı); kodu sunucu mükellefin düzeniyle ve bilinen bütün
 * kodların üstünden önerir (kayıt yazmaz), müşavir değiştirebilir; adı benzeyen bilinen cariler gösterilir, "Bunu seç" listeden seçime
 * döner. Ad ya da tür değişince öneri ve seçim düşer (eski kod yeni ada kalmasın). Seçim üst bileşene gider; bağlamayı ElleBaglama yapar.
 */
import { useEffect, useState } from 'react'
import { bankaCarileri, yeniCariKodu, type BankaCarisi, type YeniCariKodu } from '../../api/eslesmeler'
import { hataAnahtari } from '../../api/hataMesaji'
import { cariAdaylari, cariKoku } from '../../eslestirme/kurallar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim, Rozet, Yukleniyor } from '../ortak'

export interface CariSecim { kod: string; ad: string; yeni: boolean }
type Liste = { tur: 'yukleniyor' } | { tur: 'hazir'; cariler: BankaCarisi[]; planVar: boolean } | { tur: 'hata'; hata: unknown }
type Kok = '120' | '320'
/** Listede en çok bu kadar cari gösterilir; fazlası için arama daraltılır */
const GORUNEN = 30
const SECIM = 'rounded-full px-3 py-1 text-xs font-medium transition-colors'
const secimSinifi = (secili: boolean) => `${SECIM} ${secili ? 'bg-ana text-white' : 'bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-100'}`

export default function CariSecimi({ mukellefId, tutar, secim, secimAyarla }: {
  mukellefId: string; tutar: string; secim: CariSecim | null; secimAyarla: (s: CariSecim | null) => void
}) {
  const { t } = useCeviri()
  const [liste, listeAyarla] = useState<Liste>({ tur: 'yukleniyor' })
  const [mod, modAyarla] = useState<'liste' | 'yeni'>(secim?.yeni ? 'yeni' : 'liste')
  const [ara, araAyarla] = useState('')
  const [ad, adAyarla] = useState('')
  const [kok, kokAyarla] = useState<Kok>(cariKoku(tutar))
  const [oneri, oneriAyarla] = useState<YeniCariKodu | null>(null)
  const [kod, kodAyarla] = useState('')
  const [oneriliyor, oneriliyorAyarla] = useState(false)
  const [hata, hataAyarla] = useState<unknown>(null)

  useEffect(() => {
    let gecerli = true
    bankaCarileri(mukellefId).then(
      (c) => { if (gecerli) listeAyarla({ tur: 'hazir', cariler: c.cariler, planVar: c.plan_var }) },
      (h: unknown) => { if (gecerli) listeAyarla({ tur: 'hata', hata: h }) },
    )
    return () => { gecerli = false }
  }, [mukellefId])

  const cariler = liste.tur === 'hazir' ? liste.cariler : []
  const seciliCari = secim && !secim.yeni ? cariler.find((c) => c.kod === secim.kod) : undefined
  const uyanlar = cariAdaylari(cariler, ara, cariKoku(tutar)).filter((c) => c.kod !== seciliCari?.kod)
  const gorunen = [...(seciliCari ? [seciliCari] : []), ...uyanlar].slice(0, GORUNEN)
  const kalan = uyanlar.length + (seciliCari ? 1 : 0) - gorunen.length

  function modSec(yeni: 'liste' | 'yeni') {
    modAyarla(yeni)
    oneriAyarla(null)
    secimAyarla(null)
    hataAyarla(null)
  }

  function yeniDegisti(yeniAd: string, yeniKok: Kok) {
    adAyarla(yeniAd)
    kokAyarla(yeniKok)
    oneriAyarla(null)
    secimAyarla(null)
  }

  async function kodOner() {
    hataAyarla(null)
    oneriliyorAyarla(true)
    try {
      const o = await yeniCariKodu(mukellefId, { ad, kok })
      oneriAyarla(o)
      kodAyarla(o.kod)
      secimAyarla({ kod: o.kod, ad: o.ad, yeni: true })
    } catch (h) {
      hataAyarla(h)
    } finally {
      oneriliyorAyarla(false)
    }
  }

  function bunuSec(c: BankaCarisi) {
    modAyarla('liste')
    araAyarla(c.kod)
    secimAyarla({ kod: c.kod, ad: c.ad, yeni: false })
  }

  return (
    <div>
      <div className="mb-2 flex flex-wrap gap-1" role="group" aria-label={t('eslesme.elle.cari.modSec')}>
        <button type="button" aria-pressed={mod === 'liste'} className={secimSinifi(mod === 'liste')} onClick={() => modSec('liste')}>{t('eslesme.elle.cari.listeden')}</button>
        <button type="button" aria-pressed={mod === 'yeni'} className={secimSinifi(mod === 'yeni')} onClick={() => modSec('yeni')}>{t('eslesme.elle.cari.yeni')}</button>
      </div>
      {mod === 'liste' && (
        <div>
          <input className="alan mb-2 max-w-xs px-2.5 py-1.5 text-xs" value={ara} onChange={(o) => araAyarla(o.target.value)} placeholder={t('eslesme.elle.cari.ara')} aria-label={t('eslesme.elle.cari.ara')} />
          {liste.tur === 'yukleniyor' && <Yukleniyor metin={t('genel.yukleniyor')} />}
          {liste.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(liste.hata))}</Bildirim>}
          {liste.tur === 'hazir' && !liste.planVar && cariler.length === 0 && <p className="text-sm text-slate-500">{t('eslesme.elle.cari.mizanYok')}</p>}
          {liste.tur === 'hazir' && cariler.length > 0 && gorunen.length === 0 && <p className="text-sm text-slate-500">{t('eslesme.elle.cari.bos')}</p>}
          {gorunen.length > 0 && (
            <ul className="max-h-64 space-y-0.5 overflow-y-auto pr-1">
              {gorunen.map((c) => (
                <li key={c.kod}>
                  <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1 text-sm hover:bg-white">
                    <input type="radio" name={`cari-${mukellefId}-${tutar}`} checked={seciliCari?.kod === c.kod} onChange={() => secimAyarla({ kod: c.kod, ad: c.ad, yeni: false })} />
                    <span className="kod">{c.kod}</span>
                    <span className="min-w-0 flex-1 truncate text-slate-800">{c.ad || '—'}</span>
                    {c.kaynak !== 'plan' && <Rozet ton={c.kaynak === 'defter' ? 'notr' : 'uyari'}>{t(`eslesme.elle.cari.kaynak.${c.kaynak}`)}</Rozet>}
                  </label>
                </li>
              ))}
            </ul>
          )}
          {kalan > 0 && <p className="mt-1 text-xs text-slate-500">{t('eslesme.elle.cari.dahaVar', { adet: kalan })}</p>}
        </div>
      )}
      {mod === 'yeni' && (
        <div className="space-y-2">
          <div className="flex flex-wrap items-end gap-2">
            <label className="flex flex-col gap-1 text-xs text-slate-600">
              {t('eslesme.elle.cari.ad')}
              <input className="alan w-64 px-2.5 py-1.5 text-sm" value={ad} maxLength={120} onChange={(o) => yeniDegisti(o.target.value, kok)} />
            </label>
            <div className="flex gap-1" role="group" aria-label={t('eslesme.elle.cari.kok')}>
              {(['120', '320'] as const).map((k) => (
                <button key={k} type="button" aria-pressed={kok === k} className={secimSinifi(kok === k)} onClick={() => yeniDegisti(ad, k)}>
                  {t(k === '120' ? 'eslesme.elle.cari.alici' : 'eslesme.elle.cari.satici')}
                </button>
              ))}
            </div>
            <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" disabled={!ad.trim() || oneriliyor} onClick={() => void kodOner()}>
              {oneriliyor ? t('eslesme.elle.cari.oneriliyor') : t('eslesme.elle.cari.kodOner')}
            </button>
          </div>
          {oneri && (
            <div className="space-y-2">
              <label className="flex flex-col gap-1 text-xs text-slate-600">
                {t('eslesme.elle.cari.kod')}
                <input className="alan kod w-40 px-2.5 py-1.5 text-sm" value={kod} maxLength={40}
                  onChange={(o) => { kodAyarla(o.target.value); secimAyarla(o.target.value.trim() ? { kod: o.target.value.trim(), ad: oneri.ad, yeni: true } : null) }} />
              </label>
              <p className="text-xs text-slate-500">{t('eslesme.elle.cari.kodIpucu')}</p>
              {oneri.belirsiz && (
                <Bildirim ton="uyari">
                  {oneri.belirsiz.neden === 'mizan_eski' ? t('eslesme.elle.cari.belirsizEski', { gun: oneri.belirsiz.gun }) : t('eslesme.elle.cari.belirsiz')}
                </Bildirim>
              )}
              {oneri.benzerler.length > 0 && (
                <div className="text-sm">
                  <p className="text-slate-700">{t('eslesme.elle.cari.benzer')}</p>
                  <ul className="mt-1 space-y-0.5">
                    {oneri.benzerler.map((b) => (
                      <li key={b.kod} className="flex items-center gap-2">
                        <span className="kod">{b.kod}</span>
                        <span className="text-slate-800">{b.ad}</span>
                        <button type="button" className="dugme-yumusak px-2 py-0.5 text-xs" onClick={() => bunuSec(b)}>{t('eslesme.elle.cari.bunuSec')}</button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
              <p className="text-xs text-slate-500">{t('eslesme.elle.cari.yeniBilgi')}</p>
            </div>
          )}
        </div>
      )}
      {hata !== null && <div className="mt-2"><Bildirim ton="hata">{t(hataAnahtari(hata))}</Bildirim></div>}
      {secim && (
        <p className="mt-2 text-sm text-slate-700">
          {t(secim.yeni ? 'eslesme.elle.cari.yeniSecili' : 'eslesme.elle.cari.secili', { kod: secim.kod, ad: secim.ad })}
        </p>
      )}
    </div>
  )
}
