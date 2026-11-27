/** Sayfa sarıcı — içerik genişliği ve yumuşak giriş (200 ms, opaklık + 6 px). Her sayfa bununla başlar. */
import { motion } from 'framer-motion'
import type { ReactNode } from 'react'

export default function Sayfa({ genislik = 'max-w-5xl', children }: { genislik?: string; children: ReactNode }) {
  return (
    <motion.div initial={{ opacity: 0, y: 6 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.2, ease: 'easeOut' }} className={`mx-auto ${genislik}`}>
      {children}
    </motion.div>
  )
}
