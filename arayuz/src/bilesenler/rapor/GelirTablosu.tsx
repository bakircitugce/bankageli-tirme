/**
 * Gelir tablosu (T-58) — canlı mizanın 6xx akışlarından Tekdüzen gelir tablosu: bölümler (brüt satışlar, maliyet, giderler…) ve
 * ara toplamlar (net satışlar, brüt/faaliyet/olağan/dönem kârı), sonda dönem net kârı/zararı. Açılış bakiyesi GEREKMEZ (6xx
 * dönem-akış hesabı; bilançonun aksine). Gider bölümleri etikette "(−)". Sunucu iki yoldan doğrular; tutmazsa rapor gelmez.
 */
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { gelirTablosuGetir, type GelirTablosu as GelirTablosuVerisi } from '../../api/raporlar'
import { tutarYaz } from '../../bicim/tutar'
import type { Anahtar } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { IskeletListe } from '../durum'
import { Bildirim, Rozet } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: GelirTablosuVerisi } | { tur: 'hata'; hata: unknown }

export default function GelirTablosu({ mukellefId, bas, bit }: { mukellefId: string; bas: string; bit: string }) {
  const { t, dil } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    gelirTablosuGetir(mukellefId, { bas, bit }).then(
      (veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) },
      (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) },
    )
    return () => { gecerli = false }
  }, [mukellefId, bas, bit])

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={3} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const { veri } = durum
  return (
    <div className="overflow-x-auto">
      <p className="mb-3 max-w-3xl text-xs text-slate-500">{t('rapor.gelir.aciklama')}</p>
      <table className="w-full max-w-2xl text-sm">
        <tbody>
          {veri.satirlar.map((s) => {
            const sonuc = s.tur === 'sonuc'
            const kalin = sonuc || s.tur === 'ara_toplam'
            return (
              <tr key={s.anahtar} className={`border-t ${sonuc ? 'border-slate-300' : 'border-slate-100'} ${kalin ? 'font-semibold text-slate-900' : 'text-slate-700'}`}>
                <td className={`py-1.5 pr-6 ${s.tur === 'bolum' ? 'pl-4' : ''}`}>
                  {t(`rapor.gelir.${s.anahtar}` as Anahtar)}{s.tur === 'bolum' && s.isaret === -1 ? ' (−)' : ''}
                  {sonuc && <span className="ml-2"><Rozet ton={veri.kar ? 'basari' : 'hata'}>{t(veri.kar ? 'rapor.gelir.kar' : 'rapor.gelir.zarar')}</Rozet></span>}
                </td>
                <td className={`py-1.5 text-right tabular-nums ${sonuc ? 'text-base font-bold' : ''}`}>{tutarYaz(s.tutar, dil)}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
