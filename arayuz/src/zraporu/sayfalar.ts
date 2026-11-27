/**
 * Çok sayfalı PDF yüklemesinin özeti (T-21 c, saf kurallar): PDF'in her sayfası ayrı Z raporudur; sunucu sayfa sayfa sonuç döner.
 * Buradan bildirimin sayıları ve tonu çıkar: hepsi tutarlıysa başarı; eksik, tutmayan ya da daha önce yüklendiği için atlanan sayfa
 * varsa uyarı (müşavir bakmalı). Kırılırsa: 30 sayfalık yüklemede kaç Z raporunun elle bakılmayı beklediği söylenmez.
 */
import type { ZSayfaSonucu } from '../api/zraporlari'

export interface SayfaOzeti {
  sayfa: number
  tutarli: number
  eksik: number
  tutmuyor: number
  mukerrer: number
}

export function sayfaOzeti(sayfalar: ZSayfaSonucu[]): SayfaOzeti {
  const eklenen = (durum: string) => sayfalar.filter((s) => s.sonuc === 'eklendi' && s.durum === durum).length
  return {
    sayfa: sayfalar.length,
    tutarli: eklenen('tutarli'),
    eksik: eklenen('eksik'),
    tutmuyor: eklenen('tutmuyor'),
    mukerrer: sayfalar.filter((s) => s.sonuc === 'mukerrer').length,
  }
}

export const ozetTonu = (o: SayfaOzeti): 'basari' | 'uyari' => (o.eksik + o.tutmuyor + o.mukerrer === 0 ? 'basari' : 'uyari')
