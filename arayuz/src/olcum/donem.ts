/**
 * Ölçüm panosunun dönem seçimi (T-11, saf): tüm zamanlar (sınır yok), son 30 gün (bugün dahil), bu ay (ayın 1'i – bugün). Bugün
 * dışarıdan gelir: render sırasında saat okunmaz, çağıran olay işleyicisinde verir. Gün yerel takvimle YYYY-AA-GG (sunucu Türkiye
 * saatiyle süzer).
 */
export type DonemSecimi = 'hepsi' | 'son30' | 'buay'
export const DONEMLER: readonly DonemSecimi[] = ['hepsi', 'son30', 'buay']

export interface DonemAraligi {
  bas?: string
  bit?: string
}

export function gunMetni(g: Date): string {
  return `${g.getFullYear()}-${String(g.getMonth() + 1).padStart(2, '0')}-${String(g.getDate()).padStart(2, '0')}`
}

export function donemAraligi(secim: DonemSecimi, bugun: Date): DonemAraligi {
  if (secim === 'hepsi') return {}
  const bit = gunMetni(bugun)
  if (secim === 'buay') return { bas: `${bit.slice(0, 8)}01`, bit }
  return { bas: gunMetni(new Date(bugun.getFullYear(), bugun.getMonth(), bugun.getDate() - 29)), bit }
}
