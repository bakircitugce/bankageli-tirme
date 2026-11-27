/**
 * Bugün panosu isteği (T-54; K-86; yalnız ozellikler.pano açıkken): dönemin (son 7 / 30 / 90 gün, bugün dahil) ve önceki dönemin
 * akış sayıları — işlenen fatura, onaylanan fiş; değişim tam sayı yüzde, önceki dönemde yoksa null —, anlık onay bekleyen ve kontrol
 * gerekli, sıradaki belge (onay kuyruğunun ilk öğesi), son işlemler. Özelliği kapalı kartın alanı gelmez. "simdi" sunucunun saati:
 * "2 dk önce" ona göre yazılır. Tutarlar metin.
 */
import { adres, istek } from './istemci'
import type { GuvenSeviyesi, OneriSatiri } from './oneriler'
import type { FisBilgisi } from './raporlar'

export const PANO_GUNLERI = [7, 30, 90] as const
export type PanoGunu = (typeof PANO_GUNLERI)[number]

export interface Akis {
  sayi: number
  onceki: number
  degisim: number | null
}

export interface PanoKartlari {
  islenen_fatura?: Akis
  onaylanan_fis?: Akis
  onay_bekleyen?: number
  kontrol_gerekli?: number
}

export interface SiradakiBelge {
  id: string
  mukellef_id: string
  mukellef_unvan: string
  belge_id: string
  tur: FisBilgisi['belge_turu']
  yon: FisBilgisi['yon']
  numara: string
  tarih: string
  karsi_taraf_unvan: string
  odenecek: string
  para_birimi: string
  kdv: string
  vade: string | null
  seviye: GuvenSeviyesi
  satirlar: OneriSatiri[]
}

export type IslemTuru =
  | 'kayit_onay' | 'kayit_duzeltme' | 'ters_kayit' | 'fatura_yukleme' | 'ekstre_yukleme' | 'z_yukleme' | 'banka_fisi'
  | 'luca_hazir' | 'luca_aktarildi' | 'luca_iptal' | 'mizan_yukleme' | 'defter_yukleme'

export interface SonIslem {
  tur: IslemTuru
  zaman: string
  kim: string
  mukellef_id: string
  mukellef: string
  sayi: number | null
  ayrinti?: string
  belge?: { tur: FisBilgisi['belge_turu']; yon: FisBilgisi['yon']; numara: string; karsi_taraf: string; tarih: string } // kayıt işlerinde
}

export interface Pano {
  gun: PanoGunu
  bas: string
  bit: string
  simdi: string
  kartlar: PanoKartlari
  sonraki?: SiradakiBelge | null
  son_islemler: SonIslem[]
}

export const panoGetir = (gun: PanoGunu) => istek<Pano>(adres('/api/pano', { gun }))
