/**
 * Ekstre yükleme — Excel, CSV ya da MT940 (PDF bayrağı açıksa PDF de; ozellikler.ekstre_pdf, kapalıyken seçici PDF almaz ve metin
 * PDF'i anmaz) seçilir, ham bayt olarak gider; sonuç sayılarla söylenir (ekstre ve hareket: eklenen, zaten vardı). Okunamayan
 * dosyada sunucunun kodu sözlükten, nedeni ve satırı altında.
 */
import { Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import { ekstreYukle, type EkstreYuklemeSonucu } from '../../api/ekstreler'
import { hataAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { Bildirim, Yukleniyor } from '../ortak'

type Durum = { tur: 'bos' } | { tur: 'yukleniyor' } | { tur: 'bitti'; sonuc: EkstreYuklemeSonucu } | { tur: 'hata'; hata: unknown }
const UZANTILAR = '.xlsx,.csv,.txt,.sta,.940,.mt940'

export default function EkstreYukleme({ mukellefId, yuklendi }: { mukellefId: string; yuklendi: () => void }) {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  const pdfAcik = kullanici?.ozellikler?.ekstre_pdf ?? false
  const [durum, durumAyarla] = useState<Durum>({ tur: 'bos' })
  const girdi = useRef<HTMLInputElement>(null)

  async function sec(dosya: File | undefined) {
    if (!dosya) return
    durumAyarla({ tur: 'yukleniyor' })
    try {
      const sonuc = await ekstreYukle(mukellefId, dosya)
      durumAyarla({ tur: 'bitti', sonuc })
      if (sonuc.eklenen > 0) yuklendi()
    } catch (hata) {
      durumAyarla({ tur: 'hata', hata })
    } finally {
      if (girdi.current) girdi.current.value = ''
    }
  }

  return (
    <div className="flex flex-col items-end gap-3">
      <input ref={girdi} type="file" accept={pdfAcik ? `${UZANTILAR},.pdf` : UZANTILAR} className="hidden" aria-label={t(pdfAcik ? 'ekstre.dosyaSecPdf' : 'ekstre.dosyaSec')}
        onChange={(o) => void sec(o.target.files?.[0])} />
      <button type="button" className="dugme-ana" onClick={() => girdi.current?.click()} disabled={durum.tur === 'yukleniyor'}>
        <Upload className="h-4 w-4" aria-hidden="true" />
        {t('ekstre.yukle')}
      </button>
      {durum.tur === 'yukleniyor' && <Yukleniyor metin={t('ekstre.okunuyor')} />}
      {durum.tur === 'hata' && (
        <div className="w-full">
          <Bildirim ton="hata">
            {t(hataAnahtari(durum.hata))}
            {durum.hata instanceof ApiHatasi && durum.hata.ayrinti && (
              <span className="block text-xs opacity-80">
                {durum.hata.ayrinti}
                {typeof durum.hata.ek.satir === 'number' && ` · ${t('ekstre.satir', { satir: durum.hata.ek.satir })}`}
              </span>
            )}
          </Bildirim>
        </div>
      )}
      {durum.tur === 'bitti' && (
        <div className="w-full">
          <Bildirim ton={durum.sonuc.eklenen > 0 ? 'basari' : 'uyari'}>
            {t('ekstre.sonuc', { okunan: durum.sonuc.okunan, eklenen: durum.sonuc.eklenen, mukerrer: durum.sonuc.mukerrer, hareket_eklenen: durum.sonuc.hareket_eklenen, hareket_mukerrer: durum.sonuc.hareket_mukerrer })}
          </Bildirim>
        </div>
      )}
    </div>
  )
}
