/**
 * Şifre değiştirme formu (Hesabım) — mevcut şifre, yeni şifre, yeni şifre tekrar. Tekrar tutmazsa sunucuya gitmez.
 * Sunucunun alan hatası alanın altında (mevcut yanlış, zayıf, aynı); başarıda kapatılan öteki oturum sayısı söylenir.
 */
import { useState, type FormEvent } from 'react'
import { alanHataMetni, genelHataMi, hataAnahtari } from '../../api/hataMesaji'
import { sifreDegistir } from '../../api/hesap'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'

export default function SifreFormu() {
  const { t } = useCeviri()
  const [mevcut, mevcutAyarla] = useState('')
  const [yeni, yeniAyarla] = useState('')
  const [tekrar, tekrarAyarla] = useState('')
  const [uyusmuyor, uyusmuyorAyarla] = useState(false)
  const [hata, hataAyarla] = useState<unknown>(null)
  const [kapatilan, kapatilanAyarla] = useState<number | null>(null)
  const [gonderiliyor, gonderiliyorAyarla] = useState(false)
  const alanHatasi = (alan: string) => alanHataMetni(t, hata, alan)

  async function gonder(olay: FormEvent) {
    olay.preventDefault()
    hataAyarla(null)
    kapatilanAyarla(null)
    if (yeni !== tekrar) {
      uyusmuyorAyarla(true)
      return
    }
    uyusmuyorAyarla(false)
    gonderiliyorAyarla(true)
    try {
      const sonuc = await sifreDegistir(mevcut, yeni)
      kapatilanAyarla(sonuc.kapatilan_oturum)
      mevcutAyarla('')
      yeniAyarla('')
      tekrarAyarla('')
    } catch (h) {
      hataAyarla(h)
    } finally {
      gonderiliyorAyarla(false)
    }
  }

  return (
    <form onSubmit={gonder} className="kart p-6" aria-label={t('hesap.sifreDegistir')}>
      <h2 className="mb-4 text-lg font-semibold text-slate-900">{t('hesap.sifreDegistir')}</h2>
      {kapatilan !== null && (
        <div className="mb-4">
          <Bildirim ton="basari">
            {t('hesap.degisti')}
            {kapatilan > 0 && ` ${t('hesap.otekiOturumlar', { adet: kapatilan })}`}
          </Bildirim>
        </div>
      )}
      <div className="grid gap-4 sm:max-w-sm">
        <div>
          <label className="etiket" htmlFor="mevcut-sifre">{t('hesap.mevcutSifre')}</label>
          <input id="mevcut-sifre" type="password" className="alan" value={mevcut} onChange={(o) => mevcutAyarla(o.target.value)} autoComplete="current-password" required />
          {alanHatasi('mevcut_sifre') && <div className="mt-1 text-xs text-hata">{alanHatasi('mevcut_sifre')}</div>}
        </div>
        <div>
          <label className="etiket" htmlFor="yeni-sifre-1">{t('hesap.yeniSifre')}</label>
          <input id="yeni-sifre-1" type="password" className="alan" value={yeni} onChange={(o) => yeniAyarla(o.target.value)} autoComplete="new-password" required minLength={8} />
          <div className="mt-1 text-xs text-slate-400">{t('kullanici.sifreIpucu')}</div>
          {alanHatasi('yeni_sifre') && <div className="mt-1 text-xs text-hata">{alanHatasi('yeni_sifre')}</div>}
        </div>
        <div>
          <label className="etiket" htmlFor="yeni-sifre-2">{t('hesap.yeniSifreTekrar')}</label>
          <input id="yeni-sifre-2" type="password" className="alan" value={tekrar} onChange={(o) => tekrarAyarla(o.target.value)} autoComplete="new-password" required />
          {uyusmuyor && <div className="mt-1 text-xs text-hata">{t('hesap.tekrarUyusmuyor')}</div>}
        </div>
      </div>
      {genelHataMi(hata) && (
        <div className="mt-4">
          <Bildirim ton="hata">{t(hataAnahtari(hata))}</Bildirim>
        </div>
      )}
      <div className="mt-5">
        <button type="submit" className="dugme-ana" disabled={gonderiliyor}>{t('hesap.degistir')}</button>
      </div>
    </form>
  )
}
