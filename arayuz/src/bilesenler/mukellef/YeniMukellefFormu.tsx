/** Yeni mükellef formu — unvan, VKN/TCKN, NACE (seçici), defter tipi, program. Sunucunun alan hatası (ör. vkn) o alanın altında. */
import { useState, type FormEvent } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { mukellefOlustur, type Mukellef } from '../../api/mukellefler'
import type { NaceKodu } from '../../api/nace'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'
import NaceSecici from './NaceSecici'

const DEFTER_TIPLERI = ['bilanco', 'isletme', 'serbest_meslek'] as const

export default function YeniMukellefFormu({ olusturuldu, vazgec }: { olusturuldu: (m: Mukellef) => void; vazgec: () => void }) {
  const { t } = useCeviri()
  const [unvan, unvanAyarla] = useState('')
  const [vkn, vknAyarla] = useState('')
  const [nace, naceAyarla] = useState<NaceKodu | null>(null)
  const [defter, defterAyarla] = useState<string>('')
  const [program, programAyarla] = useState('')
  const [hata, hataAyarla] = useState<ApiHatasi | Error | null>(null)
  const [gonderiliyor, gonderiliyorAyarla] = useState(false)

  const alanHatasi = (alan: string) => (hata instanceof ApiHatasi && hata.alan === alan ? t(hataAnahtari(hata)) : null)

  async function gonder(olay: FormEvent) {
    olay.preventDefault()
    hataAyarla(null)
    gonderiliyorAyarla(true)
    try {
      const m = await mukellefOlustur({ unvan: unvan.trim(), vkn: vkn.trim(), nace_kodu: nace?.kod, defter_tipi: defter || undefined, program: program.trim() })
      olusturuldu(m)
    } catch (h) {
      hataAyarla(h instanceof Error ? h : new Error(String(h)))
    } finally {
      gonderiliyorAyarla(false)
    }
  }

  return (
    <form onSubmit={gonder} className="kart p-6" aria-label={t('mukellef.yeni')}>
      <h2 className="mb-4 text-lg font-semibold text-slate-900">{t('mukellef.yeni')}</h2>
      <div className="grid gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <label className="etiket" htmlFor="unvan">{t('mukellef.unvan')}</label>
          <input id="unvan" className="alan" value={unvan} onChange={(o) => unvanAyarla(o.target.value)} required minLength={2} />
        </div>
        <div>
          <label className="etiket" htmlFor="vkn">{t('mukellef.vkn')}</label>
          <input id="vkn" className="alan font-mono" value={vkn} onChange={(o) => vknAyarla(o.target.value)} required minLength={10} maxLength={11} inputMode="numeric" />
          {alanHatasi('vkn') && <div className="mt-1 text-xs text-hata">{alanHatasi('vkn')}</div>}
        </div>
        <div>
          <label className="etiket" htmlFor="program">{t('mukellef.program')}</label>
          <input id="program" className="alan" value={program} onChange={(o) => programAyarla(o.target.value)} />
        </div>
        <div className="sm:col-span-2">
          <NaceSecici secili={nace} secildi={naceAyarla} />
          {alanHatasi('nace_kodu') && <div className="mt-1 text-xs text-hata">{alanHatasi('nace_kodu')}</div>}
        </div>
        <div>
          <label className="etiket" htmlFor="defter">{t('mukellef.defterTipi')}</label>
          <select id="defter" className="alan" value={defter} onChange={(o) => defterAyarla(o.target.value)}>
            <option value="">{t('mukellef.secilmedi')}</option>
            {DEFTER_TIPLERI.map((d) => (
              <option key={d} value={d}>
                {t(`mukellef.defter.${d}`)}
              </option>
            ))}
          </select>
        </div>
      </div>
      {hata && !(hata instanceof ApiHatasi && hata.alan) && (
        <div className="mt-4">
          <Bildirim ton="hata">{t(hataAnahtari(hata))}</Bildirim>
        </div>
      )}
      <div className="mt-5 flex gap-2">
        <button type="submit" className="dugme-ana" disabled={gonderiliyor}>{t('genel.kaydet')}</button>
        <button type="button" className="dugme-ikincil" onClick={vazgec}>{t('genel.iptal')}</button>
      </div>
    </form>
  )
}
