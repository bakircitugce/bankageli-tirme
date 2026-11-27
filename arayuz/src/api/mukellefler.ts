/** Mükellef kartı istekleri (T-3) ve türleri. Tutarlar sunucudan metin gelir ("1234.56"), float'a çevrilmez (bicim/tutar.ts). */
import { adres, istek } from './istemci'

export interface Etiket {
  nace_kodu: string | null
  nace_tanim: string | null
  meslek_kodu: string | null
  meslek_tanim: string | null
  sektor_kodu: string | null
  sektor_tanim: string | null
}

export interface Arac {
  id: string
  plaka: string
  tur: 'binek' | 'ticari'
  aciklama: string
}

export interface Mukellef {
  id: string
  unvan: string
  vkn: string
  nace_kodu: string | null
  defter_tipi: 'bilanco' | 'isletme' | 'serbest_meslek' | null
  program: string
  notlar: string
  duzen_var: boolean
  duzen_yuklendi: string | null
  kayit_sayisi: number | null
  tutuyor: boolean | null
  maliyet_secenegi: string | null
  arac_sayisi: number
  etiket: Etiket
  kimlik_turu: 'vkn' | 'tckn' | null
  araclar?: Arac[]
  yan_nace_kodlari?: string[] // T-28: yalnız ozellikler.sektor_siniflandirma açıkken
  yan_etiketler?: Etiket[]
}

export interface YeniMukellef {
  unvan: string
  vkn: string
  nace_kodu?: string
  defter_tipi?: string
  program?: string
}

export interface Bulgu {
  kod: string
  seviye: 'hata' | 'uyari' | 'bilgi'
  hesap: string | null
  aciklama: string
  ayrinti: Record<string, unknown>
}

export interface BankaHesabi {
  kod: string
  ad: string
  banka: string | null
  iban: string | null
  iban_maskeli: boolean | null
  borc_bakiyesi: string
  alacak_bakiyesi: string
}

export interface Cozum {
  isletme: string
  donem: string
  kayit_sayisi: number
  yaprak_sayisi: number
  kademeler: Record<string, number>
  toplamlar: { borc: string; alacak: string; fark: string; tutuyor: boolean; yollar_tutarli: boolean; yalniz_bakiyeli?: boolean }
  cari_gruplama: Record<string, { gruplama: 'harf' | 'duz'; grup_sayisi: number; cari_sayisi: number }>
  maliyet_secenegi: '7A' | '7B' | 'karisik' | 'yok'
  bankalar: BankaHesabi[]
  bulgular: Bulgu[]
  bulgu_sayilari: Record<string, number>
  defterden?: { hesap: number; kokler: Record<string, number> } // T-24: plan geçmiş defterle tamamlandıysa (ozellikler.hesap_plani_defterden)
}

export interface Duzen {
  kaynak_dosya: string
  isletme: string
  donem: string
  baslangic: string | null
  bitis: string | null
  maliyet_secenegi: string
  kayit_sayisi: number
  tutuyor: boolean
  yuklendi: string
  cozum: Cozum
}

export interface MizanOzeti {
  mukellef_id: string
  kayit_sayisi: number
  hesap_sayisi: number
  tutuyor: boolean
  maliyet_secenegi: string
  bulgu_sayilari: Record<string, number>
  banka_sayisi: number
  yalniz_bakiyeli: boolean // T-24: mizanda yalnız bakiyesi olan hesaplar var
  yenilenen_oneri: number // T-24: plan değişti, onay bekleyen bu kadar öneri yeniden üretildi
  defterden?: number // T-24: plana geçmiş defterden eklenen hesap (yalnız ozellikler.hesap_plani_defterden açıkken)
}

export const mukellefListesi = () => istek<{ mukellefler: Mukellef[] }>('/api/mukellefler').then((c) => c.mukellefler)
export const mukellefKarti = (id: string) => istek<Mukellef>(`/api/mukellefler/${id}`)
export const mukellefOlustur = (govde: YeniMukellef) => istek<Mukellef>('/api/mukellefler', { yontem: 'POST', govde })
export const duzenGetir = (id: string) => istek<Duzen>(`/api/mukellefler/${id}/duzen`)
export const mizanYukle = (id: string, dosya: File) =>
  istek<MizanOzeti>(`/api/mukellefler/${id}/mizan`, { yontem: 'POST', hamGovde: dosya, dosyaAdi: dosya.name, zamanAsimiMs: 120_000 })
export const aracEkle = (id: string, govde: { plaka: string; tur: string; aciklama?: string }) =>
  istek<Arac>(`/api/mukellefler/${id}/araclar`, { yontem: 'POST', govde })
export const faaliyetGuncelle = (id: string, nace_kodu: string | null, yan_nace_kodlari: string[]) =>
  istek<Mukellef & { yenilenen_oneri: number }>(`/api/mukellefler/${id}/faaliyet`, { yontem: 'POST', govde: { nace_kodu, yan_nace_kodlari } })
export const hesapListesi = (id: string, sorgu: { yaprak?: boolean; kok?: string } = {}) =>
  istek<{ hesaplar: unknown[] }>(adres(`/api/mukellefler/${id}/hesaplar`, sorgu as Record<string, string | boolean>))
