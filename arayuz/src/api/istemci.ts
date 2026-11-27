/**
 * Sunucuya giden TEK kapı. Bütün istekler buradan geçer (doğrudan fetch yazılmaz — Sofkar ve Parity dersi).
 * Hata her zaman ApiHatasi olarak döner; ekran `kod`a göre sözlükten mesaj seçer (hataMesaji.ts).
 * Sunucu her hatada {kod, mesaj, ...ek} döner; kodsuz 5xx = arada bir vekil/ağ sorunu → "ulaşılamadı".
 * Dosya yüklemeleri ham bayt olarak gider (`hamGovde`, Content-Type application/octet-stream); çok parçalı form yok. Dosyanın adı
 * `dosyaAdi` ile verilir, `X-Dosya-Adi` başlığında yüzde kodlamasıyla gider (T-46: tarayıcı başlıkta ı, İ, ş, ğ taşıyamaz).
 * Oturum: çerez HttpOnly, tarayıcı kendisi taşır (credentials same-origin). Sunucu bir istekte 401 oturum_yok derse kayıtlı
 * dinleyicilere haber verilir (oturum sağlayıcısı giriş sayfasına döndürür); girişin kendi 401'i (giris_hatali) bu sayılmaz.
 */

/** Sunucumuzdan gelmeyen cevap (ağ yok, vekil hatası, zaman aşımı). */
export const ULASILAMADI = 'sunucuya_ulasilamadi'
/** Başarılı görünen ama biçimi beklenmeyen cevap (JSON değil, bozuk JSON). */
export const BEKLENMEYEN = 'beklenmeyen_cevap'
/** Sunucunun "oturum yok" kodu; yalnız bu kod oturumu düşürür. */
export const OTURUM_YOK = 'oturum_yok'
/** Arayüzün kendini tanıttığı başlık; durum değiştiren istekleri sunucu bununla ister (istek_korumasi.py). */
export const KAYNAK_BASLIGI = 'X-Istek-Kaynagi'
export const KAYNAK_DEGERI = 'constat-arayuz'
/** Yüklenen dosyanın adının başlığı; değer yüzde kodlamasıyla (sunucu çözer: arka-uc/uygulama/dosya_adi.py) */
export const DOSYA_BASLIGI = 'X-Dosya-Adi'

export class ApiHatasi extends Error {
  readonly durum: number
  readonly kod: string
  readonly ayrinti: string
  /** Sunucunun işaret ettiği alan (ör. "vkn"); form o alanın altında gösterir */
  readonly alan: string
  /** Sunucunun gövdeye eklediği öteki alanlar (ör. kalan_dk, neden) */
  readonly ek: Record<string, unknown>

  constructor(durum: number, kod: string, ayrinti = '', alan = '', ek: Record<string, unknown> = {}) {
    super(`${durum} ${kod}`)
    this.name = 'ApiHatasi'
    this.durum = durum
    this.kod = kod
    this.ayrinti = ayrinti
    this.alan = alan
    this.ek = ek
  }
}

type OturumDinleyici = () => void
const oturumDinleyicileri = new Set<OturumDinleyici>()

/** T-31: sunucu bir istekte 403 sozlesme_kabul_edilmedi derse (sözleşme bu girişte kabul edilmedi ya da metin değişti) kapı açılır. */
export const SOZLESME_YOK = 'sozlesme_kabul_edilmedi'
const sozlesmeDinleyicileri = new Set<OturumDinleyici>()

export function sozlesmeGerekincDinle(dinleyici: OturumDinleyici): () => void {
  sozlesmeDinleyicileri.add(dinleyici)
  return () => {
    sozlesmeDinleyicileri.delete(dinleyici)
  }
}

/** T-31 2. parça: sunucu bir istekte 403 lisans_gecersiz derse (lisans bitti, saat geri alındı…) lisans kapısı açılır; neden dinleyiciye gider. */
export const LISANS_YOK = 'lisans_gecersiz'
type LisansDinleyici = (neden: string) => void
const lisansDinleyicileri = new Set<LisansDinleyici>()

export function lisansGecersizseDinle(dinleyici: LisansDinleyici): () => void {
  lisansDinleyicileri.add(dinleyici)
  return () => {
    lisansDinleyicileri.delete(dinleyici)
  }
}

function hatayiYay(hata: ApiHatasi): void {
  if (hata.durum === 401 && hata.kod === OTURUM_YOK) for (const dinleyici of oturumDinleyicileri) dinleyici()
  if (hata.durum === 403 && hata.kod === SOZLESME_YOK) for (const dinleyici of sozlesmeDinleyicileri) dinleyici()
  if (hata.durum === 403 && hata.kod === LISANS_YOK) for (const dinleyici of lisansDinleyicileri) dinleyici(String(hata.ek.neden ?? ''))
}

