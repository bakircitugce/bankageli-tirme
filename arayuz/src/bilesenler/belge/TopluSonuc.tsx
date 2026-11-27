/**
 * Toplu fatura yüklemesinin özeti (T-50, K-83) — Belgeler'in "Belge yükle"si ve üstteki yükleme kutusu aynı özeti gösterir: kaç dosyada
 * kaç fatura okundu, eklendi, zaten vardı; bu mükellefin olmayan, okunamayan, paketlerde atlanan; sorunlu dosyalar adlarıyla (liste
 * kesilmez, kaydırılır); yükleme durduysa nedeni ve yüklenmeyen dosyalar.
 */
import { hataAnahtari, kodAnahtari } from '../../api/hataMesaji'
import { useCeviri } from '../../i18n/DilSaglayici'
import { ozetTonu, type TopluOzet } from '../../yukleme/toplu'
import { Bildirim } from '../ortak'

export default function TopluSonuc({ ozet }: { ozet: TopluOzet }) {
  const { t } = useCeviri()
  return (
    <Bildirim ton={ozetTonu(ozet)}>
      <span className="block">{t('toplu.sonuc', { dosya: ozet.dosya, okunan: ozet.okunan, eklenen: ozet.eklenen, mukerrer: ozet.mukerrer })}</span>
      {ozet.ilgisiz > 0 && <span className="block">{t('toplu.ilgisiz', { ilgisiz: ozet.ilgisiz })}</span>}
      {ozet.okunamayan > 0 && <span className="block">{t('toplu.okunamayan', { okunamayan: ozet.okunamayan })}</span>}
      {ozet.atlanan > 0 && <span className="block">{t('toplu.atlanan', { atlanan: ozet.atlanan, adlar: ozet.atlananlar.join(', ') })}</span>}
      {ozet.durduran != null && (
        <span className="block font-medium">{t('toplu.durdu', { neden: t(hataAnahtari(ozet.durduran)), adet: ozet.yuklenmeyen.length, adlar: ozet.yuklenmeyen.join(', ') })}</span>
      )}
      {ozet.sorunlar.length > 0 && (
        <ul aria-label={t('toplu.sorunlar')} className="mt-2 max-h-48 space-y-0.5 overflow-y-auto text-xs">
          {ozet.sorunlar.map((s, i) => (
            <li key={`${s.dosya}-${i}`}>
              <span className="kod">{s.dosya}</span> · {t(kodAnahtari(s.kod))} <span className="opacity-80">{s.mesaj}</span>
            </li>
          ))}
        </ul>
      )}
    </Bildirim>
  )
}
