/**
 * İki dilin anahtarları birebir aynı; çeviri yer tutucuları doldurur; sunucunun her hata kodunun ve her bulgu kodunun sözlükte
 * karşılığı var. Kırılırsa: İngilizce ekranda Türkçe yazı kalır ya da bir kod "beklenmeyen hata" / "Bulgu" diye görünür.
 */
import { describe, expect, it } from 'vitest'
import { hataAnahtari } from '../src/api/hataMesaji'
import { ApiHatasi } from '../src/api/istemci'
import { cevir } from '../src/i18n/ceviri'
import { en } from '../src/i18n/en'
import { tr } from '../src/i18n/tr'

function anahtarlar(nesne: Record<string, unknown>, onek = ''): string[] {
  return Object.entries(nesne).flatMap(([ad, deger]) =>
    typeof deger === 'string' ? [onek + ad] : anahtarlar(deger as Record<string, unknown>, `${onek}${ad}.`),
  )
}

/** Sunucunun ürettiği hata kodları: hatalar.py DURUM_KODLARI + uçların kendi kodları (oturum.py, yonetim.py, mukellef/, mizan/) + istemci.ts */
const SUNUCU_KODLARI = [
  'gecersiz_istek', 'oturum_yok', 'yetki_yok', 'bulunamadi', 'yontem_yok', 'cakisma', 'cok_buyuk', 'cok_fazla_istek', 'veritabani_yok',
  'buro_yok', 'kaynak_yok', 'kimlik_gecersiz', 'nace_bulunamadi', 'plaka_gecersiz', 'duzen_yok', 'mizan_okunamadi', 'mizan_yevmiye_defteri', 'dosya_bos', 'ic_hata',
  'giris_hatali', 'hesap_kilitli', 'sifre_zayif', 'sifre_yanlis', 'sifre_ayni', 'kendi_hesabi', 'belge_okunamadi', 'paket_okunamadi', 'ilgisiz_belge', 'oneri_yok', 'karar_verilmis', 'kayit_dengesiz', 'ekstre_okunamadi', 'bicim_desteklenmiyor', 'hesap_gecersiz', 'defter_okunamadi',
  'kayit_var', 'cari_kodu_baskasinda', 'donem_kapali', 'fis_tarihi_belgeden_once', 'kdv_donemi_belgeden_once', 'fis_tarihi_asildan_once', 'ters_cevrilemez',
  'donem_zaten_kapali', 'donem_bitmedi', 'donemde_bekleyen_var', 'donem_acik', 'aktarilacak_kayit_yok', 'aktarim_dogrulanamadi', 'aktarim_kapandi',
  'z_okunamadi', 'z_mukerrer', 'z_alan_gecersiz', 'z_belgede', 'rapor_dogrulanamadi', 'doviz_degil', 'kur_var', 'kur_gecersiz',
  'yedek_parolasi_var', 'yedek_parolasi_yok', 'parola_tekrar_tutmuyor', 'yedek_parolasi_zayif', 'kurtarma_kodu_yanlis',
  'sozlesme_kabul_edilmedi', 'sozlesme_degisti', 'lisans_gecersiz', 'lisans_reddedildi', 'gib_gorunumu_yok', 'gib_gorunumu_uretilemedi',
  'sunucuya_ulasilamadi', 'beklenmeyen_cevap',
]
/** efatura/dogrulama.py'nin ürettiği belge uyarı kodları */
const BELGE_UYARI_KODLARI = [
  'kalem_yok', 'kalem_toplami_tutmuyor', 'vergi_haric_tutmuyor', 'vergi_dahil_tutmuyor', 'odenecek_tutmuyor', 'kdv_tutmuyor',
  'kdv_toplami_tutmuyor', 'satici_kimlik_yok', 'alici_kimlik_yok', 'satici_kimlik_gecersiz', 'alici_kimlik_gecersiz', 'numara_bicimi',
  'para_birimi_try_degil', 'tevkifat_yok', 'tevkifat_turu_degil', 'numara_tekrar', 'kur_yok', 'kur_gecersiz',
]
/** ekstre/hareket_tablosu.py, mt940.py, pdf/ okuyucuları, dogrulama.py ve api.py'nin ürettiği ekstre uyarı kodları */
const EKSTRE_UYARI_KODLARI = [
  'iban_yok', 'iban_maskeli', 'iban_gecersiz', 'banka_tanimsiz', 'hareket_yok', 'sira_ters_cevrildi', 'para_birimi_varsayildi', 'bakiye_zinciri_tutmuyor',
  'yon_bakiyeden', 'ilk_hareket_yonu_belirsiz', 'acilis_kapanis_tutmuyor', 'bakiye_yok', 'tarih_sirasi_bozuk', 'donem_disi_hareket', 'donem_ters',
  'hesap_bankadan_varsayildi', 'hesap_eslesmedi', 'bekleyen_islem',
]
/** oneri/motor.py ETKI anahtarları (neden kodları) ve kontrol kodları */
const ONERI_NEDEN_KODLARI = [
  'cari_eslesti', 'cari_benzer', 'cari_onceki_kayit', 'cari_yeni', 'plan_yok', 'hesap_kural', 'hesap_kelime', 'hesap_varsayilan', 'hesap_sektor', 'hesap_sektor_varsayilan', 'sabit_kiymet', 'sabit_kiymet_takim', 'sabit_kiymet_sinir_yok', 'demirbas_gider', 'demirbas_gider_hesap_yok', 'doviz_geriye', 'doviz_kalan', 'doviz_tutar_tutar', 'doviz_kur_elle', 'iade_satistan', 'iade_alistan', 'iade_hesap_yok', 'iade_referans', 'banka_gunu', 'banka_cari_yok', 'banka_transfer', 'ayni_gun_z_fatura', 'hesap_ust', 'kdv_ust', 'ikili_duzen', 'satis_ust', 'satis_oransiz', 'satis_oransiz_coklu',
  'diger_vergi_maliyete', 'satis_iskontosu', 'tevkifat', 'belge_uyarisi', 'belge_hatasi', 'mukerrer_suphesi', 'donem_disi', 'tarih_gelecek',
  'kural_golge', 'iade_v1_yok', 'doviz_v1_yok', 'yuvarlama_farki', 'cari_gecmis', 'cari_gecmis_benzer', 'z_raporu', 'z_odeme_108', 'hesap_gecmis', 'hesap_gecmis_zayif',
  'doviz_kur', 'doviz_yuvarlama', 'doviz_kur_yok', 'cari_kodu_belirsiz', 'tevkifat_tablo', 'tevkifat_matrah', 'tevkifat_tablo_yok', 'tevkifat_ikili', 'oiv_ayri', 'oiv_hesap_yok',
  'cari_bankada', 'tevkifat_onaydan', 'tevkifat_defterden', 'vergi_onaydan',
]
const ONERI_KONTROL_KODLARI = ['borc_alacak', 'belge_dogrulamasi', 'mukerrer', 'donem', 'tarih']
/** eslestirme/motor.py'nin ürettiği neden kodları + api.py'nin elle bağlama kodu */
const ESLESME_NEDEN_KODLARI = [
  'tutar_eslesti', 'yuvarlama', 'ad_eslesti', 'kimlik_eslesti', 'ad_yok', 'tarih_uzak', 'toplu_odeme', 'pos', 'banka_gideri', 'transfer',
  'birden_cok_aday', 'belge_paylasilan', 'kismi_odeme_olabilir', 'tarih_disi', 'aday_yok', 'elle', 'cari_adi_gecer', 'cari_adi_kisa',
  'fatura_no_eslesti', 'fatura_no_tutar_farkli', 'cari_ogrenildi', 'hesap_ogrenildi', 'ortak_kasa',
]
/** mizan/bulgular.py, duzen.py, bankalar.py'nin ürettiği bulgu kodları */
const BULGU_KODLARI = [
  'mizan_tutmuyor', 'toplamlar_tutarsiz', 'numaralandirma_kirik', 'numaralandirma_bosluk', 'ikili_duzen', 'kdv_orani_uyumsuz',
  'kdv_orani_okunamadi', 'iban_maskeli', 'iban_gecersiz', 'banka_adi_iban_uyusmuyor', 'banka_tanimsiz', 'uyuyan_hesap', 'pos_bakiyesi',
  'ayni_banka_cok_hesap', 'bos_hesap', 'kisa_ad', 'okuma_uyarisi', 'yalniz_bakiyeli_mizan', 'alt_hesaplar_tutmuyor',
]

