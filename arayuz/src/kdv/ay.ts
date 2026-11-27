/**
 * KDV durumu sayfasının saf kuralları (T-38 deneme): ay metni ("YYYY-AA") ve ay kaydırma; satırın sonucu (ödenecek · sonraki aya
 * devreden · fark yok). Bugün dışarıdan verilir (render sırasında saat okunmaz). Tutarlar metin olarak karşılaştırılır: float yok (kural 5).
 */
import type { KdvSatiri } from '../api/kdvDurumu'

/** Yerel takvimle bu ay: "2026-11" */
export function ayMetni(g: Date): string {
  return `${g.getFullYear()}-${String(g.getMonth() + 1).padStart(2, '0')}`
}

/** "2026-01" + (−1) → "2025-12"; yıl sınırını doğru geçer */
export function ayKaydir(ay: string, adim: number): string {
  const sira = Number(ay.slice(0, 4)) * 12 + Number(ay.slice(5, 7)) - 1 + adim
  return `${Math.floor(sira / 12)}-${String((sira % 12) + 1).padStart(2, '0')}`
}

/** Metin tutar sıfırdan büyük mü ("0.00", "0", "-12.00" değil) */
export function artiMi(tutar: string): boolean {
  const ham = tutar.trim()
  return !ham.startsWith('-') && !/^0*(\.0*)?$/.test(ham)
}

export type KdvSonucu = { tur: 'odenecek' | 'devreden'; tutar: string } | { tur: 'sifir' }

/** Ayın sonucu: ödenecek varsa ödenecek, yoksa sonraki aya devreden, ikisi de yoksa fark yok */
export function sonuc(s: Pick<KdvSatiri, 'odenecek' | 'sonraki_devreden'>): KdvSonucu {
  if (artiMi(s.odenecek)) return { tur: 'odenecek', tutar: s.odenecek }
  if (artiMi(s.sonraki_devreden)) return { tur: 'devreden', tutar: s.sonraki_devreden }
  return { tur: 'sifir' }
}
