/**
 * Ekstre listesi — mükellefin banka ekstreleri: dönem, banka ve IBAN, 102 hesabı (eşleşmemişse seçim kutusu; seçim sunucuya
 * gider), hareket sayısı, açılış → kapanış, durum (tutuyor / tutmuyor + uyarı sayısı). "Hareketler" ekstreyi çekip satır içinde
 * açar: hareket tablosu (tutar işaretli: giriş yeşil, çıkış kırmızı) ve uyarılar (kodlu, sözlükten). `surum` her yüklemede artar.
 */
import { ChevronDown, ChevronUp, Landmark } from 'lucide-react'
import { useEffect, useState } from 'react'
import { ekstreGetir, ekstreHesapAta, ekstreListesi, type Ekstre, type EkstreOzeti } from '../../api/ekstreler'
import { hataAnahtari } from '../../api/hataMesaji'
import { hesapListesi } from '../../api/mukellefler'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import type { Anahtar, Dil } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { tr } from '../../i18n/tr'
import { useOturum } from '../../oturum/OturumSaglayici'
import { BosDurum, IskeletListe } from '../durum'
import { Bildirim, Rozet, type RozetTonu } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: EkstreOzeti[] } | { tur: 'hata'; hata: unknown }
type Acik = { id: string; ekstre: Ekstre | null; hata: unknown }
type Hesap = { kod: string; ad: string }
const SEVIYE_TONU: Record<'hata' | 'uyari' | 'bilgi', RozetTonu> = { hata: 'hata', uyari: 'uyari', bilgi: 'bilgi' }

function uyariAnahtari(kod: string): Anahtar {
  return kod in tr.ekstreUyari ? (`ekstreUyari.${kod}` as Anahtar) : 'ekstreUyari.bilinmeyen'
}
function yerTutucular(ayrinti: Record<string, unknown>, dil: Dil): Record<string, string | number> {
  const sonuc: Record<string, string | number> = {}
  for (const [ad, deger] of Object.entries(ayrinti)) {
    if (typeof deger !== 'string' && typeof deger !== 'number') continue
    sonuc[ad] = ['onceki', 'tutar', 'bakiye', 'acilis', 'kapanis', 'beklenen', 'hareket_toplami'].includes(ad) ? tutarYaz(deger, dil) : deger
  }
  return sonuc
}

export default function EkstreListesi({ mukellefId, surum }: { mukellefId: string; surum: number }) {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const pdfAcik = kullanici?.ozellikler?.ekstre_pdf ?? false
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [acik, acikAyarla] = useState<Acik | null>(null)
  const [hesaplar, hesaplarAyarla] = useState<Hesap[]>([])
  const [ataniyor, ataniyorAyarla] = useState<string | null>(null)

  useEffect(() => {
    let gecerli = true
    ekstreListesi(mukellefId).then(
      (liste) => { if (gecerli) durumAyarla({ tur: 'hazir', liste }) },
      (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) },
    )
    // 102 yaprakları yalnız seçim kutusu için; gelmezse kutu boş kalır, liste yine çizilir
    hesapListesi(mukellefId, { yaprak: true, kok: '102' }).then((c) => { if (gecerli) hesaplarAyarla(c.hesaplar.map((x) => { const h = x as { kod: unknown; ad: unknown }; return { kod: String(h.kod), ad: String(h.ad) } })) }, () => undefined)
    return () => { gecerli = false }
  }, [mukellefId, surum])

  async function ac(id: string) {
    if (acik?.id === id) {
      acikAyarla(null)
      return
    }
    acikAyarla({ id, ekstre: null, hata: null })
    try {
      acikAyarla({ id, ekstre: await ekstreGetir(mukellefId, id), hata: null })
    } catch (hata) {
      acikAyarla({ id, ekstre: null, hata })
    }
  }

  async function hesapSec(ekstre: EkstreOzeti, kod: string) {
    if (!kod || durum.tur !== 'hazir') return
    ataniyorAyarla(ekstre.id)
    try {
      const yeni = await ekstreHesapAta(mukellefId, ekstre.id, kod)
      durumAyarla({ tur: 'hazir', liste: durum.liste.map((e) => (e.id === yeni.id ? yeni : e)) })
    } catch (hata) {
      durumAyarla({ tur: 'hata', hata })
    } finally {
      ataniyorAyarla(null)
    }
  }

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={2} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  if (durum.liste.length === 0) return <BosDurum Simge={Landmark} baslik={t('ekstre.bos')} aciklama={t(pdfAcik ? 'ekstre.bosAciklamaPdf' : 'ekstre.bosAciklama')} />
  return (
    <table className="w-full text-sm">
      <thead className="text-xs text-slate-500">
        <tr>
          <th className="py-1.5 text-left font-medium">{t('ekstre.donem')}</th>
          <th className="py-1.5 text-left font-medium">{t('ekstre.banka')}</th>
          <th className="py-1.5 text-left font-medium">{t('ekstre.hesap')}</th>
          <th className="py-1.5 pr-4 text-right font-medium">{t('ekstre.hareket')}</th>
          <th className="py-1.5 text-right font-medium">{t('ekstre.bakiye')}</th>
          <th className="py-1.5 pl-4 text-left font-medium">{t('ekstre.durum')}</th>
          <th className="py-1.5" />
        </tr>
      </thead>
      <tbody>
        {durum.liste.map((e) => (
          <EkstreSatiri key={e.id} e={e} acik={acik?.id === e.id ? acik : null} ac={() => void ac(e.id)} dil={dil} hesaplar={hesaplar}
            ataniyor={ataniyor === e.id} hesapSec={(kod) => void hesapSec(e, kod)} />
        ))}
      </tbody>
    </table>
  )
}

