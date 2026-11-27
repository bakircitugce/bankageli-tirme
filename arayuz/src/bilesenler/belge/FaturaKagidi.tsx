/**
 * Faturanın standart görünümü (T-51; K-84) — programın okuduğu bilgilerden kâğıt düzeninde bir sayfa: satıcı, alıcı (Sayın), fatura no,
 * tarih, ETTN, kalemler, toplamlar, ödeme ve notlar. Bütün faturalarda çalışır (GİB görünümü yalnız şablonu saklanmış faturada).
 * Tutarlar metin olarak gelir, ekranda dilin biçimiyle yazılır (float yok).
 */
import type { Fatura, Taraf } from '../../api/belgeler'
import { paraYaz, tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'

function TarafSatirlari({ taraf }: { taraf: Taraf }) {
  const { t } = useCeviri()
  const adres = [taraf.adres, [taraf.ilce, taraf.il].filter(Boolean).join(' / ')].filter(Boolean).join(' · ')
  return (
    <>
      {adres && <div className="mt-0.5 text-xs text-slate-500">{adres}</div>}
      <div className="text-xs text-slate-500">
        {t('belge.vergiDairesi')}: {taraf.vergi_dairesi || '—'} · {(taraf.kimlik_turu ?? 'vkn').toLocaleUpperCase('tr')}: <span className="kod">{taraf.kimlik}</span>
      </div>
    </>
  )
}

export default function FaturaKagidi({ f }: { f: Fatura }) {
  const { t, dil } = useCeviri()
  const p = (v: string) => tutarYaz(v, dil)
  return (
    <article className="mx-auto max-w-[780px] bg-white p-6 text-[13px] text-slate-800 shadow-sm ring-1 ring-slate-200">
      <header className="flex items-start justify-between gap-6 border-b border-slate-200 pb-4">
        <div>
          <div className="text-base font-semibold">{f.satici.unvan}</div>
          <TarafSatirlari taraf={f.satici} />
        </div>
        <div className="text-right">
          <div className="text-lg font-bold tracking-wider text-ana">{t(`belge.belgeTuru.${f.belge_turu}`)}</div>
          <div className="text-xs text-slate-500">{t('belge.profil')}: {f.profil} · {t('belge.faturaTuru')}: {f.tur}</div>
        </div>
      </header>
      <div className="mt-4 grid gap-4 sm:grid-cols-2">
        <div className="rounded-lg border border-slate-200 p-3">
          <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">{t('islem.sayin')}</div>
          <div className="mt-0.5 font-medium">{f.alici.unvan}</div>
          <TarafSatirlari taraf={f.alici} />
        </div>
        <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 self-start text-xs">
          <dt className="text-slate-500">{t('islem.faturaNo')}</dt><dd className="kod">{f.numara}</dd>
          <dt className="text-slate-500">{t('islem.faturaTarihi')}</dt><dd>{tarihYaz(f.tarih, dil)}</dd>
          <dt className="text-slate-500">{t('belge.ettn')}</dt><dd className="kod break-all">{f.ettn}</dd>
        </dl>
      </div>
      <table className="mt-5 w-full text-xs">
        <thead>
          <tr className="border-y border-slate-200 bg-slate-50 text-slate-500">
            <th className="px-2 py-1.5 text-left font-medium">{t('islem.satirNo')}</th>
            <th className="px-2 py-1.5 text-left font-medium">{t('belge.malHizmet')}</th>
            <th className="px-2 py-1.5 text-right font-medium">{t('belge.miktar')}</th>
            <th className="px-2 py-1.5 text-right font-medium">{t('belge.birimFiyat')}</th>
            <th className="px-2 py-1.5 text-right font-medium">{t('belge.kdvOrani')}</th>
            <th className="px-2 py-1.5 text-right font-medium">{t('belge.kdv')}</th>
            <th className="px-2 py-1.5 text-right font-medium">{t('belge.tutar')}</th>
          </tr>
        </thead>
        <tbody>
          {f.kalemler.map((k, i) => (
            <tr key={`${k.sira}-${i}`} className="border-b border-slate-100">
              <td className="px-2 py-1.5">{k.sira}</td>
              <td className="px-2 py-1.5">{k.ad}{k.aciklama && <span className="block text-slate-500">{k.aciklama}</span>}</td>
              <td className="px-2 py-1.5 text-right tabular-nums">{k.miktar} {k.birim_adi || k.birim}</td>
              <td className="px-2 py-1.5 text-right tabular-nums">{p(k.birim_fiyat)}</td>
              <td className="px-2 py-1.5 text-right tabular-nums">{k.kdv_orani ?? '—'}</td>
              <td className="px-2 py-1.5 text-right tabular-nums">{p(k.kdv_tutari)}</td>
              <td className="px-2 py-1.5 text-right tabular-nums">{p(k.tutar)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <dl className="ml-auto mt-4 grid w-72 max-w-full grid-cols-[1fr_auto] gap-y-1 text-xs">
        <dt className="text-slate-500">{t('islem.malHizmetToplami')}</dt><dd className="text-right tabular-nums">{p(f.toplamlar.mal_hizmet)}</dd>
        <dt className="text-slate-500">{t('islem.hesaplananKdv')}</dt><dd className="text-right tabular-nums">{p(f.toplamlar.kdv)}</dd>
        <dt className="text-slate-500">{t('belge.vergilerDahil')}</dt><dd className="text-right tabular-nums">{p(f.toplamlar.vergiler_dahil)}</dd>
        <dt className="border-t border-slate-200 pt-1 font-semibold">{t('belge.odenecek')}</dt>
        <dd className="border-t border-slate-200 pt-1 text-right font-semibold tabular-nums">{paraYaz(f.toplamlar.odenecek, f.para_birimi, dil)}</dd>
      </dl>
      {f.odeme && (
        <div className="mt-4 text-xs text-slate-600">
          <span className="font-medium text-slate-700">{t('belge.odeme')}:</span> {[f.odeme.yontem, f.odeme.vade && `${t('belge.vade')} ${tarihYaz(f.odeme.vade, dil)}`,
            f.odeme.iban].filter(Boolean).join(' · ')}
        </div>
      )}
      {f.notlar.length > 0 && (
        <div className="mt-4 rounded-lg bg-slate-50 p-3 text-xs text-slate-600">
          <div className="mb-1 font-medium text-slate-700">{t('islem.notlar')}</div>
          {f.notlar.map((n, i) => <div key={i}>{n}</div>)}
        </div>
      )}
    </article>
  )
}
