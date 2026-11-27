/**
 * Önerilen kayıt — belge ayrıntısının altında (mükellef kartı): güven ve kaynak, borç/alacak satırları, "neden bu kayıt",
 * kontroller, gölgedeki kuralın ne diyeceği (parçalar OneriParcalari'nda; onay kuyruğuyla ortak). Öneri yoksa "üret".
 * Onaylama/düzeltme onay kuyruğunda (T-7); burada yalnız okuma ve yeniden üretme.
 */
import { RefreshCw, Sparkles } from 'lucide-react'
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { oneriGetir, oneriUret, type Oneri } from '../../api/oneriler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Iskelet } from '../durum'
import { Bildirim, Rozet } from '../ortak'
import KurGirisi from './KurGirisi'
import { GuvenRozeti, OneriKontrolleri, OneriNedenleri, OneriSatirlari } from './OneriParcalari'

type Durum = { tur: 'yukleniyor' } | { tur: 'yok' } | { tur: 'hazir'; oneri: Oneri } | { tur: 'hata'; hata: unknown }

export default function OnerilenKayit({ mukellefId, belgeId }: { mukellefId: string; belgeId: string }) {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [uretiliyor, uretiliyorAyarla] = useState(false)

  useEffect(() => {
    let gecerli = true
    oneriGetir(mukellefId, belgeId).then(
      (oneri) => { if (gecerli) durumAyarla({ tur: 'hazir', oneri }) },
      (hata: unknown) => { if (gecerli) durumAyarla(hata instanceof ApiHatasi && hata.kod === 'oneri_yok' ? { tur: 'yok' } : { tur: 'hata', hata }) },
    )
    return () => { gecerli = false }
  }, [mukellefId, belgeId])

  async function uret() {
    uretiliyorAyarla(true)
    try {
      durumAyarla({ tur: 'hazir', oneri: await oneriUret(mukellefId, belgeId) })
    } catch (hata) {
      durumAyarla({ tur: 'hata', hata })
    } finally {
      uretiliyorAyarla(false)
    }
  }

  const uretDugmesi = (metin: string) => (
    <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={() => void uret()} disabled={uretiliyor}>
      <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
      {metin}
    </button>
  )

  return (
    <section className="mt-5 rounded-xl border border-vurgu/20 bg-vurgu-yumusak/40 p-4" aria-label={t('oneri.baslik')}>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h4 className="flex items-center gap-2 text-sm font-semibold text-slate-900">
          <Sparkles className="h-4 w-4 text-vurgu" aria-hidden="true" />
          {t('oneri.baslik')}
        </h4>
        {durum.tur === 'hazir' && (
          <div className="flex flex-wrap items-center gap-2">
            <GuvenRozeti seviye={durum.oneri.seviye} />
            <Rozet>{t(`oneri.kaynakAd.${durum.oneri.kaynak}`)}</Rozet>
            {uretDugmesi(t('oneri.yenile'))}
          </div>
        )}
      </div>
      {durum.tur === 'yukleniyor' && <div className="mt-3 space-y-2"><Iskelet sinif="h-4 w-2/3" /><Iskelet sinif="h-4 w-1/2" /></div>}
      {durum.tur === 'hata' && <div className="mt-3"><Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim></div>}
      {durum.tur === 'yok' && (
        <div className="mt-3 flex flex-wrap items-center gap-3 text-sm text-slate-600">
          <span>{t('oneri.yok')}</span>
          {uretDugmesi(t('oneri.uret'))}
        </div>
      )}
      {durum.tur === 'hazir' && !durum.oneri.uygulanabilir && <div className="mt-3"><Bildirim ton="uyari">{t('oneri.uygulanamaz')}</Bildirim></div>}
      {durum.tur === 'hazir' && durum.oneri.nedenler.some((n) => n.kod === 'doviz_kur_yok') && (
        <KurGirisi mukellefId={mukellefId} belgeId={belgeId} paraBirimi={String(durum.oneri.nedenler.find((n) => n.kod === 'doviz_kur_yok')?.ayrinti.para_birimi ?? '')}
          uretildi={(oneri) => durumAyarla({ tur: 'hazir', oneri })} />
      )}
      {durum.tur === 'hazir' && durum.oneri.uygulanabilir && <OneriSatirlari satirlar={durum.oneri.satirlar} />}
      {durum.tur === 'hazir' && (
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <OneriNedenleri nedenler={durum.oneri.nedenler} golgeHesap={durum.oneri.golge_hesap} />
          <OneriKontrolleri kontroller={durum.oneri.kontroller} />
        </div>
      )}
    </section>
  )
}
