/**
 * Banka kesintisinin hesabı ekranda (T-49; K-82; bayrak banka_kesinti_hesabi): eşleşme satırında önerilen hesap (kod ve ad) ve nedeni —
 * kesinti türü sözlükten (Banka hizmet ücreti, BSMV, Kredi faizi, Kredi kartı ödemesi), kaynağı cümlede (daha önce seçtiğin, geçmiş defter,
 * Tekdüzen önerisi, bağlı masraf); elle bağlamada "Banka gideri" seçilince yalnız gider hesapları (satış ve yansıtma değil), önerilen hesap seçili, gövdede
 * hesap kodu; bayrak kapalıyken hesap seçimi yok, gövdede hesap kodu yok.
 * Kırılırsa: müşavir kesintinin hangi hesaba gideceğini göremez (Tuğçe 23.11), banka giderine kasa / cari seçilebilir ya da kapalı
 * özelliğin seçimi sunucuya gider (400).
 */
import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it } from 'vitest'
import type { Eslesme } from '../src/api/eslesmeler'
import EslestirmeBolumu from '../src/bilesenler/eslestirme/EslestirmeBolumu'
import { BOS_ESLESMELER, oturumluCiz, sahteFetch, YONETICI_OTURUMU, type FetchKurali } from './yardimci'

const ACIK = { ...YONETICI_OTURUMU, ozellikler: { ...YONETICI_OTURUMU.ozellikler, banka_kesinti_hesabi: true } }
const ORTAK = { karar_veren: '', karar_zamani: null, referans: '', banka: 'Yapı Kredi', hesap_kodu: '102.01.003', iban: 'TR000006700000000000000777',
  belge_ids: [], belgeler: [], guven: '0.850', seviye: 'orta' as const, durum: 'oneri' as const }
const FINANSMAN = { hesap: '780.01.001', ad: 'FİNANSMAN GİDERLERİ' }
const EFT: Eslesme = {
  ...ORTAK, id: 'x1', hareket_id: 'h1', tur: 'banka_gideri', islem_tarihi: '2026-10-07', aciklama: 'EFT UCRETI', tutar: '-5.00',
  cari_kodu: '770.05.001', cari_adi: 'BANKA MASRAFLARI',
  nedenler: [{ kod: 'banka_gideri', ayrinti: { aciklama: 'EFT UCRETI', kesinti: 'hizmet' } },
    { kod: 'kesinti_tablodan', ayrinti: { kesinti: 'hizmet', hesap: '770.05.001', ad: 'BANKA MASRAFLARI' } }],
}
const LISTE: Eslesme[] = [
  { ...EFT, cari_kodu: '780.01.001', cari_adi: 'FİNANSMAN GİDERLERİ', nedenler: [EFT.nedenler[0]!, { kod: 'kesinti_onaydan', ayrinti: { kesinti: 'hizmet', ...FINANSMAN } }] },
  { ...ORTAK, id: 'x2', hareket_id: 'h2', tur: 'banka_gideri', islem_tarihi: '2026-10-07', aciklama: 'BSMV', tutar: '-0.25', cari_kodu: '780.01.001',
    cari_adi: 'FİNANSMAN GİDERLERİ', nedenler: [{ kod: 'banka_gideri', ayrinti: { aciklama: 'BSMV', kesinti: 'bsmv' } }, { kod: 'kesinti_bsmv', ayrinti: { kesinti: 'bsmv', ...FINANSMAN } }] },
  { ...ORTAK, id: 'x3', hareket_id: 'h3', tur: 'hesap', islem_tarihi: '2026-10-08', aciklama: 'KREDI KARTI ODEMESI', tutar: '-1000.00', cari_kodu: '309.01.001',
    cari_adi: 'KREDİ KARTLARI', nedenler: [{ kod: 'kart_borcu', ayrinti: { aciklama: 'KREDI KARTI ODEMESI', kesinti: 'kart_borcu' } },
      { kod: 'kesinti_defterden', ayrinti: { kesinti: 'kart_borcu', hesap: '309.01.001', ad: 'KREDİ KARTLARI' } }] },
  { ...ORTAK, id: 'x4', hareket_id: 'h4', tur: 'banka_gideri', islem_tarihi: '2026-10-09', aciklama: 'KREDI FAIZI', tutar: '-50.00', cari_kodu: '780.01.001',
    cari_adi: 'FİNANSMAN GİDERLERİ', nedenler: [{ kod: 'kredi_faizi', ayrinti: { aciklama: 'KREDI FAIZI', kesinti: 'faiz' } }, { kod: 'kesinti_tablodan', ayrinti: { kesinti: 'faiz', ...FINANSMAN } }] },
]
const PLAN = [{ kod: '100.01.001', ad: 'MERKEZ KASA' }, { kod: '102.01.001', ad: 'ZİRAAT BANKASI' }, { kod: '309.01.001', ad: 'KREDİ KARTLARI' },
  { kod: '320.01.002', ad: 'ATLAS NAKLİYAT' }, { kod: '600.01.001', ad: 'Y.İÇİ SATIŞLAR' }, { kod: '653.01.001', ad: 'KOMİSYON GİDERLERİ' },
  { kod: '761.01.001', ad: 'PAZARLAMA YANSITMA' }, { kod: '770.05.001', ad: 'BANKA MASRAFLARI' }, { kod: '780.01.001', ad: 'FİNANSMAN GİDERLERİ' }]
