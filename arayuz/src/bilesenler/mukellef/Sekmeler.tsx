/**
 * Mükellef sayfasının sekmeleri (T-32 deneme; Mehmet 19.11: "sonsuz scroll gibi" — 13 bölüm alt alta yerine 6 sekme). Her sekmenin kendi
 * adresi var (/mukellefler/:id/:sekme): tarayıcının geri düğmesi çalışır, bağlantı paylaşılabilir. Özelliği kapalı bölümlerin sekmesi hiç
 * çizilmez (kural 8; görünür sekmeleri MukellefKarti seçer).
 */
import { Link } from 'react-router'
import { useCeviri } from '../../i18n/DilSaglayici'

// T-35 deneme: "ogrenilenler" (yalnız ozellikler.ogrenilenler açıkken görünür; görünürlüğü MukellefKarti seçer)
export type Sekme = 'ozet' | 'belgeler' | 'banka' | 'kayitlar' | 'defterler' | 'ogrenilenler' | 'ayarlar'
export const SEKMELER: readonly Sekme[] = ['ozet', 'belgeler', 'banka', 'kayitlar', 'defterler', 'ogrenilenler', 'ayarlar']

export function sekmeAdresi(mukellefId: string, sekme: Sekme): string {
  return sekme === 'ozet' ? `/mukellefler/${mukellefId}` : `/mukellefler/${mukellefId}/${sekme}`
}

export default function Sekmeler({ mukellefId, gorunur, etkin }: { mukellefId: string; gorunur: readonly Sekme[]; etkin: Sekme }) {
  const { t } = useCeviri()
  return (
    // Alt çizgi kenarlık değil iç gölge: dar ekranda yatay kaydırma için overflow-x-auto gerekiyor; kenarlıkla birlikte sekmeyi 1 piksel aşağı
    // itmek (-mb-px) dikey kaydırma çubuğu çıkarıyordu (tarayıcıda görüldü). Gölgenin üstüne etkin sekmenin mavi çizgisi biner.
    <nav aria-label={t('mukellef.sekmeler')} className="mb-5 flex gap-1 overflow-x-auto overflow-y-hidden shadow-[inset_0_-1px_0_var(--color-cizgi)]">
      {gorunur.map((s) => (
        <Link key={s} to={sekmeAdresi(mukellefId, s)} aria-current={s === etkin ? 'page' : undefined}
          className={`whitespace-nowrap border-b-2 px-4 py-2.5 text-sm font-medium transition-colors duration-150 ${
            s === etkin ? 'border-vurgu text-vurgu' : 'border-transparent text-slate-500 hover:text-slate-800'}`}>
          {t(`mukellef.sekme.${s}`)}
        </Link>
      ))}
    </nav>
  )
}
