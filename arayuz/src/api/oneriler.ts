/**
 * Kayıt önerisi ve kural istekleri (T-6). Öneri: belge başına satırlar (borç/alacak metin), güven (0–1 metin), seviye, kodlu
 * nedenler ve kontroller (ekran sözlükten yazar). Kurallar: karşı taraf + yön [+ kelime] → hesap; gölge → etkin → kapalı.
 */
import { adres, istek } from './istemci'
import type { Yon } from './belgeler'

export interface OneriSatiri {
  hesap_kodu: string
  hesap_adi: string
  borc: string
  alacak: string
  aciklama: string
  yeni_hesap: boolean
}

export interface OneriNedeni {
  kod: string
  etki: string
  ayrinti: Record<string, unknown>
}

export interface OneriKontrolu {
  kod: string
  sonuc: 'gecti' | 'uyari' | 'hata'
  ayrinti: Record<string, unknown>
}

export type OneriDurumu = 'bekliyor' | 'onaylandi' | 'duzeltildi' | 'reddedildi' | 'uygulanamaz'
export type GuvenSeviyesi = 'yuksek' | 'orta' | 'dusuk'

export interface Oneri {
  id: string
  belge_id: string
  durum: OneriDurumu
  uygulanabilir: boolean
  guven: string
  seviye: GuvenSeviyesi
  kaynak: 'kural' | 'gecmis' | 'kelime' | 'varsayilan' | 'yok' | 'z_raporu' | 'tevkifat' | 'sektor' | 'sektor_varsayilan' | 'iade' | 'banka' // T-28: faaliyet konusu / sektörün varsayılanı; T-23 iade
  satirlar: OneriSatiri[]
  nedenler: OneriNedeni[]
  kontroller: OneriKontrolu[]
  kural_id: string | null
  golge_kural_id: string | null
  golge_hesap: string
  motor_surumu: string
  olusturuldu: string
  numara: string
  yon: Yon
  tur: 'efatura' | 'earsiv' | 'z_raporu' | 'banka'
  tarih: string
  karsi_taraf_unvan: string
  karsi_taraf_kimlik: string
  odenecek: string
  tutarli: boolean
}

export interface OneriSayilari {
  toplam: number
  kural: number
  kelime: number
  gecmis: number // T-22: satıcının geçmiş defterdeki alış hesabı
  varsayilan: number
  uygulanamaz: number
  yuksek: number
  orta: number
  dusuk: number
  golge: number
}

export type KuralDurumu = 'golge' | 'etkin' | 'kapali'

export interface Kural {
  id: string
  karsi_taraf_kimlik: string
  yon: Yon
  kelime: string
  hesap_kodu: string
  hesap_adi: string
  durum: KuralDurumu
  kaynak: 'elle' | 'onay' | 'duzeltme'
  dogru: number
  yanlis: number
}

export interface YeniKural {
  karsi_taraf_kimlik: string
  yon: Yon
  kelime?: string
  hesap_kodu: string
  hesap_adi?: string
  golgede?: boolean
}

export const oneriGetir = (mukellefId: string, belgeId: string) => istek<Oneri>(`/api/mukellefler/${mukellefId}/belgeler/${belgeId}/oneri`)
export const oneriUret = (mukellefId: string, belgeId: string) => istek<Oneri>(`/api/mukellefler/${mukellefId}/belgeler/${belgeId}/oneri`, { yontem: 'POST' })
/** T-16 c: faturada kur yoksa müşavirin kuru (1 döviz = oran TL; metin) → öneri o kurla yeniden üretilir */
export const kurGir = (mukellefId: string, belgeId: string, oran: string, tarih?: string) =>
  istek<Oneri>(`/api/mukellefler/${mukellefId}/belgeler/${belgeId}/kur`, { yontem: 'POST', govde: { oran, ...(tarih ? { tarih } : {}) } })
export const oneriListesi = (mukellefId: string, durum?: OneriDurumu) =>
  istek<{ oneriler: Oneri[] }>(adres(`/api/mukellefler/${mukellefId}/oneriler`, durum ? { durum } : {})).then((c) => c.oneriler)
export const oneriSayilari = (mukellefId: string) => istek<OneriSayilari>(`/api/mukellefler/${mukellefId}/oneriler/ozet`)
export const kuralListesi = (mukellefId: string) => istek<{ kurallar: Kural[] }>(`/api/mukellefler/${mukellefId}/kurallar`).then((c) => c.kurallar)
export const kuralEkle = (mukellefId: string, govde: YeniKural) => istek<Kural>(`/api/mukellefler/${mukellefId}/kurallar`, { yontem: 'POST', govde })
export const kuralKapat = (mukellefId: string, kuralId: string) => istek<{ id: string; durum: 'kapali' }>(`/api/mukellefler/${mukellefId}/kurallar/${kuralId}/kapat`, { yontem: 'POST' })
