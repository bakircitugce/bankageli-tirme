/**
 * Bilanço (T-59) — yüklü mizanın yaprak bakiyelerinden özet bilanço (açılış bakiyeleri DAHİL; canlı DEĞİL, snapshot). Solda AKTİF
 * (dönen/duran varlıklar), sağda PASİF (kısa/uzun vadeli yabancı kaynaklar, özkaynaklar + dönem sonucu); altta denge rozeti.
 * Mizan yoksa "mizan yükle" mesajı — sahte bilanço gösterilmez. Gelir tablosundan farkı: açılış gerektirir → yüklü mizandan gelir.
 */
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { bilancoGetir, type Bilanco as BilancoVerisi, type BilancoSatiri } from '../../api/raporlar'
import { tutarYaz } from '../../bicim/tutar'
import type { Anahtar } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { IskeletListe } from '../durum'
import { Bildirim, Rozet } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: BilancoVerisi } | { tur: 'hata'; hata: unknown }

export default function Bilanco({ mukellefId }: { mukellefId: string }) {
  const { t, dil } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    bilancoGetir(mukellefId).then(
      (veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) },
      (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) },
    )
    return () => { gecerli = false }
  }, [mukellefId])

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={3} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const { veri } = durum
  if (veri.mizan_yok) return <Bildirim ton="uyari">{t('rapor.bilanco.mizanYok')}</Bildirim>

  const taraf = (baslik: string, satirlar: BilancoSatiri[], toplamEtiket: string, toplam: string) => (
    <div className="rounded-xl border border-cizgi bg-slate-50 p-4">
      <div className="mb-2 text-sm font-semibold text-slate-900">{baslik}</div>
      <table className="w-full text-sm">
        <tbody>
          {satirlar.map((s) => (
            <tr key={s.anahtar} className="border-t border-slate-100 text-slate-700">
              <td className="py-1.5 pr-4">{t(`rapor.bilanco.${s.anahtar}` as Anahtar)}</td>
              <td className="py-1.5 text-right tabular-nums">{tutarYaz(s.tutar, dil)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="border-t-2 border-slate-200 font-semibold text-slate-900">
            <td className="py-2 pr-4">{toplamEtiket}</td>
            <td className="py-2 text-right tabular-nums">{tutarYaz(toplam, dil)}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  )

  return (
    <div>
      <p className="mb-3 max-w-3xl text-xs text-slate-500">{t('rapor.bilanco.aciklama')}</p>
      <div className="grid gap-5 md:grid-cols-2">
        {taraf(t('rapor.bilanco.aktif'), veri.aktif ?? [], t('rapor.bilanco.toplamAktif'), veri.toplam_aktif ?? '0')}
        {taraf(t('rapor.bilanco.pasif'), veri.pasif ?? [], t('rapor.bilanco.toplamPasif'), veri.toplam_pasif ?? '0')}
      </div>
      <div className="mt-4">
        <Rozet ton={veri.dengeli ? 'basari' : 'hata'}>
          {veri.dengeli ? t('rapor.bilanco.dengeli') : t('rapor.bilanco.dengesiz', { fark: tutarYaz(veri.fark ?? '0', dil) })}
        </Rozet>
      </div>
    </div>
  )
}
