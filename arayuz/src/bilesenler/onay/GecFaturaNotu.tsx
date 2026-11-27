/**
 * Geç gelen fatura notu (T-17 b; K-39) — karar panelinde dönem seçicinin altında. Satırlar kurala göre kurulduysa nedenler sözlükten
 * (gecFatura.neden.*; hesap ve dönem yer tutucularıyla); kurulmadıysa (müşavir elle düzeltiyordu ya da vazgeçti) "kurala göre yeniden
 * kur" düğmesi; önizleme alınamadıysa hata metni; süresi geçmiş KDV indirilecek hesapta duruyorsa açık uyarı (K-39 d). Kaydetmez.
 */
import { RotateCcw } from 'lucide-react'
import type { GecFaturaNedeni } from '../../api/onay'
import { hataAnahtari } from '../../api/hataMesaji'
import { ayYaz } from '../../bicim/takvim'
import type { Anahtar } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'

export type GecDurumu = { tur: 'yok' } | { tur: 'yukleniyor' } | { tur: 'kuruldu'; nedenler: GecFaturaNedeni[]; elle: boolean } | { tur: 'bekliyor' }
  | { tur: 'hata'; hata: unknown }

const BILINEN = ['gec_fatura_gider', 'gec_fatura_mal', 'gec_fatura_kdv', 'gec_fatura_kdv_kalir', 'gec_fatura_sabit', 'gec_fatura_hesap_yok']

export default function GecFaturaNotu({ durum, sureGecmisKdv, yenidenKur, mesgul }: {
  durum: GecDurumu
  sureGecmisKdv: boolean
  yenidenKur: () => void
  mesgul: boolean
}) {
  const { t, dil } = useCeviri()
  if (durum.tur === 'yok' && !sureGecmisKdv) return null
  const metin = (n: GecFaturaNedeni) => BILINEN.includes(n.kod)
    ? t(`gecFatura.neden.${n.kod}` as Anahtar, { yil: String(n.yil ?? ''), hesap: n.hesap ?? '', son: ayYaz(n.son_donem, dil) })
    : t('gecFatura.neden.bilinmeyen')
  return (
    <section className="mt-4 flex flex-col gap-2" aria-label={t('gecFatura.baslik')}>
      {durum.tur === 'yukleniyor' && <Bildirim ton="bilgi">{t('gecFatura.yukleniyor')}</Bildirim>}
      {durum.tur === 'kuruldu' && (
        <Bildirim ton="uyari">
          <p className="font-medium">{t('gecFatura.kuruldu')}</p>
          <ul className="mt-1 list-disc pl-5">{durum.nedenler.map((n) => <li key={n.kod}>{metin(n)}</li>)}</ul>
        </Bildirim>
      )}
      {durum.tur === 'bekliyor' && (
        <Bildirim ton="uyari">
          <p>{t('gecFatura.bekliyor')}</p>
          <button type="button" className="dugme-yumusak mt-2 px-2 py-1 text-xs" disabled={mesgul} onClick={yenidenKur}>
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            {t('gecFatura.yenidenKur')}
          </button>
        </Bildirim>
      )}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t('gecFatura.alinamadi', { neden: t(hataAnahtari(durum.hata)) })}</Bildirim>}
      {sureGecmisKdv && <Bildirim ton="hata">{t('gecFatura.sureGecmisKdv')}</Bildirim>}
    </section>
  )
}
