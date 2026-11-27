/**
 * Z raporları (iş listesi 6, mükellef kartı) — yazar kasanın gün sonu raporunun fotoğrafı yüklenir (birden çok dosya seçilebilir; sırayla
 * yüklenir, her dosyanın sonucu ayrı söylenir). Çok sayfalı PDF'te her sayfa ayrı Z raporudur (T-21 c): sonuç sayfa sayılarıyla söylenir,
 * listede satırın hangi dosyanın kaçıncı sayfası olduğu yazar. Liste: tarih, Z no, TOPLAM, durum (tutarlı / eksik / tutmuyor), onayda ya da kayıtta;
 * satıra basınca ayrıntı açılır (fotoğraf + düzeltilebilir alanlar + kontroller). Yalnız ozellikler.z_raporu_okuma açıkken çizilir.
 */
import { Camera, ReceiptText } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { zListesi, zYukle, type ZDurum, type ZRaporu, type ZYukleme } from '../../api/zraporlari'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { ozetTonu, sayfaOzeti } from '../../zraporu/sayfalar'
import { BosDurum, IskeletListe } from '../durum'
import { Bildirim, BolumBasligi, Rozet, type RozetTonu } from '../ortak'
import ZRaporuAyrinti from './ZRaporuAyrinti'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: ZRaporu[] } | { tur: 'hata'; hata: unknown }
const DURUM_TONU: Record<ZDurum, RozetTonu> = { tutarli: 'basari', eksik: 'uyari', tutmuyor: 'hata' }

export default function ZRaporuBolumu({ mukellefId }: { mukellefId: string }) {
  const { t, dil } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [acik, acikAyarla] = useState<string | null>(null)
  const [mesgul, mesgulAyarla] = useState(false)
  const [bildirimler, bildirimlerAyarla] = useState<{ ton: RozetTonu; metin: string }[]>([])
  const secici = useRef<HTMLInputElement>(null)

  useEffect(() => {
    let gecerli = true
    zListesi(mukellefId).then((liste) => { if (gecerli) durumAyarla({ tur: 'hazir', liste }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [mukellefId])

  async function yukle(dosyalar: File[]) {
    mesgulAyarla(true)
    const sonuc: { ton: RozetTonu; metin: string }[] = []
    let son: ZYukleme | null = null
    let adet = 0
    for (const dosya of dosyalar) {
      try {
        son = await zYukle(mukellefId, dosya)
        if (son.sayfalar) {  // çok sayfalı PDF: her sayfa ayrı Z raporu; sonucu sayfa sayılarıyla söylenir
          const ozet = sayfaOzeti(son.sayfalar)
          const atlanan = ozet.mukerrer ? t('zraporu.sayfaMukerrer', { mukerrer: ozet.mukerrer }) : ''
          sonuc.push({ ton: ozetTonu(ozet), metin: t('zraporu.sayfaSonucu', { dosya: dosya.name, ...ozet }) + atlanan })
        } else {
          adet += 1
        }
      } catch (hata) {
        sonuc.push({ ton: 'hata', metin: t('zraporu.dosyaHatasi', { dosya: dosya.name, mesaj: t(hataAnahtari(hata)) }) })
      }
    }
    if (adet) sonuc.unshift({ ton: 'basari', metin: t('zraporu.yuklendi', { adet }) })
    bildirimlerAyarla(sonuc)
    try {
      durumAyarla({ tur: 'hazir', liste: await zListesi(mukellefId) })
      if (son && dosyalar.length === 1 && !son.sayfalar) acikAyarla(son.id)
    } catch (hata) {
      durumAyarla({ tur: 'hata', hata })
    } finally {
      mesgulAyarla(false)
      if (secici.current) secici.current.value = ''
    }
  }

  const degisti = (yeni: ZRaporu) =>
    durumAyarla((d) => (d.tur === 'hazir' ? { tur: 'hazir', liste: d.liste.map((z) => (z.id === yeni.id ? yeni : z)) } : d))
  const silindi = (id: string) => {
    acikAyarla(null)
    bildirimlerAyarla([{ ton: 'basari', metin: t('zraporu.silindi') }])
    durumAyarla((d) => (d.tur === 'hazir' ? { tur: 'hazir', liste: d.liste.filter((z) => z.id !== id) } : d))
  }

  return (
    <>
      <BolumBasligi sag={
        <label className={`dugme-ana cursor-pointer ${mesgul ? 'pointer-events-none opacity-60' : ''}`}>
          <Camera className="h-4 w-4" aria-hidden="true" />
          {mesgul ? t('zraporu.okunuyor') : t('zraporu.yukle')}
          <input ref={secici} type="file" className="sr-only" multiple accept="image/jpeg,image/png,application/pdf" disabled={mesgul}
            onChange={(o) => { const secilen = Array.from(o.target.files ?? []); if (secilen.length) void yukle(secilen) }} />
        </label>
      }>{t('zraporu.baslik')}</BolumBasligi>
      <p className="max-w-3xl text-xs text-slate-500">{t('zraporu.aciklama')}</p>
      {bildirimler.length > 0 && (
        <div className="mt-3 flex flex-col gap-2">{bildirimler.map((b, i) => <Bildirim key={i} ton={b.ton}>{b.metin}</Bildirim>)}</div>
      )}
      {durum.tur === 'yukleniyor' && <IskeletListe satir={2} metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <div className="mt-3"><Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim></div>}
      {durum.tur === 'hazir' && durum.liste.length === 0 && <div className="mt-4"><BosDurum Simge={ReceiptText} baslik={t('zraporu.bos')} /></div>}
      {durum.tur === 'hazir' && durum.liste.length > 0 && (
        <ul className="mt-4 divide-y divide-slate-100 text-sm">
          {durum.liste.map((z) => (
            <li key={z.id} className="py-2">
              <button type="button" className="flex w-full flex-wrap items-center justify-between gap-2 rounded-lg px-2 py-1.5 text-left hover:bg-slate-50"
                aria-expanded={acik === z.id} onClick={() => acikAyarla(acik === z.id ? null : z.id)}>
                <span className="flex flex-wrap items-center gap-3">
                  <span className="font-medium text-slate-800">{z.alanlar.tarih ? tarihYaz(z.alanlar.tarih, dil) : t('zraporu.tarihYok')}</span>
                  {z.alanlar.z_no && <span className="kod">{t('zraporu.zNo', { no: z.alanlar.z_no })}</span>}
                  {z.alanlar.toplam && <span className="text-slate-700">{tutarYaz(z.alanlar.toplam, dil)} ₺</span>}
                  {(z.sayfa_sayisi ?? 1) > 1 && (
                    <span className="text-xs text-slate-500">{t('zraporu.sayfa', { dosya: z.dosya_adi, no: z.sayfa ?? 1, toplam: z.sayfa_sayisi ?? 1 })}</span>
                  )}
                </span>
                <span className="flex flex-wrap items-center gap-2">
                  {z.kayit_id ? <Rozet ton="vurgu">{t('zraporu.kayitta')}</Rozet> : z.belge_id ? <Rozet ton="bilgi">{t('zraporu.onayda')}</Rozet> : null}
                  <Rozet ton={DURUM_TONU[z.durum]} nokta>{t(`zraporu.durum.${z.durum}`)}</Rozet>
                </span>
              </button>
              {acik === z.id && (
                <div className="mt-3 rounded-xl border border-cizgi p-4">
                  <ZRaporuAyrinti key={`${z.id}-${z.guncellendi}`} mukellefId={mukellefId} z={z} degisti={degisti} silindi={silindi} />
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
