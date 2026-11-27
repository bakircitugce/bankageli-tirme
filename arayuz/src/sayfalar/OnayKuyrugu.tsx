/**
 * Onay kuyruğu (T-7) — gerçek kuyruk: solda bekleyen öneriler (güven süzgeci), sağda karar paneli. Onayla / düzelt → sunucu
 * kayıt yazar, kural ve cari öğrenir; ne öğrenildiği bildirimde söylenir, öğe listeden çıkar, sıradaki seçilir. Sonra →
 * kuyruğun sonuna. Özellik kapalıysa (ozellikler.onay_kuyrugu) sayfa kapalı durumunu gösterir; rayda düğme de yoktur (Kabuk).
 * Veri gerçek; prototipin örnek verisi silindi. T-26 b: tevkifatlı kayıttan öğrenilen tevkifat hesapları bildirimde söylenir; sunucu bekleyen
 * tevkifatlı önerileri yenilediyse (yenilenen_oneri) liste sunucudan tazelenir — öğrenilen hesap sıradaki öneride hemen görünsün. T-27 b:
 * öğrenilen KDV dışı vergi hesabı da söylenir ("ana satıra" öğrenilen söylenmez: ayrı hesap yok). T-34 deneme: adreste ?mukellef= varsa
 * kuyruk yalnız o mükellefin önerileri (Bugün sayfasının "onay bekliyor" etiketi buraya getirir); süzgeç şeridi ve "Bütün mükellefler"
 * bağlantısı görünür, seviye sayıları listeden sayılır (sunucunun sayıları bütün büronun).
 * T-51 (K-84; ozellikler.isleme_merkezi, Mehmet 25.11 "B: iki sütun"): üstte sayı kartları, gezinme çubuğu (önceki / sonraki, süzgeç),
 * solda belge (BelgePaneli: Standart görünüm / GİB görünümü), sağda fiş ve karar (KararPaneli belgeAyri). Liste sütunu yok. Kapalıyken
 * eski ekran (liste + karar paneli) aynen.
 * T-54: adreste ?oneri= varsa o öneri seçili açılır (Bugün panosunun "Onay kuyruğunda aç"ı); kuyrukta yoksa (bu arada karara
 * bağlanmış) ilk öğe.
 */
import { motion } from 'framer-motion'
import { CheckCheck, Inbox, Lock } from 'lucide-react'
import { tutarYaz } from '../bicim/tutar'
import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'
import { hataAnahtari, kararHataMetni } from '../api/hataMesaji'
import { duzelt, ertele, kuyruk, onayla, topluOnayla, type KararSonucu, type KayitSatiri, type KuyrukOgesi, type OnaySayilari } from '../api/onay'
import { BosDurum, IskeletListe } from '../bilesenler/durum'
import BelgePaneli from '../bilesenler/onay/BelgePaneli'
import { Gezinme, SayiKartlari } from '../bilesenler/onay/IslemeParcalari'
import KararPaneli from '../bilesenler/onay/KararPaneli'
import KuyrukListesi from '../bilesenler/onay/KuyrukListesi'
import OlcumSeridi from '../bilesenler/onay/OlcumSeridi'
import { Bildirim, Segment, SayfaBasligi, type RozetTonu } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { useCeviri } from '../i18n/DilSaglayici'
import type { KayitTarihleri } from '../onay/donem'
import { sonaAt, sonrakiSecim } from '../onay/kuyruk'
import { onaySayilariDegisti } from '../onay/sayilarOlayi'
import { kararDurumu, type KararDurumu } from '../bilesenler/oneri/OneriParcalari'
import { useOturum } from '../oturum/OturumSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; ogeler: KuyrukOgesi[]; sayilar: OnaySayilari } | { tur: 'hata'; hata: unknown }
// T-47 (K-81): süzgeç güven seviyesine göre değil, durumuna göre — "Kontrol gerekli" (orta + düşük) ve "Hazır" (yüksek)
type Suzgec = 'hepsi' | KararDurumu
const SUZGECLER: Suzgec[] = ['hepsi', 'kontrol', 'hazir']

