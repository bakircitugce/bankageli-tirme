/**
 * İşleme merkezinin belge bölmesi (T-51; K-84) — seçili belge hep açık (eski ekranda "Belgeyi göster"e basmak gerekiyordu).
 * e-Fatura / e-Arşiv: iki düğme — Standart görünüm (FaturaKagidi: programın okuduğu bilgiler) ve GİB görünümü (GibGorunumu: faturanın kendi
 * şablonu). Mehmet (25.11): "hangisine basarsa onu kullansın" — seçim bu tarayıcıda hatırlanır ve sonraki faturalarda da kullanılır; GİB
 * görünümü olmayan faturada düğme kapalı, nedeni yazılı, o fatura standart görünümle açılır (seçim değişmez). Z raporu: fotoğraf ve okunan
 * alanlar (salt okunur); banka fişi: günün hareketleri. Öğe değişince üst bileşen key ile yeniden kurar (effect içinde sıfırlama yok).
 * T-53 (K-86; ozellikler.pano): araç çubuğu — faturada küçült / büyüt (oran yalnız bu belge açıkken; sonraki belge %100 açılır), tam
 * ekran (bölmenin kendisi), yazdır (yalnız data-yazdir alanı basılır). Tam ekran durumu tarayıcının olayından okunur (Esc ile çıkış da).
 */
import { useEffect, useRef, useState } from 'react'
import { belgeGetir, gibGorunumuAdresi, type Belge } from '../../api/belgeler'
import { hataAnahtari } from '../../api/hataMesaji'
import type { KuyrukOgesi } from '../../api/onay'
import { zGetir, type ZRaporu } from '../../api/zraporlari'
import { useCeviri } from '../../i18n/DilSaglayici'
import { GERCEK } from '../../onay/yakinlik'
import { useOturum } from '../../oturum/OturumSaglayici'
import FaturaKagidi from '../belge/FaturaKagidi'
import GibGorunumu from '../belge/GibGorunumu'
import { IskeletListe } from '../durum'
import { Bildirim } from '../ortak'
import ZRaporuAyrinti from '../zraporu/ZRaporuAyrinti'
import BankaFisiOzeti, { type BankaGunu } from './BankaFisiOzeti'
import BelgeAraclari from './BelgeAraclari'

type Gorunum = 'standart' | 'gib'
type Durum = { tur: 'yukleniyor' } | { tur: 'fatura'; belge: Belge } | { tur: 'z'; z: ZRaporu } | { tur: 'banka'; gun: BankaGunu } | { tur: 'hata'; hata: unknown }
const ANAHTAR = 'constat.belgeGorunumu'

function kayitliGorunum(): Gorunum {
  try {
    return localStorage.getItem(ANAHTAR) === 'gib' ? 'gib' : 'standart'
  } catch {
    return 'standart'  // depolama kapalı (gizli pencere): her açılışta standart
  }
}

export default function BelgePaneli({ oge }: { oge: KuyrukOgesi }) {
  const { t } = useCeviri()
  const pano = useOturum().kullanici?.ozellikler?.pano ?? false
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [gorunum, gorunumAyarla] = useState<Gorunum>(kayitliGorunum)
  const [yakinlik, yakinlikAyarla] = useState(GERCEK)
  const kok = useRef<HTMLElement>(null)
  const [tamEkran, tamEkranAyarla] = useState(false)
  const tamEkranVar = typeof document !== 'undefined' && document.fullscreenEnabled === true

  useEffect(() => {
    const dinle = () => tamEkranAyarla(document.fullscreenElement !== null && document.fullscreenElement === kok.current)
    document.addEventListener('fullscreenchange', dinle)
    return () => document.removeEventListener('fullscreenchange', dinle)
  }, [])

  function tamEkranDegistir() {
    if (document.fullscreenElement) void document.exitFullscreen()
    else void kok.current?.requestFullscreen()
  }

  useEffect(() => {
    let gecerli = true
    const yukle = async (): Promise<Durum> => {
      if (oge.tur === 'z_raporu' && oge.z_raporu_id) return { tur: 'z', z: await zGetir(oge.mukellef_id, oge.z_raporu_id) }
      const belge = await belgeGetir(oge.mukellef_id, oge.belge_id)
      return oge.tur === 'banka' ? { tur: 'banka', gun: belge.icerik as unknown as BankaGunu } : { tur: 'fatura', belge }
    }
    yukle().then((d) => { if (gecerli) durumAyarla(d) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [oge])

  function sec(g: Gorunum) {
    gorunumAyarla(g)
    try {
      localStorage.setItem(ANAHTAR, g)
    } catch {
      // depolama kapalı: seçim yalnız bu sayfa açıkken geçerli
    }
  }

  const gibVar = durum.tur === 'fatura' && durum.belge.gib_gorunumu === true
  const etkin: Gorunum = gorunum === 'gib' && gibVar ? 'gib' : 'standart'
  const araclar = pano && durum.tur !== 'yukleniyor' && durum.tur !== 'hata'
  return (
    <section ref={kok} aria-label={t('islem.gorunum.baslik')} className={`kart p-4 ${tamEkran ? 'overflow-auto bg-white' : ''}`}>
      {(durum.tur === 'fatura' || araclar) && (
        <div className="mb-3 flex flex-wrap items-center gap-2">
          {durum.tur === 'fatura' && (
            <div className="flex flex-wrap items-center gap-2" role="group" aria-label={t('islem.gorunum.baslik')}>
              {(['standart', 'gib'] as const).map((g) => (
                <button key={g} type="button" aria-pressed={etkin === g} disabled={g === 'gib' && !gibVar} onClick={() => sec(g)}
                  className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${etkin === g ? 'border-vurgu bg-vurgu-yumusak text-vurgu-koyu' : 'border-cizgi bg-white text-slate-600 hover:border-slate-300'}`}>
                  {t(`islem.gorunum.${g}`)}
                </button>
              ))}
              {!gibVar && <span className="text-xs text-slate-500">{t('islem.gibYok')}</span>}
            </div>
          )}
          {araclar && <BelgeAraclari yakinlik={yakinlik} yakinlikAyarla={yakinlikAyarla} buyutmeVar={durum.tur === 'fatura'} tamEkran={tamEkran}
            tamEkranVar={tamEkranVar} tamEkranDegistir={tamEkranDegistir} />}
        </div>
      )}
      {durum.tur === 'yukleniyor' && <IskeletListe satir={4} metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      <div data-yazdir="">
        {durum.tur === 'fatura' && (etkin === 'gib'
          ? <GibGorunumu key={oge.belge_id} adres={gibGorunumuAdresi(oge.mukellef_id, oge.belge_id)} yakinlik={yakinlik} />
          : <div className="overflow-auto rounded-xl bg-zemin p-3"><div style={{ zoom: yakinlik / GERCEK }}><FaturaKagidi f={durum.belge.icerik} /></div></div>)}
        {durum.tur === 'z' && <ZRaporuAyrinti mukellefId={oge.mukellef_id} z={durum.z} kipSaltOkunur />}
        {durum.tur === 'banka' && <BankaFisiOzeti gun={durum.gun} />}
      </div>
    </section>
  )
}
