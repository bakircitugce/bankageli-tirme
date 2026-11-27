/**
 * Kullanıcılar sayfası (yönetici): liste rol/durum rozetleriyle, kendi hesabında kapatma düğmesi yok, yeni kullanıcı formu
 * JSON gönderir, zayıf şifrenin nedeni alanın altında, hesabı kapatma iki adımlı ve sonucu listede.
 * Kırılırsa: yönetici kendi hesabını kapatmayı dener, zayıf şifre nedeni görünmez ya da kapatma tek tıkla olur.
 */
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import Kullanicilar from '../src/sayfalar/Kullanicilar'
import { oturumluCiz, sahteFetch } from './yardimci'

const LISTE = [
  { id: 'k1', kullanici_adi: 'tugce', ad_soyad: 'Tuğçe Örnek', rol: 'yonetici', etkin: true },
  { id: 'k2', kullanici_adi: 'ayse', ad_soyad: 'Ayşe Örnek', rol: 'personel', etkin: true },
  { id: 'k3', kullanici_adi: 'mehmet', ad_soyad: 'Mehmet Örnek', rol: 'personel', etkin: false },
]

describe('kullanıcılar', () => {
  it('listeyi rozetlerle gösterir; kendi hesabında ve kapalı hesapta kapatma düğmesi yok', async () => {
    sahteFetch([{ yol: '/api/kullanicilar', govde: { kullanicilar: LISTE } }])
    oturumluCiz(<Kullanicilar />)
    expect(await screen.findByText('3 kullanıcı')).toBeInTheDocument()
    expect(screen.getByText('Siz')).toBeInTheDocument()
    expect(screen.getByText('Yönetici')).toBeInTheDocument()
    expect(screen.getAllByText('Personel')).toHaveLength(2)
    expect(screen.getByText('Kapalı')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: 'Hesabı kapat' })).toHaveLength(1)
    expect(screen.getAllByRole('button', { name: 'Şifre sıfırla' })).toHaveLength(1)
  })

  it('şifre sıfırlama satır içi formdan JSON gider, sonuç bildirilir, form kapanır', async () => {
    const sahte = sahteFetch([
      { yol: '/api/kullanicilar', govde: { kullanicilar: LISTE } },
      { yontem: 'POST', yol: '/api/kullanicilar/k2/sifre', govde: { id: 'k2', sifirlandi: true, kapatilan_oturum: 1 } },
    ])
    oturumluCiz(<Kullanicilar />)
    await screen.findByText('3 kullanıcı')
    await userEvent.click(screen.getByRole('button', { name: 'Şifre sıfırla' }))
    await userEvent.type(screen.getByLabelText('Yeni şifre'), 'Yeni-sifre-2026')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Ayşe Örnek için yeni şifre kaydedildi; açık oturumları kapatıldı.')).toBeInTheDocument()
    expect(screen.queryByLabelText('Yeni şifre')).not.toBeInTheDocument()
    const gonderim = sahte.mock.calls.find(([u, init]) => String(u).endsWith('/api/kullanicilar/k2/sifre') && init?.method === 'POST')
    expect(JSON.parse(String(gonderim![1]?.body))).toEqual({ yeni_sifre: 'Yeni-sifre-2026' })
  })

  it('zayıf şifrenin nedeni satırda görünür, form açık kalır', async () => {
    sahteFetch([
      { yol: '/api/kullanicilar', govde: { kullanicilar: LISTE } },
      { yontem: 'POST', yol: '/api/kullanicilar/k2/sifre', durum: 400, govde: { kod: 'sifre_zayif', mesaj: 'x', alan: 'yeni_sifre', neden: 'kisa' } },
    ])
    oturumluCiz(<Kullanicilar />)
    await screen.findByText('3 kullanıcı')
    await userEvent.click(screen.getByRole('button', { name: 'Şifre sıfırla' }))
    await userEvent.type(screen.getByLabelText('Yeni şifre'), 'kisa1234')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Şifre en az 8 karakter olmalı.')).toBeInTheDocument()
    expect(screen.getByLabelText('Yeni şifre')).toBeInTheDocument()
    expect(screen.queryByText(/yeni şifre kaydedildi/)).not.toBeInTheDocument()
  })

  it('yeni kullanıcı formu JSON gönderir ve listeye ekler', async () => {
    const sahte = sahteFetch([
      { yol: '/api/kullanicilar', govde: { kullanicilar: LISTE.slice(0, 1) } },
      { yontem: 'POST', yol: '/api/kullanicilar', durum: 201, govde: (init: RequestInit | undefined) => ({ id: 'k9', etkin: true, ...(JSON.parse(String(init?.body)) as object) }) },
    ])
    oturumluCiz(<Kullanicilar />)
    await screen.findByText('1 kullanıcı')
    await userEvent.click(screen.getByRole('button', { name: 'Yeni kullanıcı' }))
    await userEvent.type(screen.getByLabelText('Kullanıcı adı'), 'Fatma.K')
    await userEvent.type(screen.getByLabelText('Ad soyad'), 'Fatma Örnek')
    await userEvent.type(screen.getByLabelText('Şifre'), 'gizli-sifre-99')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Kullanıcı eklendi.')).toBeInTheDocument()
    expect(screen.getByText('Fatma Örnek')).toBeInTheDocument()
    expect(screen.getByText('2 kullanıcı')).toBeInTheDocument()
    const gonderim = sahte.mock.calls.find(([, init]) => init?.method === 'POST')
    expect(JSON.parse(String(gonderim![1]?.body))).toEqual({ kullanici_adi: 'fatma.k', ad_soyad: 'Fatma Örnek', sifre: 'gizli-sifre-99', rol: 'personel' })
    expect((gonderim![1]?.headers as Record<string, string>)['X-Istek-Kaynagi']).toBe('constat-arayuz')
  })

  it('zayıf şifrenin nedeni şifre alanının altında görünür', async () => {
    sahteFetch([
      { yol: '/api/kullanicilar', govde: { kullanicilar: [] } },
      { yontem: 'POST', yol: '/api/kullanicilar', durum: 400, govde: { kod: 'sifre_zayif', mesaj: 'x', alan: 'sifre', neden: 'tek_tur' } },
    ])
    oturumluCiz(<Kullanicilar />)
    await screen.findByText('0 kullanıcı')
    await userEvent.click(screen.getByRole('button', { name: 'Yeni kullanıcı' }))
    await userEvent.type(screen.getByLabelText('Kullanıcı adı'), 'fatma')
    await userEvent.type(screen.getByLabelText('Ad soyad'), 'Fatma Örnek')
    await userEvent.type(screen.getByLabelText('Şifre'), 'sadeceharf')
    await userEvent.click(screen.getByRole('button', { name: 'Kaydet' }))
    expect(await screen.findByText('Şifre harf ve rakam karışık olmalı.')).toBeInTheDocument()
    expect(screen.queryByText('Kullanıcı eklendi.')).not.toBeInTheDocument()
  })

  it('hesabı kapatma iki adımlı; sonuç listede ve sunucuya gider', async () => {
    const sahte = sahteFetch([
      { yol: '/api/kullanicilar', govde: { kullanicilar: LISTE } },
      { yontem: 'POST', yol: '/api/kullanicilar/k2/pasif', govde: { id: 'k2', etkin: false } },
    ])
    oturumluCiz(<Kullanicilar />)
    await screen.findByText('3 kullanıcı')
    await userEvent.click(screen.getByRole('button', { name: 'Hesabı kapat' }))
    expect(sahte.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(false)
    await userEvent.click(screen.getByRole('button', { name: 'Evet, kapat' }))
    await waitFor(() => expect(screen.getByText('Ayşe Örnek hesabı kapatıldı.')).toBeInTheDocument())
    expect(screen.getAllByText('Kapalı')).toHaveLength(2)
    expect(screen.queryByRole('button', { name: 'Hesabı kapat' })).not.toBeInTheDocument()
    expect(sahte.mock.calls.some(([u, init]) => String(u).endsWith('/api/kullanicilar/k2/pasif') && init?.method === 'POST')).toBe(true)
  })
})
