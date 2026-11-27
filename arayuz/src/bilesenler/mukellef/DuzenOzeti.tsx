/** Mükellefin mizandan okunan düzeni: toplamlar ve dönem, kademeler, cariler, banka hesapları; bulgular BulguListesi'nde (gruplu).
 * T-24: plan geçmiş defterle tamamlandıysa (çözümde `defterden`) kaç hesabın defterden eklendiği. */
import { CheckCircle2, XCircle } from 'lucide-react'
import type { Duzen } from '../../api/mukellefler'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { BolumBasligi, Rozet } from '../ortak'
import BulguListesi from './BulguListesi'

export default function DuzenOzeti({ duzen }: { duzen: Duzen }) {
  const { t, dil } = useCeviri()
  const c = duzen.cozum
  const kademeler = Object.entries(c.kademeler)
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center gap-2">
        {c.toplamlar.tutuyor ? (
          <Rozet ton="basari"><CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />{t('mizan.tutuyor')}</Rozet>
        ) : (
          <Rozet ton="hata"><XCircle className="h-3.5 w-3.5" aria-hidden="true" />{t('mizan.tutmuyor')}</Rozet>
        )}
        <Rozet>{t('mizan.hesapSayisi', { adet: c.kayit_sayisi })}</Rozet>
        {c.defterden && c.defterden.hesap > 0 && <Rozet ton="bilgi">{t('mizan.defterdenHesap', { adet: c.defterden.hesap })}</Rozet>}
        <Rozet>{t('mizan.maliyet')}: {t(`mizan.maliyetSecenegi.${c.maliyet_secenegi}`)}</Rozet>
        <span className="ml-auto text-xs text-slate-500">
          {t('mizan.donem')}: {tarihYaz(duzen.baslangic, dil)} – {tarihYaz(duzen.bitis, dil)} · {t('mizan.kaynak', { dosya: duzen.kaynak_dosya })}
        </span>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-cizgi bg-slate-50 p-4">
          <BolumBasligi>{t('mizan.kademeler')}</BolumBasligi>
          <ul className="flex flex-wrap gap-2 text-sm">
            {kademeler.map(([ad, adet]) => (
              <li key={ad} className="rounded-lg border border-cizgi bg-white px-2.5 py-1">
                <span className="kod">{ad}</span> <span className="tabular-nums">{adet}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="rounded-xl border border-cizgi bg-slate-50 p-4">
          <BolumBasligi>{t('mizan.cariler')}</BolumBasligi>
          <ul className="flex flex-col gap-1 text-sm text-slate-700">
            {c.cari_gruplama['120'] && (
              <li>{t('mizan.alicilar', { adet: c.cari_gruplama['120'].cari_sayisi })} · {t(`mizan.gruplama.${c.cari_gruplama['120'].gruplama}`)}</li>
            )}
            {c.cari_gruplama['320'] && (
              <li>{t('mizan.saticilar', { adet: c.cari_gruplama['320'].cari_sayisi })} · {t(`mizan.gruplama.${c.cari_gruplama['320'].gruplama}`)}</li>
            )}
          </ul>
        </div>
      </div>

      <div>
        <BolumBasligi>{t('mizan.bankalar')}</BolumBasligi>
        {c.bankalar.length === 0 ? (
          <p className="text-sm text-slate-500">{t('mizan.bankaYok')}</p>
        ) : (
          <table className="w-full text-sm">
            <tbody>
              {c.bankalar.map((b) => (
                <tr key={b.kod} className="border-t border-slate-100">
                  <td className="kod py-2">{b.kod}</td>
                  <td className="py-2 text-slate-800">{b.banka ?? b.ad}</td>
                  <td className="kod py-2">
                    {b.iban ?? '—'} {b.iban_maskeli && <Rozet ton="uyari">{t('mizan.ibanMaskeli')}</Rozet>}
                  </td>
                  <td className="py-2 text-right tabular-nums">{tutarYaz(b.borc_bakiyesi, dil)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      <div>
        <BolumBasligi sag={<span className="text-xs text-slate-500">{t('mizan.bulguSayisi', { adet: c.bulgular.length })}</span>}>{t('mizan.bulgular')}</BolumBasligi>
        <BulguListesi bulgular={c.bulgular} />
      </div>
    </div>
  )
}
