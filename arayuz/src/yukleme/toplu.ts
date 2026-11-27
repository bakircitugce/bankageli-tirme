/**
 * Toplu fatura yükleme (T-50, K-83) — saf kurallar ve sıralı çalıştırıcılar; ekran (Belgeler'in "Belge yükle"si ve üstteki yükleme kutusu)
 * bunları çağırır, testler doğrudan sınar. Dosyalar SIRAYLA gider: aynı fatura iki dosyadaysa ikincisi "zaten vardı" sayılır, yeni cari
 * kodları çakışmaz. Her dosya faturanın kendi ucuna (belgeYukle) gider ve orada denetlenir; sonuçlar tek özette toplanır.
 * Dosyaya özgü ret (okunamadı, bu mükellefin değil, paket bozuk, çok büyük, boş: 400 / 413) özete adıyla yazılır, sıradakine geçilir;
 * dosyadan bağımsız hata (oturum, lisans, sunucuya ulaşılamadı, beklenmeyen hata) yüklemeyi durdurur, kalan dosyalar adlarıyla
 * "yüklenmedi" diye söylenir — hiçbir dosya sessizce düşmez. Üst kutuda önce her dosyaya bakılır (faturalariTani; sunucu kaydetmez).
 */
import { belgeYukle, type YuklemeSonucu } from '../api/belgeler'
import { ApiHatasi } from '../api/istemci'
import { dosyaTani, type EfaturaTanimasi, type Tanima } from '../api/yukleme'

export interface Sorun { dosya: string; kod: string; mesaj: string }

export interface TopluOzet {
  /** yüklenmesi denenen dosya (durduysa durana kadar) */
  dosya: number
  /** okunan fatura (bu mükellefin olmayanlar dahil) */
  okunan: number
  eklenen: number
  mukerrer: number
  /** bu mükellefin olmayan fatura: eklenmez */
  ilgisiz: number
  /** okunamayan dosya (paketlerin içindekiler dahil) */
  okunamayan: number
  /** paketlerde XML olmayan dosya: atlanır */
  atlanan: number
  /** bu mükellefin olmayan ve okunamayanlar, dosya adlarıyla (paketin içindekiler "paket.zip › ad") */
  sorunlar: Sorun[]
  atlananlar: string[]
  /** yükleme durduysa denenmeyen dosyalar (durduran dosya dahil) */
  yuklenmeyen: string[]
  /** yüklemeyi durduran hata; durmadıysa null */
  durduran: unknown
}

export const bosOzet = (): TopluOzet => ({
  dosya: 0, okunan: 0, eklenen: 0, mukerrer: 0, ilgisiz: 0, okunamayan: 0, atlanan: 0, sorunlar: [], atlananlar: [], yuklenmeyen: [], durduran: null,
})

const ILGISIZ = 'ilgisiz_belge'

/** Dosyaya özgü ret mi (özete yazılır, sıradakine geçilir)? Değilse hata yüklemeyi durdurur. */
export function dosyayaOzgu(hata: unknown): hata is ApiHatasi {
  return hata instanceof ApiHatasi && (hata.durum === 400 || hata.durum === 413)
}

/** Paketin içindeki dosya hangi paketten: "paket.zip › f1.xml"; tek dosyada yalnız adı */
function icAdi(dis: string, ic: string): string {
  return ic && ic !== dis && /\.zip$/i.test(dis) ? `${dis} › ${ic}` : dis
}

/** Bir dosyanın sunucu sonucunu özete katar (yeni özet döner) */
export function ekle(ozet: TopluOzet, dosya: string, s: YuklemeSonucu): TopluOzet {
  const ilgisiz = s.hatalar.filter((h) => h.kod === ILGISIZ).length
  return {
    ...ozet,
    dosya: ozet.dosya + 1,
    okunan: ozet.okunan + s.okunan,
    eklenen: ozet.eklenen + s.eklenen,
    mukerrer: ozet.mukerrer + s.mukerrer,
    ilgisiz: ozet.ilgisiz + ilgisiz,
    okunamayan: ozet.okunamayan + s.hatalar.length - ilgisiz,
    atlanan: ozet.atlanan + s.atlanan,
    sorunlar: [...ozet.sorunlar, ...s.hatalar.map((h) => ({ dosya: icAdi(dosya, h.dosya), kod: h.kod, mesaj: h.mesaj }))],
    atlananlar: [...ozet.atlananlar, ...s.atlananlar.map((a) => icAdi(dosya, a))],
  }
}

