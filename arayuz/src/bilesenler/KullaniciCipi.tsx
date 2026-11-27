/**
 * Üst çubuktaki kullanıcı çipi — baş harfler, ad soyad, rol; tıklanınca Hesabım sayfası. Yanında Çıkış düğmesi.
 * Çıkış sunucuda başarısız olursa hata burada söylenir, oturum düşmez.
 */
import { LogOut } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'
import { hataAnahtari } from '../api/hataMesaji'
import { basHarfler } from '../bicim/ad'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'

export default function KullaniciCipi() {
  const { t } = useCeviri()
  const { kullanici, cikis } = useOturum()
  const [cikiliyor, cikiliyorAyarla] = useState(false)
  const [hata, hataAyarla] = useState<unknown>(null)
  if (!kullanici) return null

  async function cik() {
    cikiliyorAyarla(true)
    hataAyarla(null)
    try {
      await cikis()
    } catch (h) {
      hataAyarla(h)
      cikiliyorAyarla(false)
    }
  }

  return (
    <div className="flex items-center gap-2">
      <Link
        to="/hesap"
        className="flex items-center gap-2.5 rounded-xl py-1 pl-1 pr-3 transition-colors hover:bg-slate-100 focus-visible:outline-none focus-visible:ring-[3px] focus-visible:ring-vurgu/25"
        aria-label={t('kabuk.hesabim')}
        title={t('kabuk.hesabim')}
      >
        <span className="flex h-8 w-8 items-center justify-center rounded-full bg-gradient-to-br from-vurgu to-ana-acik text-xs font-semibold text-white" aria-hidden="true">
          {basHarfler(kullanici.ad_soyad)}
        </span>
        <span className="leading-tight">
          <span className="block text-[13px] font-medium text-slate-800">{kullanici.ad_soyad}</span>
          <span className="block text-[11px] text-slate-500">{t(`kullanici.rolAd.${kullanici.rol}`)}</span>
        </span>
      </Link>
      <button type="button" className="dugme-yumusak px-2 py-2" onClick={cik} disabled={cikiliyor} aria-label={t('kabuk.cikis')} title={t('kabuk.cikis')}>
        <LogOut className="h-4 w-4" aria-hidden="true" />
      </button>
      {hata !== null && (
        <span className="text-xs text-hata" role="alert">
          {t(hataAnahtari(hata))}
        </span>
      )}
    </div>
  )
}
