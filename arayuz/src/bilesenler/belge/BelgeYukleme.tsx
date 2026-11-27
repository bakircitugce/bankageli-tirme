/**
 * Belge yükleme — XML ya da ZIP seçilir, ham bayt olarak gider; sonuç sayılarla söylenir (okunan, eklenen, zaten vardı,
 * hatalı, atlanan), okunamayan dosyalar ve atlananlar listelenir. Tek dosya okunamazsa sunucunun kodu sözlükten.
 * T-50 (K-83; bayrak toplu_yukleme): birden çok dosya seçilebilir; sırayla yüklenir (yukleme/toplu.ts), ilerleme "3 / 12", sonuç tek
 * özette (TopluSonuc). Bir dosya seçilince eskisi gibi; bayrak kapalıyken bir seferde bir dosya.
 */
import { Upload } from 'lucide-react'
import { useRef, useState } from 'react'
import { belgeYukle, type YuklemeSonucu } from '../../api/belgeler'
import { hataAnahtari, kodAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { faturalariYukle, type TopluOzet } from '../../yukleme/toplu'
import { Bildirim, Yukleniyor } from '../ortak'
import TopluSonuc from './TopluSonuc'

type Durum = { tur: 'bos' } | { tur: 'yukleniyor' } | { tur: 'bitti'; sonuc: YuklemeSonucu } | { tur: 'hata'; hata: unknown }
  | { tur: 'toplu'; sira: number; toplam: number; dosya: string } | { tur: 'topluBitti'; ozet: TopluOzet }

export default function BelgeYukleme({ mukellefId, yuklendi }: { mukellefId: string; yuklendi: () => void }) {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'bos' })
  const girdi = useRef<HTMLInputElement>(null)
  const { kullanici } = useOturum()
  const toplu = kullanici?.ozellikler.toplu_yukleme ?? false

  async function sec(dosyalar: FileList | null) {
    const liste = Array.from(dosyalar ?? [])
    if (toplu && liste.length > 1) return topluYukle(liste)
    const dosya = liste[0]
    if (!dosya) return
    durumAyarla({ tur: 'yukleniyor' })
    try {
      const sonuc = await belgeYukle(mukellefId, dosya)
      durumAyarla({ tur: 'bitti', sonuc })
      if (sonuc.eklenen > 0) yuklendi()
    } catch (hata) {
      durumAyarla({ tur: 'hata', hata })
    } finally {
      if (girdi.current) girdi.current.value = ''
    }
  }

  // T-50: birden çok dosya sırayla; liste bir fatura bile eklendiyse yenilenir
  async function topluYukle(liste: File[]) {
    if (girdi.current) girdi.current.value = ''
    const ozet = await faturalariYukle(mukellefId, liste, (sira, dosya) => durumAyarla({ tur: 'toplu', sira, toplam: liste.length, dosya: dosya.name }))
    durumAyarla({ tur: 'topluBitti', ozet })
    if (ozet.eklenen > 0) yuklendi()
  }

  return (
    <div className="flex flex-col items-end gap-3">
      <input ref={girdi} type="file" accept=".xml,.zip" multiple={toplu} className="hidden" aria-label={t('belge.dosyaSec')} onChange={(o) => void sec(o.target.files)} />
      <button type="button" className="dugme-ana" onClick={() => girdi.current?.click()} disabled={durum.tur === 'yukleniyor' || durum.tur === 'toplu'}>
        <Upload className="h-4 w-4" aria-hidden="true" />
        {t('belge.yukle')}
      </button>
      {durum.tur === 'yukleniyor' && <Yukleniyor metin={t('belge.okunuyor')} />}
      {durum.tur === 'toplu' && (
        <div className="flex items-center gap-3"><span className="kod max-w-[16rem] truncate">{durum.dosya}</span>
          <Yukleniyor metin={t('toplu.yukleniyor', { sira: durum.sira, toplam: durum.toplam })} /></div>
      )}
      {durum.tur === 'topluBitti' && <div className="w-full"><TopluSonuc ozet={durum.ozet} /></div>}
      {durum.tur === 'hata' && (
        <div className="w-full">
          <Bildirim ton="hata">
            {t(hataAnahtari(durum.hata))}
            {durum.hata instanceof ApiHatasi && durum.hata.ayrinti && <span className="block text-xs opacity-80">{durum.hata.ayrinti}</span>}
          </Bildirim>
        </div>
      )}
      {durum.tur === 'bitti' && (
        <div className="w-full">
          <Bildirim ton={durum.sonuc.hatali > 0 ? 'uyari' : 'basari'}>
            {t('belge.sonuc', { okunan: durum.sonuc.okunan, eklenen: durum.sonuc.eklenen, mukerrer: durum.sonuc.mukerrer, hatali: durum.sonuc.hatali, atlanan: durum.sonuc.atlanan })}
            {durum.sonuc.hatalar.length > 0 && (
              <ul className="mt-2 space-y-0.5 text-xs">
                {durum.sonuc.hatalar.map((h, i) => (
                  <li key={`${h.dosya}-${i}`}>
                    <span className="kod">{h.dosya}</span> · {t(kodAnahtari(h.kod))} <span className="opacity-80">{h.mesaj}</span>
                  </li>
                ))}
              </ul>
            )}
            {durum.sonuc.atlananlar.length > 0 && (
              <div className="mt-2 text-xs opacity-80">
                {t('belge.atlananlar')}: {durum.sonuc.atlananlar.join(', ')}
              </div>
            )}
          </Bildirim>
        </div>
      )}
    </div>
  )
}
