/**
 * Durum parçaları: boş durum (simge + bir cümle + bir eylem), iskelet satırlar (liste yüklenirken), istatistik kutusu.
 * Boş ekran hiçbir zaman beyaz boşluk değildir (docs/tasarim/yon-2026-11-04.md §6). Görünen her yazı çağıranın sözlüğünden.
 */
import type { LucideIcon } from 'lucide-react'
import type { ReactNode } from 'react'
import type { RozetTonu } from './ortak'

export function BosDurum({ Simge, baslik, aciklama, eylem }: { Simge: LucideIcon; baslik: string; aciklama?: string; eylem?: ReactNode }) {
  return (
    <div className="kart flex flex-col items-center px-6 py-12 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-ana-yumusak text-ana" aria-hidden="true">
        <Simge className="h-5 w-5" />
      </span>
      <div className="mt-4 text-base font-semibold text-slate-900">{baslik}</div>
      {aciklama && <p className="mt-1 max-w-sm text-sm text-slate-500">{aciklama}</p>}
      {eylem && <div className="mt-5">{eylem}</div>}
    </div>
  )
}

export function Iskelet({ sinif = 'h-4 w-full' }: { sinif?: string }) {
  return <div className={`animate-pulse rounded-md bg-slate-200/70 ${sinif}`} aria-hidden="true" />
}

/** Liste yüklenirken: kart görünümlü iskelet satırlar; ekran okuyucuya metin. */
export function IskeletListe({ satir = 3, metin }: { satir?: number; metin: string }) {
  return (
    <div role="status" aria-label={metin} className="flex flex-col gap-3">
      <span className="sr-only">{metin}</span>
      {Array.from({ length: satir }, (_, i) => (
        <div key={i} className="kart flex items-center gap-4 p-5">
          <Iskelet sinif="h-9 w-9 rounded-full" />
          <div className="flex-1 space-y-2">
            <Iskelet sinif="h-4 w-1/3" />
            <Iskelet sinif="h-3 w-1/5" />
          </div>
          <Iskelet sinif="h-5 w-16 rounded-full" />
        </div>
      ))}
    </div>
  )
}

// Samdock dokunuşu (T-39 paleti içinde): dolgulu renkli ikon çipi, beyaz ikon. Mor/siyah yok — mavi/yeşil/amber/turkuaz.
const TON_SINIFI: Record<RozetTonu, string> = {
  basari: 'bg-basari text-white',
  uyari: 'bg-uyari text-white',
  hata: 'bg-hata text-white',
  bilgi: 'bg-bilgi text-white',
  notr: 'bg-slate-400 text-white',
  vurgu: 'bg-ana text-white',
}

export function Istatistik({ etiket, deger, ipucu, Simge, ton = 'notr' }: { etiket: string; deger: ReactNode; ipucu?: ReactNode; Simge: LucideIcon; ton?: RozetTonu }) {
  return (
    <div className="kart p-5">
      <div className="flex items-center justify-between gap-3">
        <div className="text-[13px] font-medium text-slate-500">{etiket}</div>
        <span className={`flex h-9 w-9 items-center justify-center rounded-xl shadow-sm ${TON_SINIFI[ton]}`} aria-hidden="true">
          <Simge className="h-[18px] w-[18px]" />
        </span>
      </div>
      <div className="mt-3.5 text-[2rem] font-bold leading-none tracking-tight tabular-nums text-slate-900">{deger}</div>
      {ipucu && <div className="mt-2 text-xs text-slate-500">{ipucu}</div>}
    </div>
  )
}
