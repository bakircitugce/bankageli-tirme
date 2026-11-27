/**
 * Onay sayıları değişti (T-53; K-86): onay sayfası karar verilince duyurur, kabuk menüdeki bekleyen sayısını yeniden alır (sayfa
 * değişmeden de güncel kalsın). Tarayıcının kendi olay düzeni: ayrı bir durum deposu yok.
 */
export const ONAY_SAYILARI_DEGISTI = 'constat:onay-sayilari-degisti'

export const onaySayilariDegisti = (): void => {
  window.dispatchEvent(new Event(ONAY_SAYILARI_DEGISTI))
}
