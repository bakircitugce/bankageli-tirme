/**
 * Geçmiş yevmiye defteri (T-20) — mükellefin muhasebe programındaki yevmiye defteri dökümü (.xlsx) yüklenir; Constat carilerin
 * geçmiş açıklamalarını öğrenir, öneri motoru yeni faturada cariyi bunlarla da arar. Bölüm: başlık ve yükleme düğmesi, kısa açıklama,
 * yükleme sonucu (fiş, öğrenilen cari ve açıklama; tutmayan fişler satırıyla; aynı defter ikinci kez "değişen bir şey yok"), özet
 * (öğrenilen cari, açıklama, kapsanan dönem, son yükleme). Yalnız oturumun defter_ice_aktarma özelliği açıkken çizilir (MukellefKarti).
 * T-22: sunucu "alis" gönderirse (ozellikler.alis_hesap_gecmisi) alış hesabı öğrenimi de söylenir: açıklama, sonuç, özette "alış hesabı
 * belli" satıcı sayısı; mükerrer yüklemede eksik alış izleri tamamlandıysa "değişen bir şey yok" denmez. T-26 b: sunucu "tevkifat_izi"
 * gönderirse (ozellikler.tevkifat_ogrenme) tevkifatlı fişlerden öğrenilen tevkifat hesapları da söylenir; mükerrerde tamamlandıysa aynı kural.
 */
