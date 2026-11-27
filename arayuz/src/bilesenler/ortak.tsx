/** Küçük ortak parçalar: rozet, bölüm başlığı, sayfa başlığı, bildirim şeridi, yükleniyor. Görünen her yazı çağıranın sözlüğünden gelir. */
import { AlertTriangle, CheckCircle2, Info, XCircle } from 'lucide-react'
import type { ReactNode } from 'react'

export type RozetTonu = 'basari' | 'uyari' | 'hata' | 'bilgi' | 'notr' | 'vurgu'

const TONLAR: Record<RozetTonu, string> = {
  basari: 'bg-basari-yumusak text-basari',
  uyari: 'bg-uyari-yumusak text-uyari',
  hata: 'bg-hata-yumusak text-hata',
  bilgi: 'bg-bilgi-yumusak text-bilgi',
  notr: 'bg-slate-100 text-slate-600',
  vurgu: 'bg-vurgu-yumusak text-vurgu-koyu',
}

const NOKTALAR: Record<RozetTonu, string> = {
  basari: 'bg-basari',
  uyari: 'bg-uyari',
  hata: 'bg-hata',
  bilgi: 'bg-bilgi',
  notr: 'bg-slate-400',
  vurgu: 'bg-vurgu',
}

const BILDIRIM_SIMGELERI: Record<RozetTonu, typeof Info> = { basari: CheckCircle2, uyari: AlertTriangle, hata: XCircle, bilgi: Info, notr: Info, vurgu: Info }

export function Rozet({ ton = 'notr', nokta = false, children }: { ton?: RozetTonu; nokta?: boolean; children: ReactNode }) {
  return (
    <span className={`rozet ${TONLAR[ton]}`}>
      {nokta && <span className={`h-1.5 w-1.5 rounded-full ${NOKTALAR[ton]}`} aria-hidden="true" />}
      {children}
    </span>
  )
}

/**
 * Segment kontrolü (T-39 mavisi) — açık gri ray, beyaz aktif pil, mavi yazı. Süzgeç ve sekme seçicilerinde tek görsel dil.
 * kip: 'suzgec' → role=group + aria-pressed; 'sekme' → role=tablist + aria-selected (içerik değiştiren sekmeler için).
 */
export function Segment<T extends string>({ secenekler, deger, sec, etiket, adlandir, kip = 'suzgec' }: {
  secenekler: readonly T[]
  deger: T
  sec: (s: T) => void
  etiket: string
  adlandir: (s: T) => ReactNode
  kip?: 'suzgec' | 'sekme'
}) {
  const sekme = kip === 'sekme'
  return (
    <div className="inline-flex gap-0.5 rounded-full bg-slate-100 p-0.5" role={sekme ? 'tablist' : 'group'} aria-label={etiket}>
      {secenekler.map((s) => {
        const aktif = deger === s
        return (
          <button
            key={s || 'bos'}
            type="button"
            role={sekme ? 'tab' : undefined}
            aria-selected={sekme ? aktif : undefined}
            aria-pressed={sekme ? undefined : aktif}
            onClick={() => sec(s)}
            className={`rounded-full px-3.5 py-1 text-xs font-medium transition-colors ${aktif ? 'bg-white text-ana shadow-sm' : 'text-slate-500 hover:text-slate-800'}`}
          >
            {adlandir(s)}
          </button>
        )
      })}
    </div>
  )
}

export function BolumBasligi({ children, sag }: { children: ReactNode; sag?: ReactNode }) {
  return (
    <div className="mb-3 flex items-center justify-between gap-3">
      <h2 className="text-sm font-semibold text-slate-900">{children}</h2>
      {sag}
    </div>
  )
}

export function SayfaBasligi({ baslik, altBaslik, ustBaslik, sag }: { baslik: ReactNode; altBaslik?: ReactNode; ustBaslik?: ReactNode; sag?: ReactNode }) {
  return (
    <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        {ustBaslik && <div className="mb-1 text-[13px] text-slate-500">{ustBaslik}</div>}
        <h1 className="text-[1.75rem] font-semibold leading-tight text-slate-900">{baslik}</h1>
        {altBaslik && <p className="mt-1.5 text-sm text-slate-500">{altBaslik}</p>}
      </div>
      {sag && <div className="flex shrink-0 items-center gap-2">{sag}</div>}
    </div>
  )
}

export function Bildirim({ ton, children }: { ton: RozetTonu; children: ReactNode }) {
  const Simge = BILDIRIM_SIMGELERI[ton]
  return (
    <div role="status" className={`flex items-start gap-2.5 rounded-xl px-4 py-3 text-sm ${TONLAR[ton]}`}>
      <Simge className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
      <div className="min-w-0 flex-1">{children}</div>
    </div>
  )
}

export function Yukleniyor({ metin }: { metin: string }) {
  return (
    <div className="flex items-center gap-2 text-sm text-slate-500" role="status">
      <span className="inline-block h-2 w-2 animate-pulse rounded-full bg-vurgu" />
      {metin}
    </div>
  )
}
