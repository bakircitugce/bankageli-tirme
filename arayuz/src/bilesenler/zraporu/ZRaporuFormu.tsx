/**
 * Z raporu alanları formu (iş listesi 6) — müşavir fotoğrafa bakıp okunmayan alanı doldurur ya da yanlış okunanı düzeltir. Tarih,
 * saat, Z no, fiş no, cihaz no, VKN; TOPLAM ve TOPKDV; ödemeler (nakit, kredi kartı, yemek kartı, diğer); KDV dağılımı (oran, KDV dahil
 * tutar, KDV; satır eklenir / silinir); kümülatifler ve mali fiş sayısı. Tutarlar "1.301,00" ya da "1301.00" yazılabilir (zraporu/form.ts).
 * Salt okunur kipte (onaylanmış kaydı olan Z raporu) alanlar kilitli.
 */
import { Plus, Trash2 } from 'lucide-react'
import { KDV_ORANLARI, ODEME_TURLERI, type OdemeTuru } from '../../api/zraporlari'
import { useCeviri } from '../../i18n/DilSaglayici'
import type { ZForm } from '../../zraporu/form'

type MetinAlani = 'tarih' | 'saat' | 'z_no' | 'fis_no' | 'cihaz_no' | 'vkn' | 'toplam' | 'topkdv' | 'kumulatif_toplam' | 'kumulatif_kdv' | 'mali_fis_sayisi'

export default function ZRaporuFormu({ form, degistir, kilitli }: { form: ZForm; degistir: (yeni: ZForm) => void; kilitli: boolean }) {
  const { t } = useCeviri()
  const alan = (ad: MetinAlani, tip: 'text' | 'date' = 'text', tutar = false) => (
    <label key={ad} className="text-xs text-slate-500">
      {t(`zraporu.alan.${ad}`)}
      <input className="alan mt-1" type={tip} value={form[ad]} disabled={kilitli} inputMode={tutar ? 'decimal' : undefined}
        placeholder={tutar ? t('zraporu.tutarIpucu') : undefined} onChange={(o) => degistir({ ...form, [ad]: o.target.value })} />
    </label>
  )
  const odeme = (tur: OdemeTuru) => (
    <label key={tur} className="text-xs text-slate-500">
      {t(`zraporu.odeme.${tur}`)}
      <input className="alan mt-1" value={form.odemeler[tur]} disabled={kilitli} inputMode="decimal" placeholder={t('zraporu.tutarIpucu')}
        onChange={(o) => degistir({ ...form, odemeler: { ...form.odemeler, [tur]: o.target.value } })} />
    </label>
  )
  const kdvDegistir = (sira: number, ad: 'oran' | 'brut' | 'kdv', deger: string) =>
    degistir({ ...form, kdv: form.kdv.map((s, i) => (i === sira ? { ...s, [ad]: deger } : s)) })

  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-3">
        {alan('tarih', 'date')}
        {alan('saat')}
        {alan('z_no')}
        {alan('fis_no')}
        {alan('cihaz_no')}
        {alan('vkn')}
      </div>
      <div className="grid grid-cols-2 gap-3">
        {alan('toplam', 'text', true)}
        {alan('topkdv', 'text', true)}
      </div>
      <fieldset>
        <legend className="etiket">{t('zraporu.odemeBaslik')}</legend>
        <div className="mt-1 grid grid-cols-2 gap-3 xl:grid-cols-4">{ODEME_TURLERI.map(odeme)}</div>
      </fieldset>
      <fieldset>
        <legend className="etiket">{t('zraporu.kdvBaslik')}</legend>
        <div className="mt-1 flex flex-col gap-2">
          {form.kdv.map((s, sira) => (
            <div key={sira} className="grid grid-cols-[5.5rem_minmax(0,1fr)_minmax(0,1fr)_auto] items-end gap-2">
              <label className="text-xs text-slate-500">
                {t('zraporu.kdvOran')}
                <select className="alan mt-1" value={s.oran} disabled={kilitli} onChange={(o) => kdvDegistir(sira, 'oran', o.target.value)}>
                  <option value="" />
                  {KDV_ORANLARI.map((oran) => <option key={oran} value={String(oran)}>%{oran}</option>)}
                </select>
              </label>
              <label className="text-xs text-slate-500">
                {t('zraporu.kdvBrut')}
                <input className="alan mt-1" value={s.brut} disabled={kilitli} inputMode="decimal" onChange={(o) => kdvDegistir(sira, 'brut', o.target.value)} />
              </label>
              <label className="text-xs text-slate-500">
                {t('zraporu.kdvTutar')}
                <input className="alan mt-1" value={s.kdv} disabled={kilitli} inputMode="decimal" onChange={(o) => kdvDegistir(sira, 'kdv', o.target.value)} />
              </label>
              {kilitli ? <span /> : (
                <button type="button" className="dugme-yumusak px-2 py-2" aria-label={t('zraporu.kdvSil')}
                  onClick={() => degistir({ ...form, kdv: form.kdv.filter((_, i) => i !== sira) })}>
                  <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                </button>
              )}
            </div>
          ))}
          {!kilitli && (
            <button type="button" className="dugme-yumusak w-fit px-2 py-1 text-xs" onClick={() => degistir({ ...form, kdv: [...form.kdv, { oran: '', brut: '', kdv: '' }] })}>
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              {t('zraporu.kdvEkle')}
            </button>
          )}
        </div>
      </fieldset>
      <div className="grid grid-cols-2 gap-3 xl:grid-cols-3">
        {alan('kumulatif_toplam', 'text', true)}
        {alan('kumulatif_kdv', 'text', true)}
        {alan('mali_fis_sayisi')}
      </div>
    </div>
  )
}
