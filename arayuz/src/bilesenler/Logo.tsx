/**
 * Constat işareti — defter satırlarını andıran üç çizgi ve denge noktası; ray, giriş sayfası ve favicon aynı çizimi kullanır.
 * Gradyan kimliği örnek başına üretilir (useId): aynı sayfada iki işaret varken ilki gizli bir dalda kalırsa ötekinin dolgusu kaybolur.
 */
import { useId } from 'react'

export function LogoIsareti({ className = 'h-8 w-8' }: { className?: string }) {
  const kimlik = useId()
  const gradyan = `constat-isaret-${kimlik.replace(/:/g, '')}`
  return (
    <svg viewBox="0 0 32 32" className={className} aria-hidden="true">
      <defs>
        <linearGradient id={gradyan} x1="0" y1="0" x2="32" y2="32" gradientUnits="userSpaceOnUse">
          <stop stopColor="#4f7dff" />
          <stop offset="1" stopColor="#2a56cc" />
        </linearGradient>
      </defs>
      <rect width="32" height="32" rx="9" fill={`url(#${gradyan})`} />
      <path d="M9 11h14M9 16h9M9 21h14" stroke="#fff" strokeWidth="2.5" strokeLinecap="round" />
      <circle cx="22.5" cy="16" r="2" fill="#fff" />
    </svg>
  )
}
