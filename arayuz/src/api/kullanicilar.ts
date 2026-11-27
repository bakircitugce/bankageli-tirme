/** Kullanıcı yönetimi istekleri (T-13/T-14, yalnız yönetici): liste, yeni kullanıcı, hesabı kapatma, şifre sıfırlama. */
import { istek } from './istemci'
import type { Rol } from './oturum'

export interface Kullanici {
  id: string
  kullanici_adi: string
  ad_soyad: string
  rol: Rol
  etkin: boolean
}

export interface YeniKullanici {
  kullanici_adi: string
  ad_soyad: string
  sifre: string
  rol: Rol
}

export const kullaniciListesi = () => istek<{ kullanicilar: Kullanici[] }>('/api/kullanicilar').then((c) => c.kullanicilar)
export const kullaniciEkle = (govde: YeniKullanici) => istek<Kullanici>('/api/kullanicilar', { yontem: 'POST', govde })
export const kullaniciPasiflestir = (id: string) => istek<{ id: string; etkin: boolean }>(`/api/kullanicilar/${id}/pasif`, { yontem: 'POST' })
/** Yönetici bir çalışanın şifresini yeniler; kişinin açık oturumları kapanır. */
export const kullaniciSifreSifirla = (id: string, yeni_sifre: string) =>
  istek<{ id: string; sifirlandi: boolean; kapatilan_oturum: number }>(`/api/kullanicilar/${id}/sifre`, { yontem: 'POST', govde: { yeni_sifre } })
