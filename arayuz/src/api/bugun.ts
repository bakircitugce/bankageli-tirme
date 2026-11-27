/**
 * Bugün sayfasının yapılacaklar listesi (T-34 deneme; bayrak bugun_yapilacaklar): mükellef başına onay bekleyen belge, kararı bekleyen
 * banka hareketi, Luca'ya aktarılmayı bekleyen kayıt, mizanı yok / eski. Özelliği kapalı türün alanı gelmez (sunucu yazmaz).
 */
import { istek } from './istemci'

export type MizanDurumu = 'yok' | 'eski' | 'guncel'

export interface YapilacakSatiri {
  id: string
  unvan: string
  onay?: number
  banka?: number
  aktarim?: number
  mizan?: MizanDurumu
}

export interface Yapilacaklar {
  mukellefler: YapilacakSatiri[]
  isi_olmayan: number
}

export const yapilacaklar = () => istek<Yapilacaklar>('/api/bugun')
