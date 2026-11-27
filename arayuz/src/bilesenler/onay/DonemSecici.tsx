/**
 * Dönem seçici (T-17, karar paneli) — kaydın fiş (muhasebeleştirme) tarihi ve KDV dönemi. Varsayılan belgeden; belge kapanmış
 * aya düşüyorsa alanlar boş gelir ve uyarı söyler: program tarihi kendiliğinden kaydırmaz, müşavir seçer (K-20). Sorun varsa
 * (seçim eksik, belgeden önce, kapanmış ay) altında yazar; önceki yıl faturasında 681 / 689 ve KDV süresi hatırlatılır. Değer
 * üst bileşende (KararPaneli) tutulur; son söz sunucuda.
 */
import { CalendarDays } from 'lucide-react'
import { ayYaz } from '../../bicim/takvim'
import { useCeviri } from '../../i18n/DilSaglayici'
import { ayi, kapaliMi, oncekiYil, tarihSorunu, type KayitTarihleri } from '../../onay/donem'
import { Bildirim } from '../ortak'

export default function DonemSecici({ belgeTarihi, kapanmisAy, deger, degistir }: {
  belgeTarihi: string
  kapanmisAy: string | null | undefined
  deger: KayitTarihleri
  degistir: (yeni: KayitTarihleri) => void
}) {
  const { t, dil } = useCeviri()
  const sorun = tarihSorunu(belgeTarihi, deger, kapanmisAy)
  const belgeKapali = kapaliMi(ayi(belgeTarihi), kapanmisAy)
  return (
    <div className="mt-5 rounded-xl border border-cizgi p-4">
      <h3 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
        <CalendarDays className="h-4 w-4 text-slate-500" aria-hidden="true" />
        {t('donem.secici.baslik')}
      </h3>
      {belgeKapali && <div className="mt-3"><Bildirim ton="uyari">{t('donem.secici.belgeKapali', { ay: ayYaz(kapanmisAy, dil) })}</Bildirim></div>}
      <div className="mt-3 grid gap-3 sm:grid-cols-2">
        <label className="text-xs text-slate-500">
          {t('donem.secici.fisTarihi')}
          <input type="date" className="alan mt-1" value={deger.fis_tarihi} min={belgeTarihi.slice(0, 10)}
            onChange={(o) => degistir({ ...deger, fis_tarihi: o.target.value })} />
        </label>
        <label className="text-xs text-slate-500">
          {t('donem.secici.kdvDonemi')}
          <input type="month" className="alan mt-1" value={deger.kdv_donemi} min={ayi(belgeTarihi)}
            onChange={(o) => degistir({ ...deger, kdv_donemi: o.target.value })} />
        </label>
      </div>
      <p className="mt-2 text-xs text-slate-500">
        {kapanmisAy ? t('donem.secici.kapanmisAy', { ay: ayYaz(kapanmisAy, dil) }) : t('donem.secici.kapanmisYok')}
      </p>
      {sorun && !(sorun === 'secim' && belgeKapali) && (
        <p className="mt-2 text-xs font-medium text-hata" role="alert">{t(`donem.sorun.${sorun}`)}</p>
      )}
      {!sorun && oncekiYil(belgeTarihi, deger) && <div className="mt-3"><Bildirim ton="uyari">{t('donem.secici.oncekiYil')}</Bildirim></div>}
    </div>
  )
}
