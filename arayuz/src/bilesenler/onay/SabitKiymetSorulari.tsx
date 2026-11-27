/**
 * Sabit kıymet soruları (T-29; K-49 d) — onay panelinde, sunucu bir kalemi sabit kıymet önerdiğinde: resmî listedeki faydalı ömür ve üç
 * soru. Cevaplar yeterli olunca seçilen hesap söylenir; öneriden farklıysa "Bu hesapla düzelt" düzeltme tablosunu o hesapla açar (müşavir
 * yine Kaydet der: altın kural). Cevap verilmeden "Onayla" önerildiği gibi onaylar.
 */
import { useState } from 'react'
import { useCeviri } from '../../i18n/DilSaglayici'
import { sonuc, type Cevaplar, type SabitKiymetNedeni, type Sonuc } from '../../onay/sabitKiymet'

type Secenek = 'uzun' | 'kisa' | 'ayri' | 'bakim' | 'deger' | 'evet' | 'hayir'

const SORULAR: { ad: keyof Cevaplar; secenekler: Secenek[] }[] = [
  { ad: 'kullanim_suresi', secenekler: ['uzun', 'kisa'] },
  { ad: 'varlik_turu', secenekler: ['ayri', 'bakim', 'deger'] },
  { ad: 'kullanima_hazir', secenekler: ['evet', 'hayir'] },
]

export default function SabitKiymetSorulari({ neden, uygula }: { neden: SabitKiymetNedeni; uygula: (s: Sonuc) => void }) {
  const { t } = useCeviri()
  const [cevaplar, cevaplarAyarla] = useState<Cevaplar>({})
  const s = sonuc(cevaplar)
  const hedef = s ? neden.alternatifler[s] : null
  return (
    <section className="mt-5 rounded-xl border border-cizgi bg-uyari-yumusak p-4 text-sm" aria-label={t('sabitKiymet.baslik', { kalem: neden.kalem })}>
      <h4 className="font-semibold text-slate-900">{t('sabitKiymet.baslik', { kalem: neden.kalem })}</h4>
      <p className="mt-1 text-xs text-slate-600">
        {neden.omur ? t('sabitKiymet.omur', { liste_no: neden.liste_no ?? '', omur: neden.omur, oran: neden.oran ?? '' }) : t('sabitKiymet.omurYok')}
      </p>
      <div className="mt-3 flex flex-col gap-3">
        {SORULAR.map((soru) => (
          <fieldset key={soru.ad}>
            <legend className="text-xs font-medium text-slate-700">{t(`sabitKiymet.soru.${soru.ad}`)}</legend>
            <div className="mt-1 flex flex-wrap gap-3">
              {soru.secenekler.map((secenek) => (
                <label key={secenek} className="inline-flex items-center gap-1.5">
                  <input type="radio" name={`${neden.kalem}-${soru.ad}`} checked={cevaplar[soru.ad] === secenek}
                    onChange={() => cevaplarAyarla({ ...cevaplar, [soru.ad]: secenek } as Cevaplar)} />
                  {t(`sabitKiymet.cevap.${secenek}`)}
                </label>
              ))}
            </div>
          </fieldset>
        ))}
      </div>
      {s && hedef && (
        <div className="mt-3 flex flex-wrap items-center gap-3">
          <span className="font-medium text-slate-900">
            {t(`sabitKiymet.sonuc.${s}`, { hesap: hedef.kod, ad: hedef.ad })}{hedef.yeni ? ` ${t('sabitKiymet.yeniHesap')}` : ''}
          </span>
          {hedef.kod !== neden.hesap && (
            <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={() => uygula(s)}>{t('sabitKiymet.uygula')}</button>
          )}
        </div>
      )}
    </section>
  )
}
