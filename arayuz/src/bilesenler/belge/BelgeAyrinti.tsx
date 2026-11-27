/**
 * Bir belgenin ayrıntısı — taraflar, kalemler (miktar, birim fiyat, KDV, tutar), vergiler ve tevkifat, toplamlar, ödeme, notlar,
 * uyarılar (kodlu, sözlükten). Tutarlar metin üzerinden biçimlenir; float yok. T-16: toplamların yanında belgenin para birimi (₺ yalnız TL'de);
 * dövizli faturada faturanın kuru.
 */
import type { Fatura } from '../../api/belgeler'
import { kurYaz, paraYaz, tarihYaz, tutarYaz } from '../../bicim/tutar'
import type { Anahtar, Dil } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { tr } from '../../i18n/tr'
import { Rozet, type RozetTonu } from '../ortak'

const SEVIYE_TONU: Record<'hata' | 'uyari' | 'bilgi', RozetTonu> = { hata: 'hata', uyari: 'uyari', bilgi: 'bilgi' }

function uyariAnahtari(kod: string): Anahtar {
  return kod in tr.belgeUyari ? (`belgeUyari.${kod}` as Anahtar) : 'belgeUyari.bilinmeyen'
}

/** Uyarı ayrıntısındaki tutarlar ekran dilinde yazılır (metin üzerinden; "12860.00" → "12.860,00"); öteki değerler olduğu gibi */
const TUTAR_ALANLARI = ['kalemler', 'belge', 'beklenen', 'satirlar', 'fark']
function yerTutucular(ayrinti: Record<string, unknown>, dil: Dil): Record<string, string | number> {
  const sonuc: Record<string, string | number> = {}
  for (const [ad, deger] of Object.entries(ayrinti)) {
    if (typeof deger !== 'string' && typeof deger !== 'number') continue
    sonuc[ad] = TUTAR_ALANLARI.includes(ad) ? tutarYaz(deger, dil) : deger
  }
  return sonuc
}

