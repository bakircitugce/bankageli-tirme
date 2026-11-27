/**
 * Geçmiş yevmiye defteri istekleri (T-20). Yükleme ham bayt (.xlsx; ad X-Dosya-Adi); sonuç: okunan ve tutmayan fiş, bu defterden
 * öğrenilen cari hesabı ve açıklama, yeni açıklama, mükerrer (aynı defter ikinci kez) ve güncel özet. Tarihler ISO metin.
 * T-22: "alis" (alış fişlerinden satıcı başına alış hesabı) yalnız ozellikler.alis_hesap_gecmisi açıkken gelir.
 */
import { istek } from './istemci'

export interface DefterYuklemesi {
  id: string
  kaynak_dosya: string
  donem_basi: string
  donem_sonu: string
  fis_sayisi: number
  tutmayan_fis: number
  cari_hesap: number
  metin: number
  yuklendi: string
}

export interface DefterOzeti {
  cari_hesap: number
  metin: number
  donem_basi: string | null // yüklenen defterlerin ilk fişi
  donem_sonu: string | null // ve son fişi
  yukleme_sayisi: number
  son_yukleme: DefterYuklemesi | null
  alis?: { fis: number; satici: number; hesabi_belli: number } // hesabı belli: alışlarının çoğu aynı hesapta olan satıcı
}

export interface TutmayanFis {
  madde: number
  fis_no: number
  tarih: string
  satir: number
  sorunlar: string[]
}

export interface DefterYuklemeSonucu {
  mukerrer: boolean
  fis: number
  tutmayan_fis: number
  tutmayanlar: TutmayanFis[]
  donem_basi: string
  donem_sonu: string
  cari_hesap: number
  metin: number
  yeni_metin: number
  alis?: { fis: number; satici: number; yeni_fis: number } // mükerrer yüklemede de eksik alış izleri tamamlanır
  yenilenen_oneri: number // T-24: öğrenilen değişti, onay bekleyen bu kadar öneri yeniden üretildi
  plan?: { mizan_var: boolean; defterden: number; kokler: Record<string, number> } // T-24: yalnız ozellikler.hesap_plani_defterden açıkken
  tevkifat_izi?: { fis: number; iz: number; yeni: number } // T-26 b: tevkifatlı fişler (yalnız ozellikler.tevkifat_ogrenme açıkken)
  ozet: DefterOzeti
}

export const defterYukle = (mukellefId: string, dosya: File) =>
  istek<DefterYuklemeSonucu>(`/api/mukellefler/${mukellefId}/defter`, {
    yontem: 'POST', hamGovde: dosya, dosyaAdi: dosya.name, zamanAsimiMs: 300_000,
  })
export const defterOzeti = (mukellefId: string) => istek<DefterOzeti>(`/api/mukellefler/${mukellefId}/defter/ozet`)
