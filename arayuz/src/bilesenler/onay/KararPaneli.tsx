/**
 * Karar paneli — seçili öğe: başlık (karşı taraf; mükellef, yön, belge no, tarih, tutar), güven ve kaynak rozeti, belge
 * ayrıntısı (istenince sunucudan çekilir), önerilen satırlar ya da düzeltme tablosu, nedenler ve kontroller, düğmeler:
 * Onayla (kontrol hatası varsa kapalı: tutmayan belge olduğu gibi onaylanamaz, fail-closed) · Düzelt → Kaydet / Vazgeç · Sonra.
 * T-17 (ozellikler.kayit_donemi): dönem seçici — fiş tarihi ve KDV dönemi belgeden gelir, kapanmış ayda boş; sorun varken Onayla
 * ve Kaydet kapalı; tarihler kararla birlikte gider. Öğe değişince üst bileşen key ile yeniden kurar; effect içinde sıfırlama yok.
 * T-29: sunucu bir kalemi sabit kıymet önerdiyse üç soru (SabitKiymetSorulari); cevaba göre hesap düzeltme tablosuna taşınır.
 * T-17 b (ozellikler.gec_fatura, alış faturası): tarih seçimi kaydı belgenin yılından sonraya taşıyınca satırlar sunucunun kuralıyla
 * yeniden kurulup düzeltme tablosuna konur (kaydetmez; nedenler GecFaturaNotu'nda). Müşavir elle düzeltiyorsa üstüne yazılmaz, düğme
 * çıkar; yoldaki eski önizleme sıra numarasıyla düşer (olay işleyicisinde; effect yok).
 * T-51 (K-84; işleme merkezi, belgeAyri): belge solda ayrı bölmede (BelgePaneli) — burada "Belgeyi göster" yok; önerilen fişin altında
 * borç = alacak satırı; karar düğmeleri bölmenin altına yapışık (uzun fişte de görünür).
 */
