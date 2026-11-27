/**
 * Kurallar — mükellefin öğrenen kuralları: karşı taraf, yön, kelime, hesap, durum (gölge/etkin/kapalı), doğru/yanlış sayımı;
 * kapatma. Yeni kural formu (elle açılan kural etkin başlar; "gölgede başlasın" seçeneği). Onay/düzeltmeden öğrenme T-7 ile.
 */
import { Plus } from 'lucide-react'
import { useEffect, useState, type FormEvent } from 'react'
import type { Yon } from '../../api/belgeler'
import { alanHataMetni, genelHataMi, hataAnahtari } from '../../api/hataMesaji'
import { kuralEkle, kuralKapat, kuralListesi, type Kural } from '../../api/oneriler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { IskeletListe } from '../durum'
import { Bildirim, BolumBasligi, Rozet, type RozetTonu } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: Kural[] } | { tur: 'hata'; hata: unknown }
const DURUM_TONU: Record<Kural['durum'], RozetTonu> = { golge: 'bilgi', etkin: 'basari', kapali: 'notr' }

export default function KuralListesi({ mukellefId }: { mukellefId: string }) {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [formAcik, formAcikAyarla] = useState(false)
  const [mesaj, mesajAyarla] = useState<string | null>(null)

  useEffect(() => {
    kuralListesi(mukellefId).then((liste) => durumAyarla({ tur: 'hazir', liste }), (hata: unknown) => durumAyarla({ tur: 'hata', hata }))
  }, [mukellefId])

  async function kapat(k: Kural) {
    try {
      await kuralKapat(mukellefId, k.id)
      durumAyarla((d) => (d.tur === 'hazir' ? { tur: 'hazir', liste: d.liste.map((x) => (x.id === k.id ? { ...x, durum: 'kapali' } : x)) } : d))
      mesajAyarla(t('kural.kapatildi'))
    } catch (hata) {
      mesajAyarla(t(hataAnahtari(hata)))
    }
  }

  return (
    <div>
      <BolumBasligi
        sag={
          <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={() => formAcikAyarla(true)}>
            <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            {t('kural.yeni')}
          </button>
        }
      >
        {t('kural.baslik')}
      </BolumBasligi>
      <p className="mb-3 text-xs text-slate-500">{t('kural.altBaslik')}</p>
      {mesaj && <div className="mb-3"><Bildirim ton="bilgi">{mesaj}</Bildirim></div>}
      {formAcik && (
        <YeniKuralFormu
          mukellefId={mukellefId}
          vazgec={() => formAcikAyarla(false)}
          eklendi={(k) => {
            durumAyarla((d) => (d.tur === 'hazir' ? { tur: 'hazir', liste: [...d.liste, k] } : { tur: 'hazir', liste: [k] }))
            formAcikAyarla(false)
            mesajAyarla(t('kural.eklendi'))
          }}
        />
      )}
      {durum.tur === 'yukleniyor' && <IskeletListe satir={1} metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      {durum.tur === 'hazir' && durum.liste.length === 0 && <p className="text-sm text-slate-500">{t('kural.bos')}</p>}
      {durum.tur === 'hazir' && durum.liste.length > 0 && (
        <ul className="divide-y divide-slate-100 text-sm">
          {durum.liste.map((k) => (
            <li key={k.id} className="flex flex-wrap items-center gap-3 py-2">
              <span className="kod">{k.karsi_taraf_kimlik}</span>
              <Rozet ton={k.yon === 'gelen' ? 'bilgi' : 'vurgu'}>{t(`belge.yonAd.${k.yon}`)}</Rozet>
              <span className="text-slate-600">{k.kelime ? `"${k.kelime}"` : t('kural.hepsi')}</span>
              <span className="text-slate-400">→</span>
              <span className="font-medium text-slate-900"><span className="kod text-slate-800">{k.hesap_kodu}</span> {k.hesap_adi}</span>
              <Rozet ton={DURUM_TONU[k.durum]} nokta>{t(`kural.durumAd.${k.durum}`)}</Rozet>
              <span className="text-xs text-slate-500">{t('kural.sayim', { dogru: k.dogru, yanlis: k.yanlis })}</span>
              {k.durum !== 'kapali' && (
                <button type="button" className="dugme-yumusak ml-auto px-2 py-1 text-xs" onClick={() => void kapat(k)}>
                  {t('kural.kapat')}
                </button>
              )}
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

function YeniKuralFormu({ mukellefId, eklendi, vazgec }: { mukellefId: string; eklendi: (k: Kural) => void; vazgec: () => void }) {
  const { t } = useCeviri()
  const [kimlik, kimlikAyarla] = useState('')
  const [yon, yonAyarla] = useState<Yon>('gelen')
  const [kelime, kelimeAyarla] = useState('')
  const [hesapKodu, hesapKoduAyarla] = useState('')
  const [hesapAdi, hesapAdiAyarla] = useState('')
  const [golgede, golgedeAyarla] = useState(false)
  const [hata, hataAyarla] = useState<unknown>(null)
  const [gonderiliyor, gonderiliyorAyarla] = useState(false)

  async function gonder(olay: FormEvent) {
    olay.preventDefault()
    hataAyarla(null)
    gonderiliyorAyarla(true)
    try {
      eklendi(await kuralEkle(mukellefId, { karsi_taraf_kimlik: kimlik.trim(), yon, kelime: kelime.trim(), hesap_kodu: hesapKodu.trim(), hesap_adi: hesapAdi.trim(), golgede }))
    } catch (h) {
      hataAyarla(h)
    } finally {
      gonderiliyorAyarla(false)
    }
  }

  return (
    <form onSubmit={gonder} className="mb-4 grid gap-3 rounded-xl border border-cizgi bg-slate-50 p-4 sm:grid-cols-2" aria-label={t('kural.yeni')}>
      <div>
        <label className="etiket" htmlFor="kural-kimlik">{t('kural.karsiTaraf')}</label>
        <input id="kural-kimlik" className="alan font-mono" value={kimlik} onChange={(o) => kimlikAyarla(o.target.value)} required minLength={10} maxLength={11} inputMode="numeric" />
        {alanHataMetni(t, hata, 'karsi_taraf_kimlik') && <div className="mt-1 text-xs text-hata">{alanHataMetni(t, hata, 'karsi_taraf_kimlik')}</div>}
      </div>
      <div>
        <label className="etiket" htmlFor="kural-yon">{t('kural.yon')}</label>
        <select id="kural-yon" className="alan" value={yon} onChange={(o) => yonAyarla(o.target.value as Yon)}>
          <option value="gelen">{t('belge.yonAd.gelen')}</option>
          <option value="giden">{t('belge.yonAd.giden')}</option>
        </select>
      </div>
      <div>
        <label className="etiket" htmlFor="kural-kelime">{t('kural.kelime')}</label>
        <input id="kural-kelime" className="alan" value={kelime} onChange={(o) => kelimeAyarla(o.target.value)} maxLength={60} />
        <div className="mt-1 text-xs text-slate-400">{t('kural.kelimeIpucu')}</div>
        {alanHataMetni(t, hata, 'kelime') && <div className="mt-1 text-xs text-hata">{alanHataMetni(t, hata, 'kelime')}</div>}
      </div>
      <div className="grid grid-cols-[1fr_2fr] gap-2">
        <div>
          <label className="etiket" htmlFor="kural-hesap">{t('kural.hesapKodu')}</label>
          <input id="kural-hesap" className="alan font-mono" value={hesapKodu} onChange={(o) => hesapKoduAyarla(o.target.value)} required minLength={3} />
        </div>
        <div>
          <label className="etiket" htmlFor="kural-hesap-adi">{t('kural.hesapAdi')}</label>
          <input id="kural-hesap-adi" className="alan" value={hesapAdi} onChange={(o) => hesapAdiAyarla(o.target.value)} />
        </div>
      </div>
      <label className="flex items-center gap-2 text-sm text-slate-700 sm:col-span-2">
        <input type="checkbox" checked={golgede} onChange={(o) => golgedeAyarla(o.target.checked)} />
        {t('kural.golgede')}
      </label>
      {genelHataMi(hata) && <div className="sm:col-span-2"><Bildirim ton="hata">{t(hataAnahtari(hata))}</Bildirim></div>}
      <div className="flex gap-2 sm:col-span-2">
        <button type="submit" className="dugme-ana px-3 py-1.5 text-xs" disabled={gonderiliyor}>{t('genel.kaydet')}</button>
        <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" onClick={vazgec}>{t('genel.iptal')}</button>
      </div>
    </form>
  )
}
