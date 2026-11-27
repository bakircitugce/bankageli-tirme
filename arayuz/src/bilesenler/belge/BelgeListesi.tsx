/**
 * Belge listesi — mükellefin e-fatura / e-arşiv belgeleri: yön süzgeci (tümü, gelen, giden), satırda tarih, numara, karşı
 * taraf, tür ve yön, tutar, durum (tutuyor / tutmuyor + uyarı sayısı). Satırdaki "Ayrıntı" belgeyi sunucudan çekip açar.
 * `surum` her yüklemeden sonra artar ve liste yenilenir.
 */
import { ChevronDown, ChevronUp, FileText } from 'lucide-react'
import { useEffect, useState } from 'react'
import { belgeGetir, belgeListesi, type Belge, type BelgeOzeti, type Yon } from '../../api/belgeler'
import { hataAnahtari } from '../../api/hataMesaji'
import { paraYaz, tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { BosDurum, IskeletListe } from '../durum'
import OnerilenKayit from '../oneri/OnerilenKayit'
import { Bildirim, Rozet, Segment } from '../ortak'
import BelgeAyrinti from './BelgeAyrinti'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: BelgeOzeti[] } | { tur: 'hata'; hata: unknown }
type Acik = { id: string; belge: Belge | null; hata: unknown }
const SUZGECLER: readonly (Yon | '')[] = ['', 'gelen', 'giden']

export default function BelgeListesi({ mukellefId, surum }: { mukellefId: string; surum: number }) {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  // T-6: kayıt önerisi yalnız özellik açıkken çizilir; eski arka uç özellik göndermezse kapalı sayılır
  const oneriAcik = kullanici?.ozellikler?.kayit_onerisi ?? false
  const [yon, yonAyarla] = useState<Yon | ''>('')
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [acik, acikAyarla] = useState<Acik | null>(null)

  useEffect(() => {
    let gecerli = true
    belgeListesi(mukellefId, yon ? { yon } : {}).then(
      (liste) => { if (gecerli) durumAyarla({ tur: 'hazir', liste }) },
      (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) },
    )
    return () => { gecerli = false }
  }, [mukellefId, yon, surum])

  async function ac(id: string) {
    if (acik?.id === id) {
      acikAyarla(null)
      return
    }
    acikAyarla({ id, belge: null, hata: null })
    try {
      acikAyarla({ id, belge: await belgeGetir(mukellefId, id), hata: null })
    } catch (hata) {
      acikAyarla({ id, belge: null, hata })
    }
  }

  return (
    <div>
      {/* Samdock dokunuşu (T-39 mavisi): ortak Segment kontrolü. */}
      <div className="mb-4">
        <Segment secenekler={SUZGECLER} deger={yon} sec={yonAyarla} etiket={t('belge.yon')}
          adlandir={(s) => (s === '' ? t('belge.tumu') : t(`belge.yonAd.${s}`))} />
      </div>
      {durum.tur === 'yukleniyor' && <IskeletListe satir={2} metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      {durum.tur === 'hazir' && durum.liste.length === 0 && <BosDurum Simge={FileText} baslik={t('belge.bos')} aciklama={yon ? undefined : t('belge.bosAciklama')} />}
      {durum.tur === 'hazir' && durum.liste.length > 0 && (
        <table className="w-full text-sm">
          <thead className="text-xs text-slate-500">
            <tr>
              <th className="py-1.5 text-left font-medium">{t('belge.tarih')}</th>
              <th className="py-1.5 text-left font-medium">{t('belge.numara')}</th>
              <th className="py-1.5 text-left font-medium">{t('belge.karsiTaraf')}</th>
              <th className="py-1.5 text-left font-medium">{t('belge.tur')}</th>
              <th className="py-1.5 pr-5 text-right font-medium">{t('belge.tutar')}</th>
              <th className="py-1.5 text-left font-medium">{t('belge.durum')}</th>
              <th className="py-1.5" />
            </tr>
          </thead>
          <tbody>
            {durum.liste.map((b) => (
              <BelgeSatiri key={b.id} b={b} acik={acik?.id === b.id ? acik : null} ac={() => void ac(b.id)} dil={dil} mukellefId={mukellefId} oneriAcik={oneriAcik} />
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}

function BelgeSatiri({ b, acik, ac, dil, mukellefId, oneriAcik }: { b: BelgeOzeti; acik: Acik | null; ac: () => void; dil: 'tr' | 'en'; mukellefId: string; oneriAcik: boolean }) {
  const { t } = useCeviri()
  return (
    <>
      <tr className="border-t border-slate-100 transition-colors hover:bg-slate-50/70">
        <td className="py-2 tabular-nums text-slate-700">{tarihYaz(b.tarih, dil)}</td>
        <td className="kod py-2">{b.numara}</td>
        <td className="py-2 text-slate-800">
          <span className="block truncate">{b.karsi_taraf_unvan || '—'}</span>
          <span className="kod">{b.karsi_taraf_kimlik}</span>
        </td>
        <td className="py-2">
          <span className="flex flex-wrap gap-1">
            <Rozet>{t(`belge.belgeTuru.${b.tur}`)}</Rozet>
            <Rozet ton={b.yon === 'gelen' ? 'bilgi' : 'vurgu'}>{t(`belge.yonAd.${b.yon}`)}</Rozet>
          </span>
        </td>
        <td className="py-2 pr-5 text-right tabular-nums">{paraYaz(b.odenecek, b.para_birimi, dil)}</td>
        <td className="py-2">
          <Rozet ton={b.tutarli ? 'basari' : 'hata'} nokta>{b.tutarli ? t('belge.tutarli') : t('belge.tutarsiz')}</Rozet>
          {b.uyari_sayisi > 0 && <span className="ml-1 text-xs text-slate-500">{t('belge.uyariAdet', { adet: b.uyari_sayisi })}</span>}
        </td>
        <td className="py-2 text-right">
          <button type="button" className="dugme-yumusak px-2 py-1 text-xs" onClick={ac} aria-expanded={acik !== null} aria-label={`${t('belge.ayrinti')} ${b.numara}`}>
            {t('belge.ayrinti')}
            {acik ? <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" /> : <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />}
          </button>
        </td>
      </tr>
      {acik && (
        <tr className="border-t border-slate-100 bg-slate-50/60">
          <td colSpan={7} className="px-3 py-4">
            {acik.belge && <BelgeAyrinti fatura={acik.belge.icerik} />}
            {acik.belge && oneriAcik && <OnerilenKayit mukellefId={mukellefId} belgeId={b.id} />}
            {!acik.belge && acik.hata === null && <IskeletListe satir={1} metin={t('genel.yukleniyor')} />}
            {acik.hata !== null && <Bildirim ton="hata">{t(hataAnahtari(acik.hata))}</Bildirim>}
          </td>
        </tr>
      )}
    </>
  )
}
