/**
 * Mükellef kartı — kimlik ve etiket, mizan düzeni (varsa) ve yükleme, araç kartları; T-4: belgeler (e-fatura / e-arşiv yükleme,
 * liste, ayrıntı); T-5: banka ekstreleri (yükleme, liste, hareketler, 102 hesabı seçimi); T-9: banka eşleştirme (hareket ↔ fatura
 * önerileri, onay, elle bağlama); T-6: kurallar; T-20: geçmiş yevmiye defteri (cari öğrenme); T-17: dönem kilidi ve onaylanan
 * kayıtlar (ters kayıt); T-8: Luca'ya aktarım — her bölüm yalnız oturumun o özelliği açıksa çizilir (efatura_okuma, ekstre_okuma,
 * banka_eslestirme, kayit_onerisi, defter_ice_aktarma, kayit_donemi [+ onay_kuyrugu], luca_aktarim, z_raporu_okuma, defter_raporlari; kapalıyken bölüm hiç yok). Veri gerçek.
 * T-32 deneme (Mehmet 19.11: "sonsuz scroll gibi"): bölümler 6 sekmede (Sekmeler.tsx; adres /mukellefler/:id/:sekme) — Özet (mükellef
 * bilgisi, bekleyen işler), Belgeler (faturalar, Z raporları), Banka (ekstreler, eşleştirme), Kayıtlar (dönem, onaylanan kayıtlar, Luca'ya
 * aktarım), Defterler (yevmiye, mizan, muavin), Ayarlar (mizan, araçlar, geçmiş defter, kurallar). Bölümü olmayan sekme çizilmez;
 * bilinmeyen ya da kapalı sekme Özet'e düşer. Sekmelerin üstünde tek yükleme kutusu (yalnız tek_yukleme açıkken; TekYukleme.tsx):
 * yüklenen dosyanın sekmesine geçilir ve o bölümün listesi yeniden okunur. T-35 deneme (ozellikler.ogrenilenler): Öğrenilenler sekmesi —
 * kayıt kuralları (Ayarlar'dan buraya taşınır) ve Ogrenilenler.tsx (cari eşlemeleri, tevkifat, KDV dışı vergi, banka kalıpları).
 */
