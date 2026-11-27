/**
 * Dil bağlamı — seçili dil ve çeviri fonksiyonu. Varsayılan Türkçe; seçim tarayıcı deposunda kalır (yalnız kolaylık;
 * okunamazsa Türkçe). Ekranlar `useCeviri()` ile t('bolum.alan') kullanır; sözlük dışı yazı ekrana girmez.
 */
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from 'react'
import { cevir, DILLER, sozlukler, type Anahtar, type Dil } from './ceviri'

interface DilBaglami {
  dil: Dil
  dilDegistir: (dil: Dil) => void
  t: (anahtar: Anahtar, degerler?: Record<string, string | number>) => string
}

const Baglam = createContext<DilBaglami | null>(null)
const DEPO_ANAHTARI = 'constat.dil'

function kayitliDil(): Dil {
  try {
    const kayit = localStorage.getItem(DEPO_ANAHTARI)
    return DILLER.includes(kayit as Dil) ? (kayit as Dil) : 'tr'
  } catch {
    return 'tr'
  }
}

export function DilSaglayici({ children }: { children: ReactNode }) {
  const [dil, dilAyarla] = useState<Dil>(kayitliDil)
  const dilDegistir = useCallback((yeni: Dil) => {
    dilAyarla(yeni)
    try {
      localStorage.setItem(DEPO_ANAHTARI, yeni)
    } catch {
      /* depo kapalıysa seçim yalnız bu oturumda kalır */
    }
  }, [])
  const deger = useMemo<DilBaglami>(
    () => ({ dil, dilDegistir, t: (anahtar, degerler) => cevir(sozlukler[dil], anahtar, degerler) }),
    [dil, dilDegistir],
  )
  return <Baglam.Provider value={deger}>{children}</Baglam.Provider>
}

export function useCeviri(): DilBaglami {
  const baglam = useContext(Baglam)
  if (!baglam) throw new Error('useCeviri DilSaglayici içinde kullanılmalı')
  return baglam
}