/** Dosyaya özgü reddi özete katar: tek dosyanın faturası bu mükellefin değil (okundu) ya da dosya okunamadı */
export function reddet(ozet: TopluOzet, dosya: string, hata: ApiHatasi): TopluOzet {
  const ilgisiz = hata.kod === ILGISIZ ? 1 : 0
  return {
    ...ozet,
    dosya: ozet.dosya + 1,
    okunan: ozet.okunan + ilgisiz,
    ilgisiz: ozet.ilgisiz + ilgisiz,
    okunamayan: ozet.okunamayan + 1 - ilgisiz,
    sorunlar: [...ozet.sorunlar, { dosya, kod: hata.kod, mesaj: hata.ayrinti }],
  }
}

export function ozetTonu(o: TopluOzet): 'basari' | 'uyari' | 'hata' {
  if (o.durduran != null) return 'hata'
  return o.sorunlar.length > 0 ? 'uyari' : 'basari'
}

/** Faturaları sırayla yükler; ilerle(sıra, dosya) her dosyadan önce çağrılır */
export async function faturalariYukle(mukellefId: string, dosyalar: File[], ilerle: (sira: number, dosya: File) => void): Promise<TopluOzet> {
  let ozet = bosOzet()
  for (const [i, dosya] of dosyalar.entries()) {
    ilerle(i + 1, dosya)
    try {
      ozet = ekle(ozet, dosya.name, await belgeYukle(mukellefId, dosya))
    } catch (hata) {
      if (!dosyayaOzgu(hata)) return { ...ozet, durduran: hata, yuklenmeyen: dosyalar.slice(i).map((d) => d.name) }
      ozet = reddet(ozet, dosya.name, hata)
    }
  }
  return ozet
}

export interface FaturaDosyasi { dosya: File; ozet: EfaturaTanimasi }
/** Fatura olmayan dosya: tanındığı tür (ya da soruldu / tanınmadı) ya da bakılamadıysa dosyaya özgü hata */
export interface DigerDosya { dosya: File; tanima: Tanima | null; hata: ApiHatasi | null }
export interface TopluTanima { faturalar: FaturaDosyasi[]; digerleri: DigerDosya[]; durduran: unknown }

/** Üst kutu: her dosyaya sırayla bakılır (sunucu kaydetmez); faturalar ve ötekiler ayrılır */
export async function faturalariTani(mukellefId: string, dosyalar: File[], ilerle: (sira: number, dosya: File) => void): Promise<TopluTanima> {
  const sonuc: TopluTanima = { faturalar: [], digerleri: [], durduran: null }
  for (const [i, dosya] of dosyalar.entries()) {
    ilerle(i + 1, dosya)
    try {
      const tanima = await dosyaTani(mukellefId, dosya)
      if (tanima.sonuc === 'tanindi' && tanima.tur === 'efatura') sonuc.faturalar.push({ dosya, ozet: tanima.ozet })
      else sonuc.digerleri.push({ dosya, tanima, hata: null })
    } catch (hata) {
      if (!dosyayaOzgu(hata)) return { ...sonuc, durduran: hata }
      sonuc.digerleri.push({ dosya, tanima: null, hata })
    }
  }
  return sonuc
}

/** Tanınan faturaların toplamı (cümle: "{dosya} dosyada {fatura} fatura ({gelen} alış, {giden} satış)") */
export function tanimaToplami(faturalar: FaturaDosyasi[]): EfaturaTanimasi {
  return faturalar.reduce((t, { ozet: o }) => ({ fatura: t.fatura + o.fatura, gelen: t.gelen + o.gelen, giden: t.giden + o.giden,
    ilgisiz: t.ilgisiz + o.ilgisiz, okunamayan: t.okunamayan + o.okunamayan }), { fatura: 0, gelen: 0, giden: 0, ilgisiz: 0, okunamayan: 0 })
}
