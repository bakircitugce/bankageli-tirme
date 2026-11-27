/**
 * Ölçüm panosu isteği (T-11, K-8). Oranlar metin ("0.667"), karar yoksa null; ekran yüzdeye çevirir. Büro geneli ya da tek mükellef;
 * dönem karar tarihine göre (bas / bit ISO). Yalnız ozellikler.olcum_panosu açıkken istenir.
 */
import { adres, istek } from './istemci'

export type OlcumSeviyesi = 'yuksek' | 'orta' | 'dusuk'

export interface SeviyeSatiri {
  seviye: OlcumSeviyesi
  karar: number
  onay: number
  oran: string | null
  ort_guven: string | null
}

export interface Olcum {
  donem: { bas: string | null; bit: string | null }
  hedefler: { otomatik: string; yuksek_duzeltme: string }
  oneri: {
    karar: number
    onaylanan: number
    duzeltilen: number
    otomatik_oran: string | null // değişmeden onaylanan / karar
    duzeltme_oran: string | null
    yuksek_karar: number
    yuksek_duzeltilen: number
    yuksek_duzeltme_oran: string | null
    kalibrasyon_hatasi: string | null
    seviyeler: SeviyeSatiri[]
    kaynaklar: { kaynak: string; karar: number; onay: number; oran: string | null }[]
    bekleyen: number
    uygulanamaz: number
    sure_medyan_saniye: number | null
  }
  ters: { kayit: number; ters: number; oran: string | null }
  eslesme: { karar: number; onay: number; oran: string | null; seviyeler: SeviyeSatiri[] }
  mukellefler: { id: string; unvan: string; karar: number; onay: number; otomatik_oran: string | null; bekleyen: number; sure_medyan_saniye: number | null }[]
  /** T-5 c (K-29): okunamayan PDF ekstreler bankaya göre; yalnız ekstre ve PDF bayrakları açıkken gelir. banka null = anlaşılamadı. */
  pdf_taninmayan?: PdfTaninmayan[]
}

export interface PdfTaninmayan {
  banka: string | null
  neden: 'pdf_taninmadi' | 'pdf_metinsiz'
  belge: number // ayrı dosya
  deneme: number // yükleme denemesi
}

export interface OlcumSorgusu {
  mukellef_id?: string
  bas?: string
  bit?: string
}

/** Boş alanlar sorguya girmez (büro geneli, tüm zamanlar). */
export function olcumGetir(sorgu: OlcumSorgusu): Promise<Olcum> {
  const dolu = Object.fromEntries(Object.entries(sorgu).filter(([, v]) => typeof v === 'string' && v !== '')) as Record<string, string>
  return istek<Olcum>(adres('/api/olcum', dolu))
}