export default function OnayKuyrugu() {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const acik = kullanici?.ozellikler?.onay_kuyrugu ?? false
  const isleme = kullanici?.ozellikler?.isleme_merkezi ?? false  // T-51
  const topluAcik = kullanici?.ozellikler?.toplu_onay ?? false  // T-57
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [seciliId, seciliAyarla] = useState<string | null>(null)
  const [suzgec, suzgecAyarla] = useState<Suzgec>('hepsi')
  const [mesgul, mesgulAyarla] = useState(false)
  const [secimler, secimlerAyarla] = useState<Set<string>>(new Set())  // T-57: toplu onay seçimleri
  const [ozetAcik, ozetAcikAyarla] = useState(false)  // #8: toplu onay öncesi özet adımı
  const [bildirim, bildirimAyarla] = useState<{ ton: RozetTonu; metin: string } | null>(null)
  const [adres] = useSearchParams()
  const mukellefId = adres.get('mukellef')
  const istenen = adres.get('oneri')  // T-54
  const sorgu = mukellefId ? { mukellef_id: mukellefId } : {}

  useEffect(() => {
    if (!acik) return
    let gecerli = true
    kuyruk(mukellefId ? { mukellef_id: mukellefId } : {}).then(
      (c) => {
        if (!gecerli) return
        durumAyarla({ tur: 'hazir', ogeler: c.oneriler, sayilar: c.sayilar })
        seciliAyarla(c.oneriler.find((o) => o.id === istenen)?.id ?? c.oneriler[0]?.id ?? null)
      },
      (hata: unknown) => { if (gecerli) durumAyarla({ tur: 'hata', hata }) },
    )
    return () => { gecerli = false }
  }, [acik, mukellefId, istenen])

  if (!acik) return <Sayfa><BosDurum Simge={Lock} baslik={t('onay.kapali')} aciklama={t('onay.kapaliAciklama')} /></Sayfa>
  if (durum.tur === 'yukleniyor') return <Sayfa><IskeletListe satir={3} metin={t('genel.yukleniyor')} /></Sayfa>
  if (durum.tur === 'hata') return <Sayfa><Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim></Sayfa>

  const { ogeler, sayilar } = durum
  const gorunen = suzgec === 'hepsi' ? ogeler : ogeler.filter((o) => kararDurumu(o.seviye) === suzgec)
  const secili = gorunen.find((o) => o.id === seciliId) ?? gorunen[0] ?? null
  // T-57: yalnız görünen "Hazır" öğeler toplu onaya sayılır (seçimdeki bayat id'ler sayılmaz)
  const topluSecili = topluAcik ? gorunen.filter((o) => secimler.has(o.id) && kararDurumu(o.seviye) === 'hazir') : []
  // #8: onay öncesi özet — toplam borç ve etkilenen hesap kökleri (seçili fişlerin satırlarından)
  const topluToplam = topluSecili.reduce((top, o) => top + o.satirlar.reduce((a, s) => a + Number(s.borc || 0), 0), 0)
  const topluHesaplar = [...new Set(topluSecili.flatMap((o) => o.satirlar.map((s) => s.hesap_kodu.slice(0, 3))))].sort()
  const topluMizanYok = topluSecili.some((o) => o.mizan_yuklu === false)  // #17: seçilenlerden mizanı yüklü olmayan var mı
  const say = (d: KararDurumu) => ogeler.filter((o) => kararDurumu(o.seviye) === d).length
  const sayim: Record<Suzgec, number> = mukellefId
    ? { hepsi: ogeler.length, kontrol: say('kontrol'), hazir: say('hazir') }
    : { hepsi: ogeler.length, kontrol: sayilar.bekleyen_orta + sayilar.bekleyen_dusuk, hazir: sayilar.bekleyen_yuksek }

  function ogrenilenMetni(s: KararSonucu): string {
    const parcalar = [t(s.karar === 'onay' ? 'onay.kararOnay' : 'onay.kararDuzeltme')]
    if (s.ogrenilen.kural && s.ogrenilen.kural_durumu) parcalar.push(t('onay.ogrenilenKural', { hesap: s.ogrenilen.kural, durum: t(`onay.kuralDurumu.${s.ogrenilen.kural_durumu}`) }))
    if (s.ogrenilen.cari) parcalar.push(t('onay.ogrenilenCari', { hesap: s.ogrenilen.cari }))
    if (s.tevkifat?.length) parcalar.push(t('onay.ogrenilenTevkifat', { hesap: [...new Set(s.tevkifat.map((i) => i.hesap_kodu))].join(', ') }))
    const vergi = [...new Set((s.vergi ?? []).map((i) => i.hesap_kodu).filter(Boolean))]
    if (vergi.length) parcalar.push(t('onay.ogrenilenVergi', { hesap: vergi.join(', ') }))
    if (s.yenilenen_oneri) parcalar.push(t('onay.yenilenenOgrenilen', { adet: s.yenilenen_oneri }))
    if (s.uyarilar?.includes('onceki_yil_faturasi')) parcalar.push(t('donem.oncekiYilKaydedildi'))
    if (s.uyarilar?.includes('sure_gecmis_kdv')) parcalar.push(t('gecFatura.sureGecmisKdvKaydedildi'))  // T-17 b
    return parcalar.join(' ')
  }

  async function karar(oge: KuyrukOgesi, satirlar: KayitSatiri[] | null, tarihler?: KayitTarihleri) {
    mesgulAyarla(true)
    try {
      const sonuc = satirlar ? await duzelt(oge.id, satirlar, tarihler) : await onayla(oge.id, tarihler)
      bildirimAyarla({ ton: sonuc.uyarilar?.length ? 'uyari' : 'basari', metin: ogrenilenMetni(sonuc) })
      seciliAyarla(sonrakiSecim(gorunen, oge.id, seciliId))
      let yeni = { ogeler: ogeler.filter((o) => o.id !== oge.id), sayilar: sonuc.sayilar }
      if (sonuc.yenilenen_oneri) {  // T-26 b / T-27 b: bekleyen öneriler sunucuda yenilendi; eldeki kopyaları eski
        try {
          const c = await kuyruk(sorgu)
          yeni = { ogeler: c.oneriler, sayilar: c.sayilar }
        } catch {
          bildirimAyarla({ ton: 'uyari', metin: `${ogrenilenMetni(sonuc)} ${t('onay.listeTazelenemedi')}` })
        }
      }
      durumAyarla({ tur: 'hazir', ...yeni })
      onaySayilariDegisti()  // T-53: menüdeki bekleyen sayısı
    } catch (hata) {
      bildirimAyarla({ ton: 'hata', metin: kararHataMetni(t, hata) })  // T-45: başka firmanın kodunda kimin olduğu + sıradaki boş kod
    } finally {
      mesgulAyarla(false)
    }
  }

  async function sonra(oge: KuyrukOgesi) {
    mesgulAyarla(true)
    try {
      const yeni = await ertele(oge.id)
      bildirimAyarla({ ton: 'bilgi', metin: t('onay.ertelendiNot') })
      seciliAyarla(sonrakiSecim(gorunen, oge.id, seciliId))
      durumAyarla({ tur: 'hazir', ogeler: sonaAt(ogeler.map((o) => (o.id === oge.id ? { ...o, ertelendi: yeni.ertelendi } : o)), oge.id), sayilar: { ...sayilar, ertelenen: sayilar.ertelenen + (oge.ertelendi ? 0 : 1) } })
    } catch (hata) {
      bildirimAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      mesgulAyarla(false)
    }
  }

  // T-57: seçili "Hazır" önerileri tek seferde onayla; sunucu her birini ayrı savepoint'te onaylar, takılanları atlar
  async function topluOnay() {
    const idler = topluSecili.map((o) => o.id)
    if (idler.length === 0 || mesgul) return
    mesgulAyarla(true)
    try {
      const sonuc = await topluOnayla(idler)
      const onaylananIdler = new Set(sonuc.onaylanan.map((x) => x.oneri_id))
      const kalan = ogeler.filter((o) => !onaylananIdler.has(o.id))
      durumAyarla({ tur: 'hazir', ogeler: kalan, sayilar: sonuc.sayilar })
      secimlerAyarla(new Set())
      ozetAcikAyarla(false)
      if (seciliId && onaylananIdler.has(seciliId)) seciliAyarla(kalan[0]?.id ?? null)
      if (sonuc.atlanan.length) {
        const sebepler = [...new Set(sonuc.atlanan.map((a) => a.mesaj).filter(Boolean))].join(' · ')
        bildirimAyarla({ ton: 'uyari', metin: t('onay.toplu.sonucAtlanan', { onay: sonuc.onaylanan.length, atlanan: sonuc.atlanan.length, sebepler }) })
      } else {
        bildirimAyarla({ ton: 'basari', metin: t('onay.toplu.sonuc', { onay: sonuc.onaylanan.length }) })
      }
      onaySayilariDegisti()  // T-53: menüdeki bekleyen sayısı
    } catch (hata) {
      bildirimAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    } finally {
      mesgulAyarla(false)
    }
  }

  const suzgecDugmeleri = (
    <Segment secenekler={SUZGECLER} deger={suzgec} sec={(s) => { suzgecAyarla(s); seciliAyarla(null) }}
      etiket={t('onay.suzgec.baslik')} adlandir={(s) => `${t(`onay.suzgec.${s}`)} · ${sayim[s]}`} />
  )
  const panel = secili && (
    // Panel öğe başına yeniden kurulur (key): düzenleme ve belge durumu sıfırlanır; çıkış animasyonu yok (onay akışı beklemez)
    <motion.section key={secili.id} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.18 }} className={`kart ${isleme ? 'p-5' : 'p-6'}`}>
      <KararPaneli oge={secili} mesgul={mesgul} onayla={(tarihler) => void karar(secili, null, tarihler)} duzelt={(satirlar, tarihler) => void karar(secili, satirlar, tarihler)}
        ertele={() => void sonra(secili)} belgeAyri={isleme} />
    </motion.section>
  )

  return (
    <Sayfa genislik={isleme ? 'max-w-[1500px]' : 'max-w-6xl'}>
      <SayfaBasligi
        baslik={t('onay.baslik')}
        altBaslik={`${t('onay.kalan', { adet: sayilar.bekleyen })}${sayilar.ertelenen > 0 ? ` · ${t('onay.ertelenenAdet', { adet: sayilar.ertelenen })}` : ''}`}
      />
      {isleme
        ? <SayiKartlari bekleyen={sayim.hepsi} kontrol={sayim.kontrol} hazir={sayim.hazir} bugun={sayilar.bugun_onaylanan + sayilar.bugun_duzeltilen} />
        : <OlcumSeridi sayilar={sayilar} />}
      {mukellefId && (
        <div className="mb-4 flex flex-wrap items-center gap-3 rounded-xl bg-vurgu-yumusak px-4 py-2.5 text-sm text-vurgu-koyu">
          <span className="font-medium">{ogeler[0] ? t('onay.yalnizMukellef', { unvan: ogeler[0].mukellef_unvan }) : t('onay.yalnizSecili')}</span>
          <Link to="/onay" className="ml-auto font-medium hover:underline">{t('onay.butunMukellefler')}</Link>
        </div>
      )}
      {bildirim && (
        <div className="mb-4">
          <Bildirim ton={bildirim.ton}>{bildirim.metin}</Bildirim>
        </div>
      )}
      {isleme && secili
        ? <Gezinme sira={gorunen.indexOf(secili)} toplam={gorunen.length} oge={secili} sec={(i) => seciliAyarla(gorunen[i]?.id ?? null)}>{suzgecDugmeleri}</Gezinme>
        : <div className="mb-4">{suzgecDugmeleri}</div>}
      {!secili ? (
        <BosDurum Simge={Inbox} baslik={ogeler.length === 0 ? t(mukellefId ? 'onay.mukellefBos' : 'onay.hepsiBitti') : t('onay.suzgecBos')} />
      ) : isleme ? (
        <div className="grid items-start gap-4 xl:grid-cols-[minmax(0,1fr)_440px]">
          <BelgePaneli key={`belge-${secili.id}`} oge={secili} />
          {panel}
        </div>
      ) : (
        <>
          {topluAcik && topluSecili.length > 0 && (
            <div className="mb-3 rounded-xl border border-vurgu/30 bg-vurgu-yumusak px-4 py-2.5 text-sm">
              {!ozetAcik ? (
                <div className="flex flex-wrap items-center gap-3">
                  <span className="font-medium text-vurgu-koyu">{t('onay.toplu.secili', { adet: topluSecili.length })}</span>
                  <div className="ml-auto flex gap-2">
                    <button type="button" className="dugme-basari px-3 py-1.5 text-xs" disabled={mesgul} onClick={() => ozetAcikAyarla(true)}>
                      <CheckCheck className="h-3.5 w-3.5" aria-hidden="true" />
                      {t('onay.toplu.onayla')}
                    </button>
                    <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" disabled={mesgul} onClick={() => { secimlerAyarla(new Set()); ozetAcikAyarla(false) }}>
                      {t('onay.toplu.temizle')}
                    </button>
                  </div>
                </div>
              ) : (
                // #8: onay öncesi özet — kaç kayıt, toplam borç, etkilenen hesaplar; müşavir onayından önce görür
                <div className="flex flex-col gap-2">
                  <div className="font-medium text-vurgu-koyu">{t('onay.toplu.ozetBaslik')}</div>
                  <ul className="space-y-0.5 text-slate-700">
                    <li>{t('onay.toplu.ozetAdet', { adet: topluSecili.length })}</li>
                    <li>{t('onay.toplu.ozetTutar', { tutar: tutarYaz(topluToplam.toFixed(2), dil) })}</li>
                    <li>{t('onay.toplu.ozetHesaplar', { hesaplar: topluHesaplar.join(', ') })}</li>
                    {topluMizanYok && <li className="font-medium text-uyari">{t('onay.toplu.ozetMizanYok')}</li>}
                  </ul>
                  <div className="flex gap-2 pt-1">
                    <button type="button" className="dugme-basari px-3 py-1.5 text-xs" disabled={mesgul} onClick={() => void topluOnay()}>
                      <CheckCheck className="h-3.5 w-3.5" aria-hidden="true" />
                      {t('onay.toplu.ozetOnayla')}
                    </button>
                    <button type="button" className="dugme-ikincil px-3 py-1.5 text-xs" disabled={mesgul} onClick={() => ozetAcikAyarla(false)}>
                      {t('onay.toplu.vazgec')}
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
          <div className="grid gap-5 lg:grid-cols-[2fr_3fr]">
            <KuyrukListesi ogeler={gorunen} seciliId={secili.id} sec={seciliAyarla}
              secimler={topluAcik ? secimler : undefined}
              secimDegis={topluAcik ? (id, s) => secimlerAyarla((e) => { const y = new Set(e); if (s) y.add(id); else y.delete(id); return y }) : undefined} />
            {panel}
          </div>
        </>
      )}
    </Sayfa>
  )
}
