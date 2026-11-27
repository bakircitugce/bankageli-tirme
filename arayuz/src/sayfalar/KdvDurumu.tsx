/**
 * KDV durumu (T-30 ikinci kısım, T-38 deneme; K-50 — Mehmet 22.11: Excel / PDF ve e-posta metni çıkarıldı, sayfa büronun kendi kontrolü):
 * ay seçilir (varsayılan geçen ay: beyannamesi verilecek ay), her mükellef bir satır — hesaplanan, indirilecek, önceki aydan devreden,
 * sonuç (ödenecek / sonraki aya devreden / fark yok), 2 No'lu (sorumlu sıfatıyla) ödenecek, durum (onay bekleyen belge → kuyruk o mükellefe
 * süzülmüş, ay kapalı / açık, kayıt yok). Rakamlar yalnız Constat'ta onaylananlardan: sayfa bunu en üstte söyler (K-50 b); onay bekleyen
 * belge varsa sonucun altında "rakam eksik olabilir". Devreden bilinmiyorsa "Bilinmiyor" yazar, sonuç "devreden bilinmeden" işaretlenir —
 * sıfır gibi gösterilmez (kural 9). Ay değişince tablo key ile yeniden kurulur (effect içinde sıfırlama yok); bugün bileşen dışındaki
 * yardımcıyla, yalnız ilk durumda okunur. Özellik kapalıysa kapalı durumu; rayda düğme de yok (Kabuk).
 */
