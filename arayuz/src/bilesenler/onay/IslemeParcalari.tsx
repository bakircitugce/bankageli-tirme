/**
 * İşleme merkezinin küçük parçaları (T-51; K-84): sayı kartları (onay bekleyen, kontrol gerekli, hazır, bugün onaylanan), gezinme çubuğu
 * (Önceki · sıra / toplam · karşı taraf ve belge no · Sonraki; sağda süzgeç) ve borç = alacak satırı (önerilen fişin toplamları; kuruşla,
 * float yok). Sayılar dışarıdan gelir; seçimi üst bileşen tutar.
 */
import { AlertTriangle, Check, ChevronLeft, ChevronRight, CircleCheck, Inbox, ListChecks } from 'lucide-react'
import type { ReactNode } from 'react'
import type { KuyrukOgesi } from '../../api/onay'
import { tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { toplamlar } from '../../onay/kuyruk'
import { Istatistik } from '../durum'

export function SayiKartlari({ bekleyen, kontrol, hazir, bugun }: { bekleyen: number; kontrol: number; hazir: number; bugun: number }) {
  const { t } = useCeviri()
  return (
    <div className="mb-5 grid grid-cols-2 gap-4 lg:grid-cols-4">
      <Istatistik etiket={t('islem.kart.bekleyen')} deger={bekleyen} Simge={Inbox} ton="bilgi" />
      <Istatistik etiket={t('islem.kart.kontrol')} deger={kontrol} Simge={AlertTriangle} ton="uyari" />
      <Istatistik etiket={t('islem.kart.hazir')} deger={hazir} Simge={CircleCheck} ton="basari" />
      <Istatistik etiket={t('islem.kart.bugun')} deger={bugun} Simge={ListChecks} />
    </div>
  )
}

export function Gezinme({ sira, toplam, oge, sec, children }: { sira: number; toplam: number; oge: KuyrukOgesi; sec: (sira: number) => void; children: ReactNode }) {
  const { t } = useCeviri()
  return (
    <nav aria-label={t('islem.gezinme')} className="kart mb-4 flex flex-wrap items-center gap-3 px-4 py-2.5">
      <button type="button" className="dugme-ikincil px-2.5 py-1.5 text-sm" disabled={sira <= 0} onClick={() => sec(sira - 1)}>
        <ChevronLeft className="h-4 w-4" aria-hidden="true" />{t('islem.onceki')}
      </button>
      <div className="min-w-0 text-sm">
        <span className="font-semibold tabular-nums text-slate-900">{t('islem.sira', { sira: sira + 1, toplam })}</span>
        <span className="text-slate-500"> · {oge.karsi_taraf_unvan} · <span className="kod">{oge.numara}</span></span>
      </div>
      <button type="button" className="dugme-ikincil px-2.5 py-1.5 text-sm" disabled={sira >= toplam - 1} onClick={() => sec(sira + 1)}>
        {t('islem.sonraki')}<ChevronRight className="h-4 w-4" aria-hidden="true" />
      </button>
      <div className="ml-auto">{children}</div>
    </nav>
  )
}

export function DengeSatiri({ satirlar }: { satirlar: { borc: string; alacak: string }[] }) {
  const { t, dil } = useCeviri()
  const top = toplamlar(satirlar)
  const degerler = { borc: tutarYaz(top.borc, dil), alacak: tutarYaz(top.alacak, dil) }
  return (
    <div className={`mt-2 flex items-center justify-between rounded-lg px-3 py-2 text-xs font-medium ${top.tutuyor ? 'bg-basari-yumusak text-basari' : 'bg-hata-yumusak text-hata'}`}>
      <span>{t(top.tutuyor ? 'islem.denge' : 'islem.dengesiz', degerler)}</span>
      {top.tutuyor && <Check className="h-4 w-4" aria-hidden="true" />}
    </div>
  )
}
