/**
 * Lisans kapısı (T-31 2. parça, K-52) — oturum var ama lisans geçerli değilse korumalı alanın yerine çizilir (sunucu da bütün veri uçlarını
 * kapatır): nedeni, kurulum numarası (kopyala düğmesiyle; anahtar bu numaraya göre üretilir) ve yöneticiye anahtar kutusu; personel
 * yöneticisine yönlendirilir. Anahtar kaydedilince oturum sunucudan yeniden alınır: kapı kalkar (sıradaki kapı sözleşmedir).
 */
import { KeyRound, LogOut } from 'lucide-react'
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../api/hataMesaji'
import { lisansGetir, nedenAnahtari, type LisansDurumu } from '../api/lisans'
import AnahtarFormu from '../bilesenler/lisans/AnahtarFormu'
import KurulumNumarasi from '../bilesenler/lisans/KurulumNumarasi'
import { Bildirim, Yukleniyor } from '../bilesenler/ortak'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: LisansDurumu } | { tur: 'hata'; hata: unknown }

export default function LisansKapisi({ neden }: { neden: string | null }) {
  const { t } = useCeviri()
  const { kullanici, cikis, oturumuTazele } = useOturum()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    lisansGetir().then((veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [])

  return (
    <div className="flex min-h-screen items-start justify-center bg-slate-50 px-4 py-10">
      <div className="kart w-full max-w-2xl p-6">
        <h1 className="flex items-center gap-2 text-xl font-semibold text-slate-900">
          <KeyRound className="h-5 w-5 text-vurgu" aria-hidden="true" />
          {t('lisans.baslik')}
        </h1>
        <p className="mt-1 text-sm text-slate-600">{t('lisans.kapiAciklama')}</p>
        <div className="mt-4">
          <Bildirim ton="uyari">{t(nedenAnahtari(neden))}</Bildirim>
        </div>
        {durum.tur === 'yukleniyor' && <div className="mt-5"><Yukleniyor metin={t('genel.yukleniyor')} /></div>}
        {durum.tur === 'hata' && <div className="mt-5"><Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim></div>}
        {durum.tur === 'hazir' && (
          <div className="mt-5 flex flex-col gap-5">
            <KurulumNumarasi numara={durum.veri.kurulum} />
            {kullanici?.rol === 'yonetici'
              ? <AnahtarFormu kaydedildi={oturumuTazele} />
              : <Bildirim ton="bilgi">{t('lisans.yoneticiye')}</Bildirim>}
          </div>
        )}
        <div className="mt-6 border-t border-slate-100 pt-4">
          <button type="button" className="dugme-ikincil" onClick={() => void cikis()}>
            <LogOut className="h-4 w-4" aria-hidden="true" />
            {t('lisans.cik')}
          </button>
        </div>
      </div>
    </div>
  )
}
