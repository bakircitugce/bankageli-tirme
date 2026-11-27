/**
 * Mizan (T-19) — hesap başına borç, alacak, borç ve alacak bakiyesi; üst hesaplar altlarının toplamı (kademe girintiyle), ana hesap kalın;
 * altta genel toplam ve "borç = alacak". Bir hesaba basınca o hesabın muavini açılır (hesapSec). Yüklenen mizan değildir: açıklama üstte.
 */
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { mizanGetir, type Mizan } from '../../api/raporlar'
import { tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { IskeletListe } from '../durum'
import { Bildirim, Rozet } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: Mizan } | { tur: 'hata'; hata: unknown }

export default function MizanTablosu({ mukellefId, bas, bit, hesapSec }: { mukellefId: string; bas: string; bit: string; hesapSec: (kod: string) => void }) {
  const { t, dil } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    mizanGetir(mukellefId, { bas, bit }).then((veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [mukellefId, bas, bit])

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={2} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const { veri } = durum
  const tutar = (d: string) => (Number(d) ? tutarYaz(d, dil) : '')
  if (veri.satirlar.length === 0) return <p className="text-sm text-slate-500">{t('rapor.bos')}</p>
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead>
          <tr className="text-left text-xs text-slate-500">
            <th className="py-2 pr-3">{t('rapor.hesap')}</th>
            <th className="py-2 pr-3 text-right">{t('rapor.borc')}</th><th className="py-2 pr-3 text-right">{t('rapor.alacak')}</th>
            <th className="py-2 pr-3 text-right">{t('rapor.borcBakiye')}</th><th className="py-2 text-right">{t('rapor.alacakBakiye')}</th>
          </tr>
        </thead>
        <tbody>
          {veri.satirlar.map((s) => (
            <tr key={s.kod} className={`border-t border-slate-100 transition-colors hover:bg-slate-50/70 ${s.kademe === 0 ? 'font-semibold text-slate-900' : 'text-slate-700'}`}>
              <td className="py-1.5 pr-3" style={{ paddingLeft: `${s.kademe * 1.25}rem` }}>
                <button type="button" className="text-left hover:underline" aria-label={t('rapor.muavineGit', { kod: s.kod })} onClick={() => hesapSec(s.kod)}>
                  <span className="kod">{s.kod}</span> {s.ad}
                </button>
              </td>
              <td className="py-1.5 pr-3 text-right tabular-nums">{tutar(s.borc)}</td>
              <td className="py-1.5 pr-3 text-right tabular-nums">{tutar(s.alacak)}</td>
              <td className="py-1.5 pr-3 text-right tabular-nums">{tutar(s.borc_bakiye)}</td>
              <td className="py-1.5 text-right tabular-nums">{tutar(s.alacak_bakiye)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr className="border-t-2 border-slate-200 font-semibold">
            <td className="py-2">
              {t('rapor.toplam')} <span className="ml-2"><Rozet ton={veri.dengeli ? 'basari' : 'hata'}>{t(veri.dengeli ? 'rapor.dengede' : 'rapor.dengesiz')}</Rozet></span>
            </td>
            <td className="py-2 pr-3 text-right tabular-nums">{tutarYaz(veri.toplam_borc, dil)}</td>
            <td className="py-2 pr-3 text-right tabular-nums">{tutarYaz(veri.toplam_alacak, dil)}</td>
            <td colSpan={2} />
          </tr>
        </tfoot>
      </table>
    </div>
  )
}
