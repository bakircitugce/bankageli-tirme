/**
 * Banka eşleştirme bölümü (mükellef kartı, T-9) — "Eşleştir" bekleyen hareketleri belgelerle eşler ve sonucu sayılarla söyler;
 * özet satırı (T-47: güven seviyesine göre kalibrasyon yalnız Ölçüm sayfasında); üç sekme: Öneriler (karar bekleyen),
 * Eşleşmeyenler (motor "yok" dedi ya da müşavir reddetti), Kararlar (onaylanan, elle bağlanan). Her karardan sonra liste ve sayılar
 * sunucudan yenilenir. `surum` belge ya da ekstre yüklenince artar ve liste yeniden çekilir; eşleştirme kendiliğinden çalışmaz,
 * taranmamış hareket varsa söylenir ve müşavir basar. T-48: sekmelerin üstünde akış satırı (karar verilen hareket nereye gider, banka
 * fişi açıksa fişin onay kuyruğuna gittiği); karar mesajı hareketin taşındığı sekmeye düğme, banka fişi mesajı onay kuyruğuna bağlantı taşır.
 */
import { Link2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { Link } from 'react-router'
import { eslesmeListesi, eslesmeOnayla, eslesmeReddet, bankaFisleriHazirla, eslestir, type Eslesme, type EslesmeSayilari } from '../../api/eslesmeler'
import { hataAnahtari } from '../../api/hataMesaji'
import { gosterilenSekme, gruplandir, kilitliBelgeler, SEKMELER, type Sekme } from '../../eslestirme/kurallar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { BosDurum, IskeletListe } from '../durum'
import { Bildirim, BolumBasligi, Rozet, type RozetTonu } from '../ortak'
import ElleBaglama from './ElleBaglama'
import EslesmeSatiri from './EslesmeSatiri'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: Eslesme[]; sayilar: EslesmeSayilari } | { tur: 'hata'; hata: unknown }
// T-48 (Tuğçe 23.11: "onaylanan kayıtlar nereye gidiyor?"): karar mesajı hareketin taşındığı sekmeye düğme (git), banka fişi mesajı
// onay kuyruğuna bağlantı (onaya) taşır.
type Mesaj = { ton: RozetTonu; metin: string; git?: Sekme; onaya?: boolean }