describe('sözlük', () => {
  it('tr ve en aynı anahtarları taşır', () => {
    expect(anahtarlar(en).sort()).toEqual(anahtarlar(tr).sort())
  })

  it('hiçbir anahtar boş değil', () => {
    for (const sozluk of [tr, en]) {
      for (const anahtar of anahtarlar(sozluk)) {
        const [bolum, ...kalan] = anahtar.split('.')
        let deger: unknown = (sozluk as Record<string, unknown>)[bolum!]
        for (const p of kalan) deger = (deger as Record<string, unknown>)[p]
        expect(String(deger).trim(), anahtar).not.toBe('')
      }
    }
  })

  it('yer tutucuları doldurur, bilinmeyeni olduğu gibi bırakır', () => {
    expect(cevir(tr, 'sunucu.sema', { sema: 3 })).toBe('Şema sürümü 3')
    expect(cevir(tr, 'sunucu.sema')).toBe('Şema sürümü {sema}')
    expect(cevir(tr, 'mizan.gruplama.harf')).toBe('harfle gruplu')
  })

  it('sunucunun her hata kodunun karşılığı var; bilinmeyen kod genel mesaja düşer', () => {
    for (const kod of SUNUCU_KODLARI) expect(hataAnahtari(new ApiHatasi(500, kod)), kod).toBe(`hata.${kod}`)
    expect(hataAnahtari(new ApiHatasi(500, 'uydurma_kod'))).toBe('hata.bilinmeyen')
    expect(hataAnahtari(new Error('x'))).toBe('hata.bilinmeyen')
  })

  it('her öneri nedeni ve kontrol kodunun iki dilde karşılığı var', () => {
    for (const kod of ONERI_NEDEN_KODLARI) {
      expect(kod in tr.oneri.neden, kod).toBe(true)
      expect(kod in en.oneri.neden, kod).toBe(true)
    }
    for (const kod of ONERI_KONTROL_KODLARI) {
      expect(kod in tr.oneri.kontrol, kod).toBe(true)
      expect(kod in en.oneri.kontrol, kod).toBe(true)
    }
  })

  it('her eşleşme nedeninin iki dilde karşılığı var', () => {
    for (const kod of ESLESME_NEDEN_KODLARI) {
      expect(kod in tr.eslesmeNeden, kod).toBe(true)
      expect(kod in en.eslesmeNeden, kod).toBe(true)
    }
  })

  it('her belge uyarı kodunun iki dilde karşılığı var', () => {
    for (const kod of EKSTRE_UYARI_KODLARI) {
      expect(kod in tr.ekstreUyari, kod).toBe(true)
      expect(kod in en.ekstreUyari, kod).toBe(true)
    }
    for (const kod of BELGE_UYARI_KODLARI) {
      expect(kod in tr.belgeUyari, kod).toBe(true)
      expect(kod in en.belgeUyari, kod).toBe(true)
    }
  })

  it('her bulgu kodunun iki dilde karşılığı var', () => {
    for (const kod of BULGU_KODLARI) {
      expect(kod in tr.bulgu, kod).toBe(true)
      expect(kod in en.bulgu, kod).toBe(true)
    }
  })
})
