/**
 * Ölçüm panosunun parçaları (T-11): oran ve süre yazımı (metin üzerinden; karar yoksa tire), K-8 hedefiyle karşılaştırılan özet kutular,
 * seviye / kaynak / mükellef tabloları; T-5 c okunamayan PDF ekstreler bankaya göre. Veri sunucudan (api/olcum.ts); burada hesap yok,
 * yalnız gösterim.
 */
import { Clock, Hourglass, RotateCcw, ShieldCheck, Target, WandSparkles } from 'lucide-react'
import type { Olcum, PdfTaninmayan, SeviyeSatiri } from '../../api/olcum'
import { yuzdeYaz } from '../../bicim/tutar'
import type { Anahtar } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { tr } from '../../i18n/tr'
import { Istatistik } from '../durum'

/** Sunucunun metin oranı ("0.667") → "%67"; karar yoksa (null) tire: sıfır gibi gösterilmez. */
export function yuzde(oran: string | null): string {
  return oran === null ? '—' : yuzdeYaz(Number(oran))
}

export function sureYaz(saniye: number | null, t: (a: Anahtar, d?: Record<string, string | number>) => string): string {
  if (saniye === null) return '—'
  if (saniye < 3600) return t('olcum.dakika', { n: Math.max(1, Math.round(saniye / 60)) })
  if (saniye < 86400) return t('olcum.saat', { n: Math.round(saniye / 3600) })
  return t('olcum.gun', { n: Math.round(saniye / 86400) })
}

export function OzetKutulari({ o }: { o: Olcum }) {
  const { t } = useCeviri()
  const n = o.oneri
  const otomatikTamam = n.otomatik_oran !== null && Number(n.otomatik_oran) >= Number(o.hedefler.otomatik)
  const duzeltmeTamam = n.yuksek_duzeltme_oran !== null && Number(n.yuksek_duzeltme_oran) < Number(o.hedefler.yuksek_duzeltme)
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      <Istatistik etiket={t('olcum.otomatik')} deger={yuzde(n.otomatik_oran)} Simge={WandSparkles} ton={n.karar === 0 ? 'notr' : otomatikTamam ? 'basari' : 'uyari'}
        ipucu={t('olcum.otomatikIpucu', { onay: n.onaylanan, karar: n.karar, hedef: yuzde(o.hedefler.otomatik) })} />
      <Istatistik etiket={t('olcum.yuksekDuzeltme')} deger={yuzde(n.yuksek_duzeltme_oran)} Simge={ShieldCheck}
        ton={n.yuksek_karar === 0 ? 'notr' : duzeltmeTamam ? 'basari' : 'uyari'}
        ipucu={t('olcum.yuksekDuzeltmeIpucu', { duzeltilen: n.yuksek_duzeltilen, karar: n.yuksek_karar, hedef: yuzde(o.hedefler.yuksek_duzeltme) })} />
      <Istatistik etiket={t('olcum.kalibrasyon')} Simge={Target}
        deger={n.kalibrasyon_hatasi === null ? '—' : t('olcum.puan', { n: Math.round(Number(n.kalibrasyon_hatasi) * 100) })} ipucu={t('olcum.kalibrasyonIpucu')} />
      <Istatistik etiket={t('olcum.sure')} deger={sureYaz(n.sure_medyan_saniye, t)} Simge={Clock} ipucu={t('olcum.sureIpucu')} />
      <Istatistik etiket={t('olcum.bekleyen')} deger={n.bekleyen} Simge={Hourglass} ipucu={t('olcum.bekleyenIpucu', { n: n.uygulanamaz })} />
      <Istatistik etiket={t('olcum.ters')} deger={yuzde(o.ters.oran)} Simge={RotateCcw} ipucu={t('olcum.tersIpucu', { ters: o.ters.ters, kayit: o.ters.kayit })} />
    </div>
  )
}

