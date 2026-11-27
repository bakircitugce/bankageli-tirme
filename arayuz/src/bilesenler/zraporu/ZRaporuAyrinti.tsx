/**
 * Z raporu ayrıntısı (iş listesi 6) — solda fotoğraf (sunucudan Blob, tek kapıdan), sağda alanlar (ZRaporuFormu), altta kontroller.
 * "Kaydet ve kontrol et" alanları sunucuya gönderir, kontroller yeniden çalışır; tutarlı olunca Z raporu belge olur ve kayıt önerisi onay
 * kuyruğuna düşer. Onaylanmış kaydı olan Z raporu kilitli (önce ters kayıt). Belge olmamış Z raporu silinebilir (yanlış fotoğraf; iki
 * adımlı onay). Okuma özeti: kaç alan okundu, fotoğraf döndürüldü mü, motor çalışmadıysa nedeni. `kipSaltOkunur`: onay kuyruğunda
 * belgeyi göstermek için (form kilitli, düğme yok). Üst bileşen Z raporu değişince key ile yeniden kurar (effect içinde sıfırlama yok).
 */
import { Save, Trash2 } from 'lucide-react'
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { zDuzelt, zGorsel, zSil, type ZRaporu } from '../../api/zraporlari'
import type { Anahtar } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { alanlaraCevir, formaCevir, type ZForm } from '../../zraporu/form'
import { Bildirim, type RozetTonu } from '../ortak'
import ZKontrolleri from './ZKontrolleri'
import ZRaporuFormu from './ZRaporuFormu'
import ZRaporuOzeti from './ZRaporuOzeti'

type Foto = { tur: 'yukleniyor' } | { tur: 'hazir'; adres: string } | { tur: 'yok' }

function bozukAlanAdi(bozuk: string): Anahtar {
  if (bozuk.startsWith('odemeler.')) return `zraporu.odeme.${bozuk.split('.')[1]}` as Anahtar
  if (bozuk.startsWith('kdv_dagilimi')) return 'zraporu.kdvBaslik'
  return `zraporu.alan.${bozuk}` as Anahtar
}

export default function ZRaporuAyrinti({ mukellefId, z, degisti, silindi, kipSaltOkunur = false }: {
  mukellefId: string
  z: ZRaporu
  degisti?: (yeni: ZRaporu) => void
  silindi?: (id: string) => void
  kipSaltOkunur?: boolean
}) {
  const { t, dil } = useCeviri()
  const [form, formAyarla] = useState<ZForm>(() => formaCevir(z.alanlar, dil))
  const [foto, fotoAyarla] = useState<Foto>({ tur: 'yukleniyor' })
  const [mesgul, mesgulAyarla] = useState(false)
  const [silSorusu, silSorusuAyarla] = useState(false)
  const [bildirim, bildirimAyarla] = useState<{ ton: RozetTonu; metin: string } | null>(null)
  const kilitli = kipSaltOkunur || z.kayit_id !== null

  useEffect(() => {
    let gecerli = true
    let adres: string | null = null
    zGorsel(mukellefId, z.id).then(
      (blob) => {
        if (!gecerli) return
        adres = typeof URL.createObjectURL === 'function' ? URL.createObjectURL(blob) : null
        fotoAyarla(adres ? { tur: 'hazir', adres } : { tur: 'yok' })
      },
      () => { if (gecerli) fotoAyarla({ tur: 'yok' }) },
    )
    return () => {
      gecerli = false
      if (adres && typeof URL.revokeObjectURL === 'function') URL.revokeObjectURL(adres)
    }
  }, [mukellefId, z.id])

  async function kaydet() {
    const { alanlar, bozuk } = alanlaraCevir(form)
    if (!alanlar) return bildirimAyarla({ ton: 'hata', metin: t('zraporu.bozukTutar', { alan: t(bozukAlanAdi(bozuk ?? '')) }) })
    mesgulAyarla(true)
    try {
      const yeni = await zDuzelt(mukellefId, z.id, alanlar)
      bildirimAyarla({ ton: yeni.durum === 'tutarli' ? 'basari' : 'uyari', metin: t('zraporu.kaydedildi') })
      degisti?.(yeni)
    } catch (hata) {
      bildirimAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      mesgulAyarla(false)
    }
  }

  async function sil() {
    mesgulAyarla(true)
    try {
      await zSil(mukellefId, z.id)
      silindi?.(z.id)
    } catch (hata) {
      bildirimAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
      mesgulAyarla(false)
    }
  }

  const okuma = z.okuma
  return (
    <div className={kipSaltOkunur ? 'flex flex-col gap-4' : 'grid gap-5 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]'}>
      <figure className="overflow-hidden rounded-xl border border-cizgi bg-slate-50">
        {foto.tur === 'hazir' && <img src={foto.adres} alt={t('zraporu.fotograf')} className="max-h-[36rem] w-full object-contain" />}
        {foto.tur === 'yok' && <figcaption className="p-4 text-sm text-slate-500">{t('zraporu.fotografYok')}</figcaption>}
        {foto.tur === 'yukleniyor' && <div className="h-64 animate-pulse bg-slate-100" />}
      </figure>
      <div className="flex flex-col gap-4">
        {okuma?.hata && <Bildirim ton="uyari">{t('zraporu.motorYok', { neden: okuma.hata })}</Bildirim>}
        {okuma && !okuma.hata && (
          <p className="text-xs text-slate-500">
            {t('zraporu.okunan', { adet: okuma.okunan.length })}
            {okuma.aci ? ` ${t('zraporu.dondu', { aci: okuma.aci })}` : ''}
            {z.kontroller.some((k) => k.sonuc === 'hata') ? ` ${t('zraporu.hataBekliyor')}` : ''}
          </p>
        )}
        {z.kayit_id !== null && !kipSaltOkunur && <Bildirim ton="bilgi">{t('zraporu.kayitVar')}</Bildirim>}
        {kipSaltOkunur ? <ZRaporuOzeti alanlar={z.alanlar} /> : <ZRaporuFormu form={form} degistir={formAyarla} kilitli={kilitli} />}
        <div>
          <div className="etiket">{t('zraporu.kontrolBaslik')}</div>
          <div className="mt-1"><ZKontrolleri kontroller={z.kontroller} /></div>
        </div>
        {bildirim && <Bildirim ton={bildirim.ton}>{bildirim.metin}</Bildirim>}
        {!kipSaltOkunur && (
          <div className="flex flex-wrap items-center gap-2">
            <button type="button" className="dugme-ana" disabled={kilitli || mesgul} onClick={() => void kaydet()}>
              <Save className="h-4 w-4" aria-hidden="true" />
              {t('zraporu.kaydet')}
            </button>
            {z.belge_id === null && !silSorusu && (
              <button type="button" className="dugme-ikincil" disabled={mesgul} onClick={() => silSorusuAyarla(true)}>
                <Trash2 className="h-4 w-4" aria-hidden="true" />
                {t('zraporu.sil')}
              </button>
            )}
            {silSorusu && (
              <span className="flex flex-wrap items-center gap-2 text-sm text-slate-700">
                {t('zraporu.silOnay')}
                <button type="button" className="dugme-tehlike px-3 py-1.5 text-xs" disabled={mesgul} onClick={() => void sil()}>{t('zraporu.sil')}</button>
                <button type="button" className="dugme-yumusak px-3 py-1.5 text-xs" onClick={() => silSorusuAyarla(false)}>{t('genel.iptal')}</button>
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  )
}
