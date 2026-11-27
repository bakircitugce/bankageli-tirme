/** NACE araması (T-3): GET /api/nace?ara=… — liste yüklü değilse `yuklu: false`, ekran bunu söyler. */
import { adres, istek } from './istemci'

export interface NaceKodu {
  kod: string
  tanim: string
  meslek_kodu: string | null
  meslek_tanim: string | null
  sektor_kodu: string | null
  sektor_tanim: string | null
}

export const naceAra = (ara: string, adet = 8) => istek<{ yuklu: boolean; kodlar: NaceKodu[] }>(adres('/api/nace', { ara, adet }))
