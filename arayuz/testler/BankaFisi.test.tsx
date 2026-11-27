/**
 * Banka günü fişi ekranda (T-9 c): onay kuyruğunda banka fişi "Banka fişi" diye (yön yazılmadan) görünür, "Belgeyi göster" fatura
 * ayrıntısı değil fişe giren hareketleri listeler; nedenler sözlükten; fiş önerisi hazırlanınca mesaj onay kuyruğuna götürür (T-48).
 * Kırılırsa: banka fişi fatura ayrıntısıyla açılıp çöker ya da müşavir fişe hangi hareketlerin girdiğini, fişleri nerede
 * bulacağını göremez.
 */
import { screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { KuyrukOgesi, OnaySayilari } from '../src/api/onay'
import EslestirmeBolumu from '../src/bilesenler/eslestirme/EslestirmeBolumu'
import OnayKuyrugu from '../src/sayfalar/OnayKuyrugu'
import { BOS_ESLESMELER, oturumluCiz, sahteFetch, YONETICI_OTURUMU } from './yardimci'

const GUN = {
  hesap: '102.01.001', hesap_adi: 'ZİRAAT', banka: 'Ziraat Bankası', tarih: '2026-10-07',
  hareketler: [{ hareket_id: 'h1', eslesme_id: 'e1', tur: 'fatura', tutar: '-15432.00', aciklama: 'HAVALE YILDIZ YEM SAN A.S.', karsi: { kod: '320.01.001', ad: 'YILDIZ YEM' } },
    { hareket_id: 'h2', eslesme_id: 'e2', tur: 'pos', tutar: '1200.00', aciklama: 'POS TAHSILAT 123', karsi: null }],
}
const OGE: KuyrukOgesi = {
  id: 'o1', belge_id: 'b1', mukellef_id: 'm1', mukellef_unvan: 'Örnek Gıda Ltd.', durum: 'bekliyor', uygulanabilir: true, guven: '0.800', seviye: 'orta', kaynak: 'banka',
  satirlar: [{ hesap_kodu: '320.01.001', hesap_adi: 'YILDIZ YEM', borc: '15432.00', alacak: '0.00', aciklama: 'HAVALE YILDIZ YEM SAN A.S.', yeni_hesap: false },
    { hesap_kodu: '102.01.001', hesap_adi: 'ZİRAAT', borc: '0.00', alacak: '15432.00', aciklama: 'HAVALE YILDIZ YEM SAN A.S.', yeni_hesap: false }],
  nedenler: [{ kod: 'banka_gunu', etki: '0', ayrinti: { hesap: '102.01.001', tarih: '2026-10-07', hareket: 2 } }],
  kontroller: [{ kod: 'borc_alacak', sonuc: 'gecti', ayrinti: {} }], kural_id: null, golge_kural_id: null, golge_hesap: '', motor_surumu: 'b1',
  olusturuldu: '2026-11-21T10:00:00Z', numara: '102.01.001', yon: 'giden', tur: 'banka', tarih: '2026-10-07', karsi_taraf_unvan: 'Ziraat Bankası',
  karsi_taraf_kimlik: '', odenecek: '1200.00', tutarli: true, ertelendi: null, karar_veren: '', karar_zamani: null, karar_satirlari: null,
}
const SAYILAR: OnaySayilari = {
  bekleyen: 1, bekleyen_yuksek: 0, bekleyen_orta: 1, bekleyen_dusuk: 0, ertelenen: 0, uygulanamaz: 0, onaylanan: 0, duzeltilen: 0, bugun_onaylanan: 0, bugun_duzeltilen: 0,
  kalibrasyon: { yuksek: { karar: 0, onay: 0 }, orta: { karar: 0, onay: 0 }, dusuk: { karar: 0, onay: 0 } },
}

describe('banka günü fişi', () => {
  it('kuyrukta banka fişi; belgeyi göster hareketleri listeler, nedeni sözlükten', async () => {
    sahteFetch([{ yol: '/api/onay/kuyruk', govde: { oneriler: [OGE], sayilar: SAYILAR } },
      { yol: '/api/mukellefler/m1/belgeler/b1', govde: { id: 'b1', icerik: GUN } }])
    oturumluCiz(<OnayKuyrugu />, YONETICI_OTURUMU, '/onay', '/onay')
    expect(await screen.findByText(/Banka günü fişi: 102\.01\.001 hesabının .* günündeki 2 hareketi/)).toBeInTheDocument()
    expect(screen.getAllByText('Banka fişi').length).toBeGreaterThanOrEqual(1)
    expect(screen.queryByText(/Giden/)).not.toBeInTheDocument()  // banka fişinde yön yazılmaz (ne panelde ne listede)
    await userEvent.click(screen.getByRole('button', { name: 'Belgeyi göster' }))
    expect(await screen.findByText('POS TAHSILAT 123')).toBeInTheDocument()
    expect(screen.getByText('POS tahsilatı')).toBeInTheDocument()
    expect(screen.getByText('-15.432,00')).toBeInTheDocument()
  })

  it('eşleştirme bölümünde fiş önerilerini hazırla: sayılar söylenir; bayrak kapalıyken düğme yok', async () => {
    sahteFetch([{ yontem: 'POST', yol: '/api/mukellefler/m1/banka-fisleri', govde: { gun: 3, hareket: 4, oneri: 2, kilitli_gun: 1, hesapsiz_hareket: 2 } },
      { yol: '/api/mukellefler/m1/eslesmeler', govde: BOS_ESLESMELER }])
    const { unmount } = oturumluCiz(<EslestirmeBolumu mukellefId="m1" surum={0} />)
    const dugme = await screen.findByRole('button', { name: 'Banka fişi önerilerini hazırla' })
    await userEvent.click(dugme)
    expect(await screen.findByText(/3 günün 4 hareketi fişe girdi; 2 banka fişi önerisi onay kuyruğunda\. 1 günün fişi zaten onaylı/)).toBeInTheDocument()
    expect(screen.getByText(/2 hareketin ekstresinde 102 hesabı seçilmemiş/)).toBeInTheDocument()
    // T-48: fişler onay kuyruğunda onaylanır; mesaj oraya götürür. Kırılırsa müşavir fişleri nerede bulacağını bilmez.
    expect(screen.getByRole('link', { name: 'Onay kuyruğunda gör' })).toHaveAttribute('href', '/onay')
    unmount()
    oturumluCiz(<EslestirmeBolumu mukellefId="m1" surum={0} />, { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, banka_fisi: false } })
    await screen.findByRole('button', { name: 'Eşleştir' })
    expect(screen.queryByRole('button', { name: 'Banka fişi önerilerini hazırla' })).not.toBeInTheDocument()
  })
})
