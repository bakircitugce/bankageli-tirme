/** Hesabım istekleri (T-14): kullanıcının kendi şifresini değiştirmesi. Mevcut şifre sunucuda doğrulanır; öteki oturumlar kapanır. */
import { istek } from './istemci'

export interface SifreSonucu {
  degisti: boolean
  /** Kapatılan öteki oturum sayısı (bu oturum açık kalır) */
  kapatilan_oturum: number
}

export const sifreDegistir = (mevcut_sifre: string, yeni_sifre: string) =>
  istek<SifreSonucu>('/api/hesap/sifre', { yontem: 'POST', govde: { mevcut_sifre, yeni_sifre } })
