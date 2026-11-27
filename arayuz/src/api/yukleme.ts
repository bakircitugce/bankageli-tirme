/**
 * Tek yükleme kutusu (T-32 deneme; bayrak tek_yukleme): dosyanın ne olduğunu sunucuya sorar — sunucu KAYDETMEZ, yalnız dosyanın içine
 * bakıp söyler. Asıl yükleme seçilen türün kendi isteğiyle yapılır (belgeYukle, mizanYukle, defterYukle, ekstreYukle, zYukle) ve orada
 * yeniden denetlenir.
 */
import { istek } from './istemci'

export type DosyaTuru = 'efatura' | 'mizan' | 'defter' | 'ekstre' | 'z_raporu'
/** tanindi: tek tür okudu · sor: program emin değil, kullanıcı seçer · taninmadi: hiçbir açık tür okumadı */
export type TanimaSonucu = 'tanindi' | 'sor' | 'taninmadi'
/** Neden sorulduğu: fotoğraf (Z raporu mu?), taranmış PDF, yazılı ama tanınmayan PDF, PDF (ekstre PDF okuma kapalı), iki türe birden uyan dosya */
export type SorNedeni = 'fotograf' | 'pdf_metinsiz' | 'pdf_taninmadi' | 'pdf' | 'birden_cok'
/** Neden tanınmadığı: eski Excel, türün özelliği kapalı, bilinmeyen biçim, hiçbir okuyucu okuyamadı */
export type TaninmamaNedeni = 'xls' | 'kapali' | 'bicim' | 'okunamadi'

export interface EfaturaTanimasi { fatura: number; gelen: number; giden: number; ilgisiz: number; okunamayan: number }
export interface MizanTanimasi { hesap: number; isletme: string; bitis: string | null }
export interface DefterTanimasi { fis: number; tutmayan: number; ilk: string; son: string }
export interface EkstreTanimasi { ekstre: number; banka: string; iban: string; hareket: number; bas: string; son: string }

export type Tanima =
  | { sonuc: 'tanindi'; bicim: string; tur: 'efatura'; ozet: EfaturaTanimasi; adaylar: DosyaTuru[]; neden: null }
  | { sonuc: 'tanindi'; bicim: string; tur: 'mizan'; ozet: MizanTanimasi; adaylar: DosyaTuru[]; neden: null }
  | { sonuc: 'tanindi'; bicim: string; tur: 'defter'; ozet: DefterTanimasi; adaylar: DosyaTuru[]; neden: null }
  | { sonuc: 'tanindi'; bicim: string; tur: 'ekstre'; ozet: EkstreTanimasi; adaylar: DosyaTuru[]; neden: null }
  | { sonuc: 'sor'; bicim: string; tur: null; ozet: null; adaylar: DosyaTuru[]; neden: SorNedeni }
  | { sonuc: 'taninmadi'; bicim: string; tur: null; ozet: null; adaylar: DosyaTuru[]; neden: TaninmamaNedeni }

export const dosyaTani = (mukellefId: string, dosya: File) =>
  istek<Tanima>(`/api/mukellefler/${mukellefId}/dosya-tani`, { yontem: 'POST', hamGovde: dosya, dosyaAdi: dosya.name, zamanAsimiMs: 120_000 })