const sayilar = { ...BOS_ESLESMELER.sayilar, hareket: 1, bekleyen_hareket: 1, oneri: 1, banka_gideri: 1 }

function kurallar(liste: () => Eslesme[], govdeAl: (g: Record<string, unknown>) => void): FetchKurali[] {
  return [
    { yontem: 'POST', yol: '/api/mukellefler/m1/hareketler/h1/esle', govde: (init: RequestInit | undefined) => {
      const g = JSON.parse(String(init?.body)) as Record<string, unknown>
      govdeAl(g)
      return { ...EFT, durum: 'elle', cari_kodu: String(g.hesap_kodu ?? ''), cari_adi: g.hesap_kodu ? 'FİNANSMAN GİDERLERİ' : '',
        nedenler: [{ kod: 'elle', ayrinti: g.hesap_kodu ? { hesap: g.hesap_kodu, ad: 'FİNANSMAN GİDERLERİ' } : { tutar_tutuyor: false, belge_toplami: '0', hareket: '5.00' } }] }
    } },
    { yol: '/api/mukellefler/m1/hesaplar', govde: { hesaplar: PLAN } },
    { yol: '/api/mukellefler/m1/belgeler', govde: { belgeler: [] } },
    { yol: '/api/mukellefler/m1/eslesmeler', govde: () => ({ eslesmeler: liste(), sayilar }) },
  ]
}