export function SeviyeTablosu({ baslik, satirlar, guvenli }: { baslik: string; satirlar: SeviyeSatiri[]; guvenli: boolean }) {
  const { t } = useCeviri()
  return (
    <table className="w-full text-sm" aria-label={baslik}>
      <thead className="text-xs text-slate-500">
        <tr>
          <th className="py-1.5 text-left font-medium">{t('olcum.seviye')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.karar')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.isabet')}</th>
          {guvenli && <th className="py-1.5 text-right font-medium">{t('olcum.ortGuven')}</th>}
        </tr>
      </thead>
      <tbody>
        {satirlar.map((s) => (
          <tr key={s.seviye} className="border-t border-slate-100">
            <td className="py-1.5 text-slate-800">{t(`onay.seviye.${s.seviye}`)}</td>
            <td className="py-1.5 text-right tabular-nums">{s.karar}</td>
            <td className="py-1.5 text-right tabular-nums">{yuzde(s.oran)}</td>
            {guvenli && <td className="py-1.5 text-right tabular-nums">{yuzde(s.ort_guven)}</td>}
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function KaynakTablosu({ o }: { o: Olcum }) {
  const { t } = useCeviri()
  const ad = (k: string) => (k in tr.oneri.kaynakAd ? t(`oneri.kaynakAd.${k}` as Anahtar) : k)
  if (o.oneri.kaynaklar.length === 0) return <p className="text-sm text-slate-500">{t('olcum.kararYok')}</p>
  return (
    <table className="w-full text-sm" aria-label={t('olcum.kaynaklar')}>
      <thead className="text-xs text-slate-500">
        <tr>
          <th className="py-1.5 text-left font-medium">{t('olcum.kaynak')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.karar')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.isabet')}</th>
        </tr>
      </thead>
      <tbody>
        {o.oneri.kaynaklar.map((k) => (
          <tr key={k.kaynak} className="border-t border-slate-100">
            <td className="py-1.5 text-slate-800">{ad(k.kaynak)}</td>
            <td className="py-1.5 text-right tabular-nums">{k.karar}</td>
            <td className="py-1.5 text-right tabular-nums">{yuzde(k.oran)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** T-5 c: okunamayan PDF ekstreler bankaya göre (sunucu en çok belgesi olanı önce gönderir). */
export function PdfTablosu({ satirlar }: { satirlar: PdfTaninmayan[] }) {
  const { t } = useCeviri()
  if (satirlar.length === 0) return <p className="text-sm text-slate-500">{t('olcum.pdf.yok')}</p>
  const ad = (s: PdfTaninmayan) => s.banka ?? t(s.neden === 'pdf_metinsiz' ? 'olcum.pdf.metinsiz' : 'olcum.pdf.bilinmeyen')
  return (
    <table className="w-full text-sm" aria-label={t('olcum.pdf.baslik')}>
      <thead className="text-xs text-slate-500">
        <tr>
          <th className="py-1.5 text-left font-medium">{t('olcum.pdf.banka')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.pdf.belge')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.pdf.deneme')}</th>
        </tr>
      </thead>
      <tbody>
        {satirlar.map((s) => (
          <tr key={`${s.banka ?? ''}|${s.neden}`} className="border-t border-slate-100">
            <td className="py-1.5 text-slate-800">{ad(s)}</td>
            <td className="py-1.5 text-right tabular-nums">{s.belge}</td>
            <td className="py-1.5 text-right tabular-nums">{s.deneme}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function MukellefTablosu({ o }: { o: Olcum }) {
  const { t } = useCeviri()
  if (o.mukellefler.length === 0) return <p className="text-sm text-slate-500">{t('olcum.kararYok')}</p>
  return (
    <table className="w-full text-sm" aria-label={t('olcum.mukellefler')}>
      <thead className="text-xs text-slate-500">
        <tr>
          <th className="py-1.5 text-left font-medium">{t('olcum.mukellef')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.karar')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.isabet')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.bekleyenSutun')}</th>
          <th className="py-1.5 text-right font-medium">{t('olcum.sureSutun')}</th>
        </tr>
      </thead>
      <tbody>
        {o.mukellefler.map((m) => (
          <tr key={m.id} className="border-t border-slate-100">
            <td className="py-1.5 text-slate-800">{m.unvan}</td>
            <td className="py-1.5 text-right tabular-nums">{m.karar}</td>
            <td className="py-1.5 text-right tabular-nums">{yuzde(m.otomatik_oran)}</td>
            <td className="py-1.5 text-right tabular-nums">{m.bekleyen}</td>
            <td className="py-1.5 text-right tabular-nums">{sureYaz(m.sure_medyan_saniye, t)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
