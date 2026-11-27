/**
 * Hesabım: bilgiler oturumdan, şifre değiştirme formu (tekrar tutmazsa sunucuya gitmez; mevcut şifre yanlışsa alanın altında;
 * başarıda kapatılan oturum sayısı). Kırılırsa: yanlış tekrarla şifre değişir ya da hata ham görünür.
 */
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Hesabim from '../src/sayfalar/Hesabim'
import { oturumluCiz, sahteFetch } from './yardimci'

async function doldur(mevcut: string, yeni: string, tekrar: string) {
  await userEvent.type(screen.getByLabelText('Mevcut şifre'), mevcut)
  await userEvent.type(screen.getByLabelText('Yeni şifre'), yeni)
  await userEvent.type(screen.getByLabelText('Yeni şifre (tekrar)'), tekrar)
  await userEvent.click(screen.getByRole('button', { name: 'Değiştir' }))
}

describe('hesabım', () => {
  it('bilgileri oturumdan gösterir', () => {
    sahteFetch([])
    oturumluCiz(<Hesabim />, undefined, '/hesap')
    expect(screen.getAllByText('Tuğçe Örnek')).toHaveLength(2) // başlık ve "Ad soyad" satırı
    expect(screen.getByText('tugce')).toBeInTheDocument()
    expect(screen.getByText('Örnek Mali Müşavirlik')).toBeInTheDocument()
    expect(screen.getByText('Yönetici')).toBeInTheDocument()
  })

  it('tekrar tutmazsa sunucuya gitmez', async () => {
    const sahte = sahteFetch([])
    oturumluCiz(<Hesabim />, undefined, '/hesap')
    await doldur('eski-sifre-1', 'yeni-sifre-22', 'yeni-sifre-33')
    expect(await screen.findByText('Yeni şifreler birbirini tutmuyor.')).toBeInTheDocument()
    expect(sahte).not.toHaveBeenCalled()
  })

  it('mevcut şifre yanlışsa alanın altında söyler', async () => {
    sahteFetch([{ yontem: 'POST', yol: '/api/hesap/sifre', durum: 400, govde: { kod: 'sifre_yanlis', mesaj: 'x', alan: 'mevcut_sifre' } }])
    oturumluCiz(<Hesabim />, undefined, '/hesap')
    await doldur('yanlis-1', 'yeni-sifre-22', 'yeni-sifre-22')
    expect(await screen.findByText('Mevcut şifre yanlış.')).toBeInTheDocument()
    expect(screen.queryByText('Şifre değiştirildi.')).not.toBeInTheDocument()
  })

  it('başarıda JSON gönderir, kapatılan oturumu söyler, alanları boşaltır', async () => {
    const sahte = sahteFetch([{ yontem: 'POST', yol: '/api/hesap/sifre', govde: { degisti: true, kapatilan_oturum: 2 } }])
    oturumluCiz(<Hesabim />, undefined, '/hesap')
    await doldur('eski-sifre-1', 'yeni-sifre-22', 'yeni-sifre-22')
    await waitFor(() => expect(screen.getByText(/Şifre değiştirildi\. Öteki cihazlardaki 2 oturum kapatıldı\./)).toBeInTheDocument())
    expect(screen.getByLabelText('Mevcut şifre')).toHaveValue('')
    const gonderim = sahte.mock.calls.find(([, init]) => init?.method === 'POST')
    expect(JSON.parse(String(gonderim![1]?.body))).toEqual({ mevcut_sifre: 'eski-sifre-1', yeni_sifre: 'yeni-sifre-22' })
  })
})
