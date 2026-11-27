/**
 * Bugün panosunun dönem seçimi (T-54): son 7 / 30 / 90 gün, varsayılan 30. Seçim bu tarayıcıda hatırlanır — yalnız kolaylık:
 * depolama kapalıysa (gizli pencere) her açılışta 30.
 */
import { PANO_GUNLERI, type PanoGunu } from '../api/pano'

export const VARSAYILAN_GUN: PanoGunu = 30
const ANAHTAR = 'constat.panoDonemi'

export function gunMu(deger: number): deger is PanoGunu {
  return (PANO_GUNLERI as readonly number[]).includes(deger)
}

export function kayitliGun(): PanoGunu {
  try {
    const deger = Number(localStorage.getItem(ANAHTAR))
    return gunMu(deger) ? deger : VARSAYILAN_GUN
  } catch {
    return VARSAYILAN_GUN
  }
}

export function gunuKaydet(gun: PanoGunu): void {
  try {
    localStorage.setItem(ANAHTAR, String(gun))
  } catch {
    // depolama kapalı: seçim bu açılışta geçerli, hatırlanmaz
  }
}
