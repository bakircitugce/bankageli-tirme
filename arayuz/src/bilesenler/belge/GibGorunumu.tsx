/**
 * GİB görünümü (T-51; K-84) — faturanın kendi şablonuyla sunucuda çizilmiş sayfa, çerçevede. Çerçeve betiksiz (sandbox; yalnız aynı köken:
 * ekran sunucunun hata cevabını okuyabilsin); sayfanın kendi içerik güvenlik kuralı da betiği ve ağı kapatır (efatura/gorunum.py).
 * Şablonlar A4 genişliğinde çizer: çerçeve 820 px açılır, bölmeye sığacak kadar küçültülür (ölçü gözlemciyle, effect içinde). Sunucu sayfa
 * yerine hata verdiyse (JSON) çerçeve kalkar, hata sözlükten söylenir. Adres değişince üst bileşen key ile yeniden kurar.
 * T-53: yakinlik (yüzde, varsayılan 100) sığdırma ölçeğiyle çarpılır; büyütülünce bölme yana da kaydırılır.
 */
import { useLayoutEffect, useRef, useState } from 'react'
import { kodAnahtari } from '../../api/hataMesaji'
import { useCeviri } from '../../i18n/DilSaglayici'
import { Bildirim } from '../ortak'

const GENISLIK = 820
const YUKSEKLIK = 1160

export default function GibGorunumu({ adres, yakinlik = 100 }: { adres: string; yakinlik?: number }) {
  const { t } = useCeviri()
  const kap = useRef<HTMLDivElement>(null)
  const cerceve = useRef<HTMLIFrameElement>(null)
  const [olcek, olcekAyarla] = useState(1)
  const [hataKodu, hataKoduAyarla] = useState<string | null>(null)

  useLayoutEffect(() => {
    const el = kap.current
    if (!el || typeof ResizeObserver === 'undefined') return
    const gozlem = new ResizeObserver(([g]) => olcekAyarla(Math.min(1, (g?.contentRect.width || GENISLIK) / GENISLIK)))
    gozlem.observe(el)
    return () => gozlem.disconnect()
  }, [])

  function yuklendi() {
    const belge = cerceve.current?.contentDocument
    if (!belge || belge.contentType === 'text/html') return
    let kod = 'bilinmeyen'
    try {
      kod = (JSON.parse(belge.body?.textContent ?? '') as { kod?: string }).kod ?? kod
    } catch {
      // JSON değil: genel mesaj
    }
    hataKoduAyarla(kod)
  }

  if (hataKodu) return <Bildirim ton="uyari">{t(kodAnahtari(hataKodu))}</Bildirim>
  const s = (olcek * yakinlik) / 100
  return (
    <div>
      <div ref={kap} className="overflow-x-auto overflow-y-hidden rounded-lg bg-white ring-1 ring-slate-200"
        style={{ height: Math.round(YUKSEKLIK * s) + (yakinlik > 100 ? 14 : 0) }}>{/* büyütülünce yatay kaydırma çubuğunun payı */}
        <div style={{ width: Math.round(GENISLIK * s), height: Math.round(YUKSEKLIK * s) }}>
          <iframe ref={cerceve} title={t('islem.gorunum.gib')} src={adres} sandbox="allow-same-origin" onLoad={yuklendi} className="border-0 bg-white"
            style={{ width: GENISLIK, height: YUKSEKLIK, transform: `scale(${s})`, transformOrigin: 'top left' }} />
        </div>
      </div>
      <p className="mt-2 text-xs text-slate-500">{t('islem.gibNot')}</p>
    </div>
  )
}
