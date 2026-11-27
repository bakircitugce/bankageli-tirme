/**
 * Yalnız belge bölmesini yazdırır (T-53; K-86): yazdırma süresince gövdeye sınıf konur, stil.css o sınıf varken sayfanın geri kalanını
 * gizler ve yalnız data-yazdir işaretli alanı basar. Sınıf yalnız bu düğmeyle konur: başka sayfaların (KDV durumu, defterler) yazdırılması
 * etkilenmez. "İndir" yok: faturanın aslı şablonu çıkarılmış hâliyle saklanıyor, imzalı asıl değil — indirilen dosya aslı sanılırdı (K-86).
 */
export const YAZDIR_SINIFI = 'yazdir-belge'

export function belgeyiYazdir(): void {
  const govde = document.body
  const bitir = () => {
    govde.classList.remove(YAZDIR_SINIFI)
    window.removeEventListener('afterprint', bitir)
  }
  govde.classList.add(YAZDIR_SINIFI)
  window.addEventListener('afterprint', bitir)
  window.print()
}
