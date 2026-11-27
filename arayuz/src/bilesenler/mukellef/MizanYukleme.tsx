/** Mizan yükleme — Excel seçilir, ham bayt olarak gider; sonuç özeti ve hata sözlükten. T-24: yalnız bakiyeli mizanda nedeni ve çaresi,
 * plana defterden eklenen hesap (sunucu gönderirse) ve yeniden üretilen bekleyen öneri sayısı. */
import { Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { mizanYukle, type MizanOzeti } from '../../api/mukellefler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim, Yukleniyor } from '../ortak'

type Durum = { tur: 'bos' } | { tur: 'yukleniyor' } | { tur: 'bitti'; ozet: MizanOzeti } | { tur: 'hata'; hata: unknown }

export default function MizanYukleme({ mukellefId, yuklendi }: { mukellefId: string; yuklendi: () => void }) {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'bos' })
  const girdi = useRef<HTMLInputElement>(null)

  async function sec(dosya: File | undefined) {
    if (!dosya) return
    durumAyarla({ tur: 'yukleniyor' })
    try {
      const ozet = await mizanYukle(mukellefId, dosya)
      durumAyarla({ tur: 'bitti', ozet })
      yuklendi()
    } catch (hata) {
      durumAyarla({ tur: 'hata', hata })
    } finally {
      if (girdi.current) girdi.current.value = ''
    }
  }

  return (
    <div className="flex flex-col gap-3">
      <input ref={girdi} type="file" accept=".xlsx" className="hidden" aria-label={t('mizan.dosyaSec')} onChange={(o) => void sec(o.target.files?.[0])} />
      <button type="button" className="dugme-ana self-start" onClick={() => girdi.current?.click()} disabled={durum.tur === 'yukleniyor'}>
        <Upload className="h-4 w-4" aria-hidden="true" />
        {t('mizan.yukle')}
      </button>
      {durum.tur === 'yukleniyor' && <Yukleniyor metin={t('mizan.okunuyor')} />}
      {durum.tur === 'bitti' && (
        <Bildirim ton="basari">
          {t('mizan.yuklendi', { kayit: durum.ozet.kayit_sayisi, banka: durum.ozet.banka_sayisi })}
          {(durum.ozet.defterden ?? 0) > 0 && <span className="block">{t('mizan.defterdenEklendi', { adet: durum.ozet.defterden ?? 0 })}</span>}
          {durum.ozet.yenilenen_oneri > 0 && <span className="block">{t('mizan.yenilenenOneri', { adet: durum.ozet.yenilenen_oneri })}</span>}
        </Bildirim>
      )}
      {durum.tur === 'bitti' && durum.ozet.yalniz_bakiyeli && <Bildirim ton="uyari">{t('mizan.yalnizBakiyeli')}</Bildirim>}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
    </div>
  )
}
