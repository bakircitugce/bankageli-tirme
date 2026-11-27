/**
 * Belge istekleri (T-4): mükellefe e-fatura / e-arşiv yükleme (tek XML ya da ZIP paketi, ham bayt), özet liste, tek belge
 * (tam içerik), sayılar. Tutarlar sunucudan metin gelir ("15432.00"); float'a çevrilmez (bicim/tutar.ts).
 */
import { adres, istek } from './istemci'

export type BelgeTuru = 'efatura' | 'earsiv'
export type Yon = 'gelen' | 'giden'

export interface Taraf {
  kimlik: string
  kimlik_turu: 'vkn' | 'tckn' | null
  unvan: string
  vergi_dairesi: string
  il: string
  ilce: string
  adres: string
}

export interface Kalem {
  sira: string
  ad: string
  aciklama: string
  miktar: string
  birim: string
  birim_adi: string
  birim_fiyat: string
  iskonto: string
  tutar: string
  kdv_orani: string | null
  kdv_tutari: string
  diger_vergi: string
  tevkifat_orani: string | null
  satici_kodu: string
}

export interface Vergi {
  tur_kodu: string
  ad: string
  oran: string | null
  matrah: string
  tutar: string
  istisna_kodu: string
  istisna_nedeni: string
}

export interface Tevkifat {
  kod: string
  ad: string
  oran: string | null
  matrah: string
  tutar: string
}

export interface Toplamlar {
  mal_hizmet: string
  iskonto: string
  ek_ucret: string
  vergiler_haric: string
  vergi: string
  kdv: string
  vergiler_dahil: string
  tevkifat: string
  yuvarlama: string
  odenecek: string
}

export interface Odeme {
  yontem_kodu: string
  yontem: string
  vade: string
  iban: string
  aciklama: string
}

export interface BelgeUyarisi {
  kod: string
  seviye: 'hata' | 'uyari' | 'bilgi'
  ayrinti: Record<string, unknown>
}

export interface Fatura {
  belge_turu: BelgeTuru
  profil: string
  tur: string
  ettn: string
  numara: string
  tarih: string
  saat: string
  para_birimi: string
  satici: Taraf
  alici: Taraf
  kalemler: Kalem[]
  vergiler: Vergi[]
  tevkifatlar: Tevkifat[]
  toplamlar: Toplamlar
  odeme: Odeme | null
  notlar: string[]
  kaynak_dosya: string
  uyarilar: BelgeUyarisi[]
  tutarli: boolean
  kur?: Kur | null // T-16: dövizli faturada faturanın kuru (T-16 öncesi okunan belgede alan yok)
  iade_referanslari?: { numara: string; tarih: string }[] // T-23: iade faturasında iade edilen fatura
}

/** Belge düzeyi kur (UBL PricingExchangeRate): 1 kaynak para = oran hedef para; oran metin */
export interface Kur {
  kaynak_para: string
  hedef_para: string
  oran: string
  tarih: string
}

export interface BelgeOzeti {
  id: string
  tur: BelgeTuru
  yon: Yon
  ettn: string
  numara: string
  fatura_turu: string
  tarih: string
  karsi_taraf_kimlik: string
  karsi_taraf_unvan: string
  para_birimi: string
  odenecek: string
  kdv: string
  tutarli: boolean
  uyari_sayisi: number
  kaynak_dosya: string
  yuklendi: string
}

export interface Belge extends BelgeOzeti {
  icerik: Fatura
  gib_gorunumu?: boolean // T-51 (K-84): faturanın kendi görünümü var mı — yalnız isleme_merkezi açıkken
}

export interface YuklemeSonucu {
  okunan: number
  eklenen: number
  mukerrer: number
  hatali: number
  atlanan: number
  belgeler: { id: string; numara: string; yon: Yon; tur: BelgeTuru; tarih: string; odenecek: string; tutarli: boolean; uyari_sayisi: number }[]
  hatalar: { dosya: string; kod: string; mesaj: string }[]
  atlananlar: string[]
}

export interface BelgeSayilari {
  toplam: number
  gelen: number
  giden: number
  tutarsiz: number
  gelen_tutar: string
  giden_tutar: string
}

export const belgeYukle = (mukellefId: string, dosya: File) =>
  istek<YuklemeSonucu>(`/api/mukellefler/${mukellefId}/belgeler`, { yontem: 'POST', hamGovde: dosya, dosyaAdi: dosya.name, zamanAsimiMs: 300_000 })

export const belgeListesi = (mukellefId: string, sorgu: { yon?: Yon; tur?: BelgeTuru } = {}) => {
  const temiz: Record<string, string> = {}
  if (sorgu.yon) temiz.yon = sorgu.yon
  if (sorgu.tur) temiz.tur = sorgu.tur
  return istek<{ belgeler: BelgeOzeti[] }>(adres(`/api/mukellefler/${mukellefId}/belgeler`, temiz)).then((c) => c.belgeler)
}

export const belgeGetir = (mukellefId: string, belgeId: string) => istek<Belge>(`/api/mukellefler/${mukellefId}/belgeler/${belgeId}`)
/** T-51 (K-84): GİB görünümü sayfasının adresi — çerçevede açılır (sayfanın kendi içerik güvenlik kuralı; istek değil, gezinme) */
export const gibGorunumuAdresi = (mukellefId: string, belgeId: string) => `/api/mukellefler/${mukellefId}/belgeler/${belgeId}/gib-gorunumu`
export const belgeSayilari = (mukellefId: string) => istek<BelgeSayilari>(`/api/mukellefler/${mukellefId}/belgeler/ozet`)