import { Check, Clock, FileText, Pencil } from 'lucide-react'
import { useRef, useState } from 'react'
import { belgeGetir, type Fatura } from '../../api/belgeler'
import { zGetir, type ZRaporu } from '../../api/zraporlari'
import { hataAnahtari } from '../../api/hataMesaji'
import { gecFaturaOnizle, type KayitSatiri, type KuyrukOgesi } from '../../api/onay'
import { paraYaz, tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { tarihSorunu, varsayilanTarihler, type KayitTarihleri } from '../../onay/donem'
import { indirilecekKdvVar, kdvSuresiGecti, onizlemeGerekli } from '../../onay/gecFatura'
import { duzenlemeyeHazirla, kayitHazirla, type DuzenlemeSatiri } from '../../onay/kuyruk'
import { sabitKiymetNedenleri, satirlariDegistir } from '../../onay/sabitKiymet'
import { useOturum } from '../../oturum/OturumSaglayici'
import BelgeAyrinti from '../belge/BelgeAyrinti'
import { Iskelet } from '../durum'
import { GuvenRozeti, OneriKontrolleri, OneriNedenleri, OneriSatirlari } from '../oneri/OneriParcalari'
import ZRaporuAyrinti from '../zraporu/ZRaporuAyrinti'
import { Bildirim, Rozet } from '../ortak'
import DonemSecici from './DonemSecici'
import BankaFisiOzeti, { type BankaGunu } from './BankaFisiOzeti'
import GecFaturaNotu, { type GecDurumu } from './GecFaturaNotu'
import HizliSorular, { type Bolum } from './HizliSorular'
import { DengeSatiri } from './IslemeParcalari'
import KayitDuzenleyici from './KayitDuzenleyici'
import SabitKiymetSorulari from './SabitKiymetSorulari'

type BelgeDurumu = { tur: 'kapali' } | { tur: 'yukleniyor' } | { tur: 'acik'; fatura: Fatura } | { tur: 'acikZ'; z: ZRaporu } | { tur: 'acikBanka'; gun: BankaGunu }
  | { tur: 'hata'; hata: unknown }

export default function KararPaneli({ oge, mesgul, onayla, duzelt, ertele, belgeAyri = false }: {
  oge: KuyrukOgesi
  mesgul: boolean
  onayla: (tarihler?: KayitTarihleri) => void
  duzelt: (satirlar: KayitSatiri[], tarihler?: KayitTarihleri) => void
  ertele: () => void
  belgeAyri?: boolean // T-51: belge solda ayrı bölmede
}) {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const donemAcik = kullanici?.ozellikler?.kayit_donemi ?? false
  const pano = kullanici?.ozellikler?.pano ?? false  // T-56: sohbetsiz üç düğme
  const [vurgu, vurguAyarla] = useState<Bolum | null>(null)
  const [duzenleme, duzenlemeAyarla] = useState<DuzenlemeSatiri[] | null>(null)
  const [belge, belgeAyarla] = useState<BelgeDurumu>({ tur: 'kapali' })
  const [tarihler, tarihlerAyarla] = useState<KayitTarihleri>(() => varsayilanTarihler(oge.tarih, oge.kapanmis_ay))
  const hataVar = oge.kontroller.some((k) => k.sonuc === 'hata')
  const hazir = duzenleme ? kayitHazirla(duzenleme) : null
  const tarihSorunuVar = donemAcik && tarihSorunu(oge.tarih, tarihler, oge.kapanmis_ay) !== null
  const gonderilecek = donemAcik ? tarihler : undefined
  const sabitler = sabitKiymetNedenleri(oge.nedenler)
  const gecAcik = donemAcik && (kullanici?.ozellikler?.gec_fatura ?? false) && oge.yon === 'gelen' && (oge.tur === 'efatura' || oge.tur === 'earsiv')
  const [gec, gecAyarla] = useState<GecDurumu>({ tur: 'yok' })
  const istekNo = useRef(0)
  const sureGecmisKdv = gecAcik && kdvSuresiGecti(oge.tarih, tarihler.kdv_donemi) && indirilecekKdvVar(duzenleme ?? oge.satirlar)

  async function gecKur(yeni: KayitTarihleri) {
    const no = ++istekNo.current
    gecAyarla({ tur: 'yukleniyor' })
    try {
      const cevap = await gecFaturaOnizle(oge.id, yeni)
      if (no !== istekNo.current) return
      if (!cevap.uygulanir) return gecAyarla({ tur: 'yok' })
      duzenlemeAyarla(duzenlemeyeHazirla(cevap.satirlar))
      gecAyarla({ tur: 'kuruldu', nedenler: cevap.nedenler, elle: false })
    } catch (hata) {
      if (no === istekNo.current) gecAyarla({ tur: 'hata', hata })
    }
  }

  function tarihleriDegistir(yeni: KayitTarihleri) {
    tarihlerAyarla(yeni)
    if (!gecAcik) return
    if (!onizlemeGerekli(oge.tarih, yeni, oge.kapanmis_ay)) {
      istekNo.current += 1  // yoldaki önizleme düşer
      if (gec.tur === 'kuruldu' && !gec.elle) duzenlemeAyarla(null)
      return gecAyarla({ tur: 'yok' })
    }
    const kuraldan = gec.tur === 'yukleniyor' || (gec.tur === 'kuruldu' && !gec.elle)
    if (duzenleme === null || kuraldan) void gecKur(yeni)
    else gecAyarla({ tur: 'bekliyor' })
  }

  function duzenlemeDegisti(satirlar: DuzenlemeSatiri[]) {
    duzenlemeAyarla(satirlar)
    if (gec.tur === 'kuruldu' && !gec.elle) gecAyarla({ ...gec, elle: true })
  }

  function vazgec() {
    duzenlemeAyarla(null)
    if (gec.tur === 'kuruldu') gecAyarla({ tur: 'bekliyor' })
  }

  async function belgeyiAc() {
    if (belge.tur === 'acik' || belge.tur === 'acikZ' || belge.tur === 'acikBanka') return belgeAyarla({ tur: 'kapali' })
    belgeAyarla({ tur: 'yukleniyor' })
    try {
      // Z raporunun belgesi fatura değil: fotoğraf ve okunan alanlar gösterilir (iş listesi 6)
      if (oge.tur === 'z_raporu' && oge.z_raporu_id) return belgeAyarla({ tur: 'acikZ', z: await zGetir(oge.mukellef_id, oge.z_raporu_id) })
      const icerik = (await belgeGetir(oge.mukellef_id, oge.belge_id)).icerik
      // T-9 c: banka günü fişinin içeriği fatura değil, gün içeriği (hareketler)
      belgeAyarla(oge.tur === 'banka' ? { tur: 'acikBanka', gun: icerik as unknown as BankaGunu } : { tur: 'acik', fatura: icerik })
    } catch (hata) {
      belgeAyarla({ tur: 'hata', hata })
    }
  }

  // T-56: "Bu hesap neden?" / "KDV kontrolü" o bölüme kaydırır ve kısa süre çerçeveler (bilgi zaten aşağıda; yeni hesap yok)
  function goster(bolum: Bolum) {
    vurguAyarla(bolum)
    document.getElementById(`${bolum}-${oge.id}`)?.scrollIntoView?.({ behavior: 'smooth', block: 'center' })
    window.setTimeout(() => vurguAyarla((v) => (v === bolum ? null : v)), 1600)
  }
  const cerceve = (bolum: Bolum) => (vurgu === bolum ? 'rounded-lg ring-2 ring-ana/40 ring-offset-2' : undefined)

  const alanlar: [string, string][] = [
    [t('onay.mukellef'), oge.mukellef_unvan], [t('onay.belgeNo'), oge.numara], [t('onay.tarih'), tarihYaz(oge.tarih, dil)],
    [t('onay.tutar'), paraYaz(oge.odenecek, oge.para_birimi, dil)],
    // T-53 (K-86): sunucu yalnız pano açıkken gönderir; vade yalnız faturanın ödeme bilgisinde varsa
    ...(oge.kdv !== undefined ? [[t('onay.kdv'), paraYaz(oge.kdv, oge.para_birimi, dil)], [t('onay.vade'), oge.vade ? tarihYaz(oge.vade, dil) : t('onay.vadeYok')]] as [string, string][] : []),
  ]

  return (
    <div>
      <div className="flex items-start justify-between gap-4">
        <div>
          <div className="text-[11px] font-semibold uppercase tracking-[0.08em] text-slate-500">
            {t(`onay.tur.${oge.tur}`)}{oge.tur === 'banka' ? '' : ` · ${t(`onay.yon.${oge.yon}`)}`}
          </div>
          <h2 className="mt-1 text-xl font-semibold text-slate-900">{oge.tur === 'z_raporu' ? t('zraporu.zNo', { no: oge.numara }) : oge.karsi_taraf_unvan}</h2>
          <div className="kod mt-0.5">{oge.karsi_taraf_kimlik}</div>
        </div>
        <div className="flex flex-col items-end gap-1.5">
          <GuvenRozeti seviye={oge.seviye} />
          <Rozet>{t(`oneri.kaynakAd.${oge.kaynak}`)}</Rozet>
        </div>
      </div>
      {oge.mizan_yuklu === false && (
        <div className="mt-4"><Bildirim ton="uyari">{t('onay.mizanYok')}</Bildirim></div>
      )}
      <dl className={`mt-5 grid grid-cols-2 gap-x-6 gap-y-3 rounded-xl border border-cizgi bg-slate-50 p-4 text-sm ${belgeAyri ? '' : 'sm:grid-cols-4'}`}>
        {alanlar.map(([ad, deger]) => (
          <div key={ad}>
            <dt className="text-xs text-slate-500">{ad}</dt>
            <dd className="mt-0.5 font-medium text-slate-800">{deger}</dd>
          </div>
        ))}
      </dl>
      {pano && <HizliSorular oge={oge} goster={goster} />}
      {!belgeAyri && (
        <button type="button" className="dugme-yumusak mt-3 px-2 py-1 text-xs" onClick={() => void belgeyiAc()} aria-expanded={belge.tur === 'acik' || belge.tur === 'acikZ' || belge.tur === 'acikBanka'}>
          <FileText className="h-3.5 w-3.5" aria-hidden="true" />
          {belge.tur === 'acik' || belge.tur === 'acikZ' || belge.tur === 'acikBanka' ? t('onay.belgeyiGizle') : t('onay.belgeyiGoster')}
        </button>
      )}
      {belge.tur === 'yukleniyor' && <div className="mt-3 space-y-2"><Iskelet sinif="h-4 w-2/3" /><Iskelet sinif="h-4 w-1/2" /></div>}
      {belge.tur === 'hata' && <div className="mt-3"><Bildirim ton="hata">{t(hataAnahtari(belge.hata))}</Bildirim></div>}
      {belge.tur === 'acik' && <div className="mt-3 rounded-xl border border-cizgi p-4"><BelgeAyrinti fatura={belge.fatura} /></div>}
      {belge.tur === 'acikBanka' && <div className="mt-3 rounded-xl border border-cizgi p-4"><BankaFisiOzeti gun={belge.gun} /></div>}
      {belge.tur === 'acikZ' && <div className="mt-3 rounded-xl border border-cizgi p-4"><ZRaporuAyrinti mukellefId={oge.mukellef_id} z={belge.z} kipSaltOkunur /></div>}

      <h3 className="mt-6 text-sm font-semibold text-slate-900">{duzenleme ? t('onay.duzeltme') : t('onay.onerilenKayit')}</h3>
      {duzenleme ? <KayitDuzenleyici satirlar={duzenleme} degistir={duzenlemeDegisti} /> : <OneriSatirlari satirlar={oge.satirlar} />}
      {belgeAyri && !duzenleme && <DengeSatiri satirlar={oge.satirlar} />}
      <div className="mt-5 grid gap-4 sm:grid-cols-2">
        <div id={`neden-${oge.id}`} className={cerceve('neden')}><OneriNedenleri nedenler={oge.nedenler} golgeHesap={oge.golge_hesap} /></div>
        <div id={`kontrol-${oge.id}`} className={cerceve('kontrol')}><OneriKontrolleri kontroller={oge.kontroller} /></div>
      </div>
      {!duzenleme && sabitler.map((n) => (
        <SabitKiymetSorulari key={`${n.hesap}-${n.kalem}`} neden={n} uygula={(s) => duzenlemeAyarla(duzenlemeyeHazirla(satirlariDegistir(oge.satirlar, n, s)))} />
      ))}
      {hataVar && !duzenleme && <div className="mt-4"><Bildirim ton="uyari">{t('onay.onaylanamaz')}</Bildirim></div>}
      {donemAcik && <DonemSecici belgeTarihi={oge.tarih} kapanmisAy={oge.kapanmis_ay} deger={tarihler} degistir={tarihleriDegistir} />}
      {gecAcik && <GecFaturaNotu durum={gec} sureGecmisKdv={sureGecmisKdv} mesgul={mesgul} yenidenKur={() => void gecKur(tarihler)} />}

      <div className={`mt-6 flex flex-wrap gap-2 border-t border-slate-100 pt-5 ${belgeAyri ? 'sticky bottom-0 -mx-5 -mb-5 rounded-b-2xl bg-white px-5 pb-5' : ''}`}>
        {duzenleme ? (
          <>
            <button type="button" className="dugme-basari" disabled={mesgul || hazir?.sorun !== null || tarihSorunuVar || gec.tur === 'yukleniyor'}
              onClick={() => hazir && hazir.sorun === null && duzelt(hazir.satirlar, gonderilecek)}>
              <Check className="h-4 w-4" aria-hidden="true" />
              {t('onay.kaydet')}
            </button>
            <button type="button" className="dugme-ikincil" disabled={mesgul} onClick={vazgec}>
              {t('onay.vazgec')}
            </button>
          </>
        ) : (
          <>
            <button type="button" className="dugme-basari" disabled={mesgul || hataVar || tarihSorunuVar || gec.tur === 'yukleniyor'} onClick={() => onayla(gonderilecek)}>
              <Check className="h-4 w-4" aria-hidden="true" />
              {t('onay.onayla')}
            </button>
            <button type="button" className="dugme-ikincil" disabled={mesgul} onClick={() => duzenlemeAyarla(duzenlemeyeHazirla(oge.satirlar))}>
              <Pencil className="h-4 w-4" aria-hidden="true" />
              {t('onay.duzelt')}
            </button>
            <button type="button" className="dugme-ikincil" disabled={mesgul} onClick={ertele}>
              <Clock className="h-4 w-4" aria-hidden="true" />
              {t('onay.sonra')}
            </button>
          </>
        )}
      </div>
    </div>
  )
}
