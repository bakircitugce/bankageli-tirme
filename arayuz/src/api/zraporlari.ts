/**
 * Z raporu istekleri (iş listesi 6). Fotoğraf (JPEG, PNG ya da PDF) ham bayt yüklenir; sunucu görüntüden okur, kontrolleri çalıştırır.
 * PDF'in her sayfası ayrı Z raporudur (T-21 c): yükleme cevabında sayfa sayfa sonuç, listede her satırın sayfası.
 * Okunamayan alan boş gelir; müşavir fotoğrafa bakıp düzeltir (zDuzelt). Tutarlı Z raporu belge olur ve kayıt önerisi onay kuyruğuna
 * düşer. Tutarlar metin ("1301.00"); biçimleme ekranda. Fotoğraf da tek kapıdan gelir (istemci.ts dosyaIndir → Blob).
 */
import { dosyaIndir, istek } from './istemci'

export type ZDurum = 'eksik' | 'tutmuyor' | 'tutarli'
export type OdemeTuru = 'nakit' | 'kredi_karti' | 'yemek_karti' | 'diger'
export const ODEME_TURLERI: OdemeTuru[] = ['nakit', 'kredi_karti', 'yemek_karti', 'diger']
export const KDV_ORANLARI = [0, 1, 8, 10, 18, 20]

export interface ZKdvSatiri {
  oran: number
  brut: string | null
  kdv: string | null
}

export interface ZAlanlar {
  tarih: string | null
  saat: string
  z_no: string
  fis_no: string
  cihaz_no: string
  vkn: string
  toplam: string | null
  topkdv: string | null
  kdv_dagilimi: ZKdvSatiri[]
  odemeler: Partial<Record<OdemeTuru, string | null>>
  kumulatif_toplam: string | null
  kumulatif_kdv: string | null
  mali_fis_sayisi: number | null
}

export interface ZKontrol {
  kod: string
  sonuc: 'gecti' | 'uyari' | 'hata'
  ayrinti: Record<string, unknown>
}

export interface ZOkuma {
  aci?: number
  guven?: number | null
  uyarilar?: string[]
  tutanlar: string[]
  okunan: string[]
  hata: string | null
}

export interface ZRaporu {
  id: string
  durum: ZDurum
  alanlar: ZAlanlar
  kontroller: ZKontrol[]
  dosya_adi: string
  gorsel_turu: string
  belge_id: string | null
  kayit_id: string | null
  yukleyen: string
  yuklendi: string
  guncellendi: string
  /** Yüklenen dosyanın kaçıncı sayfası ve dosyada kaç sayfa var (T-21 c); fotoğrafta 1 / 1 */
  sayfa?: number
  sayfa_sayisi?: number
  okuma?: ZOkuma
}

/** Çok sayfalı PDF'te sayfa sayfa sonuç (T-21 c): her sayfa ayrı Z raporu; daha önce yüklenmiş sayfa "mukerrer" */
export interface ZSayfaSonucu {
  sayfa: number
  sonuc: 'eklendi' | 'mukerrer'
  id?: string
  durum?: ZDurum
}

/** Yükleme cevabı: ilk eklenen sayfanın Z raporu; dosya birden çok sayfaysa `sayfalar` da gelir */
export type ZYukleme = ZRaporu & { sayfalar?: ZSayfaSonucu[] }

const yol = (mukellefId: string) => `/api/mukellefler/${mukellefId}/zraporlari`

export const zListesi = (mukellefId: string) => istek<{ z_raporlari: ZRaporu[] }>(yol(mukellefId)).then((c) => c.z_raporlari)
export const zGetir = (mukellefId: string, zId: string) => istek<ZRaporu>(`${yol(mukellefId)}/${zId}`)
export const zYukle = (mukellefId: string, dosya: File) =>
  istek<ZYukleme>(yol(mukellefId), { yontem: 'POST', hamGovde: dosya, dosyaAdi: dosya.name, zamanAsimiMs: 300_000 })
export const zDuzelt = (mukellefId: string, zId: string, alanlar: ZAlanlar) =>
  istek<ZRaporu>(`${yol(mukellefId)}/${zId}/duzelt`, { yontem: 'POST', govde: { alanlar } })
export const zSil = (mukellefId: string, zId: string) => istek<{ silindi: string }>(`${yol(mukellefId)}/${zId}/sil`, { yontem: 'POST' })
export const zGorsel = (mukellefId: string, zId: string) => dosyaIndir(`${yol(mukellefId)}/${zId}/gorsel`)
