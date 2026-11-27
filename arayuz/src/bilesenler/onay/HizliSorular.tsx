/**
 * Onay ekranının sohbetsiz üç düğmesi (T-56; K-86 g; ozellikler.pano) — Tuğçe'nin taslağındaki yapay zekâ sohbetinin yerine, dil modeli
 * yok (K-30): "Bu hesap neden?" önerinin nedenlerine, "KDV kontrolü" kontrollerine götürür (ikisi de öneriyle zaten hesaplanmış; düğme
 * KararPaneli'ndeki bölüme kaydırır ve kısa süre çerçeveler); "Benzer faturalar" aynı karşı tarafın önceki faturalarını ve onaylanan
 * hesabını sunucudan ister (yalnız e-fatura / e-arşivde). Liste her açılışta istenir; alınamazsa söylenir (boş liste uydurulmaz).
 */
import { useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { benzerFaturalar, type BenzerFatura, type BenzerFaturalar } from '../../api/benzerFaturalar'
import type { KuyrukOgesi } from '../../api/onay'
import { paraYaz, tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'

export type Bolum = 'neden' | 'kontrol'
type Durum = { tur: 'kapali' } | { tur: 'yukleniyor' } | { tur: 'hazir'; veri: BenzerFaturalar } | { tur: 'hata'; hata: unknown }

export default function HizliSorular({ oge, goster }: { oge: KuyrukOgesi; goster: (bolum: Bolum) => void }) {
  const { t, dil } = useCeviri()
  const [benzer, benzerAyarla] = useState<Durum>({ tur: 'kapali' })
  const fatura = oge.tur === 'efatura' || oge.tur === 'earsiv'

  function benzerAc() {
    if (benzer.tur !== 'kapali') {
      benzerAyarla({ tur: 'kapali' })
      return
    }
    benzerAyarla({ tur: 'yukleniyor' })
    benzerFaturalar(oge.id).then((veri) => benzerAyarla({ tur: 'hazir', veri }), (hata: unknown) => benzerAyarla({ tur: 'hata', hata }))
  }

  function durumMetni(f: BenzerFatura): string {
    if (f.durum === 'kayitli') return f.hesap ? `${f.hesap.kod} ${f.hesap.ad}`.trim() : t('islem.soru.kayitli')
    return t(f.durum === 'bekliyor' ? 'islem.soru.bekliyor' : 'islem.soru.yok')
  }

  const dugme = 'rounded-md bg-ana-yumusak px-2.5 py-1 text-xs font-medium text-ana-koyu hover:bg-ana/15'
  return (
    <div className="mt-3">
      <div className="flex flex-wrap gap-2" role="group" aria-label={t('islem.soru.baslik')}>
        <button type="button" className={dugme} onClick={() => goster('neden')}>{t('islem.soru.neden')}</button>
        <button type="button" className={dugme} onClick={() => goster('kontrol')}>{t('islem.soru.kdv')}</button>
        {fatura && (
          <button type="button" className={dugme} aria-expanded={benzer.tur !== 'kapali'} onClick={benzerAc}>{t('islem.soru.benzer')}</button>
        )}
      </div>
      {benzer.tur !== 'kapali' && (
        <section className="mt-2 rounded-lg border border-cizgi p-3" aria-label={t('islem.soru.benzer')}>
          {benzer.tur === 'yukleniyor' && <p className="text-xs text-slate-500" role="status">{t('genel.yukleniyor')}</p>}
          {benzer.tur === 'hata' && <p className="text-xs text-hata" role="alert">{t('islem.soru.benzerHata')} {t(hataAnahtari(benzer.hata))}</p>}
          {benzer.tur === 'hazir' && (
            <>
              <div className="mb-1.5 text-xs font-medium text-slate-500">{t('islem.soru.benzerBaslik', { karsi: benzer.veri.karsi_taraf })}</div>
              {benzer.veri.faturalar.length === 0 ? <p className="text-xs text-slate-500">{t('islem.soru.benzerYok')}</p> : (
                <ul className="divide-y divide-slate-100 text-xs">
                  {benzer.veri.faturalar.map((f) => (
                    <li key={f.belge_id} className="flex flex-wrap items-baseline justify-between gap-x-3 py-1.5">
                      {/* sığmazsa hesap alt satıra iner: numara, tarih ve tutar kesilmez */}
                      <span className="whitespace-nowrap text-slate-700">
                        <span className="kod">{f.numara}</span> · {tarihYaz(f.tarih, dil)} · {paraYaz(f.odenecek, f.para_birimi, dil)}
                      </span>
                      <span className={`ml-auto ${f.durum === 'kayitli' ? 'font-medium text-slate-800' : 'text-slate-500'}`}>{durumMetni(f)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </>
          )}
        </section>
      )}
    </div>
  )
}
