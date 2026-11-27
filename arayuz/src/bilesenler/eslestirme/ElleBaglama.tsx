/**
 * Elle bağlama paneli — müşavir hareketin karşılığını kendi seçer: fatura (bir ya da birden çok; toplam hareketle karşılaştırılır,
 * tutmasa da bağlanır ve satırda söylenir), POS tahsilatı, banka gideri, transfer ya da "belgesi yok". Adaylar: hareketin yönündeki
 * (çıkış → alış, giriş → satış), başka harekete bağlı olmayan faturalar; motorun gördüğü adaylar ve tutarı en yakın olanlar önce.
 * Seçili fatura aramada kaybolmaz. Belgeler alınamazsa hata söylenir; "fatura yok" denmez. Cari (K-28 a; yalnız banka_elle_cari açıkken):
 * listeden ya da yeni cari (CariSecimi); cari önerisi olan satır cari türüyle ve önerilen cari seçili açılır; kodu başka cariye ait çıkan
 * yeni cari sunucuda reddedilir (409), kimin olduğu söylenir. Hesap (K-43; yalnız banka_karsi_hesap açıkken): planın yaprağı (HesapSecimi);
 * hesap önerisi olan satır hesap türüyle ve önerilen hesap seçili açılır. Banka gideri (T-49; yalnız banka_kesinti_hesabi açıkken):
 * kesintinin gider hesabı seçilir (yalnız gider hesapları, giderHesabiMi; önerilen hesap seçili açılır; seçim zorunlu değil); program seçimi
 * aynı türdeki sonraki kesintilerde hatırlar.
 */
import { useEffect, useState } from 'react'
import { belgeListesi, type BelgeOzeti } from '../../api/belgeler'
import { elleEsle, type Eslesme, type EslesmeTuru } from '../../api/eslesmeler'
import { hataAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { adayBelgeler, adaylariSirala, giderHesabiMi, hareketYonu, mutlak, secimToplami } from '../../eslestirme/kurallar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { Bildirim, Rozet, Yukleniyor } from '../ortak'
import CariSecimi, { type CariSecim } from './CariSecimi'
import HesapSecimi, { type HesapSecim } from './HesapSecimi'

/** Karşılık türleri ekrandaki sırayla; cari ve hesap yalnız bayrakları açıkken */
function turler(cariAcik: boolean, hesapAcik: boolean): EslesmeTuru[] {
  return ['fatura', ...(cariAcik ? ['cari' as const] : []), ...(hesapAcik ? ['hesap' as const] : []), 'pos', 'banka_gideri', 'transfer', 'yok']
}
/** Listede en çok bu kadar aday gösterilir; fazlası için arama daraltılır */
const GORUNEN = 30
/** Sunucunun bir hareket için kabul ettiği en çok belge (eslestirme/api.py ElleBaglama) */
const SINIR = 10
type Belgeler = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: BelgeOzeti[] } | { tur: 'hata'; hata: unknown }

