/**
 * Defter satırının açıklaması (T-19) — sunucu Türkçe cümle göndermez; belge türü, yön, numara ve karşı taraftan sözlükle kurulur
 * ("Alış faturası ABC… · Karşı taraf", "Z 42"); ters kayıtta başında "Ters kayıt:". Yevmiye ve muavin aynı metni gösterir.
 */
import type { FisBilgisi } from '../../api/raporlar'
import type { Anahtar } from '../../i18n/ceviri'

type Ceviri = (anahtar: Anahtar, degerler?: Record<string, string | number>) => string
/** Açıklamanın okuduğu alanlar (T-54: Bugün panosu da kullanır — sıradaki belge, son işlemler) */
export type FisOzeti = Pick<FisBilgisi, 'tur' | 'belge_turu' | 'yon' | 'numara' | 'karsi_taraf'>

export function fisAciklamasi(f: FisOzeti, t: Ceviri): string {
  const govde = f.belge_turu === 'z_raporu'
    ? t('zraporu.zNo', { no: f.numara })
    : f.belge_turu === 'banka' ? t('rapor.bankaFisi', { hesap: f.numara, banka: f.karsi_taraf })  // T-9 c
    : `${t(f.yon === 'gelen' ? 'rapor.alisFaturasi' : 'rapor.satisFaturasi')} ${f.numara} · ${f.karsi_taraf}`
  return f.tur === 'ters' ? `${t('rapor.ters')}: ${govde}` : govde
}
