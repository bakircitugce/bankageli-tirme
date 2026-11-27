/**
 * Dönem istekleri (T-17, dönem kilidi). Kapanmış ay = KDV'si beyan edilmiş son ay ("2026-10"; o ay ve öncesi kapalı). Kapatırken
 * o aylara düşen onay bekleyen belge varsa sunucu 409 donemde_bekleyen_var (sayısıyla) döner; ekran sorar, onaylanırsa
 * bekleyenle=true ile yeniden gönderir. Açma yalnız yöneticinin, gerekçeyle, yalnız son kapanan ay.
 */
import { istek } from './istemci'

export interface DonemOlayi {
  islem: 'kapat' | 'ac'
  onceki_ay: string | null
  yeni_ay: string | null
  kim: string
  gerekce: string
  zaman: string
}

export interface DonemDurumu {
  kapanmis_ay: string | null
  olaylar: DonemOlayi[]
  kapali_ayda_bekleyen: number
  ters_kayit: number
  kdv_duzeltmesi: number
}

export const donemGetir = (mukellefId: string) => istek<DonemDurumu>(`/api/mukellefler/${mukellefId}/donem`)
export const donemKapat = (mukellefId: string, ay: string, bekleyenle = false) =>
  istek<DonemDurumu>(`/api/mukellefler/${mukellefId}/donem/kapat`, { yontem: 'POST', govde: { ay, bekleyenle } })
export const donemAc = (mukellefId: string, gerekce: string) =>
  istek<DonemDurumu>(`/api/mukellefler/${mukellefId}/donem/ac`, { yontem: 'POST', govde: { gerekce } })
