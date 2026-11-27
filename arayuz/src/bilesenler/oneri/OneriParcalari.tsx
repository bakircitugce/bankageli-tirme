/**
 * Öneri parçaları — mükellef kartındaki Önerilen kayıt (T-6) ve onay kuyruğundaki karar paneli (T-7) aynı parçaları çizer:
 * güven rozeti, borç/alacak satırları (yeni hesap işaretli), "neden bu kayıt" (kodlu nedenler sözlükten, her birinin güvene
 * etkisiyle; tutar ve tarih ekran dilinde), kontroller. Tek kaynak: iki ekran aynı metni ve biçimi gösterir.
 */
import type { OneriKontrolu, OneriNedeni, OneriSatiri } from '../../api/oneriler'
import { kurYaz, tarihYaz, tutarYaz, yuzdeYaz } from '../../bicim/tutar'
import { cevir, sozlukler, type Anahtar, type Dil } from '../../i18n/ceviri'
import { useCeviri } from '../../i18n/DilSaglayici'
import { tr } from '../../i18n/tr'
import { Rozet, type RozetTonu } from '../ortak'

export type GuvenSeviyesi = 'yuksek' | 'orta' | 'dusuk'
export type KararDurumu = 'hazir' | 'kontrol'
export const DURUM_TONU: Record<KararDurumu, RozetTonu> = { hazir: 'basari', kontrol: 'uyari' }
/** T-47 (K-81): güven ekranda sayı ya da üç seviye olarak gösterilmez — Tuğçe (23.11): "%85" görmek müşaviri incelemeden onaylamaya
 *  itebilir. Yalnız yüksek güven "Hazır", öbürleri "Kontrol gerekli"; sayılar Ölçüm sayfasında (kalibrasyon ölçülmeye devam eder). */
export function kararDurumu(seviye: GuvenSeviyesi): KararDurumu {
  return seviye === 'yuksek' ? 'hazir' : 'kontrol'
}
const SONUC_TONU: Record<'gecti' | 'uyari' | 'hata', RozetTonu> = { gecti: 'basari', uyari: 'uyari', hata: 'hata' }

/** Sunucu kodu → sözlük anahtarı; yeni cari için harf grubu da yoksa ayrı metin (müşavir grubu da açacak); yeni cari kodu
 *  belirsizse nedenine göre (mizan eksik / mizan eski, T-25; mizan hiç yok, T-45) */
export function nedenAnahtari(kod: string, ayrinti: Record<string, unknown>): Anahtar {
  if (kod === 'cari_yeni' && ayrinti.mizansiz === true) return 'oneri.neden.cari_yeni_mizansiz'  // T-45: düzen yok, sıralı kod
  if (kod === 'cari_yeni' && ayrinti.grup_yeni === true) return 'oneri.neden.cari_yeni_grup'
  if (kod === 'cari_kodu_belirsiz' && ayrinti.neden === 'mizan_eski') return 'oneri.neden.cari_kodu_belirsiz_eski'
  if (kod === 'cari_kodu_belirsiz' && ayrinti.neden === 'mizan_yok') return 'oneri.neden.cari_kodu_belirsiz_mizansiz'
  return kod in tr.oneri.neden ? (`oneri.neden.${kod}` as Anahtar) : 'oneri.neden.bilinmeyen'
}
export function kontrolAnahtari(kod: string): Anahtar {
  return kod in tr.oneri.kontrol ? (`oneri.kontrol.${kod}` as Anahtar) : 'oneri.kontrol.bilinmeyen'
}
/** Sunucudan ham gelen ayrıntı → sözlük yer tutucuları. Tutar ve tarih ekran dilinde biçimlenir (kural 5: metin üzerinden), benzerlik yüzde. */
export function yerTutucular(ayrinti: Record<string, unknown>, dil: Dil): Record<string, string | number> {
  const sonuc: Record<string, string | number> = {}
  for (const [ad, deger] of Object.entries(ayrinti)) {
    if (typeof deger !== 'string' && typeof deger !== 'number') continue
    if (ad === 'tutar' || ad === 'doviz_tutar' || ad === 'birim' || ad === 'sinir') sonuc[ad] = tutarYaz(deger, dil)  // T-29: birim tutar, yıl sınırı
    else if (ad === 'kur') sonuc[ad] = kurYaz(deger, dil)
    else if (ad === 'tarih') sonuc[ad] = tarihYaz(String(deger), dil)
    else if (ad === 'benzerlik') sonuc[ad] = yuzdeYaz(Number(deger))
    else if (ad === 'eksik') sonuc[ad] = String(deger).split(',').map((k) => cevir(sozlukler[dil], `oneri.tevkifatEksik.${k}` as Anahtar)).join(', ')  // T-26
    else if (ad === 'engel') sonuc[ad] = cevir(sozlukler[dil], `oneri.dovizEngel.${String(deger)}` as Anahtar)  // T-16 b
    else sonuc[ad] = deger
  }
  return sonuc
}
/** "−0.25" → "−0,25"; sıfırsa boş (etkisiz neden) */
export function etkiYaz(etki: string): string {
  const sayi = Number(etki)
  if (!sayi) return ''
  return `${sayi > 0 ? '+' : '−'}${Math.abs(sayi).toFixed(2).replace('.', ',')}`
}

