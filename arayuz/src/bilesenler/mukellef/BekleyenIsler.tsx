/**
 * Özet sekmesinde bekleyen işler (T-32 deneme): onay bekleyen belge, karar bekleyen banka hareketi, Luca'ya aktarılmayı bekleyen kayıt —
 * her satır tıklanınca işin yapıldığı yere gider. Sayılar sunucudan; alınamayan sayı "—" (uydurulmaz, sıfır sanılmaz). Özelliği kapalı
 * satır hiç çizilmez (kural 8). Hepsi sıfırsa "Bekleyen iş yok".
 */
import { ArrowRight, CheckCircle2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { aktarimDurumu } from '../../api/aktarim'
import { eslesmeListesi } from '../../api/eslesmeler'
import { onaySayilari } from '../../api/onay'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { BolumBasligi } from '../ortak'

type Sayi = number | null | undefined // undefined: yükleniyor · null: alınamadı

export default function BekleyenIsler({ mukellefId }: { mukellefId: string }) {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  const onayAcik = kullanici?.ozellikler?.onay_kuyrugu ?? false
  const bankaAcik = kullanici?.ozellikler?.banka_eslestirme ?? false
  const aktarimAcik = kullanici?.ozellikler?.luca_aktarim ?? false
  const [onay, onayAyarla] = useState<Sayi>(undefined)
  const [banka, bankaAyarla] = useState<Sayi>(undefined)
  const [aktarim, aktarimAyarla] = useState<Sayi>(undefined)

  useEffect(() => {
    let gecerli = true
    const yaz = (ayarla: (s: Sayi) => void) => [(n: number) => gecerli && ayarla(n), () => gecerli && ayarla(null)] as const
    // Onay: sunucunun sayımı (kuyruk listesi 500'de kesilir, uzunluğu sayı değildir). Banka: kararı bekleyen hareket — taranmamışlar da
    // dahil (eşleştirme bölümünün "N bekliyor"u); öneri sayısı "eşleşme yok"u da içerdiği için ikisi toplanmaz (6 ↔ 4, tarayıcıda görüldü).
    if (onayAcik) onaySayilari(mukellefId).then((c) => c.bekleyen).then(...yaz(onayAyarla))
    if (bankaAcik) eslesmeListesi(mukellefId).then((c) => c.sayilar.bekleyen_hareket).then(...yaz(bankaAyarla))
    if (aktarimAcik) aktarimDurumu(mukellefId).then((c) => c.bekleyen).then(...yaz(aktarimAyarla))
    return () => { gecerli = false }
  }, [mukellefId, onayAcik, bankaAcik, aktarimAcik])

  const satirlar = [
    onayAcik && { anahtar: 'onay', sayi: onay, metin: t('mukellef.bekleyen.onay'), yol: '/onay' },
    bankaAcik && { anahtar: 'banka', sayi: banka, metin: t('mukellef.bekleyen.banka'), yol: `/mukellefler/${mukellefId}/banka` },
    aktarimAcik && { anahtar: 'aktarim', sayi: aktarim, metin: t('mukellef.bekleyen.aktarim'), yol: `/mukellefler/${mukellefId}/kayitlar` },
  ].filter((s): s is { anahtar: string; sayi: Sayi; metin: string; yol: string } => Boolean(s))
  if (satirlar.length === 0) return null // hiçbir özellik açık değil: bilgi yok, "iş yok" da denmez
  const hepsiSifir = satirlar.every((s) => s.sayi === 0)

  return (
    <section className="kart p-6">
      <BolumBasligi>{t('mukellef.bekleyen.baslik')}</BolumBasligi>
      {hepsiSifir ? (
        <p className="flex items-center gap-2 text-sm text-basari">
          <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          {t('mukellef.bekleyen.yok')}
        </p>
      ) : (
        <ul className="divide-y divide-slate-100">
          {satirlar.map((s) => (
            <li key={s.anahtar}>
              <Link to={s.yol} className="group flex items-center gap-3 py-2.5 text-sm text-slate-700 hover:text-slate-900">
                <span className={`min-w-10 rounded-lg px-2 py-0.5 text-center font-semibold tabular-nums ${
                  s.sayi ? 'bg-uyari-yumusak text-uyari' : 'bg-slate-100 text-slate-500'}`}>
                  {s.sayi === undefined ? <span className="inline-block h-3 w-4 animate-pulse rounded bg-slate-200 align-middle" /> : s.sayi === null ? '—' : s.sayi}
                </span>
                <span className="flex-1">{s.metin}</span>
                <ArrowRight className="h-4 w-4 text-slate-300 transition-colors group-hover:text-vurgu" aria-hidden="true" />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
