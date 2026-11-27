/**
 * Ölçüm panosu (T-11, K-8) — zekâ ölçülür: değişmeden onaylanan öneri oranı (hedef en az %70), yüksek güvende düzeltilen (hedef %5
 * altı), kalibrasyon hatası, belge başına süre, onay bekleyen, sonradan ters çevrilen; güven seviyesine ve önerinin kaynağına göre
 * isabet, banka eşleştirme, mükellefler (büro görünümünde), okunamayan PDF ekstreler bankaya göre (T-5 c; sunucu alanı gönderirse). Dönem (tüm zamanlar / son 30 gün / bu ay) ve kapsam (büro ya da tek
 * mükellef) seçilir; değişince içerik key ile yeniden kurulur (effect içinde sıfırlama yok), tarih olay işleyicisinde hesaplanır.
 * Özellik kapalıysa (ozellikler.olcum_panosu) kapalı durumu; rayda düğme de yoktur (Kabuk).
 */
import { Lock } from 'lucide-react'
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../api/hataMesaji'
import { mukellefListesi, type Mukellef } from '../api/mukellefler'
import { olcumGetir, type Olcum as OlcumVerisi } from '../api/olcum'
import { tarihYaz } from '../bicim/tutar'
import { BosDurum, IskeletListe } from '../bilesenler/durum'
import { KaynakTablosu, MukellefTablosu, OzetKutulari, PdfTablosu, SeviyeTablosu } from '../bilesenler/olcum/OlcumParcalari'
import { Bildirim, BolumBasligi, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { useCeviri } from '../i18n/DilSaglayici'
import { DONEMLER, donemAraligi, type DonemAraligi, type DonemSecimi } from '../olcum/donem'
import { useOturum } from '../oturum/OturumSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: OlcumVerisi } | { tur: 'hata'; hata: unknown }

function OlcumIcerigi({ mukellefId, bas, bit }: { mukellefId: string; bas: string; bit: string }) {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    olcumGetir({ mukellef_id: mukellefId, bas, bit }).then(
      (veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) },
      (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) },
    )
    return () => { gecerli = false }
  }, [mukellefId, bas, bit])

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={3} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const o = durum.veri
  return (
    <div className="flex flex-col gap-6">
      {o.oneri.karar === 0 && <Bildirim ton="bilgi">{t('olcum.kararYokAciklama')}</Bildirim>}
      <OzetKutulari o={o} />
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="kart p-5">
          <BolumBasligi>{t('olcum.seviyeBaslik')}</BolumBasligi>
          <p className="mb-2 text-xs text-slate-500">{t('olcum.seviyeAciklama')}</p>
          <SeviyeTablosu baslik={t('olcum.seviyeBaslik')} satirlar={o.oneri.seviyeler} guvenli />
        </section>
        <section className="kart p-5">
          <BolumBasligi>{t('olcum.kaynaklar')}</BolumBasligi>
          <p className="mb-2 text-xs text-slate-500">{t('olcum.kaynakAciklama')}</p>
          <KaynakTablosu o={o} />
        </section>
        <section className="kart p-5">
          <BolumBasligi>{t('olcum.eslesmeBaslik')}</BolumBasligi>
          <p className="mb-2 text-xs text-slate-500">{t('olcum.eslesmeAciklama', { onay: o.eslesme.onay, karar: o.eslesme.karar })}</p>
          <SeviyeTablosu baslik={t('olcum.eslesmeBaslik')} satirlar={o.eslesme.seviyeler} guvenli={false} />
        </section>
        {!mukellefId && (
          <section className="kart p-5">
            <BolumBasligi>{t('olcum.mukellefler')}</BolumBasligi>
            <MukellefTablosu o={o} />
          </section>
        )}
        {o.pdf_taninmayan && (
          <section className="kart p-5">
            <BolumBasligi>{t('olcum.pdf.baslik')}</BolumBasligi>
            <p className="mb-2 text-xs text-slate-500">{t('olcum.pdf.aciklama')}</p>
            <PdfTablosu satirlar={o.pdf_taninmayan} />
          </section>
        )}
      </div>
    </div>
  )
}

export default function Olcum() {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const acik = kullanici?.ozellikler?.olcum_panosu ?? false
  const [secim, secimAyarla] = useState<DonemSecimi>('hepsi')
  const [aralik, aralikAyarla] = useState<DonemAraligi>({})
  const [mukellefId, mukellefAyarla] = useState('')
  const [mukellefler, mukelleflerAyarla] = useState<Mukellef[]>([])
  const [listeHatasi, listeHatasiAyarla] = useState<unknown>(null)

  useEffect(() => {
    if (!acik) return
    let gecerli = true
    mukellefListesi().then((l) => { if (gecerli) mukelleflerAyarla(l) }, (hata: unknown) => { if (gecerli) listeHatasiAyarla(hata) })
    return () => { gecerli = false }
  }, [acik])

  if (!acik) return <Sayfa><BosDurum Simge={Lock} baslik={t('olcum.kapali')} aciklama={t('olcum.kapaliAciklama')} /></Sayfa>

  function donemSec(d: DonemSecimi) {
    secimAyarla(d)
    aralikAyarla(donemAraligi(d, new Date()))
  }

  return (
    <Sayfa genislik="max-w-6xl">
      <SayfaBasligi baslik={t('olcum.baslik')} altBaslik={t('olcum.altBaslik')} />
      <div className="mb-6 flex flex-wrap items-end gap-4">
        <div className="flex flex-col gap-1">
          <span className="text-xs text-slate-500">{t('olcum.donem')}</span>
          <div className="flex gap-1" role="group" aria-label={t('olcum.donem')}>
            {DONEMLER.map((d) => (
              <button key={d} type="button" aria-pressed={secim === d} onClick={() => donemSec(d)}
                className={`rounded-full px-3 py-1.5 text-xs font-medium ${secim === d ? 'bg-ana text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>
                {t(`olcum.donemler.${d}`)}
              </button>
            ))}
          </div>
        </div>
        <label className="text-xs text-slate-500">
          {t('olcum.kapsam')}
          <select className="alan mt-1" value={mukellefId} onChange={(o) => mukellefAyarla(o.target.value)}>
            <option value="">{t('olcum.buro')}</option>
            {mukellefler.map((m) => <option key={m.id} value={m.id}>{m.unvan}</option>)}
          </select>
        </label>
        {aralik.bas && aralik.bit && (
          <span className="pb-2 text-xs text-slate-500">{t('olcum.aralik', { bas: tarihYaz(aralik.bas, dil), bit: tarihYaz(aralik.bit, dil) })}</span>
        )}
      </div>
      {listeHatasi !== null && <div className="mb-4"><Bildirim ton="uyari">{t('olcum.listeAlinamadi', { neden: t(hataAnahtari(listeHatasi)) })}</Bildirim></div>}
      <OlcumIcerigi key={`${mukellefId}|${aralik.bas ?? ''}|${aralik.bit ?? ''}`} mukellefId={mukellefId} bas={aralik.bas ?? ''} bit={aralik.bit ?? ''} />
    </Sayfa>
  )
}
