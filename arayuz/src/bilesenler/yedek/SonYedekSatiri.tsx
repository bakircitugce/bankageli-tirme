/**
 * Bugün sayfasında yedek satırı (T-12 c; K-25) — yalnız yönetici ve ozellikler.yedekler (üst bileşen karar verir): "Son yedek: …,
 * doğrulandı" ve varsa öne çıkan uyarı (otomatik yedek çalışmıyor, yedek yok, iki günden eski, parola yok, ikinci yer yok), Yedekler
 * sayfasına bağlantı. Durum alınamazsa satır çıkmaz: Bugün'ün geri kalanını düşürmez.
 */
import { DatabaseBackup } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { yedekDurumu, type YedekDurumu } from '../../api/yedekler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { oneCikanUyari, zamanYaz } from '../../yedek/bicim'

export default function SonYedekSatiri() {
  const { t, dil } = useCeviri()
  const [veri, veriAyarla] = useState<YedekDurumu | null>(null)
  useEffect(() => {
    let gecerli = true
    yedekDurumu().then((v) => { if (gecerli) veriAyarla(v) }, () => undefined)
    return () => { gecerli = false }
  }, [])
  if (!veri) return null
  const uyari = oneCikanUyari(veri.uyarilar)
  return (
    <Link to="/yedekler" className={`mt-3 flex items-center gap-2 text-xs hover:underline ${uyari ? 'font-medium text-amber-700' : 'text-slate-500'}`}>
      <DatabaseBackup className="h-3.5 w-3.5" aria-hidden="true" />
      <span>{veri.son_yedek ? t('yedekler.bugun.son', { zaman: zamanYaz(veri.son_yedek.alindi, dil) }) : t('yedekler.bugun.yok')}</span>
      {uyari && <span>{t(`yedekler.kisa.${uyari}`)}</span>}
    </Link>
  )
}
