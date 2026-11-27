/**
 * Lisans (T-31 2. parça; Yönetim, yalnız yönetici) — lisansın durumu (no, büro, başlangıç, bitiş, kalan gün), kurulum numarası ve yeni
 * anahtar kutusu (süre bitmeden yenileme). Kaydedilince oturum yeniden alınır (bitiş uyarısı kalkar). Lisans denetimi kapalıysa
 * (geliştirme; teslim paketinde hep açık) kapalı durumu.
 */
import { KeyRound, Lock } from 'lucide-react'
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../api/hataMesaji'
import { lisansGetir, nedenAnahtari, type LisansDurumu } from '../api/lisans'
import { tarihYaz } from '../bicim/tutar'
import { BosDurum, IskeletListe } from '../bilesenler/durum'
import AnahtarFormu from '../bilesenler/lisans/AnahtarFormu'
import KurulumNumarasi from '../bilesenler/lisans/KurulumNumarasi'
import { Bildirim, BolumBasligi, Rozet, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: LisansDurumu } | { tur: 'hata'; hata: unknown }

export default function Lisans() {
  const { t, dil } = useCeviri()
  const { kullanici, oturumuTazele } = useOturum()
  const acik = kullanici?.lisans !== undefined
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [kaydedildi, kaydedildiAyarla] = useState(false)

  useEffect(() => {
    if (!acik) return
    let gecerli = true
    lisansGetir().then((veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [acik])

  if (!acik) return <Sayfa><BosDurum Simge={Lock} baslik={t('lisans.kapali')} aciklama={t('lisans.kapaliAciklama')} /></Sayfa>

  async function yeniAnahtar(veri: LisansDurumu) {
    durumAyarla({ tur: 'hazir', veri })
    kaydedildiAyarla(true)
    await oturumuTazele()
  }

  return (
    <Sayfa>
      <SayfaBasligi baslik={t('lisans.baslik')} altBaslik={t('lisans.sayfaAciklama')} />
      {durum.tur === 'yukleniyor' && <IskeletListe satir={3} metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      {durum.tur === 'hazir' && (() => {
        const v = durum.veri
        const kalan = v.kalan_gun
        return (
          <div className="flex max-w-3xl flex-col gap-5">
            {kaydedildi && <Bildirim ton="basari">{t('lisans.kaydedildi')}</Bildirim>}
            <section className="kart p-5">
              <BolumBasligi sag={v.gecerli ? <Rozet ton="basari" nokta>{t('lisans.gecerli')}</Rozet> : <Rozet ton="hata" nokta>{t('lisans.gecersizRozet')}</Rozet>}>
                {t('lisans.durum')}
              </BolumBasligi>
              {!v.gecerli && <div className="mb-4"><Bildirim ton="uyari">{t(nedenAnahtari(v.neden))}</Bildirim></div>}
              {v.lisans && (
                <dl className="grid grid-cols-1 gap-x-6 gap-y-3 text-sm sm:grid-cols-2">
                  <div><dt className="etiket">{t('lisans.no')}</dt><dd className="font-mono text-slate-900">{v.lisans.no}</dd></div>
                  <div><dt className="etiket">{t('lisans.buro')}</dt><dd className="text-slate-900">{v.lisans.buro}</dd></div>
                  <div><dt className="etiket">{t('lisans.sure')}</dt><dd className="text-slate-900">{tarihYaz(v.lisans.baslangic, dil)} – {tarihYaz(v.lisans.bitis, dil)}</dd></div>
                  {kalan !== null && kalan >= 0 && (
                    <div><dt className="etiket">{t('lisans.kalanBaslik')}</dt>
                      <dd className={kalan <= v.uyari_gunu ? 'font-medium text-uyari' : 'text-slate-900'}>
                        {kalan === 0 ? t('lisans.sonGun') : t('lisans.kalan', { gun: kalan })}
                      </dd>
                    </div>
                  )}
                </dl>
              )}
            </section>
            <section className="kart flex flex-col gap-5 p-5">
              <KurulumNumarasi numara={v.kurulum} />
              <div>
                <BolumBasligi>{t('lisans.yeniAnahtar')}</BolumBasligi>
                <AnahtarFormu kaydedildi={yeniAnahtar} />
              </div>
            </section>
            <p className="flex items-center gap-1.5 text-xs text-slate-500"><KeyRound className="h-3.5 w-3.5" aria-hidden="true" />{t('lisans.kimUretir')}</p>
          </div>
        )
      })()}
    </Sayfa>
  )
}
