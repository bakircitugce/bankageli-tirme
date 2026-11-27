/**
 * Bugün — büronun güne bakışı: saate göre selam + ad, dört özet kutusu (onay kuyruğu açıksa gerçek sayılar: bekleyen, bugün
 * onaylanan, düzeltme oranı, ertelenen; kapalıysa tire), gerçek mükellef özeti (API) ve sıradaki adım. Saat effect'te okunur
 * (render'da Date yok). Örnek veri yok (T-7 ile kalktı). T-12 c: yöneticiye "Son yedek" satırı ve öne çıkan yedek uyarısı (K-25).
 * T-34 deneme (ozellikler.bugun_yapilacaklar): mükellef özetinin yerinde "Yapılacaklar" — mükellef başına bekleyen işler (Yapilacaklar.tsx);
 * kapalıyken eskisi gibi.
 * T-54 (ozellikler.pano; K-86): dört kutu ve "Sonraki adım" yerine pano — dönem seçimi başlığın sağında (son 7 / 30 / 90 gün, bu
 * tarayıcıda hatırlanır), eğilimli kartlar, sıradaki belge, son işlemler (BugunPanosu.tsx); Yapılacaklar / mükellef özeti altta, tam
 * genişlikte. Kapalıyken eskisi gibi.
 */
import { ArrowRight, Clock, Inbox, Pencil, Sparkles, Users } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { hataAnahtari } from '../api/hataMesaji'
import { mukellefListesi, type Mukellef } from '../api/mukellefler'
import { onaySayilari, type OnaySayilari } from '../api/onay'
import type { PanoGunu } from '../api/pano'
import { basHarfler } from '../bicim/ad'
import { selamZamani } from '../bicim/takvim'
import BugunPanosu from '../bilesenler/bugun/BugunPanosu'
import { DonemSecici } from '../bilesenler/bugun/PanoKartlari'
import Yapilacaklar from '../bilesenler/bugun/Yapilacaklar'
import { Iskelet, Istatistik } from '../bilesenler/durum'
import SonYedekSatiri from '../bilesenler/yedek/SonYedekSatiri'
import { oran } from '../bilesenler/onay/OlcumSeridi'
import { BolumBasligi, Rozet, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'
import { gunuKaydet, kayitliGun } from '../pano/donem'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: Mukellef[] } | { tur: 'hata'; hata: unknown }