export default function BelgeAyrinti({ fatura }: { fatura: Fatura }) {
  const { t, dil } = useCeviri()
  const para = (deger: string) => tutarYaz(deger, dil)
  const toplamlar: [string, string][] = [
    [t('belge.malHizmet'), fatura.toplamlar.mal_hizmet],
    [t('belge.iskonto'), fatura.toplamlar.iskonto],
    [t('belge.vergilerHaric'), fatura.toplamlar.vergiler_haric],
    [t('belge.kdv'), fatura.toplamlar.kdv],
    [t('belge.vergilerDahil'), fatura.toplamlar.vergiler_dahil],
    [t('belge.tevkifat'), fatura.toplamlar.tevkifat],
    [t('belge.odenecek'), fatura.toplamlar.odenecek],
  ]
  return (
    <div className="flex flex-col gap-5 text-sm">
      <div className="grid gap-4 sm:grid-cols-2">
        {([['belge.satici', fatura.satici], ['belge.alici', fatura.alici]] as const).map(([anahtar, taraf]) => (
          <div key={anahtar} className="rounded-xl border border-cizgi bg-slate-50 p-4">
            <div className="text-xs font-medium text-slate-500">{t(anahtar)}</div>
            <div className="mt-1 font-medium text-slate-900">{taraf.unvan || '—'}</div>
            <div className="kod">{taraf.kimlik || '—'}</div>
            <div className="mt-1 text-xs text-slate-500">
              {[taraf.vergi_dairesi && `${t('belge.vergiDairesi')}: ${taraf.vergi_dairesi}`, [taraf.ilce, taraf.il].filter(Boolean).join(' / ')].filter(Boolean).join(' · ')}
            </div>
          </div>
        ))}
      </div>
      <dl className="grid grid-cols-2 gap-x-6 gap-y-2 sm:grid-cols-4">
        {([
          [t('belge.ettn'), fatura.ettn], [t('belge.profil'), fatura.profil], [t('belge.faturaTuru'), fatura.tur],
          [t('belge.kaynak'), fatura.kaynak_dosya || '—'],
          ...(fatura.kur ? [[t('belge.kur'), t('belge.kurDegeri', { para: fatura.kur.kaynak_para, oran: kurYaz(fatura.kur.oran, dil), hedef: fatura.kur.hedef_para,
            tarih: fatura.kur.tarih ? tarihYaz(fatura.kur.tarih, dil) : '—' })]] : []),
          ...(fatura.iade_referanslari ?? []).map((r) => [t('belge.iadeEdilen'), `${r.numara} · ${r.tarih ? tarihYaz(r.tarih, dil) : '—'}`]),  // T-23
        ] as [string, string][]).map(([ad, deger]) => (
          <div key={ad}>
            <dt className="text-xs text-slate-500">{ad}</dt>
            <dd className="kod text-slate-800">{deger}</dd>
          </div>
        ))}
      </dl>

      <div>
        <h4 className="mb-2 text-sm font-semibold text-slate-900">{t('belge.kalemler')}</h4>
        <table className="w-full text-sm">
          <thead className="text-xs text-slate-500">
            <tr>
              <th className="py-1.5 text-left font-medium">{t('belge.kalem')}</th>
              <th className="py-1.5 text-right font-medium">{t('belge.miktar')}</th>
              <th className="py-1.5 text-right font-medium">{t('belge.birimFiyat')}</th>
              <th className="py-1.5 text-right font-medium">{t('belge.kdvOrani')}</th>
              <th className="py-1.5 text-right font-medium">{t('belge.kdv')}</th>
              <th className="py-1.5 text-right font-medium">{t('belge.tutar')}</th>
            </tr>
          </thead>
          <tbody>
            {fatura.kalemler.map((k) => (
              <tr key={k.sira} className="border-t border-slate-100">
                <td className="py-2">
                  <span className="text-slate-800">{k.ad}</span>
                  {k.satici_kodu && <span className="kod ml-2">{k.satici_kodu}</span>}
                  {k.tevkifat_orani && <Rozet ton="uyari">{t('belge.tevkifatOrani', { oran: k.tevkifat_orani })}</Rozet>}
                </td>
                <td className="py-2 text-right tabular-nums">{k.miktar} {k.birim_adi}</td>
                <td className="py-2 text-right tabular-nums">{para(k.birim_fiyat)}</td>
                <td className="py-2 text-right tabular-nums">{k.kdv_orani !== null ? `%${k.kdv_orani}` : '—'}</td>
                <td className="py-2 text-right tabular-nums">{para(k.kdv_tutari)}</td>
                <td className="py-2 text-right font-medium tabular-nums">{para(k.tutar)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <h4 className="mb-2 text-sm font-semibold text-slate-900">{t('belge.vergiler')}</h4>
          <ul className="space-y-1">
            {fatura.vergiler.map((v, i) => (
              <li key={`${v.tur_kodu}-${i}`} className="flex justify-between gap-3">
                <span className="text-slate-700">
                  {v.ad}{v.oran !== null && ` %${v.oran}`}{v.istisna_kodu && <span className="text-xs text-slate-500"> · {v.istisna_kodu} {v.istisna_nedeni}</span>}
                </span>
                <span className="tabular-nums">{para(v.tutar)}</span>
              </li>
            ))}
            {fatura.tevkifatlar.map((v, i) => (
              <li key={`tevk-${v.kod}-${i}`} className="flex justify-between gap-3">
                <span className="text-slate-700">
                  {t('belge.tevkifat')} {v.kod}{v.oran !== null && ` %${v.oran}`}
                  <span className="block text-xs text-slate-500">{v.ad}</span>
                </span>
                <span className="tabular-nums">−{para(v.tutar)}</span>
              </li>
            ))}
          </ul>
          {fatura.odeme && (
            <div className="mt-4 text-xs text-slate-600">
              <span className="font-medium text-slate-800">{t('belge.odeme')}:</span> {fatura.odeme.yontem || fatura.odeme.yontem_kodu || '—'}
              {fatura.odeme.vade && ` · ${t('belge.vade')} ${tarihYaz(fatura.odeme.vade, dil)}`}
              {fatura.odeme.iban && <span className="kod block">{fatura.odeme.iban}</span>}
              {fatura.odeme.aciklama && <span className="block">{fatura.odeme.aciklama}</span>}
            </div>
          )}
          {fatura.notlar.length > 0 && (
            <ul className="mt-3 space-y-0.5 text-xs text-slate-500">
              {fatura.notlar.map((n, i) => <li key={i}>{n}</li>)}
            </ul>
          )}
        </div>
        <dl className="rounded-xl border border-cizgi bg-slate-50 p-4">
          {toplamlar.map(([ad, deger], i) => (
            <div key={ad} className={`flex justify-between gap-3 py-1 ${i === toplamlar.length - 1 ? 'mt-1 border-t border-slate-200 pt-2 font-semibold text-slate-900' : 'text-slate-700'}`}>
              <dt>{ad}</dt>
              <dd className="tabular-nums">{paraYaz(deger, fatura.para_birimi, dil)}</dd>
            </div>
          ))}
        </dl>
      </div>

      {fatura.uyarilar.length > 0 && (
        <div>
          <h4 className="mb-2 text-sm font-semibold text-slate-900">{t('belge.uyarilar')}</h4>
          <ul className="flex flex-col gap-1.5">
            {fatura.uyarilar.map((u, i) => (
              <li key={`${u.kod}-${i}`} className="flex items-start gap-2 rounded-lg border border-cizgi px-3 py-2">
                <Rozet ton={SEVIYE_TONU[u.seviye]}>{t(`mizan.seviye.${u.seviye}`)}</Rozet>
                <span className="text-slate-800">{t(uyariAnahtari(u.kod), yerTutucular(u.ayrinti, dil))}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
