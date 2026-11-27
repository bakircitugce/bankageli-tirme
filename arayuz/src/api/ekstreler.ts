/**
 * Banka ekstresi istekleri (T-5). Yükleme ham bayt (Excel / CSV / MT940; ad X-Dosya-Adi), isteğe bağlı hesap kodu; sonuç sayılarla
 * (ekstre ve hareket: eklenen / zaten vardı). Ekstre özeti: hesap kimliği, 102 hesabı ve eşleşme yolu, dönem, açılış/kapanış,
 * uyarılar (kodlu; ekran sözlükten). Tutarlar metin ("12860.00"); biçimleme ekranda.
 */
import { adres, istek } from './istemci'

export interface EkstreUyarisi {
  kod: string
  seviye: 'hata' | 'uyari' | 'bilgi'
  ayrinti: Record<string, unknown>
}

export type EslesmeYolu = '' | 'iban' | 'iban_maskeli' | 'banka' | 'elle'

export interface EkstreOzeti {
  id: string
  hesap_kodu: string
  hesap_adi: string
  eslesme_yolu: EslesmeYolu
  banka: string
  iban: string
  hesap_no: string
  para_birimi: string
  donem_basi: string
  donem_sonu: string
  acilis: string | null
  kapanis: string | null
  hareket_sayisi: number
  borc_toplami: string
  alacak_toplami: string
  tutarli: boolean
  uyarilar: EkstreUyarisi[]
  okuyucu: string
  bicim: string
  kaynak_dosya: string
  yuklendi: string
}

export interface EkstreHareketi {
  id: string
  sira: number
  islem_tarihi: string
  valor: string | null
  aciklama: string
  referans: string
  tutar: string
  bakiye: string | null
  eslesme_durumu: 'bekliyor' | 'eslesti' | 'elle' | 'yok'
}

export interface Ekstre extends EkstreOzeti {
  hareketler: EkstreHareketi[]
}

export interface EkstreYuklemeSonucu {
  okunan: number
  eklenen: number
  mukerrer: number
  hareket_eklenen: number
  hareket_mukerrer: number
  ekstreler: EkstreOzeti[]
}

export interface EkstreSayilari {
  toplam: number
  hesap: number
  eslesmemis: number
  tutarsiz: number
  hareket: number
  ilk_gun: string | null
  son_gun: string | null
}

export const ekstreYukle = (mukellefId: string, dosya: File, hesapKodu?: string) =>
  istek<EkstreYuklemeSonucu>(adres(`/api/mukellefler/${mukellefId}/ekstreler`, hesapKodu ? { hesap_kodu: hesapKodu } : {}), {
    yontem: 'POST', hamGovde: dosya, dosyaAdi: dosya.name, zamanAsimiMs: 300_000,
  })
export const ekstreListesi = (mukellefId: string) => istek<{ ekstreler: EkstreOzeti[] }>(`/api/mukellefler/${mukellefId}/ekstreler`).then((c) => c.ekstreler)
export const ekstreGetir = (mukellefId: string, ekstreId: string) => istek<Ekstre>(`/api/mukellefler/${mukellefId}/ekstreler/${ekstreId}`)
export const ekstreSayilari = (mukellefId: string) => istek<EkstreSayilari>(`/api/mukellefler/${mukellefId}/ekstreler/ozet`)
export const ekstreHesapAta = (mukellefId: string, ekstreId: string, hesapKodu: string) =>
  istek<EkstreOzeti>(`/api/mukellefler/${mukellefId}/ekstreler/${ekstreId}/hesap`, { yontem: 'POST', govde: { hesap_kodu: hesapKodu } })
