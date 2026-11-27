/**
 * Oturum bağlamı — kim girmiş, büro hangisi. Açılışta sunucuya sorulur (GET /api/oturum): bakılıyor → var / yok.
 * Sunucu herhangi bir istekte 401 oturum_yok derse (süre doldu, hesap kapatıldı) oturum düşer: ekran giriş sayfasına
 * döner ve nedenini söyler (istemci.ts yalnız bu kodu yayar; girişin yanlış şifre 401'i yaymaz).
 * Çıkış sunucuda başarısız olursa oturum düşürülmez — ekranda "çıktım" sanılıp sunucuda açık oturum kalmasın (fail-closed).
 * Testler `baslangic` ile hazır oturum verebilir; o zaman sunucuya sorulmaz.
 * T-31: sunucu 403 sozlesme_kabul_edilmedi derse oturumda "sözleşme gerekli" işaretlenir (Korumali kapıyı çizer); kabul edilince kalkar.
 * T-31 2. parça: sunucu 403 lisans_gecersiz derse oturumun lisansı "geçersiz" olur (Korumali lisans kapısını çizer); anahtar kaydedilince
 * oturum sunucudan yeniden alınır (oturumuTazele: lisansın ve sözleşmenin güncel hâli tek kaynaktan).
 */
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react'
import { ApiHatasi, lisansGecersizseDinle, oturumDustuguneDinle, sozlesmeGerekincDinle } from '../api/istemci'
import { cikisYap, girisYap, oturumAl, type Oturum } from '../api/oturum'

export type OturumDurumu =
  | { tur: 'bakiliyor' }
  | { tur: 'yok'; neden: 'giris_yok' | 'dustu' | 'cikis'; hata?: unknown }
  | { tur: 'var'; kullanici: Oturum }

interface OturumBaglami {
  durum: OturumDurumu
  /** Kısa yol: oturum varsa kullanıcı, yoksa null */
  kullanici: Oturum | null
  /** Başarısızsa ApiHatasi fırlatır (giris_hatali, hesap_kilitli…) */
  giris: (kullaniciAdi: string, sifre: string) => Promise<void>
  cikis: () => Promise<void>
  /** Açılış kontrolünü yineler (sunucuya ulaşılamadıysa "yeniden dene") */
  yenidenBak: () => void
  /** T-31: sözleşme bu girişte kabul edildi; kapı kalkar */
  sozlesmeKabulEdildi: () => void
  /** T-31 2. parça: oturumu bekleme ekranı göstermeden sunucudan yeniden alır (lisans kaydedildikten sonra) */
  oturumuTazele: () => Promise<void>
}

const Baglam = createContext<OturumBaglami | null>(null)

export function OturumSaglayici({ children, baslangic }: { children: ReactNode; baslangic?: Oturum }) {
  const [durum, durumAyarla] = useState<OturumDurumu>(() => (baslangic ? { tur: 'var', kullanici: baslangic } : { tur: 'bakiliyor' }))

  const sor = useCallback(() => {
    oturumAl().then(
      (kullanici) => durumAyarla({ tur: 'var', kullanici }),
      // 401 = kimse girmemiş (olağan); başka hata (sunucu kapalı) giriş sayfasında söylenir
      (hata: unknown) => durumAyarla({ tur: 'yok', neden: 'giris_yok', hata: hata instanceof ApiHatasi && hata.durum === 401 ? undefined : hata }),
    )
  }, [])

  const yenidenBak = useCallback(() => {
    durumAyarla({ tur: 'bakiliyor' })
    sor()
  }, [sor])

  useEffect(() => {
    if (!baslangic) sor()
  }, [baslangic, sor])

  useEffect(() => oturumDustuguneDinle(() => durumAyarla((d) => (d.tur === 'var' ? { tur: 'yok', neden: 'dustu' } : d))), [])
  useEffect(() => sozlesmeGerekincDinle(() => durumAyarla((d) => (d.tur === 'var' ? { tur: 'var', kullanici: { ...d.kullanici, sozlesme: { gerekli: true } } } : d))), [])
  useEffect(() => lisansGecersizseDinle((neden) => durumAyarla((d) => (d.tur === 'var'
    ? { tur: 'var', kullanici: { ...d.kullanici, lisans: { gecerli: false, neden: neden || null, kalan_gun: null, uyari: false } } }
    : d))), [])

  const oturumuTazele = useCallback(async () => {
    const kullanici = await oturumAl()
    durumAyarla({ tur: 'var', kullanici })
  }, [])

  const sozlesmeKabulEdildi = useCallback(() => {
    durumAyarla((d) => (d.tur === 'var' ? { tur: 'var', kullanici: { ...d.kullanici, sozlesme: { gerekli: false } } } : d))
  }, [])

  const giris = useCallback(async (kullaniciAdi: string, sifre: string) => {
    const kullanici = await girisYap(kullaniciAdi, sifre)
    durumAyarla({ tur: 'var', kullanici })
  }, [])

  const cikis = useCallback(async () => {
    await cikisYap()
    durumAyarla({ tur: 'yok', neden: 'cikis' })
  }, [])

  const deger = useMemo<OturumBaglami>(
    () => ({ durum, kullanici: durum.tur === 'var' ? durum.kullanici : null, giris, cikis, yenidenBak, sozlesmeKabulEdildi, oturumuTazele }),
    [durum, giris, cikis, yenidenBak, sozlesmeKabulEdildi, oturumuTazele],
  )
  return <Baglam.Provider value={deger}>{children}</Baglam.Provider>
}

export function useOturum(): OturumBaglami {
  const baglam = useContext(Baglam)
  if (!baglam) throw new Error('useOturum OturumSaglayici içinde kullanılmalı')
  return baglam
}
