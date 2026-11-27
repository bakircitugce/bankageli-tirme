/**
 * Ölçüm şeridi (K-8, kural 22) — bugün onaylanan, bugün düzeltilen, değişmeden onaylanan oranı. Oran sayılardan ekranda hesaplanır;
 * karar yoksa tire. T-47 (K-81): güven seviyesine göre kalibrasyon satırı ("Yüksek güven: 12 karar, %92 …") buradan kalktı — müşavirin
 * karar ekranında güven sayısı ya da seviyesi gösterilmez (Tuğçe, 23.11); kalibrasyon Ölçüm sayfasında.
 */
import { Check, Pencil, Sparkles } from 'lucide-react'
import type { OnaySayilari } from '../../api/onay'
import { yuzdeYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Istatistik } from '../durum'

export function oran(pay: number, payda: number): string {
  return payda > 0 ? yuzdeYaz(pay / payda) : '—'
}

export default function OlcumSeridi({ sayilar }: { sayilar: OnaySayilari }) {
  const { t } = useCeviri()
  const karar = sayilar.onaylanan + sayilar.duzeltilen
  return (
    <section aria-label={t('onay.olcum.baslik')} className="mb-5">
      <div className="grid gap-3 sm:grid-cols-3">
        <Istatistik etiket={t('onay.olcum.bugunOnay')} deger={String(sayilar.bugun_onaylanan)} Simge={Check} ton="basari" />
        <Istatistik etiket={t('onay.olcum.bugunDuzeltme')} deger={String(sayilar.bugun_duzeltilen)} Simge={Pencil} ton="notr" />
        <Istatistik etiket={t('onay.olcum.otomatik')} deger={oran(sayilar.onaylanan, karar)} ipucu={t('onay.olcum.kararSayisi', { adet: karar })} Simge={Sparkles} ton="vurgu" />
      </div>
    </section>
  )
}
