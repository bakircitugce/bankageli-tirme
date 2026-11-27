/** Yeni kullanıcı formu — kullanıcı adı, ad soyad, rol, şifre. Sunucunun alan hatası alanın altında; zayıf şifrenin nedeni sözlükten. */
import { useState, type FormEvent } from 'react'
import { alanHataMetni, genelHataMi, hataAnahtari } from '../../api/hataMesaji'
import { kullaniciEkle, type Kullanici } from '../../api/kullanicilar'
import type { Rol } from '../../api/oturum'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'

const ROLLER: readonly Rol[] = ['personel', 'yonetici']

export default function YeniKullaniciFormu({ eklendi, vazgec }: { eklendi: (k: Kullanici) => void; vazgec: () => void }) {
  const { t } = useCeviri()
  const [kullaniciAdi, kullaniciAdiAyarla] = useState('')
  const [adSoyad, adSoyadAyarla] = useState('')
  const [rol, rolAyarla] = useState<Rol>('personel')
  const [sifre, sifreAyarla] = useState('')
  const [hata, hataAyarla] = useState<unknown>(null)
  const [gonderiliyor, gonderiliyorAyarla] = useState(false)
  const alanHatasi = (alan: string) => alanHataMetni(t, hata, alan)

  async function gonder(olay: FormEvent) {
    olay.preventDefault()
    hataAyarla(null)
    gonderiliyorAyarla(true)
    try {
      eklendi(await kullaniciEkle({ kullanici_adi: kullaniciAdi.trim().toLowerCase(), ad_soyad: adSoyad.trim(), sifre, rol }))
    } catch (h) {
      hataAyarla(h)
    } finally {
      gonderiliyorAyarla(false)
    }
  }

  return (
    <form onSubmit={gonder} className="kart p-6" aria-label={t('kullanici.yeni')}>
      <h2 className="mb-4 text-lg font-semibold text-slate-900">{t('kullanici.yeni')}</h2>
      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label className="etiket" htmlFor="yeni-kullanici-adi">{t('kullanici.kullaniciAdi')}</label>
          <input id="yeni-kullanici-adi" className="alan font-mono" value={kullaniciAdi} onChange={(o) => kullaniciAdiAyarla(o.target.value)} autoComplete="off" required minLength={3} maxLength={40} />
          <div className="mt-1 text-xs text-slate-400">{t('kullanici.kullaniciAdiIpucu')}</div>
          {alanHatasi('kullanici_adi') && <div className="mt-1 text-xs text-hata">{alanHatasi('kullanici_adi')}</div>}
        </div>
        <div>
          <label className="etiket" htmlFor="yeni-ad-soyad">{t('kullanici.adSoyad')}</label>
          <input id="yeni-ad-soyad" className="alan" value={adSoyad} onChange={(o) => adSoyadAyarla(o.target.value)} autoComplete="off" required minLength={2} />
        </div>
        <div>
          <label className="etiket" htmlFor="yeni-rol">{t('kullanici.rol')}</label>
          <select id="yeni-rol" className="alan" value={rol} onChange={(o) => rolAyarla(o.target.value as Rol)}>
            {ROLLER.map((r) => (
              <option key={r} value={r}>
                {t(`kullanici.rolAd.${r}`)}
              </option>
            ))}
          </select>
          {alanHatasi('rol') && <div className="mt-1 text-xs text-hata">{alanHatasi('rol')}</div>}
        </div>
        <div>
          <label className="etiket" htmlFor="yeni-sifre">{t('kullanici.sifre')}</label>
          <input id="yeni-sifre" type="password" className="alan" value={sifre} onChange={(o) => sifreAyarla(o.target.value)} autoComplete="new-password" required minLength={8} />
          <div className="mt-1 text-xs text-slate-400">{t('kullanici.sifreIpucu')}</div>
          {alanHatasi('sifre') && <div className="mt-1 text-xs text-hata">{alanHatasi('sifre')}</div>}
        </div>
      </div>
      {genelHataMi(hata) && (
        <div className="mt-4">
          <Bildirim ton="hata">{t(hataAnahtari(hata))}</Bildirim>
        </div>
      )}
      <div className="mt-5 flex gap-2">
        <button type="submit" className="dugme-ana" disabled={gonderiliyor}>{t('genel.kaydet')}</button>
        <button type="button" className="dugme-ikincil" onClick={vazgec}>{t('genel.iptal')}</button>
      </div>
    </form>
  )
}
