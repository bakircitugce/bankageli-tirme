/**
 * Yedekler (T-12 c; K-24, K-25, K-31) — yalnız yönetici, ayrı sayfa (mükellef sayfasına eklenmez). Uyarılar (parola yok, ikinci yer yok,
 * yedek yok, iki günden eski, otomatik yedek çalışmıyor, son hata); son yedek ve durumu; "Şimdi yedek al" (yedeği uygulama almaz: yedekciye
 * istek bırakır, birkaç dakika içinde alınır); yedek parolası ve kurtarma kodu; eldeki yedekler; geri yükleme adımları (ekrandan yapılmaz,
 * komutla — yanlışlıkla basılırsa yedekten sonra girilen her şey görünmez olurdu). Özellik kapalıysa kapalı durumu.
 */
import { DatabaseBackup, Lock, RefreshCw } from 'lucide-react'
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../api/hataMesaji'
import { simdiYedekAl, yedekDurumu, type YedekDurumu } from '../api/yedekler'
import { BosDurum, IskeletListe } from '../bilesenler/durum'
import { Bildirim, BolumBasligi, Rozet, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import YedekParolasi from '../bilesenler/yedek/YedekParolasi'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'
import { boyutYaz, zamanYaz } from '../yedek/bicim'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: YedekDurumu } | { tur: 'hata'; hata: unknown }
const HATA_TONU = new Set(['yedekci_calismiyor', 'son_hata', 'yedek_yok', 'eski_yedek'])

export default function Yedekler() {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const acik = kullanici?.ozellikler?.yedekler ?? false
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [mesaj, mesajAyarla] = useState<{ ton: 'basari' | 'hata'; metin: string } | null>(null)
  const [mesgul, mesgulAyarla] = useState(false)

  function yukle() {
    yedekDurumu().then((veri) => durumAyarla({ tur: 'hazir', veri }), (hata: unknown) => durumAyarla({ tur: 'hata', hata }))
  }
  useEffect(() => {
    if (acik) yukle()
  }, [acik])

  if (!acik) return <Sayfa><BosDurum Simge={Lock} baslik={t('yedekler.kapali')} aciklama={t('yedekler.kapaliAciklama')} /></Sayfa>

  async function simdi() {
    mesgulAyarla(true)
    try {
      const c = await simdiYedekAl()
      mesajAyarla({ ton: 'basari', metin: t(c.yeni ? 'yedekler.istekBirakildi' : 'yedekler.istekZatenVar') })
      yukle()
    } catch (hata) {
      mesajAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      mesgulAyarla(false)
    }
  }

  return (
    <Sayfa>
      <SayfaBasligi baslik={t('yedekler.baslik')} altBaslik={t('yedekler.altBaslik')} />
      {durum.tur === 'yukleniyor' && <IskeletListe satir={3} metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      {durum.tur === 'hazir' && (() => {
        const v = durum.veri
        return (
          <div className="flex flex-col gap-5">
            {v.uyarilar.map((u) => (
              <Bildirim key={u} ton={HATA_TONU.has(u) ? 'hata' : 'uyari'}>
                {t(`yedekler.uyari.${u}`, { zaman: zamanYaz(v.yedekci_son_bakis, dil), hata: v.son_hata })}
              </Bildirim>
            ))}
            <section className="kart p-5">
              <BolumBasligi sag={
                <div className="flex gap-2">
                  <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={yukle} aria-label={t('yedekler.yenile')}>
                    <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />{t('yedekler.yenile')}
                  </button>
                  <button type="button" className="dugme-ana px-3 py-1.5 text-xs" disabled={mesgul || v.bekleyen_istek !== null} onClick={() => void simdi()}>
                    <DatabaseBackup className="h-3.5 w-3.5" aria-hidden="true" />{t('yedekler.simdiAl')}
                  </button>
                </div>
              }>{t('yedekler.sonYedek')}</BolumBasligi>
              {v.son_yedek ? (
                <div className="flex flex-wrap items-center gap-2 text-sm text-slate-700">
                  <span className="font-medium">{zamanYaz(v.son_yedek.alindi, dil)}</span>
                  <Rozet ton="basari" nokta>{t('yedekler.dogrulandi')}</Rozet>
                  <Rozet ton={v.son_yedek.sifreli ? 'basari' : 'uyari'} nokta>{t(v.son_yedek.sifreli ? 'yedekler.sifreli' : 'yedekler.sifresiz')}</Rozet>
                  <Rozet ton={v.son_yedek.ikinci_yer ? 'basari' : 'uyari'} nokta>{t(v.son_yedek.ikinci_yer ? 'yedekler.ikinciYerde' : 'yedekler.ikinciYerdeDegil')}</Rozet>
                </div>
              ) : <p className="text-sm text-slate-500">{t('yedekler.henuzYok')}</p>}
              {v.bekleyen_istek && <p className="mt-2 text-xs text-slate-500">{t('yedekler.istekBekliyor', { zaman: zamanYaz(v.bekleyen_istek.istendi, dil) })}</p>}
              {mesaj && <div className="mt-3"><Bildirim ton={mesaj.ton}>{mesaj.metin}</Bildirim></div>}
            </section>
            <section className="kart p-5">
              <BolumBasligi>{t('yedekler.parola.baslik')}</BolumBasligi>
              <YedekParolasi parolaVar={v.parola_var} degisti={yukle} />
            </section>
            <section className="kart p-5">
              <BolumBasligi>{t('yedekler.liste')}</BolumBasligi>
              {v.yedekler.length === 0 ? <p className="text-sm text-slate-500">{t('yedekler.henuzYok')}</p> : (
                <table className="w-full text-sm" aria-label={t('yedekler.liste')}>
                  <thead className="text-xs text-slate-500">
                    <tr>
                      <th className="py-1.5 text-left font-medium">{t('yedekler.zaman')}</th>
                      <th className="py-1.5 text-left font-medium">{t('yedekler.durum')}</th>
                      <th className="py-1.5 text-right font-medium">{t('yedekler.boyut')}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {v.yedekler.map((y) => (
                      <tr key={y.dosya} className="border-t border-slate-100">
                        <td className="py-1.5"><span className="block text-slate-800">{zamanYaz(y.alindi, dil)}</span><span className="kod">{y.dosya}</span></td>
                        <td className="py-1.5 text-slate-600">
                          {[t(`yedekler.neden.${y.neden}`), t(y.sifreli ? 'yedekler.sifreli' : 'yedekler.sifresiz'), ...(y.ikinci_yer ? [t('yedekler.ikinciYerde')] : [])].join(' · ')}
                        </td>
                        <td className="py-1.5 text-right tabular-nums">{boyutYaz(y.bayt, dil)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </section>
            <section className="kart p-5">
              <BolumBasligi>{t('yedekler.geriYukleme')}</BolumBasligi>
              <p className="text-sm text-slate-600">{t('yedekler.geriYuklemeAciklama')}</p>
              <ol className="mt-2 list-decimal pl-5 text-sm text-slate-700">
                <li><code className="kod">{t('yedekler.komut.durdur')}</code></li>
                <li><code className="kod">{t('yedekler.komut.geriYukle')}</code> — {t('yedekler.geriYuklemeParola')}</li>
                <li><code className="kod">{t('yedekler.komut.baslat')}</code></li>
              </ol>
            </section>
          </div>
        )
      })()}
    </Sayfa>
  )
}
