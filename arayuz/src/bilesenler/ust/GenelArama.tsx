/**
 * Üst çubuktaki genel arama (T-55; K-86; ozellikler.pano): fatura no, firma (mükellef ya da faturanın karşı tarafı), hesap kodu /
 * adı — büro içinde. Yazdıkça (250 ms bekleyip, en az 2 harf) sunucuya sorar; sonuçlar gruplu açılır: mükellef → mükellef sayfası,
 * fatura → onay bekliyorsa onay ekranında o öneri, değilse mükellefin Belgeler sekmesi; hesap → Defterler'de muavini (defter
 * görünümleri kapalıysa mükellefin Ayarlar sekmesi). Yukarı / aşağı ok seçer, Enter açar, Esc kapatır; dışarı tıklayınca kapanır.
 * Eski cevap yenisinin üstüne yazmaz (her yazışta önceki istek geçersiz sayılır).
 */
import { Search } from 'lucide-react'
import { useEffect, useRef, useState, type KeyboardEvent } from 'react'
import { useNavigate } from 'react-router'
import { ara, ARAMA_EN_AZ, type AramaSonucu } from '../../api/arama'
import { hataAnahtari } from '../../api/hataMesaji'
import { paraYaz, tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { aramaOgeleri } from '../../ust/aramaOgeleri'

type Durum = { tur: 'bos' } | { tur: 'hazir'; q: string; sonuc: AramaSonucu } | { tur: 'hata'; q: string; hata: unknown }
const LISTE = 'genel-arama-sonuclari'

export default function GenelArama() {
  const { t, dil } = useCeviri()
  const navigate = useNavigate()
  const defterler = useOturum().kullanici?.ozellikler?.defter_raporlari ?? false
  const [metin, metinAyarla] = useState('')
  const [acik, acikAyarla] = useState(false)
  const [secili, seciliAyarla] = useState(0)
  const [durum, durumAyarla] = useState<Durum>({ tur: 'bos' })
  const kutu = useRef<HTMLDivElement>(null)
  const aranan = metin.trim()

  useEffect(() => {
    if (aranan.length < ARAMA_EN_AZ) return
    let gecerli = true
    const zamanlayici = window.setTimeout(() => {
      ara(aranan).then((sonuc) => { if (gecerli) durumAyarla({ tur: 'hazir', q: aranan, sonuc }) },
        (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', q: aranan, hata }) })
    }, 250)
    return () => { gecerli = false; window.clearTimeout(zamanlayici) }
  }, [aranan])

  useEffect(() => {
    if (!acik) return
    const disari = (o: MouseEvent) => { if (!kutu.current?.contains(o.target as Node)) acikAyarla(false) }
    document.addEventListener('mousedown', disari)
    return () => document.removeEventListener('mousedown', disari)
  }, [acik])

  const guncel = durum.tur !== 'bos' && durum.q === aranan ? durum : null
  const ogeler = guncel?.tur === 'hazir' ? aramaOgeleri(guncel.sonuc, defterler) : []

  function git(yol: string) {
    acikAyarla(false)
    metinAyarla('')
    navigate(yol)
  }

  function tus(o: KeyboardEvent<HTMLInputElement>) {
    if (o.key === 'Escape') { acikAyarla(false); return }
    if (o.key === 'ArrowDown' || o.key === 'ArrowUp') {
      o.preventDefault()
      acikAyarla(true)
      if (ogeler.length) seciliAyarla((s) => (s + (o.key === 'ArrowDown' ? 1 : ogeler.length - 1)) % ogeler.length)
      return
    }
    if (o.key === 'Enter' && ogeler.length) git(ogeler[Math.min(secili, ogeler.length - 1)]!.yol)
  }

  const gorunur = acik && aranan.length > 0
  return (
    <div ref={kutu} className="relative w-full max-w-md">
      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" aria-hidden="true" />
      <input type="search" role="combobox" aria-expanded={gorunur} aria-controls={LISTE} aria-label={t('pano.arama.etiket')} aria-autocomplete="list"
        aria-activedescendant={gorunur && ogeler.length ? `${LISTE}-${Math.min(secili, ogeler.length - 1)}` : undefined}
        className="alan w-full py-1.5 pl-9 text-sm" placeholder={t('pano.arama.yer')} value={metin}
        onChange={(o) => { metinAyarla(o.target.value); seciliAyarla(0); acikAyarla(true) }} onFocus={() => acikAyarla(true)} onKeyDown={tus} />
      {gorunur && (
        <div className="absolute left-0 right-0 top-full z-20 mt-1 max-h-[70vh] overflow-y-auto rounded-xl border border-cizgi bg-white p-2 shadow-lg">
          {aranan.length < ARAMA_EN_AZ && <p className="px-2 py-1.5 text-sm text-slate-500">{t('pano.arama.enAz', { sayi: ARAMA_EN_AZ })}</p>}
          {aranan.length >= ARAMA_EN_AZ && !guncel && <p className="px-2 py-1.5 text-sm text-slate-500" role="status">{t('pano.arama.araniyor')}</p>}
          {guncel?.tur === 'hata' && <p className="px-2 py-1.5 text-sm text-hata" role="alert">{t(hataAnahtari(guncel.hata))}</p>}
          {guncel?.tur === 'hazir' && ogeler.length === 0 && <p className="px-2 py-1.5 text-sm text-slate-500">{t('pano.arama.sonucYok', { q: guncel.q })}</p>}
          {ogeler.length > 0 && (
            <ul id={LISTE} role="listbox" aria-label={t('pano.arama.etiket')}>
              {ogeler.map((o, i) => (
                <li key={o.anahtar}>
                  {(i === 0 || ogeler[i - 1]!.grup !== o.grup) && (
                    <div className="px-2 pb-1 pt-2 text-[11px] font-semibold uppercase tracking-wide text-slate-400">{t(`pano.arama.${o.grup}`)}</div>
                  )}
                  <div id={`${LISTE}-${i}`} role="option" aria-selected={i === secili} onMouseEnter={() => seciliAyarla(i)} onClick={() => git(o.yol)}
                    className={`flex cursor-pointer items-start gap-2 rounded-lg px-2 py-1.5 ${i === secili ? 'bg-ana-yumusak' : ''}`}>
                    <div className="min-w-0 flex-1">
                      <div className="truncate text-sm text-slate-800">{o.ana}</div>
                      <div className="truncate text-xs text-slate-500">
                        {o.alt.map((parca) => (parca.tur === 'tarih' ? tarihYaz(parca.deger, dil) : parca.tur === 'para' ? paraYaz(parca.deger, parca.birim, dil) : parca.deger)).join(' · ')}
                      </div>
                    </div>
                    {/* uzun satır kesilse de görünsün: ayrı, sağda */}
                    {o.onayda && <span className="mt-0.5 shrink-0 rounded-md bg-uyari-yumusak px-1.5 text-[11px] font-medium text-uyari">{t('pano.arama.onayda')}</span>}
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
