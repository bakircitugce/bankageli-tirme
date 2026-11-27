/**
 * Eşleşme nedeni → ekrandaki cümle. Sunucu kod ve ham ayrıntı gönderir; cümle sözlükten (eslesmeNeden.*), tutarlar ve tarih ekran
 * dilinde (metin üzerinden, float yok), belge listesi virgüllü, yön ve (T-49) kesinti türü sözlükten. "elle" kodu altı duruma ayrılır:
 * fatura toplamı tutuyor, tutmuyor, belgesiz tür, cari (listeden) ve yeni cari (K-28 a), karşı hesap (K-43), hesabı seçilmiş banka gideri
 * (T-49). Karşılıksız kod "Neden" diye görünür; ham kod ekrana çıkmaz.
 */
import type { EslesmeNedeni, EslesmeTuru } from '../../api/eslesmeler'
import { tarihYaz, tutarYaz } from '../../bicim/tutar'
import type { Anahtar, Dil } from '../../i18n/ceviri'
import { tr } from '../../i18n/tr'

type Ceviri = (anahtar: Anahtar, degerler?: Record<string, string | number>) => string
const TUTAR_ALANLARI = ['tutar', 'hareket', 'belge_tutari', 'belge_toplami']
type KesintiTuru = keyof typeof tr.eslesme.kesintiTuru

/** T-49: sunucunun kesinti türü (hizmet, pos, bsmv, faiz, kart_borcu) sözlükte var mı */
function kesintiTuruMu(deger: string | number): deger is KesintiTuru {
  return typeof deger === 'string' && deger in tr.eslesme.kesintiTuru
}

export function nedenAnahtari(n: EslesmeNedeni, tur: EslesmeTuru): Anahtar {
  if (n.kod === 'elle' && tur === 'cari') return n.ayrinti.yeni === true ? 'eslesmeNeden.elle_cari_yeni' : 'eslesmeNeden.elle_cari'
  if (n.kod === 'elle' && tur === 'hesap') return 'eslesmeNeden.elle_hesap'
  if (n.kod === 'elle' && tur === 'banka_gideri' && n.ayrinti.hesap) return 'eslesmeNeden.elle_gider'
  if (n.kod === 'elle') return tur !== 'fatura' ? 'eslesmeNeden.elle_tur' : n.ayrinti.tutar_tutuyor === true ? 'eslesmeNeden.elle' : 'eslesmeNeden.elle_tutmuyor'
  return n.kod in tr.eslesmeNeden ? (`eslesmeNeden.${n.kod}` as Anahtar) : 'eslesmeNeden.bilinmeyen'
}

export function nedenDegerleri(n: EslesmeNedeni, dil: Dil, t: Ceviri): Record<string, string | number> {
  const sonuc: Record<string, string | number> = {}
  for (const [ad, deger] of Object.entries(n.ayrinti)) {
    if (Array.isArray(deger)) sonuc[ad] = deger.map(String).join(', ')
    else if (typeof deger !== 'string' && typeof deger !== 'number') continue
    else if (TUTAR_ALANLARI.includes(ad)) sonuc[ad] = tutarYaz(deger, dil)
    else if (ad === 'tarih') sonuc[ad] = tarihYaz(String(deger), dil)
    else if (ad === 'yon' && (deger === 'gelen' || deger === 'giden')) sonuc[ad] = t(`eslesme.yonAd.${deger}`)
    else if (ad === 'kesinti' && kesintiTuruMu(deger)) sonuc[ad] = t(`eslesme.kesintiTuru.${deger}`)
    else sonuc[ad] = deger
  }
  return sonuc
}

export function nedenMetni(n: EslesmeNedeni, tur: EslesmeTuru, dil: Dil, t: Ceviri): string {
  return t(nedenAnahtari(n, tur), nedenDegerleri(n, dil, t))
}
