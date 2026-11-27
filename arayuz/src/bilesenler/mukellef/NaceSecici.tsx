/** NACE seçici — yazdıkça sunucuda arar (kod ya da meslek adı), listeden seçilir; liste yüklü değilse söyler. */
import { Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { naceAra, type NaceKodu } from '../../api/nace'
import { useCeviri } from '../../i18n/DilSaglayici'

export default function NaceSecici({ secili, secildi, kimlik = 'nace-ara', etiket }: {
  secili: NaceKodu | null
  secildi: (kod: NaceKodu | null) => void
  kimlik?: string // aynı sayfada iki seçici olunca (T-28 faaliyet kodları) alan kimliği ayrı
  etiket?: string
}) {
  const { t } = useCeviri()
  const [metin, metinAyarla] = useState('')
  const [sonuc, sonucAyarla] = useState<{ yuklu: boolean; kodlar: NaceKodu[] } | null>(null)

  useEffect(() => {
    const ara = metin.trim()
    if (ara.length < 2) {
      sonucAyarla(null)
      return
    }
    let gecerli = true
    const zamanlayici = setTimeout(() => {
      naceAra(ara).then((cevap) => {
        if (gecerli) sonucAyarla(cevap)
      }, () => {
        if (gecerli) sonucAyarla(null)
      })
    }, 200)
    return () => {
      gecerli = false
      clearTimeout(zamanlayici)
    }
  }, [metin])

  return (
    <div>
      <label className="etiket" htmlFor={kimlik}>{etiket ?? t('mukellef.nace')}</label>
      <div className="relative">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
        <input id={kimlik} className="alan pl-9" placeholder={t('mukellef.naceAra')} value={metin} onChange={(olay) => metinAyarla(olay.target.value)} autoComplete="off" />
      </div>
      {secili && (
        <div className="mt-1 text-xs text-slate-600">
          {t('mukellef.naceSecildi', { kod: secili.kod })} · {secili.tanim}
          <button type="button" className="ml-2 text-vurgu hover:underline" onClick={() => secildi(null)}>
            {t('genel.iptal')}
          </button>
        </div>
      )}
      {sonuc && !sonuc.yuklu && <div className="mt-1 text-xs text-uyari">{t('mukellef.listeYuklenmedi')}</div>}
      {sonuc && sonuc.yuklu && sonuc.kodlar.length > 0 && (
        <ul className="mt-1 max-h-56 overflow-auto rounded-xl border border-slate-200 bg-white shadow-kart" role="listbox">
          {sonuc.kodlar.map((k) => (
            <li key={k.kod}>
              <button
                type="button"
                role="option"
                aria-selected={secili?.kod === k.kod}
                className="flex w-full flex-col items-start px-3 py-2 text-left text-sm hover:bg-slate-50"
                onClick={() => { secildi(k); metinAyarla(''); sonucAyarla(null) }}
              >
                <span className="font-mono text-xs text-slate-500">{k.kod}</span>
                <span className="text-slate-800">{k.tanim}</span>
                {k.meslek_tanim && <span className="text-xs text-slate-500">{k.meslek_tanim} · {k.sektor_tanim}</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
