/**
 * Tek yükleme kutusu (T-32 deneme; Mehmet 22.11 "çok beğendim"): mükellef sayfasının üstünde, her sekmede. Dosya bırakılır ya da seçilir;
 * program dosyanın İÇİNE bakar (sunucu kaydetmeden tanır) ve ne anladığını söyler: "Bunu banka ekstresi olarak okudum: …". Kullanıcı
 * "Yükle" der ya da türü değiştirir. Emin olunmayan dosyada (fotoğraf, taranmış ya da tanınmayan PDF, iki türe uyan dosya) program tahmin
 * etmez, sorar. Dosya seçilen türün KENDİ yükleme isteğiyle gider ve orada yeniden denetlenir (yanlış türde dosya sessizce kaydedilmez);
 * sonuç o türün kendi cümlesiyle söylenir, ardından türün sekmesine geçilir (yuklendi). Bir seferde bir dosya.
 * T-50 (K-83 "Faturalar birlikte"; bayrak toplu_yukleme): birden çok dosya bırakılınca her birine sırayla bakılır; faturalar birlikte
 * sunulur (TopluTanima), tek "Yükle" ile sırayla yüklenir (yukleme/toplu.ts), sonuç tek özette (TopluSonuc); fatura olmayan dosyalar
 * adlarıyla söylenir, tek tek yüklenir. Hiç fatura yoksa ilk dosyayla bildik akış. Bayrak kapalıyken eskisi gibi tek dosya.
 */
