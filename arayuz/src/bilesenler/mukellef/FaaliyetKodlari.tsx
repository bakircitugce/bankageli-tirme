/**
 * Faaliyet kodları (T-28; K-48 a) — mükellefin ana NACE kodu ve yan faaliyet kodları. Program alış faturasının kalemlerini bu kodların
 * tanımlarıyla karşılaştırır (faaliyet konusundaki alış mal sayılır). Kaydedince onay bekleyen öneriler yeni bilgiyle yeniden üretilir;
 * kaç tanesinin yenilendiği söylenir. Yalnız ozellikler.sektor_siniflandirma açıkken çizilir (çağıran bakar).
 */
import { Pencil, X } from 'lucide-react'
import { useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { faaliyetGuncelle, type Etiket, type Mukellef } from '../../api/mukellefler'
import type { NaceKodu } from '../../api/nace'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'
import NaceSecici from './NaceSecici'

const YAN_SINIRI = 10 // sunucudaki sınırla aynı (göç 0016)

type Kod = { kod: string; tanim: string }

const etikettenKod = (e: Etiket): Kod | null => (e.nace_kodu ? { kod: e.nace_kodu, tanim: e.nace_tanim ?? '' } : null)

export default function FaaliyetKodlari({ kart, guncellendi }: { kart: Mukellef; guncellendi: (kart: Mukellef) => void }) {
  const { t } = useCeviri()
  const [duzenleniyor, duzenleniyorAyarla] = useState(false)
  const [ana, anaAyarla] = useState<Kod | null>(null)
  const [yanlar, yanlarAyarla] = useState<Kod[]>([])
  const [bekliyor, bekliyorAyarla] = useState(false)
  const [mesaj, mesajAyarla] = useState<{ ton: 'basari' | 'hata'; metin: string } | null>(null)
  const kayitli = (kart.yan_etiketler ?? []).map(etikettenKod).filter((k): k is Kod => k !== null)

  const ac = () => {
    anaAyarla(etikettenKod(kart.etiket))
    yanlarAyarla(kayitli)
    mesajAyarla(null)
    duzenleniyorAyarla(true)
  }
  const yanEkle = (k: NaceKodu | null) => {
    if (!k || k.kod === ana?.kod || yanlar.some((y) => y.kod === k.kod) || yanlar.length >= YAN_SINIRI) return
    yanlarAyarla([...yanlar, { kod: k.kod, tanim: k.tanim }])
  }
  const kaydet = async () => {
    bekliyorAyarla(true)
    try {
      const yeni = await faaliyetGuncelle(kart.id, ana?.kod ?? null, yanlar.map((y) => y.kod))
      guncellendi(yeni)
      duzenleniyorAyarla(false)
      mesajAyarla({ ton: 'basari', metin: yeni.yenilenen_oneri > 0 ? t('mukellef.faaliyetYenilendi', { sayi: yeni.yenilenen_oneri }) : t('mukellef.faaliyetKaydedildi') })
    } catch (hata) {
      mesajAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      bekliyorAyarla(false)
    }
  }

  if (!duzenleniyor) {
    return (
      <div className="grid grid-cols-[110px_1fr] gap-3 py-2 text-sm">
        <div className="text-slate-500">{t('mukellef.yanFaaliyet')}</div>
        <div className="text-slate-800">
          {kayitli.length === 0 ? '—' : (
            <ul className="flex flex-col gap-1">
              {kayitli.map((k) => <li key={k.kod}><span className="kod">{k.kod}</span> · {k.tanim}</li>)}
            </ul>
          )}
          <button type="button" className="mt-1 inline-flex items-center gap-1 text-xs text-vurgu hover:underline" onClick={ac}>
            <Pencil className="h-3 w-3" aria-hidden="true" />
            {t('mukellef.faaliyetDuzenle')}
          </button>
        </div>
        {mesaj && <div className="col-span-2"><Bildirim ton={mesaj.ton}>{mesaj.metin}</Bildirim></div>}
      </div>
    )
  }
  return (
    <div className="flex flex-col gap-3 py-3 text-sm">
      <p className="text-xs text-slate-500">{t('mukellef.faaliyetNotu')}</p>
      <NaceSecici secili={ana ? { kod: ana.kod, tanim: ana.tanim, meslek_kodu: null, meslek_tanim: null, sektor_kodu: null, sektor_tanim: null } : null}
        secildi={(k) => anaAyarla(k ? { kod: k.kod, tanim: k.tanim } : null)} kimlik="faaliyet-ana" etiket={t('mukellef.anaFaaliyet')} />
      <div>
        <div className="etiket">{t('mukellef.yanFaaliyet')}</div>
        {yanlar.length === 0 ? <div className="text-slate-500">—</div> : (
          <ul className="flex flex-col gap-1">
            {yanlar.map((y) => (
              <li key={y.kod} className="flex items-start gap-2">
                <span><span className="kod">{y.kod}</span> · {y.tanim}</span>
                <button type="button" className="text-slate-400 hover:text-hata" aria-label={t('mukellef.yanKaldir', { kod: y.kod })}
                  onClick={() => yanlarAyarla(yanlar.filter((x) => x.kod !== y.kod))}>
                  <X className="h-4 w-4" aria-hidden="true" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>
      {yanlar.length < YAN_SINIRI
        ? <NaceSecici secili={null} secildi={yanEkle} kimlik="faaliyet-yan" etiket={t('mukellef.yanEkle')} />
        : <p className="text-xs text-slate-500">{t('mukellef.yanSinir', { sayi: YAN_SINIRI })}</p>}
      {mesaj && <Bildirim ton={mesaj.ton}>{mesaj.metin}</Bildirim>}
      <div className="flex gap-2">
        <button type="button" className="dugme-ana" disabled={bekliyor} onClick={kaydet}>{t('genel.kaydet')}</button>
        <button type="button" className="dugme-ikincil" disabled={bekliyor} onClick={() => duzenleniyorAyarla(false)}>{t('genel.iptal')}</button>
      </div>
    </div>
  )
}
