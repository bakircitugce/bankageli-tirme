/**
 * Açılış sözleşmesi (T-31, K-52): oturumda "sözleşme gerekli" ise korumalı alanın yerine kapı çizilir, metin sunucudan; kutu işaretlenmeden
 * "Kabul et" kapalı; kabulle sunucuya bu sürüm gider ve sayfa açılır; "Kabul etmiyorum, çık" oturumu kapatır; sözleşme bu arada
 * değiştiyse güncel metin yeniden alınır ve kutu boşalır; herhangi bir istekte sunucu 403 sozlesme_kabul_edilmedi derse kapı açılır;
 * gerekli değilse kapı yok.
 * Kırılırsa: kullanıcı sözleşmeyi görmeden ya da kabul etmeden programı kullanır, ya da kabul eden kullanıcı kapıda takılır.
 */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Route, Routes } from 'react-router'
import { describe, expect, it } from 'vitest'
import { istek } from '../src/api/istemci'
import Korumali from '../src/oturum/Korumali'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const GEREKLI = { ...YONETICI_OTURUMU, sozlesme: { gerekli: true } }
const METIN = { surum: 'taslak-1', metin: 'CONSTAT KULLANIM SÖZLEŞMESİ\n\n3. Yasaklar. Kopyalanamaz.', ozet: 'abc', kabul_edildi: false }
const alan = (
  <Routes>
    <Route element={<Korumali />}>
      <Route path="/" element={<p>Bugün sayfası</p>} />
    </Route>
  </Routes>
)

describe('açılış sözleşmesi', () => {
  it('kutu işaretlenmeden kabul edilmez; kabulle sayfa açılır', async () => {
    let kabul: unknown = null
    sahteFetch([{ yol: '/api/sozlesme/kabul', yontem: 'POST', govde: (init: RequestInit | undefined) => { kabul = JSON.parse(String(init?.body)); return { kabul: true, surum: 'taslak-1' } } },
      { yol: '/api/sozlesme', govde: METIN }])
    oturumluCiz(alan, GEREKLI)
    expect(await screen.findByText(/3\. Yasaklar\. Kopyalanamaz\./)).toBeInTheDocument()
    expect(screen.queryByText('Bugün sayfası')).not.toBeInTheDocument()
    const dugme = screen.getByRole('button', { name: 'Kabul et ve devam et' })
    expect(dugme).toBeDisabled()
    await userEvent.click(screen.getByLabelText('Okudum, anladım, kabul ediyorum'))
    await userEvent.click(dugme)
    expect(await screen.findByText('Bugün sayfası')).toBeInTheDocument()
    expect(kabul).toEqual({ surum: 'taslak-1', okudum: true })
  })

  it('kabul etmeyen çıkar; sözleşme değiştiyse güncel metin gelir', async () => {
    let cikis = false
    let surum = 'taslak-1'
    sahteFetch([{ yol: '/api/oturum/cikis', yontem: 'POST', govde: () => { cikis = true; return { cikis: true } } },
      { yol: '/api/sozlesme/kabul', yontem: 'POST', durum: 409, govde: () => { surum = 'taslak-2'; return { kod: 'sozlesme_degisti', mesaj: '' } } },
      { yol: '/api/sozlesme', govde: () => ({ ...METIN, surum, metin: `Sürüm ${surum}` }) }])
    oturumluCiz(alan, GEREKLI)
    await screen.findByText('Sürüm taslak-1')
    await userEvent.click(screen.getByLabelText('Okudum, anladım, kabul ediyorum'))
    await userEvent.click(screen.getByRole('button', { name: 'Kabul et ve devam et' }))
    expect(await screen.findByText('Sürüm taslak-2')).toBeInTheDocument()
    expect(screen.getByText('Sözleşme değişti; güncel metni okuyup yeniden kabul edin.')).toBeInTheDocument()
    expect(screen.getByLabelText('Okudum, anladım, kabul ediyorum')).not.toBeChecked()
    await userEvent.click(screen.getByRole('button', { name: 'Kabul etmiyorum, çık' }))
    expect(cikis).toBe(true)
  })

  it('gerekli değilse kapı yok; bir istek 403 sozlesme_kabul_edilmedi derse kapı açılır', async () => {
    sahteFetch([{ yol: '/api/mukellefler', durum: 403, govde: { kod: 'sozlesme_kabul_edilmedi', mesaj: '' } }, { yol: '/api/sozlesme', govde: METIN }])
    oturumluCiz(alan, YONETICI_OTURUMU)
    expect(screen.getByText('Bugün sayfası')).toBeInTheDocument()
    await istek('/api/mukellefler').catch(() => undefined)
    expect(await screen.findByText('Kullanım sözleşmesi')).toBeInTheDocument()
    expect(screen.queryByText('Bugün sayfası')).not.toBeInTheDocument()
  })
})