export default function Bugun() {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  const onayAcik = kullanici?.ozellikler?.onay_kuyrugu ?? false
  const yapilacakAcik = kullanici?.ozellikler?.bugun_yapilacaklar ?? false
  const panoAcik = kullanici?.ozellikler?.pano ?? false
  const [saat, saatAyarla] = useState<number | null>(null)
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [sayilar, sayilarAyarla] = useState<OnaySayilari | null>(null)
  const [gun, gunAyarla] = useState<PanoGunu>(kayitliGun)
  useEffect(() => {
    saatAyarla(new Date().getHours())
    if (yapilacakAcik) return // mükellef özeti yerine Yapılacaklar kendi listesini ister
    mukellefListesi().then((liste) => durumAyarla({ tur: 'hazir', liste }), (hata: unknown) => durumAyarla({ tur: 'hata', hata }))
  }, [yapilacakAcik])
  useEffect(() => {
    if (!onayAcik) return
    let gecerli = true
    // Sayılar gelmezse kutular tire kalır; mükellef özeti ayrı yüklenir, biri ötekini düşürmez
    onaySayilari().then((s) => { if (gecerli) sayilarAyarla(s) }, () => undefined)
    return () => { gecerli = false }
  }, [onayAcik])

  function gunSec(g: PanoGunu) {
    gunAyarla(g)
    gunuKaydet(g)
  }

  const ad = kullanici?.ad_soyad.trim().split(/\s+/)[0] ?? ''
  const karar = sayilar ? sayilar.onaylanan + sayilar.duzeltilen : 0
  const kutular = [
    { anahtar: 'bugun.onayBekleyen', deger: sayilar ? String(sayilar.bekleyen) : '—', Simge: Inbox, ton: 'vurgu' },
    { anahtar: 'bugun.bugunOnaylanan', deger: sayilar ? String(sayilar.bugun_onaylanan) : '—', Simge: Sparkles, ton: 'basari' },
    { anahtar: 'bugun.duzeltme', deger: sayilar ? oran(sayilar.duzeltilen, karar) : '—', Simge: Pencil, ton: 'notr' },
    { anahtar: 'bugun.ertelenen', deger: sayilar ? String(sayilar.ertelenen) : '—', Simge: Clock, ton: 'uyari' },
  ] as const
  const ozet = yapilacakAcik ? <Yapilacaklar /> : <MukellefOzeti durum={durum} />

  return (
    <Sayfa>
      <SayfaBasligi
        baslik={
          <span className="font-serif text-[2.4rem] font-normal leading-none">
            {t(`bugun.selam.${selamZamani(saat ?? 9)}`)}
            {ad && `, ${ad}`}
          </span>
        }
        altBaslik={sayilar ? t('bugun.altBaslik', { adet: sayilar.bekleyen }) : t('bugun.altBaslikKapali')}
        sag={panoAcik ? <DonemSecici gun={gun} degistir={gunSec} /> : undefined}
      />
      {panoAcik ? <BugunPanosu gun={gun} /> : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {kutular.map((k) => (
              <Istatistik key={k.anahtar} etiket={t(k.anahtar)} deger={k.deger} Simge={k.Simge} ton={k.ton} />
            ))}
          </div>
          {!onayAcik && <p className="mt-3 text-xs text-slate-400">{t('bugun.kuyrukKapali')}</p>}
        </>
      )}
      {kullanici?.rol === 'yonetici' && (kullanici.ozellikler?.yedekler ?? false) && <SonYedekSatiri />}

      {panoAcik ? <div className="mt-8">{ozet}</div> : (
        <div className="mt-8 grid gap-5 lg:grid-cols-[3fr_2fr]">
          {ozet}
          <section className="kart flex flex-col p-6">
            <BolumBasligi>{t('bugun.sonrakiAdim')}</BolumBasligi>
            <p className="text-sm leading-relaxed text-slate-600">{t('bugun.sonrakiAdimAciklama')}</p>
            <div className="mt-auto flex flex-col gap-2 pt-5">
              {onayAcik && (
                <Link to="/onay" className="kart-ust flex items-center justify-between px-4 py-3 text-sm font-medium text-slate-800">
                  <span className="flex items-center gap-2.5">
                    <Inbox className="h-4 w-4 text-vurgu" aria-hidden="true" />
                    {t('bugun.kuyrugaGit')}
                  </span>
                  <ArrowRight className="h-4 w-4 text-slate-400" aria-hidden="true" />
                </Link>
              )}
              <Link to="/mukellefler" className="kart-ust flex items-center justify-between px-4 py-3 text-sm font-medium text-slate-800">
                <span className="flex items-center gap-2.5">
                  <Users className="h-4 w-4 text-vurgu" aria-hidden="true" />
                  {t('bugun.mukelleflereGit')}
                </span>
                <ArrowRight className="h-4 w-4 text-slate-400" aria-hidden="true" />
              </Link>
            </div>
          </section>
        </div>
      )}
    </Sayfa>
  )
}

function MukellefOzeti({ durum }: { durum: Durum }) {
  const { t } = useCeviri()
  return (
    <section className="kart p-6">
      <BolumBasligi
        sag={
          <Link to="/mukellefler" className="text-[13px] font-medium text-vurgu-koyu hover:underline">
            {t('genel.tumunuGor')}
          </Link>
        }
      >
        {t('bugun.sonMukellefler')}
      </BolumBasligi>
      {durum.tur === 'yukleniyor' && (
        <div className="space-y-3" role="status" aria-label={t('genel.yukleniyor')}>
          <Iskelet sinif="h-10 w-full" />
          <Iskelet sinif="h-10 w-full" />
        </div>
      )}
      {durum.tur === 'hata' && <p className="text-sm text-hata">{t(hataAnahtari(durum.hata))}</p>}
      {durum.tur === 'hazir' && durum.liste.length === 0 && <p className="text-sm text-slate-500">{t('bugun.mukellefYok')}</p>}
      {durum.tur === 'hazir' && durum.liste.length > 0 && (
        <>
          <ul className="divide-y divide-slate-100">
            {durum.liste.slice(0, 5).map((m) => (
              <li key={m.id}>
                <Link to={`/mukellefler/${m.id}`} className="-mx-2 flex items-center gap-3 rounded-lg px-2 py-2.5 transition-colors hover:bg-slate-50">
                  <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-ana-yumusak text-[11px] font-semibold text-ana" aria-hidden="true">
                    {basHarfler(m.unvan)}
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block truncate text-sm font-medium text-slate-800">{m.unvan}</span>
                    <span className="kod block">{m.vkn}</span>
                  </span>
                  <Rozet ton={m.duzen_var ? 'basari' : 'notr'} nokta>{m.duzen_var ? t('mukellef.duzenVar') : t('mukellef.duzenYok')}</Rozet>
                </Link>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-slate-500">
            {t('bugun.mizanYuklu', { yuklu: durum.liste.filter((m) => m.duzen_var).length, toplam: durum.liste.length })}
          </p>
        </>
      )}
    </section>
  )
}
