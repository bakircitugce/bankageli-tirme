/**
 * Lisansın bitişi yaklaşınca kabuğun üstünde uyarı (T-31 2. parça) — oturumun lisans özetinde uyari varsa çizilir (eşiği sunucu
 * anahtarın süresine göre verir: aylık anahtarda son 7, yıllıkta son 30 gün; K-54); yönetici Lisans sayfasına (yeni anahtar), personel yöneticisine yönlendirilir. Lisans zorunlu değilse (alan yok) hiçbir şey.
 */
import { Link } from 'react-router'
import { useCeviri } from '../../i18n/DilSaglayici'
import { useOturum } from '../../oturum/OturumSaglayici'
import { Bildirim } from '../ortak'

export default function LisansUyarisi() {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  const lisans = kullanici?.lisans
  if (!lisans?.uyari || lisans.kalan_gun === null) return null
  return (
    <div className="mb-6">
      <Bildirim ton="uyari">
        {lisans.kalan_gun === 0 ? t('lisans.uyariSonGun') : t('lisans.uyari', { gun: lisans.kalan_gun })}{' '}
        {kullanici?.rol === 'yonetici'
          ? <Link to="/lisans" className="font-medium underline">{t('lisans.yeniAnahtar')}</Link>
          : t('lisans.uyariPersonel')}
      </Bildirim>
    </div>
  )
}