import { CheckCircle2, CircleHelp, FileWarning, UploadCloud } from 'lucide-react'
import { useRef, useState, type DragEvent, type ReactNode } from 'react'
import { belgeYukle } from '../../api/belgeler'
import { defterYukle } from '../../api/defter'
import { ekstreYukle } from '../../api/ekstreler'
import { hataAnahtari } from '../../api/hataMesaji'
import { ApiHatasi } from '../../api/istemci'
import { mizanYukle } from '../../api/mukellefler'
import { dosyaTani, type DosyaTuru, type Tanima } from '../../api/yukleme'
import { zYukle } from '../../api/zraporlari'
import { tarihYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { acikTurler, baskaTurler, yuklenebilir } from '../../yukleme/kurallar'
import { faturalariTani, faturalariYukle, type DigerDosya, type FaturaDosyasi, type TopluOzet } from '../../yukleme/toplu'
import TopluSonuc from '../belge/TopluSonuc'
import { Bildirim, Yukleniyor } from '../ortak'
import TopluTanima from './TopluTanima'

type Sonuc = { ton: 'basari' | 'uyari'; metin: string }
// not: birden çok dosya bırakıldıysa "yalnız ilki alındı" (öteki dosyalar sessizce düşmez)
type Durum =
  | { tur: 'bos' }
  | { tur: 'bakiyor'; dosya: File; not: string }
  | { tur: 'tanima'; dosya: File; tanima: Tanima; baska: boolean; not: string }
  | { tur: 'yukleniyor'; dosya: File; hedef: DosyaTuru }
  | { tur: 'bitti'; dosya: File; sonuc: Sonuc }
  | { tur: 'hata'; dosya: File; hata: unknown; tanima: Tanima | null }
  // T-50: birden çok dosya — önce hepsine bakılır, faturalar birlikte yüklenir
  | { tur: 'topluBakiyor' | 'topluYukleniyor'; sira: number; toplam: number; dosya: File }
  | { tur: 'topluHazir'; faturalar: FaturaDosyasi[]; digerleri: DigerDosya[] }
  | { tur: 'topluBitti'; ozet: TopluOzet }

export default function TekYukleme({ mukellefId, yuklendi }: { mukellefId: string; yuklendi: (tur: DosyaTuru) => void }) {
  const { t, dil } = useCeviri()
  const { kullanici } = useOturum()
  const acik = acikTurler(kullanici?.ozellikler)
  const toplu = kullanici?.ozellikler.toplu_yukleme ?? false
  const [durum, durumAyarla] = useState<Durum>({ tur: 'bos' })
  const [ustunde, ustundeAyarla] = useState(false)
  const girdi = useRef<HTMLInputElement>(null)
  const mesgul = durum.tur === 'bakiyor' || durum.tur === 'yukleniyor' || durum.tur === 'topluBakiyor' || durum.tur === 'topluYukleniyor'

  async function tani(dosyalar: FileList | null | undefined) {
    const liste = Array.from(dosyalar ?? [])
    const dosya = liste[0]
    if (girdi.current) girdi.current.value = ''
    if (!dosya || mesgul) return
    if (toplu && liste.length > 1) return topluTani(liste)
    const not = liste.length > 1 ? t('yukleme.tekDosya', { adet: liste.length - 1 }) : ''
    durumAyarla({ tur: 'bakiyor', dosya, not })
    try {
      const tanima = await dosyaTani(mukellefId, dosya)
      durumAyarla({ tur: 'tanima', dosya, tanima, baska: false, not })
    } catch (hata) {
      durumAyarla({ tur: 'hata', dosya, hata, tanima: null })
    }
  }

  async function topluTani(liste: File[]) {
    const sonuc = await faturalariTani(mukellefId, liste, (sira, dosya) => durumAyarla({ tur: 'topluBakiyor', sira, toplam: liste.length, dosya }))
    if (sonuc.durduran != null) return durumAyarla({ tur: 'hata', dosya: liste[0]!, hata: sonuc.durduran, tanima: null })
    if (sonuc.faturalar.length > 0) return durumAyarla({ tur: 'topluHazir', faturalar: sonuc.faturalar, digerleri: sonuc.digerleri })
    // Hiç fatura yok: ilk dosyayla bildik akış; öteki dosyaların alınmadığı söylenir (sessizce düşmez)
    const ilk = sonuc.digerleri[0]!
    const not = t('toplu.faturaYok', { adet: liste.length - 1 })
    durumAyarla(ilk.tanima ? { tur: 'tanima', dosya: ilk.dosya, tanima: ilk.tanima, baska: false, not } : { tur: 'hata', dosya: ilk.dosya, hata: ilk.hata, tanima: null })
  }

  async function topluYukle(faturalar: FaturaDosyasi[]) {
    const liste = faturalar.map((f) => f.dosya)
    const ozet = await faturalariYukle(mukellefId, liste, (sira, dosya) => durumAyarla({ tur: 'topluYukleniyor', sira, toplam: liste.length, dosya }))
    durumAyarla({ tur: 'topluBitti', ozet })
    if (ozet.dosya > 0) yuklendi('efatura')
  }

  async function gonder(hedef: DosyaTuru, dosya: File): Promise<Sonuc> {
    switch (hedef) {
      case 'efatura': {
        const s = await belgeYukle(mukellefId, dosya)
        return { ton: s.hatali > 0 ? 'uyari' : 'basari', metin: t('belge.sonuc', { okunan: s.okunan, eklenen: s.eklenen, mukerrer: s.mukerrer, hatali: s.hatali, atlanan: s.atlanan }) }
      }
      case 'ekstre': {
        const s = await ekstreYukle(mukellefId, dosya)
        return { ton: 'basari', metin: t('ekstre.sonuc', { okunan: s.okunan, eklenen: s.eklenen, mukerrer: s.mukerrer, hareket_eklenen: s.hareket_eklenen, hareket_mukerrer: s.hareket_mukerrer }) }
      }
      case 'defter': {
        const s = await defterYukle(mukellefId, dosya)
        return { ton: s.tutmayan_fis > 0 ? 'uyari' : 'basari', metin: s.mukerrer ? t('defter.mukerrer') : t('defter.sonuc', { fis: s.fis, cari_hesap: s.cari_hesap, metin: s.metin, yeni_metin: s.yeni_metin }) }
      }
      case 'mizan': {
        const s = await mizanYukle(mukellefId, dosya)
        return { ton: s.tutuyor ? 'basari' : 'uyari', metin: t('mizan.yuklendi', { kayit: s.kayit_sayisi, banka: s.banka_sayisi }) }
      }
      case 'z_raporu': {
        const s = await zYukle(mukellefId, dosya)
        return { ton: 'basari', metin: t('zraporu.yuklendi', { adet: s.sayfalar ? s.sayfalar.filter((p) => p.sonuc === 'eklendi').length : 1 }) }
      }
    }
  }

  async function yukle(hedef: DosyaTuru, dosya: File, tanima: Tanima) {
    durumAyarla({ tur: 'yukleniyor', dosya, hedef })
    try {
      const sonuc = await gonder(hedef, dosya)
      durumAyarla({ tur: 'bitti', dosya, sonuc })
      yuklendi(hedef)
    } catch (hata) {
      durumAyarla({ tur: 'hata', dosya, hata, tanima })
    }
  }

  function birak(o: DragEvent) {
    o.preventDefault()
    ustundeAyarla(false)
    void tani(o.dataTransfer.files)
  }

  function cumle(tanima: Tanima): string {
    switch (tanima.tur) {
      case 'efatura': return t('yukleme.tanindi.efatura', { fatura: tanima.ozet.fatura, gelen: tanima.ozet.gelen, giden: tanima.ozet.giden })
      case 'mizan': return tanima.ozet.bitis ? t('yukleme.tanindi.mizan', { hesap: tanima.ozet.hesap, bitis: tarihYaz(tanima.ozet.bitis, dil) })
        : t('yukleme.tanindi.mizanTarihsiz', { hesap: tanima.ozet.hesap })
      case 'defter': return t('yukleme.tanindi.defter', { fis: tanima.ozet.fis, ilk: tarihYaz(tanima.ozet.ilk, dil), son: tarihYaz(tanima.ozet.son, dil) })
      case 'ekstre': return t('yukleme.tanindi.ekstre', { banka: tanima.ozet.banka, bas: tarihYaz(tanima.ozet.bas, dil), son: tarihYaz(tanima.ozet.son, dil), hareket: tanima.ozet.hareket })
      default: return tanima.sonuc === 'sor' ? t(`yukleme.sor.${tanima.neden}`) : t('yukleme.taninmadi.baslik')
    }
  }

  function ekBilgiler(tanima: Tanima): string[] {
    if (tanima.sonuc === 'sor') return []
    if (tanima.sonuc === 'taninmadi') return [t(`yukleme.taninmadi.${tanima.neden}`)]
    switch (tanima.tur) {
      case 'efatura': {
        const { ilgisiz, okunamayan, gelen, giden } = tanima.ozet
        return [ilgisiz > 0 ? (gelen + giden > 0 ? t('yukleme.ilgisiz', { ilgisiz }) : t('yukleme.hepsiIlgisiz')) : '',
          okunamayan > 0 ? t('yukleme.okunamayan', { okunamayan }) : ''].filter(Boolean)
      }
      case 'mizan': return tanima.ozet.isletme ? [t('yukleme.isletme', { ad: tanima.ozet.isletme })] : []
      case 'defter': return tanima.ozet.tutmayan > 0 ? [t('yukleme.tutmayan', { tutmayan: tanima.ozet.tutmayan })] : []
      case 'ekstre': return tanima.ozet.ekstre > 1 ? [t('yukleme.cokEkstre', { ekstre: tanima.ozet.ekstre })] : []
    }
  }

  // Tanıma sonrası düğmeler: tanındıysa "Yükle"; sorulduysa adaylar; her durumda "Başka tür seç" ve "Vazgeç"
  function dugmeler(dosya: File, tanima: Tanima, baska: boolean, not: string): ReactNode {
    const onerilen = tanima.sonuc === 'tanindi' ? [tanima.tur] : tanima.adaylar.filter((a) => acik.includes(a))
    // Türün özelliği kapalıysa (sunucu dosyanın ne olduğunu bildi ama o tür açık değil) başka tür sunulmaz: öteki uçlar da reddeder ya da
    // yanlışlıkla kabul eder (kapalı defter → mizan ucu)
    const digerleri = tanima.sonuc === 'taninmadi' && tanima.neden === 'kapali' ? []
      : baskaTurler(acik, onerilen, tanima.sonuc === 'tanindi' ? tanima.tur : null)
    return (
      <div className="mt-3 flex flex-wrap items-center gap-2">
        {tanima.sonuc === 'tanindi' && yuklenebilir(tanima, acik) && (
          <button type="button" className="dugme-ana" onClick={() => void yukle(tanima.tur, dosya, tanima)}>{t('yukleme.yukle')}</button>
        )}
        {tanima.sonuc === 'sor' && onerilen.map((a, i) => (
          <button key={a} type="button" className={i === 0 ? 'dugme-ana' : 'dugme-ikincil'} onClick={() => void yukle(a, dosya, tanima)}>
            {t('yukleme.olarakYukle', { tur: t(`yukleme.tur.${a}`) })}
          </button>
        ))}
        {digerleri.length > 0 && !baska && (
          <button type="button" className="dugme-yumusak" onClick={() => durumAyarla({ tur: 'tanima', dosya, tanima, baska: true, not })}>{t('yukleme.baskaTur')}</button>
        )}
        <button type="button" className="dugme-yumusak" onClick={() => durumAyarla({ tur: 'bos' })}>{t('yukleme.vazgec')}</button>
        {baska && (
          <div className="flex w-full flex-wrap items-center gap-2 border-t border-slate-100 pt-2">
            <span className="text-xs text-slate-500">{t('yukleme.baskaTurAciklama')}</span>
            {digerleri.map((a) => (
              <button key={a} type="button" className="dugme-ikincil px-3 py-1.5 text-[13px]" onClick={() => void yukle(a, dosya, tanima)}>
                {t('yukleme.olarakYukle', { tur: t(`yukleme.tur.${a}`) })}
              </button>
            ))}
          </div>
        )}
      </div>
    )
  }

  const dosyaAdi = (dosya: File) => <span className="kod max-w-[16rem] truncate">{dosya.name}</span>
  // Yükleme hatasında "Başka tür seç": dosya tanınmıştı, kullanıcı başka türle yeniden deneyebilir
  const hataTanimasi = durum.tur === 'hata' ? durum.tanima : null
  const sonDugmeler = (
    <>
      <button type="button" className="dugme-ikincil" onClick={() => girdi.current?.click()}>{t('yukleme.yeniDosya')}</button>
      <button type="button" className="dugme-yumusak" onClick={() => durumAyarla({ tur: 'bos' })}>{t('yukleme.kapat')}</button>
    </>
  )

  return (
    <section aria-label={t('yukleme.baslik')} onDragOver={(o) => { o.preventDefault(); if (!mesgul) ustundeAyarla(true) }}
      onDragLeave={() => ustundeAyarla(false)} onDrop={birak}
      className={`mb-5 rounded-2xl border-2 border-dashed bg-white p-4 transition-colors duration-150 ${ustunde ? 'border-vurgu bg-vurgu-yumusak' : 'border-cizgi'}`}>
      <input ref={girdi} type="file" multiple={toplu} className="hidden" aria-label={t('yukleme.sec')} onChange={(o) => void tani(o.target.files)} />
      {durum.tur === 'bos' && (
        <div className="flex flex-wrap items-center gap-3">
          <UploadCloud className="h-5 w-5 shrink-0 text-vurgu" aria-hidden="true" />
          <p className="min-w-0 flex-1 text-sm text-slate-600">{t(toplu ? 'yukleme.bosToplu' : 'yukleme.bos')}</p>
          <button type="button" className="dugme-ikincil" onClick={() => girdi.current?.click()}>{t('yukleme.sec')}</button>
        </div>
      )}
      {durum.tur === 'bakiyor' && <div className="flex items-center gap-3">{dosyaAdi(durum.dosya)}<Yukleniyor metin={t('yukleme.bakiyor')} /></div>}
      {durum.tur === 'tanima' && (
        <div>
          <div className="flex items-start gap-3">
            {durum.tanima.sonuc === 'tanindi' ? <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-basari" aria-hidden="true" />
              : durum.tanima.sonuc === 'sor' ? <CircleHelp className="mt-0.5 h-5 w-5 shrink-0 text-vurgu" aria-hidden="true" />
                : <FileWarning className="mt-0.5 h-5 w-5 shrink-0 text-uyari" aria-hidden="true" />}
            <div className="min-w-0 flex-1 text-sm">
              <p className="font-medium text-slate-900">{cumle(durum.tanima)}</p>
              {ekBilgiler(durum.tanima).map((satir) => <p key={satir} className="text-slate-600">{satir}</p>)}
              {durum.not && <p className="text-uyari">{durum.not}</p>}
              <p className="mt-1 text-xs text-slate-400">{t('yukleme.dosya')} {dosyaAdi(durum.dosya)}</p>
            </div>
          </div>
          {dugmeler(durum.dosya, durum.tanima, durum.baska, durum.not)}
        </div>
      )}
      {durum.tur === 'yukleniyor' && (
        <div className="flex items-center gap-3">{dosyaAdi(durum.dosya)}<Yukleniyor metin={t('yukleme.yukleniyor', { tur: t(`yukleme.tur.${durum.hedef}`) })} /></div>
      )}
      {(durum.tur === 'bitti' || durum.tur === 'hata') && (
        <div className="flex flex-col gap-3">
          {durum.tur === 'bitti' ? <Bildirim ton={durum.sonuc.ton}>{durum.sonuc.metin}</Bildirim> : (
            <Bildirim ton="hata">
              {t(hataAnahtari(durum.hata))}
              {durum.hata instanceof ApiHatasi && durum.hata.ayrinti && <span className="block text-xs opacity-80">{durum.hata.ayrinti}</span>}
            </Bildirim>
          )}
          <div className="flex flex-wrap gap-2">
            {hataTanimasi && (
              <button type="button" className="dugme-ikincil" onClick={() => durumAyarla({ tur: 'tanima', dosya: durum.dosya, tanima: hataTanimasi, baska: true, not: '' })}>
                {t('yukleme.baskaTur')}
              </button>
            )}
            {sonDugmeler}
          </div>
        </div>
      )}
      {(durum.tur === 'topluBakiyor' || durum.tur === 'topluYukleniyor') && (
        <div className="flex items-center gap-3">{dosyaAdi(durum.dosya)}
          <Yukleniyor metin={t(durum.tur === 'topluBakiyor' ? 'toplu.bakiyor' : 'toplu.yukleniyor', { sira: durum.sira, toplam: durum.toplam })} /></div>
      )}
      {durum.tur === 'topluHazir' && (
        <TopluTanima faturalar={durum.faturalar} digerleri={durum.digerleri} yukle={() => void topluYukle(durum.faturalar)} vazgec={() => durumAyarla({ tur: 'bos' })} />
      )}
      {durum.tur === 'topluBitti' && (
        <div className="flex flex-col gap-3">
          <TopluSonuc ozet={durum.ozet} />
          <div className="flex flex-wrap gap-2">{sonDugmeler}</div>
        </div>
      )}
    </section>
  )
}
