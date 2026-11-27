/**
 * Bugün sayfasının yapılacaklar listesi (T-34 deneme; ozellikler.bugun_yapilacaklar): büronun işi olan mükellefleri, en çok işi olan önce
 * (sıra sunucudan). Her satırda bekleyen işler kısa etiketlerle; etikete basınca işin yapıldığı yere gidilir — onay: onay kuyruğu bu mükellefe
 * süzülmüş (/onay?mukellef=), banka: Banka sekmesi, Luca: Kayıtlar sekmesi, mizan: Ayarlar sekmesi. Sayılar sunucudan; alınamazsa hata
 * söylenir (uydurulmaz, "iş yok" denmez). İşi olmayan mükellefler alt satırda sayıyla; hiç iş yoksa "Bugün bekleyen iş yok".
 */
import { CheckCircle2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { yapilacaklar, type YapilacakSatiri, type Yapilacaklar as Liste } from '../../api/bugun'
import { hataAnahtari } from '../../api/hataMesaji'
import { basHarfler } from '../../bicim/ad'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Iskelet } from '../durum'
import { BolumBasligi } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: Liste } | { tur: 'hata'; hata: unknown }
type Etiket = { anahtar: string; metin: string; yol: string; ton: 'is' | 'mizan' }

export default function Yapilacaklar() {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    yapilacaklar().then((liste) => { if (gecerli) durumAyarla({ tur: 'hazir', liste }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [])

  function etiketler(s: YapilacakSatiri): Etiket[] {
    const e: Etiket[] = []
    if (s.onay) e.push({ anahtar: 'onay', metin: t('bugun.yapilacak.onay', { adet: s.onay }), yol: `/onay?mukellef=${s.id}`, ton: 'is' })
    if (s.banka) e.push({ anahtar: 'banka', metin: t('bugun.yapilacak.banka', { adet: s.banka }), yol: `/mukellefler/${s.id}/banka`, ton: 'is' })
    if (s.aktarim) e.push({ anahtar: 'aktarim', metin: t('bugun.yapilacak.aktarim', { adet: s.aktarim }), yol: `/mukellefler/${s.id}/kayitlar`, ton: 'is' })
    if (s.mizan === 'yok' || s.mizan === 'eski') {
      e.push({ anahtar: 'mizan', metin: t(`bugun.yapilacak.mizan.${s.mizan}`), yol: `/mukellefler/${s.id}/ayarlar`, ton: 'mizan' })
    }
    return e
  }

  return (
    <section className="kart p-6">
      <BolumBasligi sag={<Link to="/mukellefler" className="text-[13px] font-medium text-vurgu-koyu hover:underline">{t('bugun.yapilacak.tumu')}</Link>}>
        {t('bugun.yapilacak.baslik')}
      </BolumBasligi>
      {durum.tur === 'yukleniyor' && (
        <div className="space-y-3" role="status" aria-label={t('genel.yukleniyor')}>
          <Iskelet sinif="h-12 w-full" />
          <Iskelet sinif="h-12 w-full" />
        </div>
      )}
      {durum.tur === 'hata' && <p className="text-sm text-hata">{t(hataAnahtari(durum.hata))}</p>}
      {durum.tur === 'hazir' && durum.liste.mukellefler.length === 0 && (
        <p className="flex items-center gap-2 text-sm text-basari">
          <CheckCircle2 className="h-4 w-4" aria-hidden="true" />
          {t('bugun.yapilacak.yok')}
        </p>
      )}
      {durum.tur === 'hazir' && durum.liste.mukellefler.length > 0 && (
        <ul className="divide-y divide-slate-100">
          {durum.liste.mukellefler.map((s) => (
            // İki kat: üstte ad, altta etiketler — tek satırda uzun etiketler adı sıfıra kadar sıkıştırıyordu (tarayıcıda görüldü)
            <li key={s.id} className="flex items-start gap-3 py-3">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-ana-yumusak text-[11px] font-semibold text-ana" aria-hidden="true">
                {basHarfler(s.unvan)}
              </span>
              <div className="min-w-0 flex-1">
              <Link to={`/mukellefler/${s.id}`} className="block truncate text-sm font-medium text-slate-800 hover:text-vurgu-koyu">{s.unvan}</Link>
              <span className="mt-1.5 flex flex-wrap gap-1.5">
                {etiketler(s).map((e) => (
                  <Link key={e.anahtar} to={e.yol} className={`rounded-full px-2.5 py-1 text-xs font-medium transition-colors ${
                    e.ton === 'is' ? 'bg-uyari-yumusak text-uyari hover:bg-amber-100' : 'bg-bilgi-yumusak text-bilgi hover:bg-blue-100'}`}>
                    {e.metin}
                  </Link>
                ))}
              </span>
              </div>
            </li>
          ))}
        </ul>
      )}
      {durum.tur === 'hazir' && durum.liste.isi_olmayan > 0 && (
        <p className="mt-3 text-xs text-slate-500">{t('bugun.yapilacak.isiOlmayan', { adet: durum.liste.isi_olmayan })}</p>
      )}
    </section>
  )
}