/** Önerinin durumu: "Hazır" ya da "Kontrol gerekli" (T-47: güven yüzdesi yok). */
export function GuvenRozeti({ seviye }: { seviye: GuvenSeviyesi }) {
  const { t } = useCeviri()
  const durum = kararDurumu(seviye)
  return (
    <Rozet ton={DURUM_TONU[durum]} nokta>
      {t(`oneri.durum.${durum}`)}
    </Rozet>
  )
}

export function OneriSatirlari({ satirlar }: { satirlar: OneriSatiri[] }) {
  const { t, dil } = useCeviri()
  return (
    <table className="mt-3 w-full text-sm">
      <thead className="text-xs text-slate-500">
        <tr>
          <th className="py-1.5 text-left font-medium">{t('oneri.hesap')}</th>
          <th className="py-1.5 text-right font-medium">{t('onay.borc')}</th>
          <th className="py-1.5 text-right font-medium">{t('onay.alacak')}</th>
        </tr>
      </thead>
      <tbody>
        {satirlar.map((s, i) => (
          <tr key={`${s.hesap_kodu}-${i}`} className="border-t border-slate-200/70">
            <td className="py-1.5">
              <span className="kod text-slate-800">{s.hesap_kodu}</span> <span className="text-slate-800">{s.hesap_adi}</span>
              {s.yeni_hesap && <Rozet ton="uyari">{t('oneri.yeniHesap')}</Rozet>}
              {s.aciklama && <span className="block text-xs text-slate-500">{s.aciklama}</span>}
            </td>
            <td className="py-1.5 text-right tabular-nums">{s.borc === '0.00' ? '' : tutarYaz(s.borc, dil)}</td>
            <td className="py-1.5 text-right tabular-nums">{s.alacak === '0.00' ? '' : tutarYaz(s.alacak, dil)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

export function OneriNedenleri({ nedenler, golgeHesap }: { nedenler: OneriNedeni[]; golgeHesap: string }) {
  const { t, dil } = useCeviri()
  return (
    <div>
      <div className="mb-1.5 text-xs font-medium text-slate-500">{t('oneri.nedenler')}</div>
      <ul className="space-y-1 text-sm text-slate-700">
        {nedenler.map((n, i) => (
          <li key={`${n.kod}-${i}`} className="flex justify-between gap-3">
            <span>{t(nedenAnahtari(n.kod, n.ayrinti), yerTutucular(n.ayrinti, dil))}</span>
            <span className="shrink-0 text-xs tabular-nums text-slate-400">{etkiYaz(n.etki)}</span>
          </li>
        ))}
        {golgeHesap && <li className="text-xs text-slate-500">{t('oneri.golge', { hesap: golgeHesap })}</li>}
      </ul>
    </div>
  )
}

export function OneriKontrolleri({ kontroller }: { kontroller: OneriKontrolu[] }) {
  const { t } = useCeviri()
  return (
    <div>
      <div className="mb-1.5 text-xs font-medium text-slate-500">{t('oneri.kontroller')}</div>
      <ul className="space-y-1 text-sm">
        {kontroller.map((k) => (
          <li key={k.kod} className="flex items-center justify-between gap-3">
            <span className="text-slate-700">{t(kontrolAnahtari(k.kod))}</span>
            <Rozet ton={SONUC_TONU[k.sonuc]} nokta>{t(`oneri.sonuc.${k.sonuc}`)}</Rozet>
          </li>
        ))}
      </ul>
    </div>
  )
}