export default function ElleBaglama({ mukellefId, eslesme, kilitli, baglandi, vazgec }: {
  mukellefId: string; eslesme: Eslesme; kilitli: ReadonlySet<string>; baglandi: (e: Eslesme) => void; vazgec: () => void
}) {
  const { t, dil } = useCeviri()
  const ozellikler = useOturum().kullanici?.ozellikler
  const cariAcik = ozellikler?.banka_elle_cari ?? false
  const hesapAcik = ozellikler?.banka_karsi_hesap ?? false
  const giderAcik = ozellikler?.banka_kesinti_hesabi ?? false  // T-49
  const yon = hareketYonu(eslesme.tutar)
  const kapali = (eslesme.tur === 'cari' && !cariAcik) || (eslesme.tur === 'hesap' && !hesapAcik)
  const [tur, turAyarla] = useState<EslesmeTuru>(eslesme.tur === 'yok' || kapali ? 'fatura' : eslesme.tur)
  const [cari, cariAyarla] = useState<CariSecim | null>(eslesme.tur === 'cari' && eslesme.cari_kodu ? { kod: eslesme.cari_kodu, ad: eslesme.cari_adi ?? '', yeni: false } : null)
  const [hesap, hesapAyarla] = useState<HesapSecim | null>(eslesme.tur === 'hesap' && eslesme.cari_kodu ? { kod: eslesme.cari_kodu, ad: eslesme.cari_adi ?? '' } : null)
  const [gider, giderAyarla] = useState<HesapSecim | null>(eslesme.tur === 'banka_gideri' && eslesme.cari_kodu ? { kod: eslesme.cari_kodu, ad: eslesme.cari_adi ?? '' } : null)
  const [belgeler, belgelerAyarla] = useState<Belgeler>({ tur: 'yukleniyor' })
  const [secili, seciliAyarla] = useState<string[]>(eslesme.tur === 'fatura' ? eslesme.belge_ids : [])
  const [ara, araAyarla] = useState('')
  const [gonderiliyor, gonderiliyorAyarla] = useState(false)
  const [hata, hataAyarla] = useState<unknown>(null)

  useEffect(() => {
    let gecerli = true
    belgeListesi(mukellefId, { yon }).then(
      (liste) => { if (gecerli) belgelerAyarla({ tur: 'hazir', liste }) },
      (h: unknown) => { if (gecerli) belgelerAyarla({ tur: 'hata', hata: h }) },
    )
    return () => { gecerli = false }
  }, [mukellefId, yon])

  const hepsi = belgeler.tur === 'hazir' ? belgeler.liste : []
  // "Yok" önerisinde belge_ids motorun gördüğü adaylardır (aynı tutarlı faturalar, paylaşılan belge); listede öne alınır
  const motorAdaylari = new Set(eslesme.tur === 'yok' ? eslesme.belge_ids : [])
  const seciliBelgeler = hepsi.filter((b) => secili.includes(b.id) && !kilitli.has(b.id))
  const digerleri = adaylariSirala(adayBelgeler(hepsi, yon, kilitli, ara), eslesme.tutar, motorAdaylari).filter((b) => !secili.includes(b.id))
  const gorunen = [...seciliBelgeler, ...digerleri].slice(0, Math.max(GORUNEN, seciliBelgeler.length))
  const kalan = seciliBelgeler.length + digerleri.length - gorunen.length
  const { toplam, tutuyor } = secimToplami(seciliBelgeler.map((b) => b.odenecek), eslesme.tutar)
  const dolu = seciliBelgeler.length >= SINIR

  const sec = (id: string) => seciliAyarla((s) => (s.includes(id) ? s.filter((x) => x !== id) : s.length >= SINIR ? s : [...s, id]))

  function hataMetni(h: unknown): string {
    if (h instanceof ApiHatasi && h.kod === 'cakisma') return t('eslesme.elle.belgeKilitli')
    if (h instanceof ApiHatasi && h.kod === 'cari_kodu_baskasinda') return t('eslesme.elle.cari.kodDolu', { hesap: String(h.ek.hesap_kodu ?? ''), ad: String(h.ek.hesap_adi ?? '') })
    return t(hataAnahtari(h))
  }

  async function bagla() {
    hataAyarla(null)
    gonderiliyorAyarla(true)
    try {
      const govde = tur === 'cari' && cari
        ? { tur, belge_ids: [], cari_kodu: cari.kod, ...(cari.yeni ? { cari_adi: cari.ad, yeni: true } : {}) }
        : tur === 'hesap' && hesap ? { tur, belge_ids: [], hesap_kodu: hesap.kod }
        : tur === 'banka_gideri' && giderAcik && gider ? { tur, belge_ids: [], hesap_kodu: gider.kod }
        : { tur, belge_ids: tur === 'fatura' ? seciliBelgeler.map((b) => b.id) : [] }
      baglandi(await elleEsle(mukellefId, eslesme.hareket_id, govde))
    } catch (h) {
      hataAyarla(h)
      gonderiliyorAyarla(false)
    }
  }

  return (
    <div role="group" aria-label={`${t('eslesme.elle.baslik')} ${eslesme.aciklama}`}>
      <div className="mb-3 flex flex-wrap items-center gap-1" role="group" aria-label={t('eslesme.elle.turSec')}>
        {turler(cariAcik, hesapAcik).map((x) => (
          <button key={x} type="button" aria-pressed={tur === x} onClick={() => turAyarla(x)}
            className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${tur === x ? 'bg-ana text-white' : 'bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-100'}`}>
            {x === 'yok' ? t('eslesme.elle.belgesiz') : t(`eslesme.tur.${x}`)}
          </button>
        ))}
      </div>
      {tur === 'fatura' && (
        <div>
          <input className="alan mb-2 max-w-xs px-2.5 py-1.5 text-xs" value={ara} onChange={(o) => araAyarla(o.target.value)} placeholder={t('eslesme.elle.ara')} aria-label={t('eslesme.elle.ara')} />
          {belgeler.tur === 'yukleniyor' && <Yukleniyor metin={t('genel.yukleniyor')} />}
          {belgeler.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(belgeler.hata))}</Bildirim>}
          {belgeler.tur === 'hazir' && gorunen.length === 0 && <p className="text-sm text-slate-500">{t('eslesme.elle.belgeYok')}</p>}
          {gorunen.length > 0 && (
            <ul className="max-h-64 space-y-0.5 overflow-y-auto pr-1">
              {gorunen.map((b) => (
                <li key={b.id}>
                  <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1 text-sm hover:bg-white">
                    <input type="checkbox" checked={secili.includes(b.id)} disabled={dolu && !secili.includes(b.id)} onChange={() => sec(b.id)} />
                    <span className="kod">{b.numara}</span>
                    <span className="min-w-0 flex-1 truncate text-slate-800">{b.karsi_taraf_unvan || '—'}</span>
                    {motorAdaylari.has(b.id) && <Rozet ton="bilgi">{t('eslesme.elle.motorAdayi')}</Rozet>}
                    <span className="tabular-nums text-xs text-slate-500">{tarihYaz(b.tarih, dil)}</span>
                    <span className="w-28 text-right tabular-nums text-slate-800">{tutarYaz(b.odenecek, dil)}</span>
                  </label>
                </li>
              ))}
            </ul>
          )}
          {kalan > 0 && <p className="mt-1 text-xs text-slate-500">{t('eslesme.elle.dahaVar', { adet: kalan })}</p>}
          {dolu && <p className="mt-1 text-xs text-slate-500">{t('eslesme.elle.sinir', { sinir: SINIR })}</p>}
          {seciliBelgeler.length > 0 && (
            <p className="mt-2 flex flex-wrap items-center gap-2 text-sm text-slate-700">
              {t('eslesme.elle.secim', { adet: seciliBelgeler.length, toplam: tutarYaz(toplam, dil), hareket: tutarYaz(mutlak(eslesme.tutar), dil) })}
              <Rozet ton={tutuyor ? 'basari' : 'uyari'} nokta>{tutuyor ? t('eslesme.elle.tutuyor') : t('eslesme.elle.tutmuyor')}</Rozet>
            </p>
          )}
        </div>
      )}
      {tur === 'cari' && <CariSecimi mukellefId={mukellefId} tutar={eslesme.tutar} secim={cari} secimAyarla={cariAyarla} />}
      {tur === 'hesap' && <HesapSecimi mukellefId={mukellefId} secim={hesap} secimAyarla={hesapAyarla} />}
      {tur === 'banka_gideri' && giderAcik && (
        <HesapSecimi mukellefId={mukellefId} secim={gider} secimAyarla={giderAyarla} suzgec={giderHesabiMi} ipucu="eslesme.elle.gider.ipucu" />
      )}
      {hata !== null && (
        <div className="mt-3">
          <Bildirim ton="hata">{hataMetni(hata)}</Bildirim>
        </div>
      )}
      <div className="mt-3 flex gap-2">
        <button type="button" className="dugme-ana px-3 py-1.5 text-xs" disabled={gonderiliyor || (tur === 'fatura' && seciliBelgeler.length === 0) || (tur === 'cari' && !cari) || (tur === 'hesap' && !hesap)} onClick={() => void bagla()}>
          {t('eslesme.elle.bagla')}
        </button>
        <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={vazgec}>{t('genel.iptal')}</button>
      </div>
    </div>
  )
}
