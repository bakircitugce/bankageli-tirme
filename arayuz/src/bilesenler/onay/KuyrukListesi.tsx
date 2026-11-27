/**
 * Kuyruk listesi — her öğe bir düğme: mükellef, karşı taraf, yön · belge no · tarih, tutar; durum rozeti ("Hazır" / "Kontrol gerekli";
 * T-47: güven yüzdesi yok) ve sol renk çizgisi; ertelenen ve tutmayan belge işaretli. Seçili öğe aria-current.
 */
import { AnimatePresence, motion } from 'framer-motion'
import type { KuyrukOgesi } from '../../api/onay'
import { paraYaz, tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Rozet } from '../ortak'
import { DURUM_TONU, kararDurumu, type KararDurumu } from '../oneri/OneriParcalari'

const DURUM_CIZGISI: Record<KararDurumu, string> = { hazir: 'bg-basari', kontrol: 'bg-uyari' }

export default function KuyrukListesi({ ogeler, seciliId, sec, secimler, secimDegis }: {
  ogeler: KuyrukOgesi[]; seciliId: string | null; sec: (id: string) => void
  secimler?: Set<string>; secimDegis?: (id: string, secili: boolean) => void // T-57: toplu seçim (yalnız "Hazır" öğeler seçilebilir)
}) {
  const { t, dil } = useCeviri()
  return (
    <ul className="flex flex-col gap-2" aria-label={t('onay.baslik')}>
      <AnimatePresence initial={false}>
        {ogeler.map((o) => {
          const secili = o.id === seciliId
          const durum = kararDurumu(o.seviye)
          return (
            <motion.li key={o.id} layout initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, x: 24 }} transition={{ duration: 0.18 }}
              className={secimDegis ? 'flex items-center gap-2.5' : undefined}>
              {secimDegis && (
                <input type="checkbox" className="h-4 w-4 shrink-0 accent-ana disabled:opacity-30"
                  checked={secimler?.has(o.id) ?? false} disabled={durum !== 'hazir'}
                  onChange={(e) => secimDegis(o.id, e.target.checked)}
                  aria-label={t('onay.toplu.sec')} title={durum !== 'hazir' ? t('onay.toplu.yalnizHazir') : undefined} />
              )}
              <button
                type="button"
                onClick={() => sec(o.id)}
                aria-current={secili ? 'true' : undefined}
                className={`relative w-full overflow-hidden rounded-2xl border bg-white p-4 pl-5 text-left shadow-kart transition-all duration-150 ${secili ? 'border-vurgu ring-[3px] ring-vurgu/15' : 'border-cizgi hover:-translate-y-px hover:border-slate-300 hover:shadow-kart-ust'}`}
              >
                <span className={`absolute inset-y-0 left-0 w-1 ${DURUM_CIZGISI[durum]}`} aria-hidden="true" />
                <div className="flex items-center justify-between gap-3">
                  <span className="truncate text-[11px] font-semibold uppercase tracking-[0.08em] text-slate-500">{o.mukellef_unvan}</span>
                  <Rozet ton={DURUM_TONU[durum]}>{t(`oneri.durum.${durum}`)}</Rozet>
                </div>
                <div className="mt-1 font-medium text-slate-900">{o.tur === 'z_raporu' ? t('zraporu.zNo', { no: o.numara }) : o.karsi_taraf_unvan}</div>
                <div className="mt-0.5 flex items-center justify-between gap-3 text-sm text-slate-500">
                  <span className="truncate">
                    {o.tur === 'banka' ? t('onay.tur.banka') : t(`onay.yon.${o.yon}`)} · <span className="kod">{o.numara}</span> · {tarihYaz(o.tarih, dil)}
                  </span>
                  <span className="shrink-0 tabular-nums">{paraYaz(o.odenecek, o.para_birimi, dil)}</span>
                </div>
                {(o.ertelendi || !o.tutarli) && (
                  <div className="mt-2 flex gap-2">
                    {o.ertelendi && <Rozet ton="notr">{t('onay.ertelendi')}</Rozet>}
                    {!o.tutarli && <Rozet ton="hata">{t('onay.tutmuyor')}</Rozet>}
                  </div>
                )}
              </button>
            </motion.li>
          )
        })}
      </AnimatePresence>
    </ul>
  )
}