export default function EslestirmeBolumu({ mukellefId, surum }: { mukellefId: string; surum: number }) {
  const { t } = useCeviri()
  const fisAcik = useOturum().kullanici?.ozellikler?.banka_fisi ?? false  // T-9 c
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [secilenSekme, sekmeAyarla] = useState<Sekme | null>(null)
  const [acikId, acikIdAyarla] = useState<string | null>(null)
  const [mesaj, mesajAyarla] = useState<Mesaj | null>(null)
  const [calisiyor, calisiyorAyarla] = useState(false)
  const [islemde, islemdeAyarla] = useState<string | null>(null)

  useEffect(() => {
    let gecerli = true
    eslesmeListesi(mukellefId).then(
      (c) => { if (gecerli) durumAyarla({ tur: 'hazir', liste: c.eslesmeler, sayilar: c.sayilar }) },
      (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) },
    )
    return () => { gecerli = false }
  }, [mukellefId, surum])

  async function tazele() {
    const c = await eslesmeListesi(mukellefId)
    durumAyarla({ tur: 'hazir', liste: c.eslesmeler, sayilar: c.sayilar })
  }

  async function calistir() {
    calisiyorAyarla(true)
    mesajAyarla(null)
    acikIdAyarla(null)
    try {
      const s = await eslestir(mukellefId)
      await tazele()
      mesajAyarla(s.hareket === 0
        ? { ton: 'bilgi', metin: t('eslesme.sonucBos') }
        : { ton: 'basari', metin: t('eslesme.sonuc', { hareket: s.hareket, fatura: s.fatura, pos: s.pos, banka_gideri: s.banka_gideri, transfer: s.transfer, yok: s.yok })
          + (s.cari ? ` ${t('eslesme.sonucCari', { cari: s.cari })}` : '') + (s.ogrenilen ? ` ${t('eslesme.sonucOgrenilen', { adet: s.ogrenilen })}` : '') })
    } catch (hata) {
      mesajAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      calisiyorAyarla(false)
    }
  }

  async function fisleriHazirla() {
    calisiyorAyarla(true)
    mesajAyarla(null)
    try {
      const s = await bankaFisleriHazirla(mukellefId)
      mesajAyarla(s.gun === 0
        ? { ton: 'bilgi', metin: t('eslesme.fisBos') }
        : { ton: 'basari', metin: [t('eslesme.fisSonuc', { gun: s.gun, hareket: s.hareket, oneri: s.oneri }),
          s.kilitli_gun ? t('eslesme.fisKilitli', { gun: s.kilitli_gun }) : '', s.hesapsiz_hareket ? t('eslesme.fisHesapsiz', { hareket: s.hesapsiz_hareket }) : '']
          .filter(Boolean).join(' '), onaya: s.oneri > 0 })
    } catch (hata) {
      mesajAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      calisiyorAyarla(false)
    }
  }

  async function karar(e: Eslesme, onay: boolean) {
    islemdeAyarla(e.id)
    mesajAyarla(null)
    acikIdAyarla(null)
    try {
      await (onay ? eslesmeOnayla : eslesmeReddet)(mukellefId, e.id)
      await tazele()
      mesajAyarla({ ton: onay ? 'basari' : 'bilgi', metin: t(onay ? 'eslesme.onaylandi' : 'eslesme.reddedildi'), git: onay ? 'karar' : 'eslesmeyen' })
    } catch (hata) {
      mesajAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
      // Karar başka pencerede verilmiş olabilir (409): liste sunucudakiyle eşitlenir. Asıl hata yukarıda söylendi;
      // yenileme de düşerse eski liste kalır, ayrıca söylenmez.
      await tazele().catch(() => undefined)
    } finally {
      islemdeAyarla(null)
    }
  }

  function baglandi() {
    acikIdAyarla(null)
    mesajAyarla({ ton: 'basari', metin: t('eslesme.elleBaglandi'), git: 'karar' })
    tazele().catch((hata: unknown) => mesajAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) }))
  }

  const hazir = durum.tur === 'hazir' ? durum : null
  const gruplar = gruplandir(hazir?.liste ?? [])
  const sekme = gosterilenSekme(secilenSekme, gruplar)
  return (
    <div>
      <BolumBasligi
        sag={
          <div className="flex flex-wrap gap-2">
            {fisAcik && (
              <button type="button" className="dugme-ikincil" onClick={() => void fisleriHazirla()} disabled={calisiyor || hazir === null}>
                {t('eslesme.fisHazirla')}
              </button>
            )}
            <button type="button" className="dugme-ana" onClick={() => void calistir()} disabled={calisiyor || hazir === null}>
              <Link2 className="h-4 w-4" aria-hidden="true" />
              {calisiyor ? t('eslesme.calisiyor') : t('eslesme.calistir')}
            </button>
          </div>
        }
      >
        {t('eslesme.baslik')}
      </BolumBasligi>
      <p className="mb-3 text-xs text-slate-500">{t('eslesme.altBaslik')}</p>
      {mesaj && (
        <div className="mb-3">
          <Bildirim ton={mesaj.ton}>
            {mesaj.metin}
            {/* Sekme zaten ekrandaysa düğme çizilmez (basınca bir şey olmayan düğme şaşırtır) */}
            {mesaj.git && mesaj.git !== sekme && (
              <button type="button" className="ml-2 font-medium underline" onClick={() => { sekmeAyarla(mesaj.git ?? null); acikIdAyarla(null) }}>
                {t('eslesme.sekmeyeGit', { sekme: t(`eslesme.sekme.${mesaj.git}`) })}
              </button>
            )}
            {mesaj.onaya && <Link to="/onay" className="ml-2 font-medium underline">{t('eslesme.onayaGit')}</Link>}
          </Bildirim>
        </div>
      )}
      {durum.tur === 'yukleniyor' && <IskeletListe satir={2} metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      {hazir && <Ozet sayilar={hazir.sayilar} />}
      {hazir && hazir.liste.length === 0 && (
        <BosDurum Simge={Link2} baslik={t('eslesme.bos')} aciklama={hazir.sayilar.hareket === 0 ? t('eslesme.bosEkstreYok') : t('eslesme.bosAciklama')} />
      )}
      {hazir && hazir.liste.length > 0 && (
        <>
          <p className="mb-2 text-xs text-slate-500">{t(fisAcik ? 'eslesme.akisFis' : 'eslesme.akis')}</p>
          <div className="mb-3 flex gap-1" role="group" aria-label={t('eslesme.sekme.baslik')}>
            {SEKMELER.map((s) => (
              <button key={s} type="button" aria-pressed={sekme === s} onClick={() => { sekmeAyarla(s); acikIdAyarla(null) }}
                className={`rounded-full px-3 py-1 text-xs font-medium transition-colors ${sekme === s ? 'bg-ana text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'}`}>
                {t(`eslesme.sekme.${s}`)} <span className="tabular-nums opacity-70">{gruplar[s].length}</span>
              </button>
            ))}
          </div>
          {gruplar[sekme].length === 0 ? (
            <p className="text-sm text-slate-500">{t('eslesme.sekmeBos')}</p>
          ) : (
            <table className="w-full text-sm">
              <thead className="text-xs text-slate-500">
                <tr>
                  <th className="py-1.5 text-left font-medium">{t('eslesme.tarih')}</th>
                  <th className="py-1.5 text-left font-medium">{t('eslesme.hareket')}</th>
                  <th className="py-1.5 pr-5 text-right font-medium">{t('eslesme.tutar')}</th>
                  <th className="py-1.5 text-left font-medium">{t('eslesme.eslesen')}</th>
                  <th className="py-1.5" />
                </tr>
              </thead>
              <tbody>
                {gruplar[sekme].map((e) => (
                  <EslesmeSatiri key={e.id} e={e} islemde={islemde === e.id} onayla={() => void karar(e, true)} reddet={() => void karar(e, false)}
                    paneliAc={() => acikIdAyarla(acikId === e.id ? null : e.id)}
                    panel={acikId === e.id
                      ? <ElleBaglama mukellefId={mukellefId} eslesme={e} kilitli={kilitliBelgeler(hazir.liste, e.hareket_id)} baglandi={baglandi} vazgec={() => acikIdAyarla(null)} />
                      : null} />
                ))}
              </tbody>
            </table>
          )}
        </>
      )}
    </div>
  )
}

/** Özet satırı: sayılar sunucudan. Hiç hareket yoksa çizilmez. T-47 (K-81): güven seviyesine göre kalibrasyon satırı buradan kalktı —
 *  güven yüzdeleri yalnız Ölçüm sayfasında (müşavirin karar ekranında güven sayısı ya da seviyesi gösterilmez). */
function Ozet({ sayilar }: { sayilar: EslesmeSayilari }) {
  const { t } = useCeviri()
  if (sayilar.hareket === 0) return null
  // Bekleyen ama önerisi olmayan hareket: son eşleştirmeden sonra yüklenmiş
  const taranmamis = Math.max(0, sayilar.bekleyen_hareket - sayilar.oneri)
  return (
    <div className="mb-3 text-xs text-slate-500">
      <p className="flex flex-wrap items-center gap-2">
        <span>{t('eslesme.ozet', { hareket: sayilar.hareket, bekleyen: sayilar.bekleyen_hareket, onaylanan: sayilar.onaylanan, elle: sayilar.elle, reddedilen: sayilar.reddedilen })}</span>
        {taranmamis > 0 && <Rozet ton="uyari" nokta>{t('eslesme.taranmamis', { adet: taranmamis })}</Rozet>}
      </p>
    </div>
  )
}