import { ArrowLeft } from 'lucide-react'
import { useCallback, useEffect, useState, type ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { hataAnahtari } from '../api/hataMesaji'
import { ApiHatasi } from '../api/istemci'
import { duzenGetir, mukellefKarti, type Arac, type Duzen, type Mukellef } from '../api/mukellefler'
import { basHarfler } from '../bicim/ad'
import AktarimBolumu from '../bilesenler/aktarim/AktarimBolumu'
import BelgeListesi from '../bilesenler/belge/BelgeListesi'
import BelgeYukleme from '../bilesenler/belge/BelgeYukleme'
import DefterBolumu from '../bilesenler/defter/DefterBolumu'
import DonemBolumu from '../bilesenler/donem/DonemBolumu'
import KayitListesi from '../bilesenler/donem/KayitListesi'
import { IskeletListe } from '../bilesenler/durum'
import EkstreListesi from '../bilesenler/ekstre/EkstreListesi'
import EkstreYukleme from '../bilesenler/ekstre/EkstreYukleme'
import EslestirmeBolumu from '../bilesenler/eslestirme/EslestirmeBolumu'
import AracKarti from '../bilesenler/mukellef/AracKarti'
import BekleyenIsler from '../bilesenler/mukellef/BekleyenIsler'
import DuzenOzeti from '../bilesenler/mukellef/DuzenOzeti'
import FaaliyetKodlari from '../bilesenler/mukellef/FaaliyetKodlari'
import MizanYukleme from '../bilesenler/mukellef/MizanYukleme'
import Sekmeler, { SEKMELER, sekmeAdresi, type Sekme } from '../bilesenler/mukellef/Sekmeler'
import TekYukleme from '../bilesenler/mukellef/TekYukleme'
import type { DosyaTuru } from '../api/yukleme'
import { acikTurler, TUR_SEKMESI } from '../yukleme/kurallar'
import KuralListesi from '../bilesenler/oneri/KuralListesi'
import Ogrenilenler from '../bilesenler/ogrenilen/Ogrenilenler'
import DefterRaporlari from '../bilesenler/rapor/DefterRaporlari'
import ZRaporuBolumu from '../bilesenler/zraporu/ZRaporuBolumu'
import { Bildirim, BolumBasligi, Rozet, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; kart: Mukellef; duzen: Duzen | null } | { tur: 'hata'; hata: unknown }

const Bolum = ({ children }: { children: ReactNode }) => <section className="kart p-6">{children}</section>

export default function MukellefKarti() {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  const { id = '', sekme } = useParams()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [belgeSurumu, belgeSurumuAyarla] = useState(0)
  const [ekstreSurumu, ekstreSurumuAyarla] = useState(0)
  // Eski bir arka uç özellik listesi göndermezse bölüm kapalı sayılır (fail-closed)
  const belgelerAcik = kullanici?.ozellikler?.efatura_okuma ?? false
  const kurallarAcik = kullanici?.ozellikler?.kayit_onerisi ?? false
  const ekstrelerAcik = kullanici?.ozellikler?.ekstre_okuma ?? false
  const eslestirmeAcik = kullanici?.ozellikler?.banka_eslestirme ?? false
  const defterAcik = kullanici?.ozellikler?.defter_ice_aktarma ?? false
  const donemAcik = kullanici?.ozellikler?.kayit_donemi ?? false
  const kayitlarAcik = donemAcik && (kullanici?.ozellikler?.onay_kuyrugu ?? false)
  const aktarimAcik = kullanici?.ozellikler?.luca_aktarim ?? false
  const zRaporuAcik = kullanici?.ozellikler?.z_raporu_okuma ?? false
  const defterlerAcik = kullanici?.ozellikler?.defter_raporlari ?? false
  const sektorAcik = kullanici?.ozellikler?.sektor_siniflandirma ?? false
  const tekYuklemeAcik = (kullanici?.ozellikler?.tek_yukleme ?? false) && acikTurler(kullanici?.ozellikler).length > 0
  const ogrenilenlerAcik = kullanici?.ozellikler?.ogrenilenler ?? false // T-35: açıkken kurallar da Öğrenilenler sekmesinde
  const [donemSurumu, donemSurumuAyarla] = useState(0)
  const [yuklemeSurumu, yuklemeSurumuAyarla] = useState(0) // tek kutudan yüklenen Z raporu ya da defter: bölüm yeniden kurulur
  const git = useNavigate()
  const sekmeAcik: Record<Sekme, boolean> = {
    ozet: true, belgeler: belgelerAcik || zRaporuAcik, banka: ekstrelerAcik || eslestirmeAcik,
    kayitlar: donemAcik || kayitlarAcik || aktarimAcik, defterler: defterlerAcik, ogrenilenler: ogrenilenlerAcik, ayarlar: true,
  }
  const gorunur = SEKMELER.filter((s) => sekmeAcik[s])
  const etkin: Sekme = gorunur.find((s) => s === sekme) ?? 'ozet'

  const yukle = useCallback(() => {
    Promise.all([
      mukellefKarti(id),
      duzenGetir(id).catch((hata: unknown) => {
        if (hata instanceof ApiHatasi && hata.kod === 'duzen_yok') return null
        throw hata
      }),
    ]).then(([kart, duzen]) => durumAyarla({ tur: 'hazir', kart, duzen }), (hata: unknown) => durumAyarla({ tur: 'hata', hata }))
  }, [id])

  useEffect(() => {
    yukle()
  }, [yukle])

  if (durum.tur === 'yukleniyor') return <Sayfa><IskeletListe satir={2} metin={t('genel.yukleniyor')} /></Sayfa>
  if (durum.tur === 'hata') return <Sayfa><Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim></Sayfa>
  const { kart, duzen } = durum
  const aracEklendi = (a: Arac) => durumAyarla({ tur: 'hazir', kart: { ...kart, araclar: [...(kart.araclar ?? []), a], arac_sayisi: kart.arac_sayisi + 1 }, duzen })
  const tekYuklemeBitti = (tur: DosyaTuru) => {
    if (tur === 'efatura') belgeSurumuAyarla((s) => s + 1)
    else if (tur === 'ekstre') ekstreSurumuAyarla((s) => s + 1)
    else if (tur === 'mizan') yukle()
    else yuklemeSurumuAyarla((s) => s + 1)
    git(sekmeAdresi(kart.id, TUR_SEKMESI[tur]))
  }
  const satirlar = [
    [t('mukellef.nace'), kart.etiket.nace_kodu ? `${kart.etiket.nace_kodu} · ${kart.etiket.nace_tanim ?? ''}` : t('mukellef.secilmedi')],
    [t('mukellef.meslek'), kart.etiket.meslek_tanim ?? '—'],
    [t('mukellef.sektor'), kart.etiket.sektor_tanim ?? '—'],
    [t('mukellef.defterTipi'), kart.defter_tipi ? t(`mukellef.defter.${kart.defter_tipi}`) : t('mukellef.secilmedi')],
    [t('mukellef.program'), kart.program || '—'],
  ] as const

  return (
    <Sayfa>
      <Link to="/mukellefler" className="dugme-yumusak -ml-3 mb-3 px-3 py-1.5 text-[13px]">
        <ArrowLeft className="h-4 w-4" aria-hidden="true" />
        {t('mukellef.geri')}
      </Link>
      <SayfaBasligi
        baslik={
          <span className="flex items-center gap-3">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-ana-yumusak text-sm font-semibold text-ana" aria-hidden="true">
              {basHarfler(kart.unvan)}
            </span>
            {kart.unvan}
          </span>
        }
        altBaslik={<span className="kod">{kart.vkn}</span>}
        sag={<Rozet ton={kart.duzen_var ? 'basari' : 'notr'} nokta>{kart.duzen_var ? t('mukellef.duzenVar') : t('mukellef.duzenYok')}</Rozet>}
      />
      {tekYuklemeAcik && <TekYukleme mukellefId={kart.id} yuklendi={tekYuklemeBitti} />}
      <Sekmeler mukellefId={kart.id} gorunur={gorunur} etkin={etkin} />
      <div className="flex flex-col gap-5">
        {etkin === 'ozet' && (
          <div className="grid gap-5 lg:grid-cols-2">
            <Bolum>
              <BolumBasligi>{t('mukellef.kart')}</BolumBasligi>
              <dl className="divide-y divide-slate-100 text-sm">
                {satirlar.map(([ad, deger]) => (
                  <div key={ad} className="grid grid-cols-[110px_1fr] gap-3 py-2">
                    <dt className="text-slate-500">{ad}</dt>
                    <dd className="text-slate-800">{deger}</dd>
                  </div>
                ))}
              </dl>
              {sektorAcik && <FaaliyetKodlari kart={kart} guncellendi={(yeni) => durumAyarla({ tur: 'hazir', kart: { ...kart, ...yeni }, duzen })} />}
            </Bolum>
            <BekleyenIsler mukellefId={kart.id} />
          </div>
        )}
        {etkin === 'belgeler' && belgelerAcik && (
          <Bolum>
            <BolumBasligi sag={<BelgeYukleme mukellefId={kart.id} yuklendi={() => belgeSurumuAyarla((s) => s + 1)} />}>{t('belge.baslik')}</BolumBasligi>
            <BelgeListesi mukellefId={kart.id} surum={belgeSurumu} />
          </Bolum>
        )}
        {etkin === 'belgeler' && zRaporuAcik && <Bolum><ZRaporuBolumu key={yuklemeSurumu} mukellefId={kart.id} /></Bolum>}
        {etkin === 'banka' && ekstrelerAcik && (
          <Bolum>
            <BolumBasligi sag={<EkstreYukleme mukellefId={kart.id} yuklendi={() => ekstreSurumuAyarla((s) => s + 1)} />}>{t('ekstre.baslik')}</BolumBasligi>
            <EkstreListesi mukellefId={kart.id} surum={ekstreSurumu} />
          </Bolum>
        )}
        {etkin === 'banka' && eslestirmeAcik && <Bolum><EslestirmeBolumu mukellefId={kart.id} surum={belgeSurumu + ekstreSurumu} /></Bolum>}
        {etkin === 'kayitlar' && donemAcik && (
          <Bolum><DonemBolumu mukellefId={kart.id} surum={donemSurumu} degisti={() => donemSurumuAyarla((s) => s + 1)} /></Bolum>
        )}
        {etkin === 'kayitlar' && kayitlarAcik && (
          <Bolum><KayitListesi mukellefId={kart.id} surum={donemSurumu} degisti={() => donemSurumuAyarla((s) => s + 1)} /></Bolum>
        )}
        {etkin === 'kayitlar' && aktarimAcik && <Bolum><AktarimBolumu mukellefId={kart.id} surum={donemSurumu} /></Bolum>}
        {etkin === 'defterler' && defterlerAcik && <Bolum><DefterRaporlari key={donemSurumu} mukellefId={kart.id} /></Bolum>}
        {etkin === 'ogrenilenler' && ogrenilenlerAcik && (
          <>
            <p className="text-sm text-slate-600">{t('ogrenilen.aciklama')}</p>
            {kurallarAcik && <Bolum><KuralListesi mukellefId={kart.id} /></Bolum>}
            <Ogrenilenler mukellefId={kart.id} />
          </>
        )}
        {etkin === 'ayarlar' && (
          <>
            <Bolum>
              <BolumBasligi sag={<MizanYukleme mukellefId={kart.id} yuklendi={yukle} />}>{t('mizan.baslik')}</BolumBasligi>
              {duzen ? <DuzenOzeti duzen={duzen} /> : <p className="text-sm text-slate-500">{t('mukellef.duzenYok')}</p>}
            </Bolum>
            {defterAcik && <Bolum><DefterBolumu key={yuklemeSurumu} mukellefId={kart.id} /></Bolum>}
            <Bolum><AracKarti mukellefId={kart.id} araclar={kart.araclar ?? []} eklendi={aracEklendi} /></Bolum>
            {kurallarAcik && !ogrenilenlerAcik && <Bolum><KuralListesi mukellefId={kart.id} /></Bolum>}
          </>
        )}
      </div>
    </Sayfa>
  )
}
