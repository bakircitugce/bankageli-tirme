/**
 * Üst çubuktaki bildirim zili (T-55; K-86; ozellikler.pano): sunucunun şu an geçerli bildirimleri — onay bekleyen, mizanı eski / yok,
 * lisans bitiyor, yedek (yalnız yöneticiye; birden çok uyarıda en önemlisi, Bugün'deki yedek satırıyla aynı sıra: oneCikanUyari). Zilin
 * üstünde bildirim sayısı (sıfırsa yok); basınca liste açılır, her bildirim işin yerine götürür. Sayfa değişince, dakikada bir ve onay
 * kararından sonra (menüdeki sayıyla aynı duyuru) yenilenir; alınamazsa sayı gösterilmez (uydurulmaz). Esc ve dışarı tıklama kapatır.
 */
import { Bell } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router'
import { bildirimler as bildirimleriGetir, type Bildirim } from '../../api/bildirimler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { ONAY_SAYILARI_DEGISTI } from '../../onay/sayilarOlayi'
import { useOturum } from '../../oturum/OturumSaglayici'
import { oneCikanUyari } from '../../yedek/bicim'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: Bildirim[] } | { tur: 'hata' }

export default function BildirimZili() {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  const { pathname } = useLocation()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [acik, acikAyarla] = useState(false)
  const kutu = useRef<HTMLDivElement>(null)
  const yonetici = kullanici?.rol === 'yonetici'
  const yapilacaklar = kullanici?.ozellikler?.bugun_yapilacaklar ?? false

  useEffect(() => {
    let gecerli = true
    const getir = () => {
      // Alınamazsa eski liste de gösterilmez (bayat sayı uydurulmaz)
      bildirimleriGetir().then((c) => { if (gecerli) durumAyarla({ tur: 'hazir', liste: c.bildirimler }) }, () => { if (gecerli) durumAyarla({ tur: 'hata' }) })
    }
    getir()
    const zamanlayici = window.setInterval(getir, 60_000)
    window.addEventListener(ONAY_SAYILARI_DEGISTI, getir)
    return () => {
      gecerli = false
      window.clearInterval(zamanlayici)
      window.removeEventListener(ONAY_SAYILARI_DEGISTI, getir)
    }
  }, [pathname])

  useEffect(() => {
    if (!acik) return
    const disari = (o: MouseEvent) => { if (!kutu.current?.contains(o.target as Node)) acikAyarla(false) }
    const tus = (o: globalThis.KeyboardEvent) => { if (o.key === 'Escape') acikAyarla(false) }
    document.addEventListener('mousedown', disari)
    document.addEventListener('keydown', tus)
    return () => { document.removeEventListener('mousedown', disari); document.removeEventListener('keydown', tus) }
  }, [acik])

  function satir(b: Bildirim): { metin: string; yol: string | null; not?: string } {
    if (b.tur === 'onay_bekleyen') return { metin: t('pano.bildirim.onay_bekleyen', { sayi: b.sayi }), yol: '/onay' }
    if (b.tur === 'mizan_eski' || b.tur === 'mizan_yok') return { metin: t(`pano.bildirim.${b.tur}`, { sayi: b.sayi }), yol: yapilacaklar ? '/' : '/mukellefler' }
    if (b.tur === 'lisans_bitiyor') {
      return { metin: t('pano.bildirim.lisans_bitiyor', { gun: b.kalan_gun }), yol: yonetici ? '/lisans' : null, not: yonetici ? undefined : t('pano.bildirim.yoneticiye') }
    }
    const uyari = oneCikanUyari(b.uyarilar)
    return { metin: uyari ? t(`pano.bildirim.yedek.${uyari}`) : t('pano.bildirim.yedekGenel'), yol: '/yedekler' }
  }

  const liste = durum.tur === 'hazir' ? durum.liste : []
  const sayi = liste.length
  return (
    <div ref={kutu} className="relative">
      <button type="button" className="relative flex h-8 w-8 items-center justify-center rounded-lg text-slate-500 hover:bg-slate-100"
        aria-label={sayi ? t('pano.bildirim.acSayili', { sayi }) : t('pano.bildirim.ac')} aria-expanded={acik} onClick={() => acikAyarla((a) => !a)}>
        <Bell className="h-[18px] w-[18px]" aria-hidden="true" />
        {sayi > 0 && (
          <span className="absolute -right-1 -top-1 min-w-[18px] rounded-full bg-hata px-1 text-center text-[11px] font-semibold leading-[18px] text-white" aria-hidden="true">
            {sayi}
          </span>
        )}
      </button>
      {acik && (
        <div className="absolute right-0 top-full z-20 mt-1 w-80 rounded-xl border border-cizgi bg-white p-2 shadow-lg" role="region" aria-label={t('pano.bildirim.baslik')}>
          <div className="px-2 pb-1 pt-1 text-xs font-semibold text-slate-500">{t('pano.bildirim.baslik')}</div>
          {durum.tur === 'yukleniyor' && <p className="px-2 py-1.5 text-sm text-slate-500" role="status">{t('genel.yukleniyor')}</p>}
          {durum.tur === 'hata' && <p className="px-2 py-1.5 text-sm text-slate-500">{t('pano.bildirim.alinamadi')}</p>}
          {durum.tur === 'hazir' && liste.length === 0 && <p className="px-2 py-1.5 text-sm text-slate-500">{t('pano.bildirim.yok')}</p>}
          {liste.length > 0 && (
            <ul>
              {liste.map((b) => {
                const s = satir(b)
                return (
                  <li key={b.tur}>
                    {s.yol ? (
                      <Link to={s.yol} onClick={() => acikAyarla(false)} className="block rounded-lg px-2 py-2 text-sm text-slate-800 hover:bg-slate-50">{s.metin}</Link>
                    ) : (
                      <div className="px-2 py-2 text-sm text-slate-800">{s.metin}{s.not && <span className="block text-xs text-slate-500">{s.not}</span>}</div>
                    )}
                  </li>
                )
              })}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
