/**
 * Z raporu formu (iş listesi 6) — saf kurallar: sunucu alanları ↔ form metinleri. Tutar Türkçe ya da düz yazılabilir ("1.301,00",
 * "1301,00", "1301.00"); sunucuya "1301.00" gider (onay/kuyruk.ts tutarMetniDuzelt tek kaynak). Boş tutar boş (null) gider. Anlaşılmayan
 * tutar sunucuya hiç gitmez: hangi alan olduğu söylenir (tahmin yok). Tamamen boş KDV satırı atılır. Türkçe ekranda tutar formda
 * "1.301,00" gösterilir; İngilizce ekranda düz "1301.00" ("1,301.00" yazımı tek kaynak kuralında virgülü ondalık sayardı).
 */
import { ODEME_TURLERI, type OdemeTuru, type ZAlanlar, type ZKdvSatiri } from '../api/zraporlari'
import { tutarYaz } from '../bicim/tutar'
import type { Dil } from '../i18n/ceviri'
import { tutarMetniDuzelt } from '../onay/kuyruk'

export interface ZFormKdv {
  oran: string
  brut: string
  kdv: string
}

export interface ZForm {
  tarih: string
  saat: string
  z_no: string
  fis_no: string
  cihaz_no: string
  vkn: string
  toplam: string
  topkdv: string
  kumulatif_toplam: string
  kumulatif_kdv: string
  mali_fis_sayisi: string
  odemeler: Record<OdemeTuru, string>
  kdv: ZFormKdv[]
}

export const TUTAR_ALANLARI = ['toplam', 'topkdv', 'kumulatif_toplam', 'kumulatif_kdv'] as const

export function formaCevir(a: ZAlanlar, dil: Dil = 'en'): ZForm {
  const y = (deger: string | null | undefined) => (deger === null || deger === undefined ? '' : dil === 'tr' ? tutarYaz(deger, 'tr') : deger)
  const odemeler = Object.fromEntries(ODEME_TURLERI.map((tur) => [tur, y(a.odemeler[tur])])) as Record<OdemeTuru, string>
  return {
    tarih: a.tarih ?? '', saat: a.saat, z_no: a.z_no, fis_no: a.fis_no, cihaz_no: a.cihaz_no, vkn: a.vkn,
    toplam: y(a.toplam), topkdv: y(a.topkdv), kumulatif_toplam: y(a.kumulatif_toplam), kumulatif_kdv: y(a.kumulatif_kdv),
    mali_fis_sayisi: a.mali_fis_sayisi === null ? '' : String(a.mali_fis_sayisi), odemeler,
    kdv: a.kdv_dagilimi.map((s) => ({ oran: String(s.oran), brut: y(s.brut), kdv: y(s.kdv) })),
  }
}

/** Boş → null; anlaşılmayan → undefined (bozuk). */
function tutar(metin: string): string | null | undefined {
  if (!metin.trim()) return null
  const duzgun = tutarMetniDuzelt(metin)
  return duzgun === '' ? undefined : duzgun
}

export function alanlaraCevir(f: ZForm): { alanlar: ZAlanlar | null; bozuk: string | null } {
  const tutarlar: Record<string, string | null> = {}
  for (const alan of TUTAR_ALANLARI) {
    const deger = tutar(f[alan])
    if (deger === undefined) return { alanlar: null, bozuk: alan }
    tutarlar[alan] = deger
  }
  const odemeler: Partial<Record<OdemeTuru, string>> = {}
  for (const tur of ODEME_TURLERI) {
    const deger = tutar(f.odemeler[tur])
    if (deger === undefined) return { alanlar: null, bozuk: `odemeler.${tur}` }
    if (deger !== null) odemeler[tur] = deger
  }
  const kdv: ZKdvSatiri[] = []
  for (const [sira, s] of f.kdv.entries()) {
    if (!s.oran.trim() && !s.brut.trim() && !s.kdv.trim()) continue
    const brut = tutar(s.brut)
    const kdvTutari = tutar(s.kdv)
    if (brut === undefined || kdvTutari === undefined || !/^\d{1,2}$/.test(s.oran.trim())) return { alanlar: null, bozuk: `kdv_dagilimi.${sira}` }
    kdv.push({ oran: Number(s.oran.trim()), brut, kdv: kdvTutari })
  }
  const sayi = f.mali_fis_sayisi.trim()
  if (sayi && !/^\d{1,7}$/.test(sayi)) return { alanlar: null, bozuk: 'mali_fis_sayisi' }
  return {
    alanlar: {
      tarih: f.tarih || null, saat: f.saat.trim(), z_no: f.z_no.trim(), fis_no: f.fis_no.trim(), cihaz_no: f.cihaz_no.trim().toUpperCase(),
      vkn: f.vkn.trim(), toplam: tutarlar.toplam ?? null, topkdv: tutarlar.topkdv ?? null, kumulatif_toplam: tutarlar.kumulatif_toplam ?? null,
      kumulatif_kdv: tutarlar.kumulatif_kdv ?? null, mali_fis_sayisi: sayi ? Number(sayi) : null, odemeler, kdv_dagilimi: kdv,
    },
    bozuk: null,
  }
}
