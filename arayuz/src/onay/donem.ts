/**
 * Dönem kuralları, ekran tarafı (T-17, K-20) — sunucudaki donem/kurallar.py ile aynı kurallar; son söz sunucuda (ekran yalnız
 * erken söyler). Fiş tarihi ve KDV dönemi varsayılanı belgeden; belge kapanmış aya düşüyorsa varsayılan yok (insan seçer).
 * Tarihler ISO metin ("2026-10-05"), aylar "2026-10"; Date nesnesi kullanılmaz (saat dilimi kayması olmasın, render saf kalsın).
 */

export interface KayitTarihleri {
  fis_tarihi: string
  kdv_donemi: string
}

export type TarihSorunu = 'secim' | 'fis_belgeden_once' | 'kdv_belgeden_once' | 'fis_kapali' | 'kdv_kapali'

const GUN = /^\d{4}-\d{2}-\d{2}$/
const AY = /^\d{4}-\d{2}$/

export const ayi = (iso: string): string => iso.slice(0, 7)

/** Ay ("2026-10") kapanmış aya (dahil) kadar mı? "YYYY-AA" metinleri sözlük sırasıyla karşılaştırılır. */
export const kapaliMi = (ay: string, kapanmisAy: string | null | undefined): boolean => !!kapanmisAy && ay <= kapanmisAy

export function varsayilanTarihler(belgeTarihi: string, kapanmisAy: string | null | undefined): KayitTarihleri {
  if (kapaliMi(ayi(belgeTarihi), kapanmisAy)) return { fis_tarihi: '', kdv_donemi: '' }
  return { fis_tarihi: belgeTarihi.slice(0, 10), kdv_donemi: ayi(belgeTarihi) }
}

/** Sunucunun sırasıyla aynı: seçim eksik → belgeden önce → kapanmış ay. Sorun yoksa null. */
export function tarihSorunu(belgeTarihi: string, t: KayitTarihleri, kapanmisAy: string | null | undefined): TarihSorunu | null {
  if (!GUN.test(t.fis_tarihi) || !AY.test(t.kdv_donemi)) return 'secim'
  if (t.fis_tarihi < belgeTarihi.slice(0, 10)) return 'fis_belgeden_once'
  if (t.kdv_donemi < ayi(belgeTarihi)) return 'kdv_belgeden_once'
  if (kapaliMi(ayi(t.fis_tarihi), kapanmisAy)) return 'fis_kapali'
  if (kapaliMi(t.kdv_donemi, kapanmisAy)) return 'kdv_kapali'
  return null
}

/** Fiş tarihi ya da KDV dönemi belgenin yılından sonraki yıla düşüyor mu (681 / 689 ve KDV süresi müşavire hatırlatılır). */
export function oncekiYil(belgeTarihi: string, t: KayitTarihleri): boolean {
  const yil = Number(belgeTarihi.slice(0, 4))
  return [t.fis_tarihi, t.kdv_donemi].some((d) => d.length >= 4 && Number(d.slice(0, 4)) > yil)
}

/** "2026-12" → "2027-01" */
export function sonrakiAy(ay: string): string {
  const yil = Number(ay.slice(0, 4))
  const a = Number(ay.slice(5, 7))
  return a === 12 ? `${yil + 1}-01` : `${yil}-${String(a + 1).padStart(2, '0')}`
}
