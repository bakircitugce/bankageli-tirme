/**
 * Onaylanan kayıtlar (T-17, mükellef kartı) — fiş tarihi, KDV dönemi, belge, karşı taraf, tutar (borç toplamı), durum: geçerli /
 * ters çevrildi / ters kayıt (+ KDV düzeltmesi işareti, gerekçe), aktarım. Geçerli olağan kayıtta "Ters kayıt" satırın altında
 * formu açar; sonuç söylenir, liste yenilenir. Kayıt silinmez, değiştirilmez (K-20). Yalnız onay_kuyrugu ve kayit_donemi açıkken.
 * `surum` dışarıdan artar (dönem değişince sayılar ve liste yenilenir).
 */
import { ClipboardList, Undo2 } from 'lucide-react'
import { Fragment, useEffect, useState } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { kayitlar, type Kayit, type TersKayitSonucu } from '../../api/onay'
import { ayYaz } from '../../bicim/takvim'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { toplamlar } from '../../onay/kuyruk'
import { BosDurum, IskeletListe } from '../durum'
import { Bildirim, BolumBasligi, Rozet } from '../ortak'
import TersKayitFormu from './TersKayitFormu'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: Kayit[] } | { tur: 'hata'; hata: unknown }

function DurumRozeti({ k }: { k: Kayit }) {
  const { t } = useCeviri()
  if (k.tur === 'ters') return <Rozet ton="uyari">{t('kayit.durum.ters')}</Rozet>
  if (k.durum === 'ters_cevrildi') return <Rozet ton="notr">{t('kayit.durum.tersCevrildi')}</Rozet>
  return <Rozet ton="basari" nokta>{t('kayit.durum.gecerli')}</Rozet>
}

export default function KayitListesi({ mukellefId, surum, degisti }: { mukellefId: string; surum: number; degisti: () => void }) {
  const { t, dil } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [acikId, acikAyarla] = useState<string | null>(null)
  const [sonuc, sonucAyarla] = useState<string | null>(null)

  useEffect(() => {
    let gecerli = true
    kayitlar(mukellefId).then((liste) => { if (gecerli) durumAyarla({ tur: 'hazir', liste }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [mukellefId, surum])

  function bitti(s: TersKayitSonucu) {
    acikAyarla(null)
    const parcalar = [t('kayit.ters.yazildi', { tarih: tarihYaz(s.fis_tarihi, dil) })]
    if (s.kdv_duzeltmesi) parcalar.push(t('kayit.ters.kdvDuzeltmesi'))
    if (s.oneri_id) parcalar.push(t('kayit.ters.kuyrukta'))
    sonucAyarla(parcalar.join(' '))
    degisti()
  }

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={2} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  return (
    <>
      <BolumBasligi>{t('kayit.baslik')}</BolumBasligi>
      {sonuc && <div className="mb-3"><Bildirim ton="basari">{sonuc}</Bildirim></div>}
      {durum.liste.length === 0 ? (
        <BosDurum Simge={ClipboardList} baslik={t('kayit.bos')} aciklama={t('kayit.bosAciklama')} />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="text-xs text-slate-500">
              <tr className="text-left">
                <th className="py-2 pr-4 font-medium">{t('kayit.fisTarihi')}</th>
                <th className="py-2 pr-4 font-medium">{t('kayit.kdvDonemi')}</th>
                <th className="py-2 pr-4 font-medium">{t('kayit.belge')}</th>
                <th className="py-2 pr-4 font-medium">{t('kayit.karsiTaraf')}</th>
                <th className="py-2 pr-4 text-right font-medium">{t('kayit.tutar')}</th>
                <th className="py-2 pr-4 font-medium">{t('kayit.durumBaslik')}</th>
                <th className="py-2" />
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {durum.liste.map((k) => (
                <Fragment key={k.id}>
                  <tr>
                    <td className="py-2.5 pr-4 tabular-nums">{k.fis_tarihi ? tarihYaz(k.fis_tarihi, dil) : '—'}</td>
                    <td className="py-2.5 pr-4">{ayYaz(k.kdv_donemi, dil)}</td>
                    <td className="py-2.5 pr-4"><span className="kod">{k.numara}</span></td>
                    <td className="py-2.5 pr-4">
                      {k.belge_turu === 'z_raporu' ? t('zraporu.zNo', { no: k.numara }) : k.karsi_taraf_unvan}
                      {k.gerekce && <span className="block text-xs text-slate-500">{t('kayit.gerekceSatiri', { gerekce: k.gerekce })}</span>}
                    </td>
                    <td className="py-2.5 pr-4 text-right tabular-nums">{tutarYaz(toplamlar(k.satirlar).borc, dil)}</td>
                    <td className="py-2.5 pr-4">
                      <span className="flex flex-wrap gap-1"><DurumRozeti k={k} />{k.kdv_duzeltmesi && <Rozet ton="hata">{t('kayit.durum.kdvDuzeltmesi')}</Rozet>}</span>
                    </td>
                    <td className="py-2.5 text-right">
                      {k.tur === 'olagan' && k.durum === 'gecerli' && (
                        <button type="button" className="dugme-yumusak px-2 py-1 text-xs" aria-expanded={acikId === k.id}
                          aria-label={t('kayit.ters.dugmeAdi', { belge: k.numara })} onClick={() => acikAyarla(acikId === k.id ? null : k.id)}>
                          <Undo2 className="h-3.5 w-3.5" aria-hidden="true" />
                          {t('kayit.ters.dugme')}
                        </button>
                      )}
                    </td>
                  </tr>
                  {acikId === k.id && (
                    <tr><td colSpan={7} className="pb-4"><TersKayitFormu kayit={k} bitti={bitti} vazgec={() => acikAyarla(null)} /></td></tr>
                  )}
                </Fragment>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
