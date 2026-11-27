/**
 * Uygulama kökü — dil ve oturum sağlayıcıları, yönlendirme. Giriş sayfası (/giris) kabuğun dışında; öteki her sayfa
 * Korumali'nin ardında (oturum yoksa /giris). Sayfalar: Bugün (/), Onay kuyruğu (/onay, örnek veri), Mükellefler (/mukellefler),
 * mükellef kartı (/mukellefler/:id/:sekme?; T-32 sekmeler), Hesabım (/hesap), Kullanıcılar ve Yedekler (/kullanicilar, /yedekler; yalnız yönetici).
 */
import { BrowserRouter, Navigate, Route, Routes } from 'react-router'
import Kabuk from './bilesenler/Kabuk'
import { DilSaglayici } from './i18n/DilSaglayici'
import Korumali, { YoneticiGerekli } from './oturum/Korumali'
import { OturumSaglayici } from './oturum/OturumSaglayici'
import Bugun from './sayfalar/Bugun'
import Giris from './sayfalar/Giris'
import Hesabim from './sayfalar/Hesabim'
import KdvDurumu from './sayfalar/KdvDurumu'
import Kullanicilar from './sayfalar/Kullanicilar'
import Lisans from './sayfalar/Lisans'
import Yedekler from './sayfalar/Yedekler'
import MukellefKarti from './sayfalar/MukellefKarti'
import Mukellefler from './sayfalar/Mukellefler'
import Olcum from './sayfalar/Olcum'
import OnayKuyrugu from './sayfalar/OnayKuyrugu'

export default function Uygulama() {
  return (
    <DilSaglayici>
      <OturumSaglayici>
        <BrowserRouter>
          <Yonlendirme />
        </BrowserRouter>
      </OturumSaglayici>
    </DilSaglayici>
  )
}

export function Yonlendirme() {
  return (
    <Routes>
      <Route path="/giris" element={<Giris />} />
      <Route element={<Korumali />}>
        <Route path="/" element={<Kabuk />}>
          <Route index element={<Bugun />} />
          <Route path="onay" element={<OnayKuyrugu />} />
          <Route path="mukellefler" element={<Mukellefler />} />
          <Route path="mukellefler/:id/:sekme?" element={<MukellefKarti />} />
          <Route path="olcum" element={<Olcum />} />
          <Route path="kdv" element={<KdvDurumu />} />
          <Route path="hesap" element={<Hesabim />} />
          <Route element={<YoneticiGerekli />}>
            <Route path="kullanicilar" element={<Kullanicilar />} />
            <Route path="yedekler" element={<Yedekler />} />
            <Route path="lisans" element={<Lisans />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Route>
    </Routes>
  )
}
