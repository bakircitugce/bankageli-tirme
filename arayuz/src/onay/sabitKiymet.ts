/**
 * Sabit kıymet soruları (T-29; K-49 d) — saf kurallar. Program bir yıldan uzun kullanılıp kullanılmayacağını, alışın ayrı bir varlık mı,
 * yedek parça / bakım mı, değer artırıcı mı olduğunu ve kullanıma hazır olup olmadığını faturadan bilemez: onay ekranı sorar, cevaba göre
 * hesap seçilir (sunucunun önerinin nedenine yazdığı `alternatifler` arasından) ve kalemin satırı o hesaba taşınır.
 */
import type { OneriNedeni, OneriSatiri } from '../api/oneriler'

export type Sonuc = 'sabit' | 'gider' | 'bakim' | 'yatirim'
export interface Cevaplar {
  kullanim_suresi?: 'uzun' | 'kisa'
  varlik_turu?: 'ayri' | 'bakim' | 'deger'
  kullanima_hazir?: 'evet' | 'hayir'
}
export interface AlternatifHesap { kod: string; ad: string; yeni: boolean }
export interface SabitKiymetNedeni {
  kalem: string
  hesap: string
  alternatifler: Record<Sonuc, AlternatifHesap>
  liste_no?: string
  omur?: number
  oran?: string
}

/** Sunucunun sorduğu sabit kıymet nedenleri (ayrıntısında `sorular` ve dört alternatif hesap olanlar). */
export function sabitKiymetNedenleri(nedenler: OneriNedeni[]): SabitKiymetNedeni[] {
  return nedenler.filter((n) => Array.isArray(n.ayrinti.sorular) && n.ayrinti.alternatifler).map((n) => n.ayrinti as unknown as SabitKiymetNedeni)
}

/** Cevaplardan hesap türü; karar için yeterli cevap yoksa null. Bir yıldan kısa kullanım ve yedek parça / bakım tek başına yeter. */
export function sonuc(c: Cevaplar): Sonuc | null {
  if (c.kullanim_suresi === 'kisa') return 'gider' // VUK 313: bir yıldan fazla kullanılmayan amortismana tabi değil
  if (c.varlik_turu === 'bakim') return 'bakim' // normal bakım ve yedek parça gider
  if (!c.kullanim_suresi || !c.varlik_turu) return null
  if (c.varlik_turu === 'deger') return 'sabit' // değer artırıcı harcama varlığın maliyetine
  if (!c.kullanima_hazir) return null
  return c.kullanima_hazir === 'hayir' ? 'yatirim' : 'sabit'
}

/** Kalemin satırını hedef hesaba taşır: önerilen sabit kıymet hesabındaki, açıklaması kalem adı olan satır (yoksa o hesaptaki ilk borç satırı). */
export function satirlariDegistir(satirlar: OneriSatiri[], n: SabitKiymetNedeni, s: Sonuc): OneriSatiri[] {
  const hedef = n.alternatifler[s]
  const adaylar = satirlar.map((x, i) => ({ x, i })).filter(({ x }) => x.hesap_kodu === n.hesap && x.borc !== '0.00')
  const secilen = (adaylar.find(({ x }) => x.aciklama === n.kalem) ?? adaylar[0])?.i
  return satirlar.map((x, i) => (i === secilen ? { ...x, hesap_kodu: hedef.kod, hesap_adi: hedef.ad, yeni_hesap: hedef.yeni } : x))
}
