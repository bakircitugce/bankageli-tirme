/**
 * Elle karşı hesap seçimi (T-9 c ikinci kısım (3); K-43 d) — faturası ve carisi olmayan banka hareketinin (maaş, ortaklar, kasa, kredi
 * kartı borcu …) karşı hesabı: mükellefin planının yaprak hesapları, banka (102) ve cariler (120 / 320: "Cari" türüyle seçilir) dışında;
 * arama kod ve adda; seçili hesap aramada kaybolmaz. Yeni hesap açılmaz (hesap programda açılır, mizan yenilenir). Seçim üst bileşene
 * gider; bağlamayı ElleBaglama yapar. Liste alınamazsa hata söylenir; mizan yoksa "önce mizan yükle". T-49: banka giderinde yalnız gider
 * hesapları (suzgec) ve kendi ipucu; seçim zorunlu değildir (seçilmezse banka fişi eski kuralla yazar).
 */
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { hesapListesi } from '../../api/mukellefler'
import { karsiHesapAdaylari } from '../../eslestirme/kurallar'
import type { Anahtar } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim, Yukleniyor } from '../ortak'

export interface HesapSecim { kod: string; ad: string }
type Liste = { tur: 'yukleniyor' } | { tur: 'hazir'; hesaplar: HesapSecim[] } | { tur: 'hata'; hata: unknown }
/** Listede en çok bu kadar hesap gösterilir; fazlası için arama daraltılır */
const GORUNEN = 30

function hesapMi(x: unknown): x is HesapSecim {
  return typeof x === 'object' && x !== null && typeof (x as HesapSecim).kod === 'string' && typeof (x as HesapSecim).ad === 'string'
}

export default function HesapSecimi({ mukellefId, secim, secimAyarla, suzgec, ipucu = 'eslesme.elle.hesap.ipucu' }: {
  mukellefId: string; secim: HesapSecim | null; secimAyarla: (s: HesapSecim | null) => void
  /** Listede kalacak hesaplar (T-49: banka giderinde yalnız gider hesapları); verilmezse banka ve cari dışındaki bütün yapraklar */
  suzgec?: (kod: string) => boolean
  ipucu?: Anahtar
}) {
  const { t } = useCeviri()
  const [liste, listeAyarla] = useState<Liste>({ tur: 'yukleniyor' })
  const [ara, araAyarla] = useState('')

  useEffect(() => {
    let gecerli = true
    hesapListesi(mukellefId, { yaprak: true }).then(
      (c) => { if (gecerli) listeAyarla({ tur: 'hazir', hesaplar: c.hesaplar.filter(hesapMi).map((h) => ({ kod: h.kod, ad: h.ad })) }) },
      (h: unknown) => { if (gecerli) listeAyarla({ tur: 'hata', hata: h }) },
    )
    return () => { gecerli = false }
  }, [mukellefId])

  const hesaplar = liste.tur === 'hazir' ? karsiHesapAdaylari(liste.hesaplar, '').filter((h) => !suzgec || suzgec(h.kod)) : []
  const secili = secim ? hesaplar.find((h) => h.kod === secim.kod) : undefined
  const uyanlar = karsiHesapAdaylari(hesaplar, ara).filter((h) => h.kod !== secili?.kod)
  const gorunen = [...(secili ? [secili] : []), ...uyanlar].slice(0, GORUNEN)
  const kalan = uyanlar.length + (secili ? 1 : 0) - gorunen.length

  return (
    <div>
      <p className="mb-2 text-xs text-slate-500">{t(ipucu)}</p>
      <input className="alan mb-2 max-w-xs px-2.5 py-1.5 text-xs" value={ara} onChange={(o) => araAyarla(o.target.value)} placeholder={t('eslesme.elle.hesap.ara')} aria-label={t('eslesme.elle.hesap.ara')} />
      {liste.tur === 'yukleniyor' && <Yukleniyor metin={t('genel.yukleniyor')} />}
      {liste.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(liste.hata))}</Bildirim>}
      {liste.tur === 'hazir' && hesaplar.length === 0 && <p className="text-sm text-slate-500">{t('eslesme.elle.hesap.mizanYok')}</p>}
      {liste.tur === 'hazir' && hesaplar.length > 0 && gorunen.length === 0 && <p className="text-sm text-slate-500">{t('eslesme.elle.hesap.bos')}</p>}
      {gorunen.length > 0 && (
        <ul className="max-h-64 space-y-0.5 overflow-y-auto pr-1">
          {gorunen.map((h) => (
            <li key={h.kod}>
              <label className="flex cursor-pointer items-center gap-2 rounded-lg px-2 py-1 text-sm hover:bg-white">
                <input type="radio" name={`hesap-${mukellefId}`} checked={secili?.kod === h.kod} onChange={() => secimAyarla({ kod: h.kod, ad: h.ad })} />
                <span className="kod">{h.kod}</span>
                <span className="min-w-0 flex-1 truncate text-slate-800">{h.ad || '—'}</span>
              </label>
            </li>
          ))}
        </ul>
      )}
      {kalan > 0 && <p className="mt-1 text-xs text-slate-500">{t('eslesme.elle.hesap.dahaVar', { adet: kalan })}</p>}
      {secim && <p className="mt-2 text-sm text-slate-700">{t('eslesme.elle.hesap.secili', { kod: secim.kod, ad: secim.ad })}</p>}
    </div>
  )
}
