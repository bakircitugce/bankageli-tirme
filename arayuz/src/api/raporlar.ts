/**
 * Defter görünümü istekleri (T-19): onaylanan kayıtlardan yevmiye, mizan ve muavin. Dönem isteğe bağlı (bas, bit: YYYY-AA-GG). Sunucu
 * toplamları iki yoldan doğrular; tutmazsa rapor gelmez (hata.rapor_dogrulanamadi). Tutarlar metin ("12860.00"); biçimleme ekranda.
 */
import { adres, istek } from './istemci'

export interface Donem {
  bas?: string
  bit?: string
}

interface Ortak {
  bas: string | null
  bit: string | null
  tarihsiz: number
}

export interface DefterSatiri {
  hesap_kodu: string
  hesap_adi: string
  aciklama: string
  borc: string
  alacak: string
}

export interface FisBilgisi {
  kayit_id: string
  fis_tarihi: string
  tur: 'olagan' | 'ters'
  belge_turu: 'efatura' | 'earsiv' | 'z_raporu' | 'banka' // T-9 c: banka günü fişi
  yon: 'gelen' | 'giden'
  numara: string
  karsi_taraf: string
}

export interface YevmiyeMaddesi extends FisBilgisi {
  madde: number
  durum: 'gecerli' | 'ters_cevrildi'
  borc: string
  alacak: string
  satirlar: DefterSatiri[]
}

export interface Yevmiye extends Ortak {
  maddeler: YevmiyeMaddesi[]
  toplam_borc: string
  toplam_alacak: string
  dengeli: boolean
}

export interface MizanSatiri {
  kod: string
  ad: string
  kademe: number
  yaprak: boolean
  borc: string
  alacak: string
  borc_bakiye: string
  alacak_bakiye: string
}

export interface Mizan extends Ortak {
  satirlar: MizanSatiri[]
  toplam_borc: string
  toplam_alacak: string
  dengeli: boolean
}

export interface MuavinSatiri extends FisBilgisi {
  madde: number | null
  hesap_kodu: string
  aciklama: string
  borc: string
  alacak: string
  bakiye: string
}

export interface Muavin extends Ortak {
  hesap: string
  ad: string
  devir_borc: string
  devir_alacak: string
  devir_bakiye: string
  satirlar: MuavinSatiri[]
  toplam_borc: string
  toplam_alacak: string
  kapanis_bakiye: string
}

export interface GelirSatiri {
  anahtar: string // sözlükte rapor.gelir.<anahtar>
  tur: 'bolum' | 'ara_toplam' | 'sonuc'
  isaret?: number // bölümde +1 gelir / −1 gider (etikette "(−)")
  tutar: string
}

export interface GelirTablosu extends Ortak {
  satirlar: GelirSatiri[]
  donem_net_kari: string
  toplam_6xx: string
  kar: boolean
}

export interface BilancoSatiri {
  anahtar: string // sözlükte rapor.bilanco.<anahtar>
  tutar: string
}

export interface Bilanco {
  mizan_yok: boolean // yüklü mizan yoksa bilanço üretilmez (sahte bilanço yok)
  aktif?: BilancoSatiri[]
  pasif?: BilancoSatiri[]
  toplam_aktif?: string
  toplam_pasif?: string
  dengeli?: boolean
  fark?: string
}

const yol = (mukellefId: string, ad: string) => `/api/mukellefler/${mukellefId}/raporlar/${ad}`
const sorgu = (d: Donem, ek: Record<string, string> = {}) =>
  Object.fromEntries(Object.entries({ ...d, ...ek }).filter(([, v]) => typeof v === 'string' && v !== '')) as Record<string, string>

export const yevmiyeGetir = (mukellefId: string, d: Donem) => istek<Yevmiye>(adres(yol(mukellefId, 'yevmiye'), sorgu(d)))
export const mizanGetir = (mukellefId: string, d: Donem) => istek<Mizan>(adres(yol(mukellefId, 'mizan'), sorgu(d)))
export const muavinGetir = (mukellefId: string, hesap: string, d: Donem) => istek<Muavin>(adres(yol(mukellefId, 'muavin'), sorgu(d, { hesap })))
export const gelirTablosuGetir = (mukellefId: string, d: Donem) => istek<GelirTablosu>(adres(yol(mukellefId, 'gelir-tablosu'), sorgu(d)))
// Bilanço yüklü mizan snapshot'ıdır — dönem süzgeci yok (canlı değil).
export const bilancoGetir = (mukellefId: string) => istek<Bilanco>(yol(mukellefId, 'bilanco'))
