/**
 * Bildirim zili (T-55; K-86; yalnız ozellikler.pano açıkken): büronun şu an dikkat isteyen durumları — onay bekleyen, mizanı eski /
 * yok mükellef sayısı, lisansın bitmesine kalan gün, yedek uyarıları (yalnız yöneticiye). Saklanmaz, "okundu" yok: durum düzelince
 * sunucu göndermez.
 */
import { istek } from './istemci'
import type { YedekUyarisi } from './yedekler'

export type Bildirim =
  | { tur: 'onay_bekleyen'; sayi: number }
  | { tur: 'mizan_eski'; sayi: number }
  | { tur: 'mizan_yok'; sayi: number }
  | { tur: 'lisans_bitiyor'; kalan_gun: number }
  | { tur: 'yedek'; uyarilar: YedekUyarisi[] }

export const bildirimler = () => istek<{ bildirimler: Bildirim[] }>('/api/bildirimler')
