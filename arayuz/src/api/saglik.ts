/** GET /api/saglik — sunucu ve veritabanı ayakta mı; şema ve arka uç sürümü. */
import { istek } from './istemci'

export interface Saglik {
  durum: 'ok'
  veritabani: 'ok'
  sema: number
  surum: string
}

export function saglikAl(): Promise<Saglik> {
  return istek<Saglik>('/api/saglik')
}
