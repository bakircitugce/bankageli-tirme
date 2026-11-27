/**
 * Geç gelen fatura, ekran tarafı (T-17 b; K-39) — kuralın kendisi sunucuda (onay/gec_fatura.py; önizleme ucu satırları kurar). Burada
 * yalnız: önizleme ne zaman istenir (tarihler sorunsuz ve fiş ya da KDV belgenin yılından sonra; iade ya da aynı yıl gibi durumlarda son
 * sözü sunucu "uygulanmaz" diye söyler), KDV'nin indirim süresi geçti mi (KDV dönemi belge yılını izleyen yılın aralığından sonra,
 * KDVK 29/3) ve satırlarda indirilecek KDV borcu (191) duruyor mu — K-39 d uyarısı (sunucu kayıtta da söyler).
 */
import { oncekiYil, tarihSorunu, type KayitTarihleri } from './donem'
import { kurus, tutarMetniDuzelt } from './kuyruk'

export function onizlemeGerekli(belgeTarihi: string, t: KayitTarihleri, kapanmisAy: string | null | undefined): boolean {
  return tarihSorunu(belgeTarihi, t, kapanmisAy) === null && oncekiYil(belgeTarihi, t)
}

export function kdvSuresiGecti(belgeTarihi: string, kdvDonemi: string): boolean {
  return /^\d{4}-\d{2}$/.test(kdvDonemi) && Number(kdvDonemi.slice(0, 4)) > Number(belgeTarihi.slice(0, 4)) + 1
}

/** Öneri satırı API biçiminde ("2572.00"), düzeltme satırı ekranda yazıldığı gibi ("2.572,00"); ikisi de tek yoldan kuruşa çevrilir. */
export function indirilecekKdvVar(satirlar: { hesap_kodu: string; borc: string }[]): boolean {
  return satirlar.some((s) => {
    const tutar = tutarMetniDuzelt(s.borc)
    return s.hesap_kodu.trim().startsWith('191') && tutar !== '' && kurus(tutar) > 0n
  })
}
