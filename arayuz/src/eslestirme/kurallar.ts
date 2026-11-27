/**
 * Banka eşleştirmenin saf kuralları (T-9) — ekran bunları çağırır, testler doğrudan sınar.
 * Sekme: öneri (karar bekleyen, karşılığı olan) · eşleşmeyen (motor "yok" dedi ya da müşavir reddetti) · karar (onaylanan, elle).
 * Hareketin yönü: para çıkışı gelen (alış) faturayı öder, para girişi giden (satış) faturayı tahsil eder (sunucuyla aynı kural).
 * Kilitli belge: başka bir hareketin onaylı ya da elle bağındaki belge; aday gösterilmez (sunucu da 409 der). Hareketin kendi
 * bağındaki belge kilitli sayılmaz: müşavir belge ekleyebilir, bağı değiştirebilir. Tutarlar kuruş tam sayısıyla (float yok).
 * Elle cari (K-28 a): olağan kök hareketin yönünden, cari araması kod ve adda. Elle karşı hesap (K-43): planın yaprakları, banka (102)
 * ve cariler (120 / 320: "Cari" türüyle seçilir) dışında; arama kod ve adda.
 */
import type { BelgeOzeti, Yon } from '../api/belgeler'
import type { BankaCarisi, Eslesme } from '../api/eslesmeler'
import { kurus, toplamlar } from '../onay/kuyruk'

export type Sekme = 'oneri' | 'eslesmeyen' | 'karar'
export const SEKMELER: readonly Sekme[] = ['oneri', 'eslesmeyen', 'karar']

export function sekmesi(e: Pick<Eslesme, 'durum' | 'tur'>): Sekme {
  if (e.durum === 'onaylandi' || e.durum === 'elle') return 'karar'
  if (e.durum === 'reddedildi' || e.tur === 'yok') return 'eslesmeyen'
  return 'oneri'
}

export function gruplandir(liste: Eslesme[]): Record<Sekme, Eslesme[]> {
  const sonuc: Record<Sekme, Eslesme[]> = { oneri: [], eslesmeyen: [], karar: [] }
  for (const e of liste) sonuc[sekmesi(e)].push(e)
  return sonuc
}

/** Müşavir sekme seçmediyse ilk dolu sekme gösterilir (öneriler bitince eşleşmeyenler öne gelir) */
export function gosterilenSekme(secilen: Sekme | null, gruplar: Record<Sekme, Eslesme[]>): Sekme {
  return secilen ?? SEKMELER.find((s) => gruplar[s].length > 0) ?? 'oneri'
}

export function hareketYonu(tutar: string): Yon {
  return tutar.trim().startsWith('-') ? 'gelen' : 'giden'
}

/** "-15432.00" → "15432.00" */
export function mutlak(tutar: string): string {
  return tutar.trim().replace(/^[-+]/, '')
}

export function kilitliBelgeler(liste: Eslesme[], hareketId: string): Set<string> {
  const sonuc = new Set<string>()
  for (const e of liste) {
    if (e.hareket_id === hareketId || (e.durum !== 'onaylandi' && e.durum !== 'elle')) continue
    for (const b of e.belge_ids) sonuc.add(b)
  }
  return sonuc
}

/** Hareketin yönündeki, başka harekete bağlı olmayan belgeler; arama numara, unvan ve kimlikte (Türkçe harf duyarlı küçültme) */
export function adayBelgeler(belgeler: BelgeOzeti[], yon: Yon, kilitli: ReadonlySet<string>, ara = ''): BelgeOzeti[] {
  const aranan = ara.trim().toLocaleLowerCase('tr')
  return belgeler.filter((b) => b.yon === yon && !kilitli.has(b.id)
    && (!aranan || `${b.numara} ${b.karsi_taraf_unvan} ${b.karsi_taraf_kimlik}`.toLocaleLowerCase('tr').includes(aranan)))
}

