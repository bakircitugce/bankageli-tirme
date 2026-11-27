/**
 * Z raporu kontrolleri (iş listesi 6) — sunucunun kontrol listesi (zraporu/dogrulama.py) okunur metne: başlık sözlükten
 * (zraporu.kontrol.*), tutmayan kontrolün ayrıntısı tutarlar ekran dilinde (zraporu.ayrinti.*). Geçti · uyarı · hata simgesiyle.
 */
import { AlertTriangle, CheckCircle2, XCircle } from 'lucide-react'
import type { ZKontrol } from '../../api/zraporlari'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import type { Anahtar } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'

const BILINEN = ['zorunlu', 'kdv_orani', 'dagilim_toplami', 'kdv_toplami', 'odeme_toplami', 'vkn', 'tarih', 'kumulatif', 'mukerrer_z', 'tek_rapor']
const ALAN_ADLARI: Record<string, Anahtar> = { odemeler: 'zraporu.odemeBaslik', kdv_dagilimi: 'zraporu.kdvBaslik' }

export default function ZKontrolleri({ kontroller }: { kontroller: ZKontrol[] }) {
  const { t, dil } = useCeviri()
  const tutar = (deger: unknown) => (typeof deger === 'string' ? tutarYaz(deger, dil) : String(deger ?? ''))

  function ayrinti(k: ZKontrol): string {
    const a = k.ayrinti
    if (k.sonuc === 'gecti') return ''
    switch (k.kod) {
      case 'zorunlu':
        return t('zraporu.ayrinti.zorunlu', { alanlar: (a.alanlar as string[]).map((ad) => t(ALAN_ADLARI[ad] ?? (`zraporu.alan.${ad}` as Anahtar))).join(', ') })
      case 'kdv_orani':
        return t('zraporu.ayrinti.kdv_orani', { kdv: tutar(a.kdv), beklenen: tutar(a.beklenen) })
      case 'dagilim_toplami':
        return t('zraporu.ayrinti.dagilim_toplami', { dagilim: tutar(a.dagilim), toplam: tutar(a.toplam) })
      case 'kdv_toplami':
        return t('zraporu.ayrinti.kdv_toplami', { dagilim: tutar(a.dagilim), topkdv: tutar(a.topkdv) })
      case 'odeme_toplami':
        return t('zraporu.ayrinti.odeme_toplami', { odemeler: tutar(a.odemeler), toplam: tutar(a.toplam) })
      case 'vkn':
        return t(`zraporu.ayrinti.vkn_${String(a.neden)}` as Anahtar, { vkn: String(a.vkn ?? '') })
      case 'tarih':
        return t('zraporu.ayrinti.tarih', { tarih: tarihYaz(String(a.tarih), dil) })
      case 'kumulatif':
        return t(`zraporu.ayrinti.kumulatif_${String(a.neden)}` as Anahtar, {
          beklenen: tutar(a.beklenen), okunan: tutar(a.okunan), onceki_z: String(a.onceki_z ?? ''), atlanan: String(a.atlanan ?? ''),
        })
      case 'mukerrer_z':
        return t('zraporu.ayrinti.mukerrer_z', { z_no: String(a.z_no ?? '') })
      case 'tek_rapor':  // T-21 c (3)
        return t('zraporu.ayrinti.tek_rapor')
      default:
        return ''
    }
  }

  return (
    <ul className="flex flex-col gap-1.5 text-sm" aria-label={t('zraporu.kontrolBaslik')}>
      {kontroller.map((k, sira) => {
        const Simge = k.sonuc === 'gecti' ? CheckCircle2 : k.sonuc === 'uyari' ? AlertTriangle : XCircle
        const renk = k.sonuc === 'gecti' ? 'text-emerald-600' : k.sonuc === 'uyari' ? 'text-amber-600' : 'text-rose-600'
        const baslik = BILINEN.includes(k.kod) ? t(`zraporu.kontrol.${k.kod}` as Anahtar, { oran: String(k.ayrinti.oran ?? '') }) : t('zraporu.kontrol.bilinmeyen')
        const metin = ayrinti(k)
        return (
          <li key={`${k.kod}-${sira}`} className="flex items-start gap-2" data-sonuc={k.sonuc}>
            <Simge className={`mt-0.5 h-4 w-4 shrink-0 ${renk}`} aria-label={t(`oneri.sonuc.${k.sonuc}`)} />
            <span>
              <span className="text-slate-800">{baslik}</span>
              {metin && <span className="text-slate-500"> — {metin}</span>}
            </span>
          </li>
        )
      })}
    </ul>
  )
}
