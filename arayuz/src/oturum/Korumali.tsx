/**
 * Korumalı alan — oturum yoksa giriş sayfasına yönlendirir (gelinen yol state'te kalır, giriş sonrası oraya dönülür);
 * bakılırken bekleme ekranı. YoneticiGerekli: yönetici olmayanı ana sayfaya döndürür (sunucu zaten 403 verir; bu yalnız ekran).
 * T-31: oturum var ama sözleşme bu girişte kabul edilmediyse alanın yerine sözleşme kapısı çizilir (sunucu da bütün veri uçlarını kapatır).
 * T-31 2. parça: lisans geçerli değilse önce lisans kapısı (sunucuda da lisans kapısı sözleşmeden önce gelir).
 */
import { Navigate, Outlet, useLocation } from 'react-router'
import { Yukleniyor } from '../bilesenler/ortak'
import { useCeviri } from '../i18n/DilSaglayici'
import LisansKapisi from '../sayfalar/LisansKapisi'
import SozlesmeKapisi from '../sayfalar/SozlesmeKapisi'
import { useOturum } from './OturumSaglayici'

export default function Korumali() {
  const { durum } = useOturum()
  const { t } = useCeviri()
  const konum = useLocation()
  if (durum.tur === 'bakiliyor') {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <Yukleniyor metin={t('giris.bakiliyor')} />
      </div>
    )
  }
  if (durum.tur === 'yok') return <Navigate to="/giris" replace state={{ gelinen: konum.pathname }} />
  if (durum.kullanici.lisans && !durum.kullanici.lisans.gecerli) return <LisansKapisi neden={durum.kullanici.lisans.neden} />
  if (durum.kullanici.sozlesme?.gerekli) return <SozlesmeKapisi />
  return <Outlet />
}

export function YoneticiGerekli() {
  const { kullanici } = useOturum()
  if (kullanici?.rol !== 'yonetici') return <Navigate to="/" replace />
  return <Outlet />
}
