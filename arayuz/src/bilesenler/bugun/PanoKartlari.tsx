/**
 * Bugün panosunun dört kartı (T-54; K-86): işlenen fatura ve onaylanan fiş — dönemin sayısı ve önceki döneme göre eğilim (artış
 * yeşil; azalış gri: daha az fatura kötü demek değil; önceki dönemde yoksa yüzde yazılmaz); onay bekleyen ve kontrol gerekli — anlık
 * ("şu an": geçmişi tutulmuyor, eğilim uydurulmaz, K-86 d). Özelliği kapalı kartın sunucuda alanı yok: kart çizilmez. Dönem seçimi
 * (son 7 / 30 / 90 gün) sayfa başlığının sağında.
 */
import { AlertTriangle, CheckCheck, FileText, Inbox } from 'lucide-react'
import { PANO_GUNLERI, type Akis, type PanoGunu, type PanoKartlari as Kartlar } from '../../api/pano'
import { useCeviri } from '../../i18n/DilSaglayici'
import { egilim } from '../../pano/kurallar'
import { gunMu } from '../../pano/donem'
import { Istatistik } from '../durum'

function EgilimSatiri({ akis, gun }: { akis: Akis; gun: PanoGunu }) {
  const { t } = useCeviri()
  const e = egilim(akis)
  if (e.tur === 'artis') return <span className="font-medium text-basari">{t('pano.egilim.artis', { yuzde: e.yuzde, gun })}</span>
  if (e.tur === 'azalis') return <span>{t('pano.egilim.azalis', { yuzde: e.yuzde, gun })}</span>
  return <span>{t(`pano.egilim.${e.tur}`, { gun })}</span>
}

export default function PanoKartlari({ kartlar, gun }: { kartlar: Kartlar; gun: PanoGunu }) {
  const { t } = useCeviri()
  const { islenen_fatura: fatura, onaylanan_fis: fis, onay_bekleyen: bekleyen, kontrol_gerekli: kontrol } = kartlar
  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      {fatura && (
        <Istatistik etiket={t('pano.kart.islenenFatura')} deger={fatura.sayi} Simge={FileText} ton="vurgu" ipucu={<EgilimSatiri akis={fatura} gun={gun} />} />
      )}
      {fis && <Istatistik etiket={t('pano.kart.onaylananFis')} deger={fis.sayi} Simge={CheckCheck} ton="basari" ipucu={<EgilimSatiri akis={fis} gun={gun} />} />}
      {bekleyen !== undefined && <Istatistik etiket={t('pano.kart.onayBekleyen')} deger={bekleyen} Simge={Inbox} ton="notr" ipucu={t('pano.suAn')} />}
      {kontrol !== undefined && <Istatistik etiket={t('pano.kart.kontrolGerekli')} deger={kontrol} Simge={AlertTriangle} ton="uyari" ipucu={t('pano.suAn')} />}
    </div>
  )
}

export function DonemSecici({ gun, degistir }: { gun: PanoGunu; degistir: (gun: PanoGunu) => void }) {
  const { t } = useCeviri()
  return (
    <select className="alan w-auto py-1.5 text-sm" aria-label={t('pano.donem')} value={gun}
      onChange={(o) => { const g = Number(o.target.value); if (gunMu(g)) degistir(g) }}>
      {PANO_GUNLERI.map((g) => <option key={g} value={g}>{t('pano.gun', { gun: g })}</option>)}
    </select>
  )
}
