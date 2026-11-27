/**
 * Luca'ya aktarım (T-8, mükellef kartı) — onaylanan kayıtlardan Luca'nın fiş aktarım Excel'i. Bekleyen kayıt sayısı; fiş tarihi
 * olmayan (T-17 öncesi) kayıt uyarısı; çift kayıt uyarısı (Luca'nın kendi e-fatura aktarımı da açıksa aynı fatura iki kez girer).
 * "Aktarım dosyası hazırla" → sunucu dosyayı iki yoldan doğrular; liste: dönem, kayıt ve satır sayısı, borç toplamı, durum;
 * hazır dosyada İndir · "Luca'ya aldım" (kayıtlar aktarıldı) · İptal (gerekçeyle; kayıtlar sonraki dosyaya girer).
 * Hazır dosyada hesap planında olmayan hesaplar (yeni cariler) listelenir: Luca'ya almadan önce açılmaları gerekir (T-25).
 * Yalnız ozellikler.luca_aktarim açıkken çizilir.
 */
import { CheckCheck, Download, FileSpreadsheet, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { aktarimDosyasi, aktarimDurumu, aktarimHazirla, aktarimIptal, aktarimOnayla, type Aktarim, type AktarimDurumu } from '../../api/aktarim'
import { hataAnahtari } from '../../api/hataMesaji'
import { duzenGetir, type Bulgu } from '../../api/mukellefler'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { IskeletListe } from '../durum'
import BulguListesi from '../mukellef/BulguListesi'
import { Bildirim, BolumBasligi, Rozet, type RozetTonu } from '../ortak'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; veri: AktarimDurumu } | { tur: 'hata'; hata: unknown }
const DURUM_TONU: Record<Aktarim['durum'], RozetTonu> = { hazir: 'uyari', aktarildi: 'basari', iptal: 'notr' }