import { ChevronLeft, ChevronRight, Lock } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { hataAnahtari } from '../api/hataMesaji'
import { kdvDurumu, type KdvDurumu as Veri, type KdvSatiri } from '../api/kdvDurumu'
import { ayYaz } from '../bicim/takvim'
import { tutarYaz } from '../bicim/tutar'
import { BosDurum, IskeletListe } from '../bilesenler/durum'
import { Bildirim, Rozet, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { useCeviri } from '../i18n/DilSaglayici'
import { artiMi, ayKaydir, ayMetni, sonuc } from '../kdv/ay'
import { useOturum } from '../oturum/OturumSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: Veri } | { tur: 'hata'; hata: unknown }

/** Bu ay (yerel takvim) — bileşen dışında; yalnız ilk durumda çağrılır (render sırasında saat okunmaz) */
function buAy(): string {
  return ayMetni(new Date())
}

function Satir({ s }: { s: KdvSatiri }) {
  const { t, dil } = useCeviri()
  const tutar = (m: string) => tutarYaz(m, dil)
  const r = sonuc(s)
  return (
    <tr className="align-top">
      <td className="px-4 py-3">
        <Link to={`/mukellefler/${s.mukellef_id}`} className="font-medium text-slate-800 hover:text-vurgu">{s.unvan}</Link>
      </td>
      <td className="px-3 py-3 text-right tabular-nums">{tutar(s.hesaplanan)}</td>
      <td className="px-3 py-3 text-right tabular-nums">{tutar(s.indirilecek)}</td>
      <td className="px-3 py-3 text-right tabular-nums">
        {s.devreden_onceki === null ? <span className="text-uyari">{t('kdv.bilinmiyor')}</span> : tutar(s.devreden_onceki)}
      </td>
      <td className="px-3 py-3 text-right">
        <span className={`whitespace-nowrap font-medium tabular-nums ${r.tur === 'odenecek' ? 'text-slate-900' : 'text-slate-600'}`}>
          {r.tur === 'sifir' ? t('kdv.sifir') : t(r.tur === 'odenecek' ? 'kdv.odenecek' : 'kdv.devredenSonraki', { tutar: tutar(r.tutar) })}
        </span>
        {!s.devreden_kesin && <div className="text-xs text-uyari">{t('kdv.kesinDegil')}</div>}
        {s.bekleyen > 0 && <div className="text-xs text-uyari">{t('kdv.eksikOlabilir')}</div>}
      </td>
      <td className="px-3 py-3 text-right tabular-nums">{artiMi(s.sorumlu_odenecek) ? tutar(s.sorumlu_odenecek) : '—'}</td>
      <td className="px-4 py-3">
        <div className="flex flex-wrap gap-1.5">
          {s.bekleyen > 0 && (
            <Link to={`/onay?mukellef=${s.mukellef_id}`}><Rozet ton="uyari">{t('kdv.bekleyen', { adet: s.bekleyen })}</Rozet></Link>
          )}
          <Rozet ton={s.kapali ? 'basari' : 'notr'}>{t(s.kapali ? 'kdv.ayKapali' : 'kdv.ayAcik')}</Rozet>
          {s.kayit === 0 && s.bekleyen === 0 && <Rozet ton="notr">{t('kdv.kayitYok')}</Rozet>}
        </div>
      </td>
    </tr>
  )
}

function Tablo({ ay }: { ay: string }) {
  const { t, dil } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    kdvDurumu(ay).then((veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [ay])

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={3} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const { satirlar } = durum.veri
  if (satirlar.length === 0) return <section className="kart p-6"><p className="text-sm text-slate-500">{t('kdv.bos')}</p></section>
  return (
    <section className="kart overflow-x-auto">
      <table className="w-full min-w-[56rem] text-sm" aria-label={t('kdv.tabloAdi', { ay: ayYaz(ay, dil) })}>
        <thead className="border-b border-cizgi text-xs text-slate-500">
          <tr>
            <th scope="col" className="px-4 py-2.5 text-left font-medium">{t('kdv.sutun.mukellef')}</th>
            <th scope="col" className="px-3 py-2.5 text-right font-medium">{t('kdv.sutun.hesaplanan')}</th>
            <th scope="col" className="px-3 py-2.5 text-right font-medium">{t('kdv.sutun.indirilecek')}</th>
            <th scope="col" className="px-3 py-2.5 text-right font-medium">{t('kdv.sutun.devreden')}</th>
            <th scope="col" className="px-3 py-2.5 text-right font-medium">{t('kdv.sutun.sonuc')}</th>
            <th scope="col" className="px-3 py-2.5 text-right font-medium">{t('kdv.sutun.sorumlu')}</th>
            <th scope="col" className="px-4 py-2.5 text-left font-medium">{t('kdv.sutun.durum')}</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {satirlar.map((s) => <Satir key={s.mukellef_id} s={s} />)}
        </tbody>
      </table>
      {satirlar.some((s) => !s.devreden_kesin) && <p className="border-t border-cizgi px-4 py-2.5 text-xs text-slate-500">{t('kdv.kesinDegilAciklama')}</p>}
    </section>
  )
}

export default function KdvDurumu() {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const acik = kullanici?.ozellikler?.kdv_durumu ?? false
  const [simdi] = useState(buAy)
  const [ay, ayAyarla] = useState(() => ayKaydir(simdi, -1))

  if (!acik) return <Sayfa><BosDurum Simge={Lock} baslik={t('kdv.kapali')} aciklama={t('kdv.kapaliAciklama')} /></Sayfa>

  const ayGezinme = (
    <div className="flex items-center gap-1" role="group" aria-label={t('kdv.ay')}>
      <button type="button" className="dugme-ikincil px-2.5" aria-label={t('kdv.oncekiAy')} onClick={() => ayAyarla((a) => ayKaydir(a, -1))}>
        <ChevronLeft className="h-4 w-4" aria-hidden="true" />
      </button>
      <span className="min-w-36 text-center text-sm font-medium text-slate-800" aria-live="polite">{ayYaz(ay, dil)}</span>
      <button type="button" className="dugme-ikincil px-2.5" aria-label={t('kdv.sonrakiAy')} disabled={ay >= simdi}
        onClick={() => ayAyarla((a) => ayKaydir(a, 1))}>
        <ChevronRight className="h-4 w-4" aria-hidden="true" />
      </button>
    </div>
  )

  return (
    <Sayfa genislik="max-w-6xl">
      <SayfaBasligi baslik={t('kdv.baslik')} altBaslik={t('kdv.altBaslik')} sag={ayGezinme} />
      <div className="mb-4"><Bildirim ton="bilgi">{t('kdv.kapsam')}</Bildirim></div>
      <Tablo key={ay} ay={ay} />
    </Sayfa>
  )
}
