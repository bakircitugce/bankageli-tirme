/**
 * Muavin (T-19) — bir hesabın (ve alt hesaplarının) dönem hareketleri: devir satırı, her hareket (tarih, yevmiye madde no, açıklama, borç,
 * alacak, yürüyen bakiye), altta dönem toplamları ve kapanış bakiyesi. Hesap mizandan seçilir ya da yazılır; "Göster" ile istenir.
 * Bakiye borç − alacak (eksi: alacak bakiyesi).
 */
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { muavinGetir, type Muavin } from '../../api/raporlar'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { IskeletListe } from '../durum'
import { Bildirim } from '../ortak'
import { fisAciklamasi } from './fisAciklamasi'

type Durum = { tur: 'bos' } | { tur: 'yukleniyor' } | { tur: 'hazir'; veri: Muavin } | { tur: 'hata'; hata: unknown }

export default function MuavinTablosu({ mukellefId, bas, bit, baslangicHesabi }: { mukellefId: string; bas: string; bit: string; baslangicHesabi: string }) {
  const { t, dil } = useCeviri()
  const [yazilan, yazilanAyarla] = useState(baslangicHesabi)
  const [hesap, hesapAyarla] = useState(baslangicHesabi)
  const [durum, durumAyarla] = useState<Durum>(baslangicHesabi ? { tur: 'yukleniyor' } : { tur: 'bos' })

  useEffect(() => {
    if (!hesap) return undefined
    let gecerli = true
    muavinGetir(mukellefId, hesap, { bas, bit }).then((veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [mukellefId, hesap, bas, bit])

  const tutar = (d: string) => (Number(d) ? tutarYaz(d, dil) : '')
  return (
    <div className="flex flex-col gap-3">
      <form className="flex flex-wrap items-end gap-2" onSubmit={(o) => { o.preventDefault(); durumAyarla({ tur: 'yukleniyor' }); hesapAyarla(yazilan.trim()) }}>
        <label className="text-xs text-slate-500">
          {t('rapor.hesapKodu')}
          <input className="alan mt-1 w-48" value={yazilan} onChange={(o) => yazilanAyarla(o.target.value)} />
        </label>
        <button type="submit" className="dugme-ikincil" disabled={!yazilan.trim()}>{t('rapor.goster')}</button>
      </form>
      {durum.tur === 'bos' && <p className="text-sm text-slate-500">{t('rapor.hesapSec')}</p>}
      {durum.tur === 'yukleniyor' && <IskeletListe satir={2} metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      {durum.tur === 'hazir' && (
        <div className="overflow-x-auto">
          <div className="mb-2 font-medium text-slate-800"><span className="kod">{durum.veri.hesap}</span> {durum.veri.ad}</div>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-slate-500">
                <th className="py-2 pr-3">{t('rapor.tarih')}</th><th className="py-2 pr-3">{t('rapor.madde')}</th><th className="py-2 pr-3">{t('rapor.aciklama2')}</th>
                <th className="py-2 pr-3 text-right">{t('rapor.borc')}</th><th className="py-2 pr-3 text-right">{t('rapor.alacak')}</th>
                <th className="py-2 text-right">{t('rapor.bakiye')}</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-t border-slate-100 text-slate-500">
                <td className="py-1.5 pr-3" colSpan={3}>{t('rapor.devir')}</td>
                <td className="py-1.5 pr-3 text-right tabular-nums">{tutar(durum.veri.devir_borc)}</td>
                <td className="py-1.5 pr-3 text-right tabular-nums">{tutar(durum.veri.devir_alacak)}</td>
                <td className="py-1.5 text-right tabular-nums">{tutarYaz(durum.veri.devir_bakiye, dil)}</td>
              </tr>
              {durum.veri.satirlar.map((s, i) => (
                <tr key={`${s.kayit_id}-${i}`} className="border-t border-slate-100">
                  <td className="py-1.5 pr-3 tabular-nums">{tarihYaz(s.fis_tarihi, dil)}</td>
                  <td className="py-1.5 pr-3 tabular-nums">{s.madde ?? '—'}</td>
                  <td className="py-1.5 pr-3">
                    <span className="text-slate-800">{fisAciklamasi(s, t)}</span>
                    {s.hesap_kodu !== durum.veri.hesap && <span className="kod ml-2">{s.hesap_kodu}</span>}
                    {s.aciklama && <span className="block text-xs text-slate-500">{s.aciklama}</span>}
                  </td>
                  <td className="py-1.5 pr-3 text-right tabular-nums">{tutar(s.borc)}</td>
                  <td className="py-1.5 pr-3 text-right tabular-nums">{tutar(s.alacak)}</td>
                  <td className="py-1.5 text-right tabular-nums">{tutarYaz(s.bakiye, dil)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr className="border-t-2 border-slate-200 font-semibold">
                <td className="py-2" colSpan={3}>{t('rapor.kapanis')}</td>
                <td className="py-2 pr-3 text-right tabular-nums">{tutarYaz(durum.veri.toplam_borc, dil)}</td>
                <td className="py-2 pr-3 text-right tabular-nums">{tutarYaz(durum.veri.toplam_alacak, dil)}</td>
                <td className="py-2 text-right tabular-nums">{tutarYaz(durum.veri.kapanis_bakiye, dil)}</td>
              </tr>
            </tfoot>
          </table>
          {durum.veri.satirlar.length === 0 && <p className="mt-2 text-sm text-slate-500">{t('rapor.hareketYok')}</p>}
        </div>
      )}
    </div>
  )
}
