/**
 * Öğrenilenler (T-35 deneme; K-36 f; ozellikler.ogrenilenler): programın müşavirin kararlarından ve geçmiş defterden öğrendikleri, mükellef
 * başına, her biri kaynağıyla — cari eşlemeleri (onay / düzeltme), tevkifat hesapları (hesap adından / geçmiş defterden / onayınızdan),
 * KDV dışı vergi hesapları, banka açıklama kalıpları. Yalnız gösterir: yanlış bir şey müşavirin o türden bir öneriyi düzeltmesiyle değişir
 * (son karar kazanır); bunu söyleyen açıklama sekmenin en üstünde (MukellefKarti: kuralları da anlatır). Bölüm yalnız sunucu gönderdiyse
 * çizilir (özellik kapalıysa alan yok, kural 8); boş bölüm "Henüz öğrenilen yok" der. Kayıt kuralları (KuralListesi) bu sekmede,
 * bileşenin üstünde (MukellefKarti).
 */
import { useEffect, useState, type ReactNode } from 'react'
import { hataAnahtari } from '../../api/hataMesaji'
import { ogrenilenler, type Ogrenilenler as Veri, type TevkifatSatiri } from '../../api/ogrenilenler'
import { useCeviri } from '../../i18n/DilSaglayici'
import { IskeletListe } from '../durum'
import { Bildirim, BolumBasligi, Rozet } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: Veri } | { tur: 'hata'; hata: unknown }

const Bolum = ({ baslik, children }: { baslik: string; children: ReactNode }) => (
  <section className="kart p-6"><BolumBasligi>{baslik}</BolumBasligi>{children}</section>
)
const Hesap = ({ kod, ad }: { kod: string; ad: string }) => <span><span className="kod">{kod}</span> <span className="text-slate-600">{ad}</span></span>

export default function Ogrenilenler({ mukellefId }: { mukellefId: string }) {
  const { t } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })

  useEffect(() => {
    let gecerli = true
    ogrenilenler(mukellefId).then((veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [mukellefId])

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={2} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const { cariler, tevkifat, vergi, banka } = durum.veri
  const bos = <p className="text-sm text-slate-500">{t('ogrenilen.bos')}</p>

  function tevkifatNe(s: TevkifatSatiri): string {
    const oran = `${Number(s.anahtar) / 10}/10`
    switch (s.rol) {
      case 'kesinti': return t('ogrenilen.tevkifatRol.kesinti', { oran })
      case 'sorumlu': return t('ogrenilen.tevkifatRol.sorumlu', { oran: s.anahtar })
      case 'matrah': return t('ogrenilen.tevkifatRol.matrah', { kod: s.anahtar, ad: s.etiket })
      case 'satis': return t('ogrenilen.tevkifatRol.satis', { oran })
      case 'hesaplanan': return t('ogrenilen.tevkifatRol.hesaplanan', { oran })
      default: return t(`ogrenilen.tevkifatRol.${s.rol}`)
    }
  }

  return (
    <div className="flex flex-col gap-5">
      {cariler && (
        <Bolum baslik={t('ogrenilen.cariler')}>
          {cariler.length === 0 ? bos : (
            <ul className="divide-y divide-slate-100 text-sm">
              {cariler.map((c) => (
                <li key={`${c.karsi_taraf_kimlik}-${c.kok}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2">
                  <span className="min-w-0 flex-1"><span className="font-medium text-slate-800">{c.karsi_taraf_unvan ?? c.karsi_taraf_kimlik}</span>
                    {c.karsi_taraf_unvan && <span className="kod ml-2">{c.karsi_taraf_kimlik}</span>}</span>
                  <Hesap kod={c.hesap_kodu} ad={c.hesap_adi} />
                  <Rozet ton="bilgi">{t(`ogrenilen.cariKaynak.${c.kaynak}`)}</Rozet>
                </li>
              ))}
            </ul>
          )}
        </Bolum>
      )}
      {tevkifat && (
        <Bolum baslik={t('ogrenilen.tevkifat')}>
          {tevkifat.length === 0 ? bos : (
            <ul className="divide-y divide-slate-100 text-sm">
              {tevkifat.map((s) => (
                <li key={`${s.rol}-${s.anahtar}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2">
                  <span className="min-w-0 flex-1 text-slate-800">{tevkifatNe(s)}</span>
                  <Hesap kod={s.hesap_kodu} ad={s.hesap_adi} />
                  <Rozet ton={s.kaynak === 'ad' ? 'notr' : 'bilgi'}>{t(`ogrenilen.kaynak.${s.kaynak}`)}</Rozet>
                </li>
              ))}
            </ul>
          )}
        </Bolum>
      )}
      {vergi && (
        <Bolum baslik={t('ogrenilen.vergi')}>
          {vergi.length === 0 ? bos : (
            <ul className="divide-y divide-slate-100 text-sm">
              {vergi.map((v) => (
                <li key={v.tur} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2">
                  <span className="min-w-0 flex-1 text-slate-800">{v.tur_adi} <span className="kod">{v.tur}</span></span>
                  {v.ana ? <span className="text-slate-600">{t('ogrenilen.anaSatir')}</span> : <Hesap kod={v.hesap_kodu} ad={v.hesap_adi} />}
                  <Rozet ton="bilgi">{t('ogrenilen.kaynak.onay')}</Rozet>
                </li>
              ))}
            </ul>
          )}
        </Bolum>
      )}
      {banka && (
        <Bolum baslik={t('ogrenilen.banka')}>
          {banka.kararlar.length === 0 ? bos : (
            <ul className="divide-y divide-slate-100 text-sm">
              {banka.kararlar.map((k) => (
                <li key={`${k.metin}-${k.hesap_kodu}`} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2">
                  <span className="kod min-w-0 flex-1">{k.metin}</span>
                  <Hesap kod={k.hesap_kodu} ad={k.hesap_adi} />
                </li>
              ))}
            </ul>
          )}
          {banka.karar_sayisi > banka.kararlar.length && (
            <p className="mt-2 text-xs text-slate-500">{t('ogrenilen.bankaIlk', { gosterilen: banka.kararlar.length, toplam: banka.karar_sayisi })}</p>
          )}
          {banka.defter_kalibi > 0 && <p className="mt-2 text-xs text-slate-500">{t('ogrenilen.bankaDefter', { adet: banka.defter_kalibi })}</p>}
        </Bolum>
      )}
    </div>
  )
}
