/**
 * Genel aramanın sonuçlarını tek listeye çevirir (T-55, saf): sıra mükellefler → faturalar → hesaplar (ok tuşları bu sırayla gezer);
 * her öğenin gideceği yer — mükellef: mükellef sayfası; fatura: önerisi onay bekliyorsa onay ekranında o öneri (/onay?oneri=), değilse
 * mükellefin Belgeler sekmesi; hesap: defter görünümleri açıksa Defterler sekmesinde muavini (?hesap=), değilse Ayarlar sekmesi.
 * Biçimleme ekranda (tarih, tutar dile göre): alt satır parça parça gelir.
 */
import type { AramaSonucu } from '../api/arama'

export type Grup = 'mukellefler' | 'faturalar' | 'hesaplar'
export type Parca = { tur: 'metin'; deger: string } | { tur: 'tarih'; deger: string } | { tur: 'para'; deger: string; birim: string }

export interface AramaOgesi {
  anahtar: string
  grup: Grup
  yol: string
  ana: string
  alt: Parca[]
  onayda: boolean
}

export function aramaOgeleri(sonuc: AramaSonucu, defterler: boolean): AramaOgesi[] {
  const m: AramaOgesi[] = sonuc.mukellefler.map((k) => ({
    anahtar: `m-${k.id}`, grup: 'mukellefler', yol: `/mukellefler/${k.id}`, ana: k.unvan, alt: [{ tur: 'metin', deger: k.vkn }], onayda: false,
  }))
  const f: AramaOgesi[] = (sonuc.faturalar ?? []).map((b) => {
    const onayda = b.oneri_durumu === 'bekliyor' && b.oneri_id !== null
    return {
      anahtar: `f-${b.id}`, grup: 'faturalar', yol: onayda ? `/onay?oneri=${b.oneri_id}` : `/mukellefler/${b.mukellef_id}/belgeler`,
      ana: b.karsi_taraf ? `${b.numara} · ${b.karsi_taraf}` : b.numara,
      alt: [{ tur: 'metin', deger: b.mukellef }, { tur: 'tarih', deger: b.tarih }, { tur: 'para', deger: b.odenecek, birim: b.para_birimi }], onayda,
    }
  })
  const h: AramaOgesi[] = (sonuc.hesaplar ?? []).map((k) => ({
    anahtar: `h-${k.mukellef_id}-${k.kod}`, grup: 'hesaplar',
    yol: defterler ? `/mukellefler/${k.mukellef_id}/defterler?hesap=${encodeURIComponent(k.kod)}` : `/mukellefler/${k.mukellef_id}/ayarlar`,
    ana: `${k.kod} ${k.ad}`.trim(), alt: [{ tur: 'metin', deger: k.mukellef }], onayda: false,
  }))
  return [...m, ...f, ...h]
}
