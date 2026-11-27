/**
 * Mükellefler — büronun mükellef listesi (gerçek, T-3 API), unvan/VKN araması (ekranda süzme) ve yeni mükellef formu.
 * Kart tıklanınca mükellef kartına gider. Boş durumda ilk mükellefi ekleme çağrısı; yüklenirken iskelet satırlar.
 */
import { Plus, Search, Users } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { hataAnahtari } from '../api/hataMesaji'
import { mukellefListesi, type Mukellef } from '../api/mukellefler'
import { basHarfler } from '../bicim/ad'
import { BosDurum, IskeletListe } from '../bilesenler/durum'
import YeniMukellefFormu from '../bilesenler/mukellef/YeniMukellefFormu'
import { Bildirim, Rozet, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { useCeviri } from '../i18n/DilSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: Mukellef[] } | { tur: 'hata'; hata: unknown }

function uyar(m: Mukellef, arama: string): boolean {
  const a = arama.trim().toLocaleLowerCase('tr-TR')
  return a === '' || m.unvan.toLocaleLowerCase('tr-TR').includes(a) || m.vkn.includes(a)
}

export default function Mukellefler() {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [formAcik, formAcikAyarla] = useState(false)
  const [mesaj, mesajAyarla] = useState<string | null>(null)
  const [arama, aramaAyarla] = useState('')

  useEffect(() => {
    mukellefListesi().then((liste) => durumAyarla({ tur: 'hazir', liste }), (hata: unknown) => durumAyarla({ tur: 'hata', hata }))
  }, [])

  const suzulmus = durum.tur === 'hazir' ? durum.liste.filter((m) => uyar(m, arama)) : []
  return (
    <Sayfa>
      <SayfaBasligi
        baslik={t('mukellef.baslik')}
        altBaslik={durum.tur === 'hazir' ? t('mukellef.adet', { adet: durum.liste.length }) : undefined}
        sag={
          <>
            <div className="relative">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
              <input className="alan w-64 pl-9" placeholder={t('mukellef.ara')} aria-label={t('mukellef.ara')} value={arama} onChange={(o) => aramaAyarla(o.target.value)} />
            </div>
            <button type="button" className="dugme-ana" onClick={() => formAcikAyarla(true)}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              {t('mukellef.yeni')}
            </button>
          </>
        }
      />
      {mesaj && (
        <div className="mb-4">
          <Bildirim ton="basari">{mesaj}</Bildirim>
        </div>
      )}
      {formAcik && (
        <div className="mb-6">
          <YeniMukellefFormu
            vazgec={() => formAcikAyarla(false)}
            olusturuldu={(m) => {
              durumAyarla((d) => (d.tur === 'hazir' ? { tur: 'hazir', liste: [m, ...d.liste] } : { tur: 'hazir', liste: [m] }))
              formAcikAyarla(false)
              mesajAyarla(t('mukellef.olusturuldu'))
            }}
          />
        </div>
      )}
      {durum.tur === 'yukleniyor' && <IskeletListe metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      {durum.tur === 'hazir' && durum.liste.length === 0 && !formAcik && (
        <BosDurum
          Simge={Users}
          baslik={t('mukellef.bos')}
          aciklama={t('mukellef.bosAciklama')}
          eylem={
            <button type="button" className="dugme-ana" onClick={() => formAcikAyarla(true)}>
              <Plus className="h-4 w-4" aria-hidden="true" />
              {t('mukellef.ilkEkle')}
            </button>
          }
        />
      )}
      {durum.tur === 'hazir' && durum.liste.length > 0 && suzulmus.length === 0 && <BosDurum Simge={Search} baslik={t('mukellef.aramaBos')} />}
      {suzulmus.length > 0 && (
        <ul className="grid gap-3 sm:grid-cols-2">
          {suzulmus.map((m) => (
            <li key={m.id}>
              <Link to={`/mukellefler/${m.id}`} className="kart-ust block p-5">
                <div className="flex items-start gap-3">
                  <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-ana-yumusak text-xs font-semibold text-ana" aria-hidden="true">
                    {basHarfler(m.unvan)}
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-start justify-between gap-3">
                      <div className="truncate font-medium text-slate-900">{m.unvan}</div>
                      <Rozet ton={m.duzen_var ? 'basari' : 'notr'} nokta>{m.duzen_var ? t('mukellef.duzenVar') : t('mukellef.duzenYok')}</Rozet>
                    </div>
                    <div className="kod mt-0.5">{m.vkn}</div>
                    <div className="mt-2 text-sm text-slate-600">
                      {m.etiket.meslek_tanim ?? m.etiket.nace_tanim ?? t('mukellef.secilmedi')}
                      {m.etiket.sektor_tanim && <span className="text-slate-400"> · {m.etiket.sektor_tanim}</span>}
                    </div>
                    <div className="mt-2.5 flex flex-wrap gap-1.5">
                      {m.defter_tipi && <Rozet>{t(`mukellef.defter.${m.defter_tipi}`)}</Rozet>}
                      {m.program && <Rozet>{m.program}</Rozet>}
                    </div>
                  </div>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Sayfa>
  )
}
