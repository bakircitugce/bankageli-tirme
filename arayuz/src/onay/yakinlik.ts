/**
 * Belge bölmesinde büyütme oranı (T-53; K-86) — saf kurallar. Oran TAM SAYI yüzde tutulur (%50 … %200, %10 adım): ondalık toplama
 * birikmez (0.1 + 0.2 gibi), ekranda hep düz sayı görünür. %100 = bölmeye sığan boyut (GİB görünümünde sığdırma ölçeğiyle çarpılır).
 */
export const EN_AZ = 50
export const EN_COK = 200
export const ADIM = 10
export const GERCEK = 100

export const buyut = (yuzde: number): number => Math.min(EN_COK, yuzde + ADIM)
export const kucult = (yuzde: number): number => Math.max(EN_AZ, yuzde - ADIM)