describe('banka kesintisinin hesabı (T-49)', () => {
  it('satırda önerilen hesap ve nedeni: tür ve kaynak sözlükten', async () => {
    sahteFetch(kurallar(() => LISTE, () => undefined))
    oturumluCiz(<EslestirmeBolumu mukellefId="m1" surum={0} />, ACIK)
    expect(await screen.findByText('Banka hizmet ücreti için daha önce seçtiğin hesap: 780.01.001 FİNANSMAN GİDERLERİ')).toBeInTheDocument()
    expect(screen.getByText('BSMV, bağlı olduğu masrafın hesabına: 780.01.001 FİNANSMAN GİDERLERİ')).toBeInTheDocument()
    expect(screen.getByText('Açıklama kredi kartı borç ödemesi diyor: gider değil, kart borcu kapanır')).toBeInTheDocument()
    expect(screen.getByText('Kredi kartı ödemesi geçmiş defterde bu hesaba yazılmış: 309.01.001 KREDİ KARTLARI')).toBeInTheDocument()
    expect(screen.getByText('Açıklama kredi faizi diyor')).toBeInTheDocument()
    expect(screen.getByText('Kredi faizi için Tekdüzen önerisi, hesap planından: 780.01.001 FİNANSMAN GİDERLERİ — kontrol et')).toBeInTheDocument()
    const satir = screen.getByText('EFT UCRETI').closest('tr')!
    expect(within(satir).getByText('780.01.001')).toBeInTheDocument()  // banka giderinde de hesap satırda görünür (eskiden yalnız cari ve hesapta)
    expect(within(satir).getByText('Banka gideri')).toBeInTheDocument()
  })

  it('elle banka giderinde yalnız gider hesapları, önerilen hesap seçili; Bağla hesap kodunu gönderir', async () => {
    let govde: Record<string, unknown> | null = null
    sahteFetch(kurallar(() => [govde ? { ...EFT, durum: 'elle', cari_kodu: '780.01.001', cari_adi: 'FİNANSMAN GİDERLERİ',
      nedenler: [{ kod: 'elle', ayrinti: { ...FINANSMAN } }] } : EFT], (g) => { govde = g }))
    oturumluCiz(<EslestirmeBolumu mukellefId="m1" surum={0} />, ACIK)
    expect(await screen.findByText('Banka hizmet ücreti için Tekdüzen önerisi, hesap planından: 770.05.001 BANKA MASRAFLARI — kontrol et')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Elle bağla EFT UCRETI 07.10.2026' }))
    const panel = await screen.findByRole('group', { name: 'Hareketin karşılığını seç EFT UCRETI' })
    expect(within(panel).getByRole('button', { name: 'Banka gideri' })).toHaveAttribute('aria-pressed', 'true')
    expect(await within(panel).findAllByRole('radio')).toHaveLength(3)
    // seçili (önerilen) hesap başta, sonra kod sırası; kasa, kart borcu, banka, cari, satış (600) ve yansıtma (761) yok
    expect(within(panel).getAllByText(/^\d{3}\.\d/).map((x) => x.textContent)).toEqual(['770.05.001', '653.01.001', '780.01.001'])
    expect(within(panel).getByText(/Kesintinin yazılacağı gider hesabını seç/)).toBeInTheDocument()
    expect(within(panel).getByText('Seçilen hesap: 770.05.001 BANKA MASRAFLARI')).toBeInTheDocument()
    await userEvent.click(within(panel).getByRole('radio', { name: /FİNANSMAN GİDERLERİ/ }))
    await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
    await waitFor(() => expect(govde).toEqual({ tur: 'banka_gideri', belge_ids: [], hesap_kodu: '780.01.001' }))
    expect(await screen.findByText('Elle banka giderine bağlandı: 780.01.001 FİNANSMAN GİDERLERİ')).toBeInTheDocument()
  })

  it('bayrak kapalıyken banka giderinde hesap seçimi yok; gövdede hesap kodu yok', async () => {
    let govde: Record<string, unknown> | null = null
    const eski: Eslesme = { ...EFT, cari_kodu: '', cari_adi: '', nedenler: [{ kod: 'banka_gideri', ayrinti: { aciklama: 'EFT UCRETI' } }] }
    sahteFetch(kurallar(() => [eski], (g) => { govde = g }))
    oturumluCiz(<EslestirmeBolumu mukellefId="m1" surum={0} />)
    await userEvent.click(await screen.findByRole('button', { name: 'Elle bağla EFT UCRETI 07.10.2026' }))
    const panel = await screen.findByRole('group', { name: 'Hareketin karşılığını seç EFT UCRETI' })
    expect(within(panel).getByRole('button', { name: 'Banka gideri' })).toHaveAttribute('aria-pressed', 'true')
    expect(within(panel).queryByRole('radio')).toBeNull()
    await userEvent.click(within(panel).getByRole('button', { name: 'Bağla' }))
    await waitFor(() => expect(govde).toEqual({ tur: 'banka_gideri', belge_ids: [] }))
  })
})
