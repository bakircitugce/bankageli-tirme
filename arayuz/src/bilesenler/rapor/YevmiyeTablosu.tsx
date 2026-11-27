/**
 * Yevmiye defteri (T-19) — dönemin maddeleri: madde no, fiş tarihi, açıklama (ters kayıt ve ters çevrilmiş asıl işaretli), satırlar
 * (hesap, satır açıklaması, borç, alacak) ve madde toplamı; altta genel toplam ve "borç = alacak". Dönem değişince üst bileşen key ile
 * yeniden kurar (effect içinde sıfırlama yok).
 */
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { yevmiyeGetir, type Yevmiye } from '../../api/raporlar'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { IskeletListe } from '../durum'
import { Bildirim, Rozet } from '../ortak'
import { fisAciklamasi } from './fisAciklamasi'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: Yevmiye } | { tur: 'hata'; hata: unknown }

export default function YevmiyeTablosu({ mukellefId, bas, bit }: { mukellefId: string; bas: string; bit: string }) {
  const { t, dil } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    yevmiyeGetir(mukellefId, { bas, bit }).then((veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [mukellefId, bas, bit])

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={2} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const { veri } = durum
  const tutar = (d: string) => (Number(d) ? tutarYaz(d, dil) : '')
  return (
    <div className="flex flex-col gap-3">
      {veri.tarihsiz > 0 && <Bildirim ton="uyari">{t('rapor.tarihsiz', { adet: veri.tarihsiz })}</Bildirim>}
      {veri.maddeler.length === 0 ? <p className="text-sm text-slate-500">{t('rapor.bos')}</p> : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500">
                <th className="py-2 pr-3">{t('rapor.madde')}</th><th className="py-2 pr-3">{t('rapor.hesap')}</th><th className="py-2 pr-3">{t('rapor.aciklama2')}</th>
                <th className="py-2 pr-3 text-right">{t('rapor.borc')}</th><th className="py-2 text-right">{t('rapor.alacak')}</th>
              </tr>
            </thead>
            {veri.maddeler.map((d) => (
              <tbody key={d.kayit_id} className="border-t border-slate-100">
                <tr className="bg-slate-50/70">
                  <td className="py-1.5 pr-3 font-medium tabular-nums">{d.madde}</td>
                  <td className="py-1.5 pr-3 tabular-nums" colSpan={2}>
                    <span className="mr-2 text-slate-500">{tarihYaz(d.fis_tarihi, dil)}</span>
                    <span className="font-medium text-slate-800">{fisAciklamasi(d, t)}</span>
                    {d.durum === 'ters_cevrildi' && <span className="ml-2"><Rozet ton="notr">{t('rapor.tersCevrildi')}</Rozet></span>}
                  </td>
                  <td className="py-1.5 pr-3 text-right tabular-nums text-slate-500">{tutarYaz(d.borc, dil)}</td>
                  <td className="py-1.5 text-right tabular-nums text-slate-500">{tutarYaz(d.alacak, dil)}</td>
                </tr>
                {d.satirlar.map((s, i) => (
                  <tr key={i}>
                    <td />
                    <td className="py-1 pr-3"><span className="kod">{s.hesap_kodu}</span> <span className="text-slate-600">{s.hesap_adi}</span></td>
                    <td className="py-1 pr-3 text-slate-500">{s.aciklama}</td>
                    <td className="py-1 pr-3 text-right tabular-nums">{tutar(s.borc)}</td>
                    <td className="py-1 text-right tabular-nums">{tutar(s.alacak)}</td>
                  </tr>
                ))}
              </tbody>
            ))}
            <tfoot>
              <tr className="border-t-2 border-slate-200 font-semibold">
                <td className="py-2" colSpan={3}>
                  {t('rapor.toplam')} <span className="ml-2"><Rozet ton={veri.dengeli ? 'basari' : 'hata'}>{t(veri.dengeli ? 'rapor.dengede' : 'rapor.dengesiz')}</Rozet></span>
                </td>
                <td className="py-2 pr-3 text-right tabular-nums">{tutarYaz(veri.toplam_borc, dil)}</td>
                <td className="py-2 text-right tabular-nums">{tutarYaz(veri.toplam_alacak, dil)}</td>
              </tr>
            </tfoot>
          </table>
        </div>
      )}
    </div>
  )
}