/** Sıra: motorun gördüğü adaylar önce, sonra tutarı hareket tutarına en yakın olan, eşitlikte eski tarihli */
export function adaylariSirala(belgeler: BelgeOzeti[], hareketTutari: string, motorAdaylari: ReadonlySet<string>): BelgeOzeti[] {
  const hedef = kurus(mutlak(hareketTutari))
  const uzaklik = (b: BelgeOzeti): bigint => {
    const f = kurus(b.odenecek) - hedef
    return f < 0n ? -f : f
  }
  return [...belgeler].sort((a, b) => {
    const oncelik = (motorAdaylari.has(a.id) ? 0 : 1) - (motorAdaylari.has(b.id) ? 0 : 1)
    if (oncelik !== 0) return oncelik
    const ua = uzaklik(a)
    const ub = uzaklik(b)
    return ua < ub ? -1 : ua > ub ? 1 : a.tarih.localeCompare(b.tarih)
  })
}

/** K-28 a: hareketin carisinin olağan kökü — para girişi alıcıdan (120), çıkışı satıcıya (320); müşavir değiştirebilir */
export function cariKoku(tutar: string): '120' | '320' {
  return hareketYonu(tutar) === 'giden' ? '120' : '320'
}

/** Aramaya uyan cariler (kod ya da ad, Türkçe harf duyarlı); hareketin yönündeki kök önce, sonra kod sırası */
export function cariAdaylari(cariler: BankaCarisi[], ara: string, kok: '120' | '320'): BankaCarisi[] {
  const aranan = ara.trim().toLocaleLowerCase('tr')
  const uyan = cariler.filter((c) => !aranan || `${c.kod} ${c.ad}`.toLocaleLowerCase('tr').includes(aranan))
  return uyan.sort((a, b) => Number(!a.kod.startsWith(`${kok}.`)) - Number(!b.kod.startsWith(`${kok}.`)) || a.kod.localeCompare(b.kod))
}

/** K-43: karşı hesap adayları — planın yaprakları; banka ve cari kökleri dışarıda (sunucu da reddeder); arama kod ve adda, kod sırası */
export function karsiHesapAdaylari(hesaplar: { kod: string; ad: string }[], ara: string): { kod: string; ad: string }[] {
  const aranan = ara.trim().toLocaleLowerCase('tr')
  return hesaplar
    .filter((h) => !KARSI_HESAP_DISI.includes(h.kod.split('.')[0]!) && (!aranan || `${h.kod} ${h.ad}`.toLocaleLowerCase('tr').includes(aranan)))
    .sort((a, b) => a.kod.localeCompare(b.kod))
}
const KARSI_HESAP_DISI = ['102', '120', '320']

/** T-49: banka giderinin hesabı yalnız gider hesabı olabilir (sunucuyla aynı kural: eslestirme/kesinti.py gider_hesabi_mi; öteki hesap
 * "Hesap" türüyle) — 63 / 65 / 66 / 68 grupları, 7/A'nın ana gider hesapları (710 … 780; 7x1 yansıtma değil), 7/B'nin 790 … 797'si.
 * Satış (600), satılan malın maliyeti (621) ve yansıtma (761) de 6 / 7 ile başlar ama banka gideri olamaz. */
export function giderHesabiMi(kod: string): boolean {
  const k = kod.split('.')[0] ?? ''
  if (!/^\d{3}$/.test(k)) return false
  return (k[0] === '6' && '3568'.includes(k[1]!)) || (k[0] === '7' && (('12345678'.includes(k[1]!) && k[2] === '0') || (k >= '790' && k <= '797')))
}

/** Seçilen belgelerin toplamı ("5000.00") ve hareket tutarını kuruşu kuruşuna tutup tutmadığı */
export function secimToplami(tutarlar: string[], hareketTutari: string): { toplam: string; tutuyor: boolean } {
  const t = toplamlar([...tutarlar.map((x) => ({ borc: x, alacak: '0.00' })), { borc: '0.00', alacak: mutlak(hareketTutari) }])
  return { toplam: t.borc, tutuyor: t.tutuyor }
}
