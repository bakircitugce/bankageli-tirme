/**
 * Eşleşme satırı — bir ekstre hareketi ve karşılığı: tarih, açıklama (banka ve 102 hesabı), işaretli tutar (çıkış kırmızı, giriş
 * yeşil); eşleşme türü ile yanında öneride güven rozeti, kararda durum ve karar veren; altında bağlanan faturalar, cari, karşı hesap ya da
 * (T-49) kesintinin hesabı ve nedenler (kodlu, sözlükten). Düğmeler tek sırada kalır (sütun içeriği kadar dar), neden metnine yer kalsın diye.
 * Öneride Onayla / Reddet ("yok" önerisinde yalnız elle bağlama); karar verilmiş satırda "Değiştir" aynı paneli açar.
 */
import type { ReactNode } from 'react'
import type { Eslesme, EslesmeDurumu, EslesmeTuru } from '../../api/eslesmeler'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { GuvenRozeti } from '../oneri/OneriParcalari'
import { Rozet, type RozetTonu } from '../ortak'
import { nedenMetni } from './nedenMetni'

const TUR_TONU: Record<EslesmeTuru, RozetTonu> = { fatura: 'bilgi', pos: 'vurgu', banka_gideri: 'notr', transfer: 'notr', cari: 'bilgi', hesap: 'bilgi', yok: 'uyari' }
const DURUM_TONU: Record<EslesmeDurumu, RozetTonu> = { oneri: 'notr', onaylandi: 'basari', reddedildi: 'hata', elle: 'bilgi' }

export default function EslesmeSatiri({ e, panel, islemde, onayla, reddet, paneliAc }: {
  e: Eslesme; panel: ReactNode; islemde: boolean; onayla: () => void; reddet: () => void; paneliAc: () => void
}) {
  const { t, dil } = useCeviri()
  const onerilebilir = e.durum === 'oneri' && e.tur !== 'yok'
  const kararli = e.durum === 'onaylandi' || e.durum === 'elle'
  const kim = `${e.aciklama} ${tarihYaz(e.islem_tarihi, dil)}`
  return (
    <>
      <tr className="border-t border-slate-100 align-top">
        <td className="py-2.5 pr-3 tabular-nums text-slate-700">{tarihYaz(e.islem_tarihi, dil)}</td>
        <td className="py-2.5 pr-3">
          <span className="block text-slate-800">{e.aciklama || '—'}</span>
          {e.detay && <span className="block text-xs text-slate-600">{e.detay}</span>}
          <span className="text-xs text-slate-500">
            {e.banka || '—'}
            {e.hesap_kodu && <> · <span className="kod">{e.hesap_kodu}</span></>}
          </span>
        </td>
        <td className={`py-2.5 pr-5 text-right tabular-nums ${e.tutar.startsWith('-') ? 'text-hata' : 'text-basari'}`}>{tutarYaz(e.tutar, dil)}</td>
        <td className="py-2.5 pr-3">
          <div className="flex flex-wrap items-center gap-1.5">
            <Rozet ton={TUR_TONU[e.tur]}>{t(`eslesme.tur.${e.tur}`)}</Rozet>
            {onerilebilir && <GuvenRozeti seviye={e.seviye} />}
            {e.durum !== 'oneri' && <Rozet ton={DURUM_TONU[e.durum]} nokta>{t(`eslesme.durum.${e.durum}`)}</Rozet>}
            {e.durum !== 'oneri' && e.karar_veren && <span className="text-xs text-slate-400">{e.karar_veren}</span>}
          </div>
          {(e.tur === 'cari' || e.tur === 'hesap' || e.tur === 'banka_gideri') && e.cari_kodu && (
            <span className="mt-1 block text-slate-800">
              <span className="kod">{e.cari_kodu}</span> {e.cari_adi}
            </span>
          )}
          {e.tur === 'fatura' && e.belgeler.map((b) => (
            <span key={b.id} className="mt-1 block text-slate-800">
              <span className="kod">{b.numara}</span> {b.karsi_taraf_unvan} · {tutarYaz(b.odenecek, dil)} · {tarihYaz(b.tarih, dil)}
            </span>
          ))}
          <ul className="mt-1 space-y-0.5 text-xs text-slate-500" aria-label={`${t('eslesme.nedenler')} ${kim}`}>
            {e.nedenler.map((n, i) => <li key={`${n.kod}-${i}`}>{nedenMetni(n, e.tur, dil, t)}</li>)}
          </ul>
        </td>
        <td className="w-px whitespace-nowrap py-2.5 text-right">
          <div className="flex justify-end gap-1">
            {onerilebilir && (
              <button type="button" className="dugme-basari px-3 py-1.5 text-xs" disabled={islemde} onClick={onayla} aria-label={`${t('eslesme.onayla')} ${kim}`}>
                {t('eslesme.onayla')}
              </button>
            )}
            {onerilebilir && (
              <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" disabled={islemde} onClick={reddet} aria-label={`${t('eslesme.reddet')} ${kim}`}>
                {t('eslesme.reddet')}
              </button>
            )}
            <button type="button" className="dugme-yumusak px-2 py-1.5 text-xs" disabled={islemde} onClick={paneliAc} aria-expanded={panel !== null}
              aria-label={`${kararli ? t('eslesme.degistir') : t('eslesme.elleBagla')} ${kim}`}>
              {kararli ? t('eslesme.degistir') : t('eslesme.elleBagla')}
            </button>
          </div>
        </td>
      </tr>
      {panel !== null && (
        <tr className="border-t border-slate-100 bg-slate-50/60">
          <td colSpan={5} className="px-3 py-4">{panel}</td>
        </tr>
      )}
    </>
  )
}