import { CalendarRange, FileText, History, Scale, Upload, Users } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { defterOzeti, defterYukle, type DefterOzeti, type DefterYuklemeSonucu } from '../../api/defter'
import { hataAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { IskeletListe, Istatistik } from '../durum'
import { Bildirim, BolumBasligi, Yukleniyor } from '../ortak'

type OzetDurumu = { tur: 'yukleniyor' } | { tur: 'hazir'; ozet: DefterOzeti } | { tur: 'hata'; hata: unknown }
type Yukleme = { tur: 'bos' } | { tur: 'yukleniyor' } | { tur: 'bitti'; sonuc: DefterYuklemeSonucu } | { tur: 'hata'; hata: unknown }

/** T-24: planın defterle tamamlanması (sunucu "plan" gönderirse) ve yeniden üretilen bekleyen öneriler. */
function PlanSatiri({ sonuc }: { sonuc: DefterYuklemeSonucu }) {
  const { t } = useCeviri()
  const satirlar: string[] = []
  if (sonuc.plan && !sonuc.plan.mizan_var) satirlar.push(t('defter.planMizanYok'))
  else if (sonuc.plan && sonuc.plan.defterden > 0) satirlar.push(t('defter.planaEklenen', { adet: sonuc.plan.defterden }))
  if (sonuc.yenilenen_oneri > 0) satirlar.push(t('defter.yenilenenOneri', { adet: sonuc.yenilenen_oneri }))
  if (satirlar.length === 0) return null
  return <Bildirim ton="bilgi">{satirlar.map((s) => <span key={s} className="block">{s}</span>)}</Bildirim>
}

function Sonuc({ sonuc }: { sonuc: DefterYuklemeSonucu }) {
  const { t } = useCeviri()
  if (sonuc.mukerrer) {
    const ust = sonuc.alis && sonuc.alis.yeni_fis > 0
      ? <Bildirim ton="basari">{t('defter.mukerrerAlis', { yeni_fis: sonuc.alis.yeni_fis })}</Bildirim>
      : sonuc.tevkifat_izi && sonuc.tevkifat_izi.yeni > 0
        ? <Bildirim ton="basari">{t('defter.mukerrerTevkifat', { yeni: sonuc.tevkifat_izi.yeni })}</Bildirim>
        : <Bildirim ton="bilgi">{t('defter.mukerrer')}</Bildirim>
    return <div className="flex flex-col gap-2">{ust}<PlanSatiri sonuc={sonuc} /></div>
  }
  const liste = sonuc.tutmayanlar.map((f) => t('defter.tutmayanFis', { madde: f.madde, satir: f.satir })).join(', ')
  return (
    <div className="flex flex-col gap-2">
      <Bildirim ton="basari">
        {t('defter.sonuc', { fis: sonuc.fis, cari_hesap: sonuc.cari_hesap, metin: sonuc.metin, yeni_metin: sonuc.yeni_metin })}
        {sonuc.alis && <span className="block">{t('defter.sonucAlis', { fis: sonuc.alis.fis, satici: sonuc.alis.satici, yeni_fis: sonuc.alis.yeni_fis })}</span>}
        {sonuc.tevkifat_izi && sonuc.tevkifat_izi.fis > 0 && (
          <span className="block">{t('defter.sonucTevkifat', { fis: sonuc.tevkifat_izi.fis, yeni: sonuc.tevkifat_izi.yeni })}</span>
        )}
      </Bildirim>
      <PlanSatiri sonuc={sonuc} />
      {sonuc.tutmayan_fis > 0 && (
        <Bildirim ton="uyari">{t('defter.tutmayan', { adet: sonuc.tutmayan_fis, liste: sonuc.tutmayan_fis > sonuc.tutmayanlar.length ? `${liste}, …` : liste })}</Bildirim>
      )}
    </div>
  )
}

function Ozet({ ozet }: { ozet: DefterOzeti }) {
  const { t, dil } = useCeviri()
  const son = ozet.son_yukleme
  if (!son) return <p className="text-sm text-slate-500">{t('defter.bos')}</p>
  return (
    <div className={`grid gap-4 sm:grid-cols-2 ${ozet.alis ? 'xl:grid-cols-5' : 'xl:grid-cols-4'}`}>
      <Istatistik etiket={t('defter.cariHesap')} deger={ozet.cari_hesap} Simge={Users} ton="vurgu" />
      {ozet.alis && (
        <Istatistik etiket={t('defter.alisHesabi')} deger={ozet.alis.hesabi_belli} ipucu={t('defter.alisIpucu', { satici: ozet.alis.satici, fis: ozet.alis.fis })}
          Simge={Scale} ton="vurgu" />
      )}
      <Istatistik etiket={t('defter.metin')} deger={ozet.metin} ipucu={t('defter.metinIpucu')} Simge={FileText} />
      <Istatistik etiket={t('defter.donem')} deger={<span className="text-base">{tarihYaz(ozet.donem_basi, dil)} – {tarihYaz(ozet.donem_sonu, dil)}</span>} Simge={CalendarRange} />
      <Istatistik etiket={t('defter.sonYukleme')} deger={<span className="block truncate text-base" title={son.kaynak_dosya}>{son.kaynak_dosya || '—'}</span>}
        ipucu={t('defter.sonYuklemeIpucu', { tarih: tarihYaz(son.yuklendi.slice(0, 10), dil), fis: son.fis_sayisi })} Simge={History} />
    </div>
  )
}

export default function DefterBolumu({ mukellefId }: { mukellefId: string }) {
  const { t } = useCeviri()
  const alisAcik = useOturum().kullanici?.ozellikler?.alis_hesap_gecmisi ?? false
  const [ozet, ozetAyarla] = useState<OzetDurumu>({ tur: 'yukleniyor' })
  const [yukleme, yuklemeAyarla] = useState<Yukleme>({ tur: 'bos' })
  const girdi = useRef<HTMLInputElement>(null)

  useEffect(() => {
    let gecerli = true
    defterOzeti(mukellefId).then(
      (o) => { if (gecerli) ozetAyarla({ tur: 'hazir', ozet: o }) },
      (hata: unknown) => { if (gecerli) ozetAyarla({ tur: 'hata', hata }) },
    )
    return () => { gecerli = false }
  }, [mukellefId])

  async function sec(dosya: File | undefined) {
    if (!dosya) return
    yuklemeAyarla({ tur: 'yukleniyor' })
    try {
      const sonuc = await defterYukle(mukellefId, dosya)
      yuklemeAyarla({ tur: 'bitti', sonuc })
      ozetAyarla({ tur: 'hazir', ozet: sonuc.ozet })
    } catch (hata) {
      yuklemeAyarla({ tur: 'hata', hata })
    } finally {
      if (girdi.current) girdi.current.value = ''
    }
  }

  const dugme = (
    <>
      <input ref={girdi} type="file" accept=".xlsx" className="hidden" aria-label={t('defter.dosyaSec')} onChange={(o) => void sec(o.target.files?.[0])} />
      <button type="button" className="dugme-ikincil" onClick={() => girdi.current?.click()} disabled={yukleme.tur === 'yukleniyor'}>
        <Upload className="h-4 w-4" aria-hidden="true" />
        {t('defter.yukle')}
      </button>
    </>
  )
  return (
    <>
      <BolumBasligi sag={dugme}>{t('defter.baslik')}</BolumBasligi>
      <p className="mb-4 max-w-3xl text-sm text-slate-500">{t('defter.aciklama')}{alisAcik && ` ${t('defter.aciklamaAlis')}`}</p>
      <div className="mb-4 flex flex-col gap-2 empty:hidden">
        {yukleme.tur === 'yukleniyor' && <Yukleniyor metin={t('defter.okunuyor')} />}
        {yukleme.tur === 'bitti' && <Sonuc sonuc={yukleme.sonuc} />}
        {yukleme.tur === 'hata' && (
          <Bildirim ton="hata">
            {t(hataAnahtari(yukleme.hata))}
            {yukleme.hata instanceof ApiHatasi && yukleme.hata.ayrinti && (
              <span className="block text-xs opacity-80">
                {yukleme.hata.ayrinti}
                {typeof yukleme.hata.ek.satir === 'number' && ` · ${t('defter.satir', { satir: yukleme.hata.ek.satir })}`}
              </span>
            )}
          </Bildirim>
        )}
      </div>
      {ozet.tur === 'yukleniyor' && <IskeletListe satir={1} metin={t('genel.yukleniyor')} />}
      {ozet.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(ozet.hata))}</Bildirim>}
      {ozet.tur === 'hazir' && <Ozet ozet={ozet.ozet} />}
    </>
  )
}
