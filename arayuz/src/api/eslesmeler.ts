/**
 * Banka eşleştirme istekleri (T-9). Çalıştırma bekleyen hareketleri belgelerle eşler (kararlar durur); liste hareket, ekstre ve
 * belge özetleriyle gelir; öneri onaylanır ya da reddedilir; hareket elle bağlanır (fatura: belge seçimi; cari: listeden ya da yeni cari,
 * yalnız banka_elle_cari açıkken; hesap: planın yaprağı, yalnız banka_karsi_hesap açıkken; öteki türlerde belge yok). Elle cari için
 * cari listesi ve yeni cari kodu önerisi (kayıt yazmaz). Tür "hesap"ta karşı hesap, T-49 (banka_kesinti_hesabi açıkken) "banka_gideri"nde
 * kesintinin hesabı cari_kodu / cari_adi alanlarında gelir; elle banka giderine hesap_kodu verilebilir (gider hesabı yaprağı).
 * Nedenler kodlu (ekran sözlükten yazar), güven ve tutarlar metin ("0.950", "-15432.00"); biçimleme ekranda.
 */
import type { Yon } from './belgeler'
import { istek } from './istemci'

export type EslesmeTuru = 'fatura' | 'pos' | 'banka_gideri' | 'transfer' | 'cari' | 'hesap' | 'yok' // cari: iş listesi 10 / K-28 a; hesap: K-43
export type EslesmeDurumu = 'oneri' | 'onaylandi' | 'reddedildi' | 'elle'
export type EslesmeSeviyesi = 'yuksek' | 'orta' | 'dusuk'

export interface EslesmeNedeni {
  kod: string
  ayrinti: Record<string, unknown>
}

export interface EslesmeBelgesi {
  id: string
  numara: string
  tarih: string
  yon: Yon
  odenecek: string
  karsi_taraf_unvan: string
  karsi_taraf_kimlik: string
  tutarli: boolean
}

export interface Eslesme {
  id: string
  hareket_id: string
  tur: EslesmeTuru
  belge_ids: string[]
  guven: string
  seviye: EslesmeSeviyesi
  nedenler: EslesmeNedeni[]
  durum: EslesmeDurumu
  karar_veren: string
  karar_zamani: string | null
  islem_tarihi: string
  aciklama: string
  detay?: string // bankanın ikinci açıklama sütunu (iş listesi 10)
  cari_kodu?: string // tür "cari": önerilen cari; "hesap": karşı hesap (K-43); "banka_gideri": kesintinin hesabı (T-49; boş olabilir)
  cari_adi?: string
  referans: string
  /** İşaretli: eksi para çıkışı, artı para girişi */
  tutar: string
  banka: string
  hesap_kodu: string
  iban: string
  /** belge_ids'in özetleri; "yok" önerisinde motorun gördüğü adaylar olabilir */
  belgeler: EslesmeBelgesi[]
}

export interface EslesmeSayilari {
  bekleyen_hareket: number
  hareket: number
  oneri: number
  onaylanan: number
  reddedilen: number
  elle: number
  fatura: number
  pos: number
  banka_gideri: number
  transfer: number
  yok: number
  /** Seviye başına: motorun önerisine kaç hüküm verildi, kaçı onaydı (reddedilip elle bağlanan öneri red sayılır) */
  kalibrasyon: Record<EslesmeSeviyesi, { karar: number; onay: number }>
}

export interface EslestirSonucu {
  hareket: number
  belge: number
  yenilenen: number
  fatura: number
  pos: number
  banka_gideri: number
  transfer: number
  cari?: number // iş listesi 10
  hesap?: number // T-9 c (3): karşı hesap önerisi
  ogrenilen?: number // T-9 c (3): bellekten öğrenilen cari ya da hesap önerisi (yalnız banka_karsi_hesap açıkken)
  /** T-49: kesinti hesabının kaynağı başına öneri sayısı (ogrenildi, onaydan, defterden, tablodan, genel, bsmv, hesap_yok, cari); yalnız banka_kesinti_hesabi açıkken */
  kesinti?: Record<string, number>
  yok: number
  yuksek: number
  orta: number
  dusuk: number
  sayilar: EslesmeSayilari
}

export const eslestir = (mukellefId: string) => istek<EslestirSonucu>(`/api/mukellefler/${mukellefId}/eslestir`, { yontem: 'POST', zamanAsimiMs: 120_000 })
/** T-9 c: onaylanan / elle bağlanan eşleşmelerden 102 hesabı ve gün başına banka fişi önerisi (onay kuyruğuna düşer) */
export interface BankaFisiSonucu { gun: number; hareket: number; oneri: number; kilitli_gun: number; hesapsiz_hareket: number }
export const bankaFisleriHazirla = (mukellefId: string) => istek<BankaFisiSonucu>(`/api/mukellefler/${mukellefId}/banka-fisleri`, { yontem: 'POST' })
export const eslesmeListesi = (mukellefId: string) => istek<{ eslesmeler: Eslesme[]; sayilar: EslesmeSayilari }>(`/api/mukellefler/${mukellefId}/eslesmeler`)
export const eslesmeOnayla = (mukellefId: string, eslesmeId: string) => istek<Eslesme>(`/api/mukellefler/${mukellefId}/eslesmeler/${eslesmeId}/onayla`, { yontem: 'POST' })
export const eslesmeReddet = (mukellefId: string, eslesmeId: string) => istek<Eslesme>(`/api/mukellefler/${mukellefId}/eslesmeler/${eslesmeId}/reddet`, { yontem: 'POST' })
/** Elle bağlamanın gövdesi: cari türünde cari_kodu (+ yeni caride cari_adi ve yeni: true); hesap türünde ve (T-49) banka giderinde hesap_kodu */
export interface ElleBaglamaGovdesi { tur: EslesmeTuru; belge_ids: string[]; cari_kodu?: string; cari_adi?: string; yeni?: boolean; hesap_kodu?: string }
export const elleEsle = (mukellefId: string, hareketId: string, govde: ElleBaglamaGovdesi) =>
  istek<Eslesme>(`/api/mukellefler/${mukellefId}/hareketler/${hareketId}/esle`, { yontem: 'POST', govde })

/** K-28 a: Constat'ın bildiği cariler ve kaynağı — plan (mizan), defter (geçmiş defter), onayli (onaylı faturadan, programda henüz yok),
 * bekleyen (onay bekleyen faturada önerilmiş yeni cari), banka (banka kararlarında kullanılmış) */
export type CariKaynagi = 'plan' | 'defter' | 'onayli' | 'bekleyen' | 'banka'
export interface BankaCarisi { kod: string; ad: string; kaynak: CariKaynagi }
export interface YeniCariKodu {
  kod: string
  ad: string
  grup_yeni: boolean
  /** Kod programda dolu olabilir: mizan eksik ya da eski (K-35) */
  belirsiz: { neden: 'mizan_eksik' } | { neden: 'mizan_eski'; gun: number } | null
  /** Adı benzeyen bilinen cariler (en çok üç): yeni açmadan önce bakılsın */
  benzerler: (BankaCarisi & { benzerlik: string })[]
}
export const bankaCarileri = (mukellefId: string) => istek<{ cariler: BankaCarisi[]; plan_var: boolean }>(`/api/mukellefler/${mukellefId}/banka-carileri`)
export const yeniCariKodu = (mukellefId: string, govde: { ad: string; kok: '120' | '320' }) =>
  istek<YeniCariKodu>(`/api/mukellefler/${mukellefId}/banka-carileri/yeni-kod`, { yontem: 'POST', govde })
