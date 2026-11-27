import { readFileSync } from 'node:fs'
import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

const paket = JSON.parse(readFileSync(new URL('./package.json', import.meta.url), 'utf8')) as { version: string; author: string }
// T-31 (3) yazılı koruma: telif satırı ekranda (sözlükte genel.telif, sahip __SAHIP__) ve paketlenmiş her betik dosyasının başında.
// 🔴 postBanner: not sıkıştırmadan SONRA eklenir — banner ile verilince sıkıştırıcı yorumu siliyordu (derlemede görüldü, dosyada yoktu).
// Sahibin adı tek yerde: package.json "author"; depo kökündeki LICENSE ile aynı olduğunu testler/Telif.test.tsx denetler.
const TELIF = `/*! Constat · © 2026 ${paket.author} · Tüm hakları saklıdır / All rights reserved · izinsiz kopyalanamaz, değiştirilemez, dağıtılamaz */`

export default defineConfig({
  plugins: [react(), tailwindcss()],
  define: { __SURUM__: JSON.stringify(paket.version), __SAHIP__: JSON.stringify(paket.author) },
  build: { rolldownOptions: { output: { postBanner: TELIF } } },
  server: {
    port: 5190,
    strictPort: true,
    // Arka uç geliştirmede 8190'da (ekran 5190 ile eş). 8000 bu makinede başka projenin, 8180 Parity'nin.
    // İkinci bir arka uç (ör. yeni kodla 8191) denenecekse ARKA_UC_ADRESI ortam değişkeniyle değiştirilir.
    proxy: { '/api': process.env.ARKA_UC_ADRESI ?? 'http://127.0.0.1:8190' },
  },
  test: {
    testTimeout: 15_000,
    environment: 'jsdom',
    setupFiles: ['./testler/kurulum.ts'],
    include: ['testler/**/*.test.{ts,tsx}'],
    css: false,
  },
})
