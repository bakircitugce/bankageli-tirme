/** Ad soyaddan baş harfler (çip ve liste avatarı): "Tuğçe Örnek" → "TÖ"; Türkçe büyük harf (i → İ). */
export function basHarfler(adSoyad: string): string {
  return adSoyad
    .trim()
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((parca) => parca.charAt(0).toLocaleUpperCase('tr-TR'))
    .join('')
}
