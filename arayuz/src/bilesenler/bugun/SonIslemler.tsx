/**
 * Bugün panosunun son işlemleri (T-54; K-86): büronun son 30 günündeki en yeni 8 iş (sunucu seçer) — ne yapıldı (sözlükten), hangi
 * mükellef (basınca mükellef sayfası), ayrıntı (kayıtta belgenin açıklaması defter görünümleriyle aynı; ekstrede banka), ne zaman
 * (sunucunun saatine göre "2 dk önce"; bir haftadan eskisi tarih) ve kim (tutuluyorsa — fatura, ekstre, banka fişi, mizan, defter
 * yükleyeni tutulmuyor, yazılmaz). Liste boşsa "Son 30 günde işlem yok".
 */
import {
  BookOpen, Check, CheckCheck, FileOutput, FileSpreadsheet, Landmark, Pencil, Receipt, RotateCcw, Upload, X, type LucideIcon,
} from 'lucide-react'
import { Link } from 'react-router'
import type { IslemTuru, SonIslem } from '../../api/pano'
import { tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { goreliZaman } from '../../pano/kurallar'
import { BolumBasligi } from '../ortak'
import { fisAciklamasi } from '../rapor/fisAciklamasi'

const GUN = 30 // sunucunun baktığı süre (pano/son_islemler.py GUN)

const SIMGELER: Record<IslemTuru, { Simge: LucideIcon; renk: string }> = {
  kayit_onay: { Simge: Check, renk: 'text-basari' },
  kayit_duzeltme: { Simge: Pencil, renk: 'text-basari' },
  ters_kayit: { Simge: RotateCcw, renk: 'text-uyari' },
  fatura_yukleme: { Simge: Upload, renk: 'text-ana' },
  ekstre_yukleme: { Simge: Landmark, renk: 'text-ana' },
  z_yukleme: { Simge: Receipt, renk: 'text-ana' },
  banka_fisi: { Simge: Landmark, renk: 'text-slate-500' },
  luca_hazir: { Simge: FileOutput, renk: 'text-slate-500' },
  luca_aktarildi: { Simge: CheckCheck, renk: 'text-basari' },
  luca_iptal: { Simge: X, renk: 'text-slate-400' },
  mizan_yukleme: { Simge: FileSpreadsheet, renk: 'text-ana' },
  defter_yukleme: { Simge: BookOpen, renk: 'text-ana' },
}

export default function SonIslemler({ islemler, simdi }: { islemler: SonIslem[]; simdi: string }) {
  const { t, dil } = useCeviri()

  function zamanMetni(zaman: string): string {
    const z = goreliZaman(zaman, simdi)
    if (z.tur === 'az') return t('pano.zaman.az')
    if (z.tur === 'tarih') return tarihYaz(z.gun, dil)
    return t(`pano.zaman.${z.tur}`, { sayi: z.sayi })
  }

  function ayrinti(i: SonIslem): string {
    if (i.belge) return fisAciklamasi({ tur: 'olagan', belge_turu: i.belge.tur, yon: i.belge.yon, numara: i.belge.numara, karsi_taraf: i.belge.karsi_taraf }, t)
    return i.ayrinti ?? ''
  }

  return (
    <section className="kart p-6">
      <BolumBasligi sag={<span className="text-xs text-slate-400">{t('pano.son.kapsam', { gun: GUN })}</span>}>{t('pano.son.baslik')}</BolumBasligi>
      {islemler.length === 0 ? <p className="text-sm text-slate-500">{t('pano.son.bos', { gun: GUN })}</p> : (
        <ul className="divide-y divide-slate-100">
          {islemler.map((i) => {
            const { Simge, renk } = SIMGELER[i.tur]
            const detay = ayrinti(i)
            return (
              <li key={`${i.tur}-${i.zaman}-${i.mukellef_id}`} className="flex gap-3 py-2.5">
                <span className={`mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-slate-50 ${renk}`} aria-hidden="true">
                  <Simge className="h-4 w-4" />
                </span>
                <div className="min-w-0 flex-1 text-sm">
                  <div className="text-slate-800">
                    {t(`pano.islem.${i.tur}`, { sayi: i.sayi ?? '' })}
                    {' · '}
                    <Link to={`/mukellefler/${i.mukellef_id}`} className="font-medium hover:underline">{i.mukellef}</Link>
                  </div>
                  {detay && <div className="truncate text-xs text-slate-500">{detay}</div>}
                  <div className="text-xs text-slate-400">{zamanMetni(i.zaman)}{i.kim && ` · ${i.kim}`}</div>
                </div>
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