/** Oturum düşünce (sunucu 401 oturum_yok dedi) çağrılır; dönen fonksiyon kaydı siler. */
export function oturumDustuguneDinle(dinleyici: OturumDinleyici): () => void {
  oturumDinleyicileri.add(dinleyici)
  return () => {
    oturumDinleyicileri.delete(dinleyici)
  }
}

type Yontem = 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'

interface Secenek {
  yontem?: Yontem
  /** JSON olarak gönderilir */
  govde?: unknown
  /** Dosya gibi ham bayt (JSON'a çevrilmez; Content-Type application/octet-stream) */
  hamGovde?: Blob | ArrayBuffer
  /** Ek başlıklar */
  basliklar?: Record<string, string>
  /** Yüklenen dosyanın adı (T-46): DOSYA_BASLIGI'nda yüzde kodlamasıyla gider. 🔴 Tarayıcı istek başlığında ISO-8859-1 dışı harf
   * (ı, İ, ş, ğ) taşıyamaz: ad ham yazılırsa fetch isteği hiç göndermez, ekran "Sunucuya ulaşılamadı" der (Tuğçe'nin "MİZAN …" dosyası). */
  dosyaAdi?: string
  zamanAsimiMs?: number
}

function kodOku(govde: unknown): string | null {
  if (govde && typeof govde === 'object' && 'kod' in govde && typeof govde.kod === 'string') return govde.kod
  return null
}

async function gonder(yol: string, ayar: RequestInit, zamanAsimiMs: number): Promise<Response> {
  try {
    return await fetch(yol, {
      ...ayar,
      credentials: 'same-origin',
      // Cevap gelmeyen istek açılış ekranını sonsuza dek bekletmesin (HUAYSI dersi)
      signal: typeof AbortSignal.timeout === 'function' ? AbortSignal.timeout(zamanAsimiMs) : undefined,
    })
  } catch (hata) {
    throw new ApiHatasi(0, ULASILAMADI, hata instanceof Error ? hata.message : String(hata))
  }
}

async function hataCevabi(yanit: Response): Promise<ApiHatasi> {
  const jsonMu = (yanit.headers.get('content-type') ?? '').includes('application/json')
  const govde: unknown = jsonMu ? await yanit.json().catch(() => null) : null
  const kod = kodOku(govde) ?? (yanit.status >= 500 ? ULASILAMADI : 'bilinmeyen')
  const nesne: Record<string, unknown> = govde && typeof govde === 'object' ? (govde as Record<string, unknown>) : {}
  const { mesaj, alan, kod: _kod, ...ek } = nesne
  return new ApiHatasi(yanit.status, kod, typeof mesaj === 'string' ? mesaj : '', typeof alan === 'string' ? alan : '', ek)
}

/** JSON isteği: başarılıysa gövdeyi verir; aksi hâlde ApiHatasi fırlatır. */
export async function istek<T>(yol: string, secenek: Secenek = {}): Promise<T> {
  const { yontem = 'GET', govde, hamGovde, dosyaAdi, basliklar: ek, zamanAsimiMs = 30_000 } = secenek
  const basliklar: Record<string, string> = { Accept: 'application/json', ...ek, [KAYNAK_BASLIGI]: KAYNAK_DEGERI }
  if (dosyaAdi !== undefined) basliklar[DOSYA_BASLIGI] = encodeURIComponent(dosyaAdi)
  const ayar: RequestInit = { method: yontem, headers: basliklar }
  if (hamGovde !== undefined) {
    basliklar['Content-Type'] = 'application/octet-stream'
    ayar.body = hamGovde
  } else if (govde !== undefined) {
    basliklar['Content-Type'] = 'application/json'
    ayar.body = JSON.stringify(govde)
  }
  const yanit = await gonder(yol, ayar, zamanAsimiMs)
  if (!yanit.ok) {
    const hata = await hataCevabi(yanit)
    hatayiYay(hata)
    throw hata
  }
  try {
    return (await yanit.json()) as T
  } catch (hata) {
    throw new ApiHatasi(yanit.status, BEKLENMEYEN, hata instanceof Error ? hata.message : String(hata))
  }
}

/** Dosya indirme (T-8 Luca aktarım dosyası): aynı kapı, aynı hata ve oturum düşme kuralları; gövde Blob. */
export async function dosyaIndir(yol: string, zamanAsimiMs = 60_000): Promise<Blob> {
  const yanit = await gonder(yol, { method: 'GET', headers: { [KAYNAK_BASLIGI]: KAYNAK_DEGERI } }, zamanAsimiMs)
  if (!yanit.ok) {
    const hata = await hataCevabi(yanit)
    hatayiYay(hata)
    throw hata
  }
  return yanit.blob()
}

/** Sorgu dizgisiyle adres: adres('/api/nace', { ara: 'tavuk' }) → '/api/nace?ara=tavuk' */
export function adres(yol: string, sorgu?: Record<string, string | number | boolean>): string {
  if (!sorgu || Object.keys(sorgu).length === 0) return yol
  return `${yol}?${new URLSearchParams(Object.entries(sorgu).map(([a, d]) => [a, String(d)])).toString()}`
}
