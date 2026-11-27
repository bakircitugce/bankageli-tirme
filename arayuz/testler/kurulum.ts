/**
 * Test ortamı — jest-dom eşleştiricileri; her testten sonra ekran, tarayıcı deposu ve sahte fetch temizlenir.
 * Tarayıcı adresi de köke döner (BrowserRouter testleri birbirinin sayfasında başlamasın).
 * Kırılırsa: testler birbirinin durumunu görür (bir testin dil seçimi ya da sayfası ötekine geçer).
 */
import '@testing-library/jest-dom/vitest'
import { cleanup, configure } from '@testing-library/react'
import { afterEach, vi } from 'vitest'

configure({ asyncUtilTimeout: 5_000 })

afterEach(() => {
  cleanup()
  localStorage.clear()
  window.history.replaceState(null, '', '/')
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
})