export default function AktarimBolumu({ mukellefId, surum = 0 }: { mukellefId: string; surum?: number }) {
  const { t, dil } = useCeviri()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [mesgul, mesgulAyarla] = useState(false)
  const [iptalId, iptalIdAyarla] = useState<string | null>(null)
  const [gerekce, gerekceAyarla] = useState('')
  const [bildirim, bildirimAyarla] = useState<{ ton: RozetTonu; metin: string } | null>(null)
  const [kirik, kirikAyarla] = useState<Bulgu[]>([])  // T-57 Faz 1: hesap planı sıra no tutarsızlığı (düzenden okunur)

  useEffect(() => {
    let gecerli = true
    aktarimDurumu(mukellefId).then((veri) => { if (gecerli) durumAyarla({ tur: 'hazir', veri }) }, (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) })
    return () => { gecerli = false }
  }, [mukellefId, surum])

  // T-57 Faz 1: mükellefin düzenindeki "numaralandirma_kirik" bulgusunu aktarım ÖNCESİ uyarı olarak göster (gerçek tespit; düzen/mizan
  // yoksa ya da alınamazsa uyarı yok — uydurulmaz). Bu yalnız var olan bulguyu yüzeye çıkarır; otomatik düzeltme yoktur.
  useEffect(() => {
    let gecerli = true
    duzenGetir(mukellefId).then(
      (d) => { if (gecerli) kirikAyarla(d.cozum.bulgular.filter((b) => b.kod === 'numaralandirma_kirik')) },
      () => { if (gecerli) kirikAyarla([]) },
    )
    return () => { gecerli = false }
  }, [mukellefId])

  async function yap(is: () => Promise<AktarimDurumu>, basari: string) {
    mesgulAyarla(true)
    try {
      durumAyarla({ tur: 'hazir', veri: await is() })
      iptalIdAyarla(null)
      gerekceAyarla('')
      bildirimAyarla({ ton: 'basari', metin: basari })
    } catch (hata) {
      bildirimAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      mesgulAyarla(false)
    }
  }

  async function indir(a: Aktarim) {
    try {
      const dosya = await aktarimDosyasi(mukellefId, a.id)
      const adres = URL.createObjectURL(dosya)
      const baglanti = document.createElement('a')
      baglanti.href = adres
      baglanti.download = a.dosya_adi
      baglanti.click()
      URL.revokeObjectURL(adres)
    } catch (hata) {
      bildirimAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    }
  }

  if (durum.tur === 'yukleniyor') return <IskeletListe satir={1} metin={t('genel.yukleniyor')} />
  if (durum.tur === 'hata') return <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>
  const { veri } = durum
  return (
    <>
      <BolumBasligi sag={
        <button type="button" className="dugme-ana" disabled={mesgul || veri.bekleyen === 0}
          onClick={() => void yap(() => aktarimHazirla(mukellefId), t('aktarim.hazirlandi'))}>
          <FileSpreadsheet className="h-4 w-4" aria-hidden="true" />
          {t('aktarim.hazirla')}
        </button>
      }>{t('aktarim.baslik')}</BolumBasligi>
      <p className="text-sm text-slate-700">{t('aktarim.bekleyen', { adet: veri.bekleyen })}</p>
      <p className="mt-1 max-w-3xl text-xs text-slate-500">{t('aktarim.aciklama')}</p>
      <div className="mt-3 flex flex-col gap-2">
        <Bildirim ton="uyari">{t('aktarim.ciftKayit')}</Bildirim>
        {veri.tarihsiz > 0 && <Bildirim ton="uyari">{t('aktarim.tarihsiz', { adet: veri.tarihsiz })}</Bildirim>}
        {bildirim && <Bildirim ton={bildirim.ton}>{bildirim.metin}</Bildirim>}
      </div>
      {kirik.length > 0 && (
        <div className="mt-3 rounded-xl border border-cizgi bg-slate-50 p-4">
          <BolumBasligi sag={<span className="text-xs text-slate-500">{t('aktarim.siraNoAdet', { adet: kirik.length })}</span>}>{t('aktarim.siraNoBaslik')}</BolumBasligi>
          <p className="mb-3 text-xs text-slate-600">{t('aktarim.siraNoAciklama')}</p>
          <BulguListesi bulgular={kirik} />
        </div>
      )}
      {veri.aktarimlar.length > 0 && (
        <ul className="mt-4 divide-y divide-slate-100 text-sm">
          {veri.aktarimlar.map((a) => (
            <li key={a.id} className="py-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-medium text-slate-800">
                    {tarihYaz(a.ilk_fis_tarihi, dil)} – {tarihYaz(a.son_fis_tarihi, dil)} · {t('aktarim.sayilar', { kayit: a.kayit_sayisi, satir: a.satir_sayisi })}
                  </div>
                  <div className="text-xs text-slate-500">{t('aktarim.toplam', { tutar: tutarYaz(a.borc_toplami, dil) })} · {a.hazirlayan} · {tarihYaz(a.hazirlandi, dil)}</div>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  <Rozet ton={DURUM_TONU[a.durum]}>{t(`aktarim.durum.${a.durum}`)}</Rozet>
                  <button type="button" className="dugme-yumusak px-2 py-1 text-xs" onClick={() => void indir(a)} aria-label={t('aktarim.indirAdi', { ad: a.dosya_adi })}>
                    <Download className="h-3.5 w-3.5" aria-hidden="true" />
                    {t('aktarim.indir')}
                  </button>
                  {a.durum === 'hazir' && (
                    <>
                      <button type="button" className="dugme-basari px-2 py-1 text-xs" disabled={mesgul}
                        onClick={() => void yap(() => aktarimOnayla(mukellefId, a.id), t('aktarim.onaylandi'))}>
                        <CheckCheck className="h-3.5 w-3.5" aria-hidden="true" />
                        {t('aktarim.lucayaAldim')}
                      </button>
                      <button type="button" className="dugme-ikincil px-2 py-1 text-xs" disabled={mesgul} onClick={() => iptalIdAyarla(iptalId === a.id ? null : a.id)}>
                        <X className="h-3.5 w-3.5" aria-hidden="true" />
                        {t('aktarim.iptal')}
                      </button>
                    </>
                  )}
                </div>
              </div>
              {a.gerekce && <div className="mt-1 text-xs text-slate-500">{t('kayit.gerekceSatiri', { gerekce: a.gerekce })}</div>}
              {a.yeni_hesaplar && a.yeni_hesaplar.length > 0 && (
                <div className="mt-2">
                  <Bildirim ton="uyari">
                    {t('aktarim.yeniHesaplar', { adet: a.yeni_hesaplar.length })}
                    <ul className="mt-1.5 space-y-1">
                      {a.yeni_hesaplar.map((h) => (
                        <li key={h.kod} className="flex flex-wrap items-center gap-2">
                          <span className="kod">{h.kod}</span>
                          <span>{h.ad}</span>
                          <Rozet ton="notr">{t(h.cari ? 'aktarim.yeniCari' : 'aktarim.yeniHesap')}</Rozet>
                        </li>
                      ))}
                    </ul>
                  </Bildirim>
                </div>
              )}
              {iptalId === a.id && (
                <div className="mt-2 flex flex-wrap items-end gap-2">
                  <label className="min-w-64 flex-1 text-xs text-slate-500">
                    {t('aktarim.iptalGerekcesi')}
                    <input className="alan mt-1" value={gerekce} maxLength={300} onChange={(o) => gerekceAyarla(o.target.value)} />
                  </label>
                  <button type="button" className="dugme-tehlike px-3 py-1.5 text-xs" disabled={mesgul || gerekce.trim().length < 3}
                    onClick={() => void yap(() => aktarimIptal(mukellefId, a.id, gerekce.trim()), t('aktarim.iptalEdildi'))}>
                    {t('aktarim.iptalEt')}
                  </button>
                </div>
              )}
            </li>
          ))}
        </ul>
      )}
    </>
  )
}
