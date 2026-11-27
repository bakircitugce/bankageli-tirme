/**
 * Bulgu listesi: seviyeye göre gruplar (hata, uyarı, bilgi sırası), beşten uzun grup katlanır ve düğmeyle açılır, kısa grup
 * katlanmaz. Kırılırsa: 27 "sırada boşluk" bilgisi önemli bulguları boğar ya da düğme bulguları hiç göstermez.
 */
import { screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { Bulgu } from '../src/api/mukellefler'
import BulguListesi from '../src/bilesenler/mukellef/BulguListesi'
import { sayfaCiz } from './yardimci'

const bilgi = (i: number): Bulgu => ({ kod: 'numaralandirma_bosluk', seviye: 'bilgi', hesap: `120.${String(i).padStart(2, '0')}`, aciklama: '', ayrinti: {} })
const HATA: Bulgu = { kod: 'mizan_tutmuyor', seviye: 'hata', hesap: null, aciklama: '', ayrinti: {} }
const UYARI: Bulgu = { kod: 'iban_maskeli', seviye: 'uyari', hesap: '102.01.006', aciklama: '', ayrinti: {} }

describe('bulgu listesi', () => {
  it('gruplar hata → uyarı → bilgi sırasında, uzun grup katlanır ve açılır', async () => {
    const bulgular = [...Array.from({ length: 8 }, (_, i) => bilgi(i)), UYARI, HATA]
    sayfaCiz(<BulguListesi bulgular={bulgular} />)
    const basliklar = screen.getAllByText(/^(Hata|Uyarı|Bilgi)$/).map((e) => e.textContent)
    expect(basliklar).toEqual(['Hata', 'Uyarı', 'Bilgi'])
    expect(screen.getByText('Borç ve alacak toplamları eşit değil')).toBeInTheDocument()
    expect(screen.getAllByText(/altında sırada boşluk var/)).toHaveLength(5)
    const dugme = screen.getByRole('button', { name: '3 tane daha göster' })
    await userEvent.click(dugme)
    expect(screen.getAllByText(/altında sırada boşluk var/)).toHaveLength(8)
    await userEvent.click(screen.getByRole('button', { name: 'Daha az göster' }))
    expect(screen.getAllByText(/altında sırada boşluk var/)).toHaveLength(5)
  })

  it('kısa grup katlanmaz, boş liste "bulunmadı" der', () => {
    const { unmount } = sayfaCiz(<BulguListesi bulgular={[bilgi(1), bilgi(2)]} />)
    expect(within(screen.getByRole('list')).getAllByRole('listitem')).toHaveLength(2)
    expect(screen.queryByRole('button')).not.toBeInTheDocument()
    unmount()
    sayfaCiz(<BulguListesi bulgular={[]} />)
    expect(screen.getByText('Tutarsızlık bulunmadı.')).toBeInTheDocument()
  })
})
