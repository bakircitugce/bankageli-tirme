/**
 * Açılış sözleşmesi kapısı (T-31, K-52) — oturum var ama bu girişte sözleşme kabul edilmediyse korumalı alanın yerine çizilir: metin
 * (sunucudan), "Okudum, anladım, kabul ediyorum" kutusu işaretlenmeden "Kabul et ve devam et" kapalı; "Kabul etmiyorum, çık" oturumu
 * kapatır. Sözleşme bu arada değiştiyse (409) güncel metin yeniden alınır. Metnin dili Türkçedir (bağlayıcı metin); İngilizce ekranda
 * bunu söyleyen bir not çıkar.
 */
import { FileSignature, LogOut } from 'lucide-react'
import { useEffect, useState } from 'react'
import { ApiHatasi } from '../api/istemci'
import { hataAnahtari } from '../api/hataMesaji'
import { sozlesmeGetir, sozlesmeKabulEt, type Sozlesme } from '../api/sozlesme'
import { Bildirim, Yukleniyor } from '../bilesenler/ortak'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; sozlesme: Sozlesme } | { tur: 'hata'; hata: unknown }

export default function SozlesmeKapisi() {
  const { t, dil } = useCeviri()
  const { cikis, sozlesmeKabulEdildi } = useOturum()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [okudum, okudumAyarla] = useState(false)
  const [mesgul, mesgulAyarla] = useState(false)
  const [hata, hataAyarla] = useState<unknown>(null)

  function yukle() {
    sozlesmeGetir().then((sozlesme) => durumAyarla({ tur: 'hazir', sozlesme }), (h: unknown) => durumAyarla({ tur: 'hata', hata: h }))
  }
  useEffect(() => {
    let gecerli = true
    sozlesmeGetir().then((sozlesme) => { if (gecerli) durumAyarla({ tur: 'hazir', sozlesme }) }, (h: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata: h }) })
    return () => { gecerli = false }
  }, [])

  async function kabulEt(surum: string) {
    mesgulAyarla(true)
    hataAyarla(null)
    try {
      await sozlesmeKabulEt(surum)
      sozlesmeKabulEdildi()
    } catch (h) {
      hataAyarla(h)
      if (h instanceof ApiHatasi && h.kod === 'sozlesme_degisti') {
        okudumAyarla(false)
        yukle()
      }
    } finally {
      mesgulAyarla(false)
    }
  }

  return (
    <div className="flex min-h-screen items-start justify-center bg-slate-50 px-4 py-10">
      <div className="kart w-full max-w-3xl p-6">
        <h1 className="flex items-center gap-2 text-xl font-semibold text-slate-900">
          <FileSignature className="h-5 w-5 text-vurgu" aria-hidden="true" />
          {t('sozlesme.baslik')}
        </h1>
        <p className="mt-1 text-sm text-slate-600">{t('sozlesme.aciklama')}</p>
        {dil === 'en' && <p className="mt-1 text-xs text-slate-500">{t('sozlesme.dilNotu')}</p>}
        {durum.tur === 'yukleniyor' && <div className="mt-6"><Yukleniyor metin={t('genel.yukleniyor')} /></div>}
        {durum.tur === 'hata' && <div className="mt-6"><Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim></div>}
        {durum.tur === 'hazir' && (
          <>
            <div className="mt-5 max-h-[55vh] overflow-y-auto whitespace-pre-wrap rounded-xl border border-cizgi bg-white p-4 text-sm leading-relaxed text-slate-800"
              role="document" aria-label={t('sozlesme.baslik')}>
              {durum.sozlesme.metin}
            </div>
            <label className="mt-4 flex items-start gap-2 text-sm font-medium text-slate-800">
              <input type="checkbox" className="mt-0.5" checked={okudum} onChange={(o) => okudumAyarla(o.target.checked)} />
              {t('sozlesme.okudum')}
            </label>
            {hata !== null && <div className="mt-3"><Bildirim ton="hata">{t(hataAnahtari(hata))}</Bildirim></div>}
            <div className="mt-5 flex flex-wrap gap-2 border-t border-slate-100 pt-4">
              <button type="button" className="dugme-ana" disabled={!okudum || mesgul} onClick={() => void kabulEt(durum.sozlesme.surum)}>
                {t('sozlesme.kabulEt')}
              </button>
              <button type="button" className="dugme-ikincil" disabled={mesgul} onClick={() => void cikis()}>
                <LogOut className="h-4 w-4" aria-hidden="true" />
                {t('sozlesme.cik')}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  )
}
