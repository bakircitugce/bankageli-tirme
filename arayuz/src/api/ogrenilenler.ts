/**
 * Öğrenilenler ekranı (T-35 deneme; bayrak ogrenilenler): programın müşavirin kararlarından ve geçmiş defterden öğrendikleri, mükellef
 * başına. Her bölüm yalnız kendi özelliği açıkken gelir (sunucu yazmaz). Kayıt kuralları kendi isteğiyle (oneriler.ts).
 */
import { istek } from './istemci'

export type TevkifatKaynagi = 'ad' | 'defter' | 'onay'
export type TevkifatRolu = 'kesinti' | 'sorumlu' | 'matrah' | 'satis' | 'hesaplanan' | 'izleme_alacak' | 'izleme_borc'

export interface CariEslemesi {
  karsi_taraf_kimlik: string
  karsi_taraf_unvan: string | null
  kok: '120' | '320'
  hesap_kodu: string
  hesap_adi: string
  kaynak: 'onay' | 'duzeltme'
  guncellendi: string
}

export interface TevkifatSatiri {
  rol: TevkifatRolu
  anahtar: string // kesinti, satış, hesaplanan: tevkifat oranı (%; 50 = 5/10) · sorumlu: KDV oranı · matrah: tevkifat kodu
  etiket: string // matrahta tevkifat kodunun adı
  hesap_kodu: string
  hesap_adi: string
  kaynak: TevkifatKaynagi
  ikili: boolean
}

export interface VergiSatiri { tur: string; tur_adi: string; hesap_kodu: string; hesap_adi: string; ana: boolean; kaynak: string }
export interface BankaKalibi { metin: string; hesap_kodu: string; hesap_adi: string }

export interface Ogrenilenler {
  cariler?: CariEslemesi[]
  tevkifat?: TevkifatSatiri[]
  vergi?: VergiSatiri[]
  banka?: { kararlar: BankaKalibi[]; karar_sayisi: number; defter_kalibi: number }
}

export const ogrenilenler = (mukellefId: string) => istek<Ogrenilenler>(`/api/mukellefler/${mukellefId}/ogrenilenler`)