function EkstreSatiri({ e, acik, ac, dil, hesaplar, ataniyor, hesapSec }: {
  e: EkstreOzeti; acik: Acik | null; ac: () => void; dil: Dil; hesaplar: Hesap[]; ataniyor: boolean; hesapSec: (kod: string) => void
}) {
  const { t } = useCeviri()
  const uyariSayisi = e.uyarilar.filter((u) => u.seviye !== 'bilgi').length
  return (
    <>
      <tr className="border-t border-slate-100">
        <td className="py-2 tabular-nums text-slate-700">{tarihYaz(e.donem_basi, dil)} – {tarihYaz(e.donem_sonu, dil)}</td>
        <td className="py-2 text-slate-800">
          <span className="block">{e.banka || '—'}</span>
          <span className="kod">{e.iban || e.hesap_no || '—'}</span>
        </td>
        <td className="py-2">
          {e.hesap_kodu && (
            <span title={e.eslesme_yolu ? t(`ekstre.yol.${e.eslesme_yolu}`) : undefined}>
              <span className="kod">{e.hesap_kodu}</span>
              <span className="block truncate text-xs text-slate-500">{e.hesap_adi}</span>
            </span>
          )}
          {/* Eşleşmemiş ya da bankadan varsayılmış hesap: müşavir seçer / değiştirir; IBAN'la ya da elle bağlanan hesap değişmez */}
          {(!e.hesap_kodu || e.eslesme_yolu === 'banka') && (
            <select className="alan mt-1 px-2 py-1 text-xs" aria-label={`${e.hesap_kodu ? t('ekstre.hesapDegistir') : t('ekstre.hesapSec')} ${e.iban || e.hesap_no}`} defaultValue="" disabled={ataniyor} onChange={(o) => hesapSec(o.target.value)}>
              <option value="">{ataniyor ? t('ekstre.hesapSeciliyor') : e.hesap_kodu ? t('ekstre.hesapDegistir') : t('ekstre.hesapSec')}</option>
              {hesaplar.map((h) => <option key={h.kod} value={h.kod}>{h.kod} {h.ad}</option>)}
            </select>
          )}
        </td>
        <td className="py-2 pr-4 text-right tabular-nums">{e.hareket_sayisi}</td>
        <td className="py-2 text-right tabular-nums">{e.acilis === null ? '—' : tutarYaz(e.acilis, dil)} → {e.kapanis === null ? '—' : tutarYaz(e.kapanis, dil)}</td>
        <td className="py-2 pl-4">
          <Rozet ton={e.tutarli ? 'basari' : 'hata'} nokta>{e.tutarli ? t('ekstre.tutarli') : t('ekstre.tutarsiz')}</Rozet>
          {uyariSayisi > 0 && <span className="ml-1 text-xs text-slate-500">{t('ekstre.uyariAdet', { adet: uyariSayisi })}</span>}
        </td>
        <td className="py-2 text-right">
          <button type="button" className="dugme-yumusak px-2 py-1 text-xs" onClick={ac} aria-expanded={acik !== null} aria-label={`${t('ekstre.hareketler')} ${e.iban || e.hesap_no} ${tarihYaz(e.donem_sonu, dil)}`}>
            {t('ekstre.hareketler')}
            {acik ? <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" /> : <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />}
          </button>
        </td>
      </tr>
      {acik && (
        <tr className="border-t border-slate-100 bg-slate-50/60">
          <td colSpan={7} className="px-3 py-4">
            {acik.ekstre && <EkstreAyrinti ekstre={acik.ekstre} dil={dil} />}
            {!acik.ekstre && acik.hata === null && <IskeletListe satir={1} metin={t('genel.yukleniyor')} />}
            {acik.hata !== null && <Bildirim ton="hata">{t(hataAnahtari(acik.hata))}</Bildirim>}
          </td>
        </tr>
      )}
    </>
  )
}

function EkstreAyrinti({ ekstre, dil }: { ekstre: Ekstre; dil: Dil }) {
  const { t } = useCeviri()
  return (
    <div>
      <div className="mb-3 flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-500">
        <span>{t('ekstre.kaynak')}: <span className="kod">{ekstre.kaynak_dosya || '—'}</span></span>
        <span>{t('ekstre.okuyucu')}: <span className="kod">{ekstre.okuyucu}</span></span>
        <span>{ekstre.para_birimi}</span>
      </div>
      {ekstre.uyarilar.length > 0 && (
        <ul className="mb-3 space-y-1 text-sm" aria-label={t('ekstre.uyarilar')}>
          {ekstre.uyarilar.map((u, i) => (
            <li key={`${u.kod}-${i}`} className="flex items-start gap-2">
              <Rozet ton={SEVIYE_TONU[u.seviye]} nokta>{t(`ekstre.seviye.${u.seviye}`)}</Rozet>
              <span className="text-slate-700">{t(uyariAnahtari(u.kod), yerTutucular(u.ayrinti, dil))}</span>
            </li>
          ))}
        </ul>
      )}
      {ekstre.hareketler.length === 0 ? (
        <p className="text-sm text-slate-500">{t('ekstre.hareketYok')}</p>
      ) : (
        <table className="w-full text-sm">
          <thead className="text-xs text-slate-500">
            <tr>
              <th className="py-1.5 text-left font-medium">{t('ekstre.tarih')}</th>
              <th className="py-1.5 text-left font-medium">{t('ekstre.aciklama')}</th>
              <th className="py-1.5 text-left font-medium">{t('ekstre.referans')}</th>
              <th className="py-1.5 text-right font-medium">{t('ekstre.tutar')}</th>
              <th className="py-1.5 text-right font-medium">{t('ekstre.hareketBakiye')}</th>
            </tr>
          </thead>
          <tbody>
            {ekstre.hareketler.map((h) => (
              <tr key={h.id} className="border-t border-slate-200/70">
                <td className="py-1.5 tabular-nums text-slate-700">{tarihYaz(h.islem_tarihi, dil)}</td>
                <td className="py-1.5 text-slate-800">{h.aciklama || '—'}</td>
                <td className="kod py-1.5">{h.referans}</td>
                <td className={`py-1.5 text-right tabular-nums ${h.tutar.startsWith('-') ? 'text-hata' : 'text-basari'}`}>{tutarYaz(h.tutar, dil)}</td>
                <td className="py-1.5 text-right tabular-nums">{h.bakiye === null ? '—' : tutarYaz(h.bakiye, dil)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  )
}
