/**
 * Bugün sayfası: onay kuyruğu açıksa gerçek sayılar (bekleyen, bugün onaylanan, düzeltme oranı, ertelenen) ve kuyruk bağlantısı;
 * kapalıysa tire ve bağlantı yok. Kırılırsa: ekran örnek sayı gösterir ya da kapalı özelliğin düğmesi ekranda kalır.
 */
import { screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import type { OnaySayilari } from '../src/api/onay'
import Bugun from '../src/sayfalar/Bugun'
import { oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const SAYILAR: OnaySayilari = {
  bekleyen: 3, bekleyen_yuksek: 1, bekleyen_orta: 0, bekleyen_dusuk: 2, ertelenen: 1, uygulanamaz: 0, onaylanan: 4, duzeltilen: 1, bugun_onaylanan: 2, bugun_duzeltilen: 1,
  kalibrasyon: { yuksek: { karar: 3, onay: 3 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 2, onay: 1 } },
}

describe('bugün', () => {
  it('kuyruk açıkken sayılar sunucudan gelir ve kuyruk bağlantısı var', async () => {
    sahteFetch([{ yol: '/api/onay/sayilar', govde: SAYILAR }, { yol: '/api/mukellefler', govde: { mukellefler: [] } }])
    oturumluCiz(<Bugun />)
    expect(await screen.findByText('Bugün kuyrukta 3 belge var.')).toBeInTheDocument()
    expect(screen.getByText('Bugün onaylanan')).toBeInTheDocument()
    expect(screen.getByText('%20')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: 'Kuyruğa git' })).toBeInTheDocument()
    expect(screen.queryByText('—')).toBeNull()
  })

  it('kuyruk kapalıyken tire ve bağlantı yok', async () => {
    sahteFetch([{ yol: '/api/mukellefler', govde: { mukellefler: [] } }])
    oturumluCiz(<Bugun />, { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, onay_kuyrugu: false } })
    expect(await screen.findByText('Henüz mükellef yok.')).toBeInTheDocument()
    expect(screen.getAllByText('—')).toHaveLength(4)
    expect(screen.queryByRole('link', { name: 'Kuyruğa git' })).toBeNull()
    expect(screen.getByText('Onay kuyruğu kapalı; sayılar o açılınca gelir.')).toBeInTheDocument()
  })
})
