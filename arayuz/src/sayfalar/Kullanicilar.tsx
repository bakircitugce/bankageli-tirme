/**
 * Kullanıcılar — yalnız yönetici: büronun kullanıcıları (rol ve durum rozetleriyle), yeni kullanıcı, hesabı kapatma, şifre sıfırlama.
 * Satır işleri KullaniciSatiri'nda; burada liste durumu ve bildirimler. Kendi hesabı kapatılamaz, şifresi buradan değişmez (Hesabım).
 */
import { Plus } from 'lucide-react'
import { useEffect, useState } from 'react'
import { hataAnahtari } from '../api/hataMesaji'
import { kullaniciListesi, kullaniciPasiflestir, kullaniciSifreSifirla, type Kullanici } from '../api/kullanicilar'
import { IskeletListe } from '../bilesenler/durum'
import KullaniciSatiri from '../bilesenler/kullanici/KullaniciSatiri'
import YeniKullaniciFormu from '../bilesenler/kullanici/YeniKullaniciFormu'
import { Bildirim, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'

type Durum = { tur: 'yukleniyor' } | { tur: 'hazir'; liste: Kullanici[] } | { tur: 'hata'; hata: unknown }

export default function Kullanicilar() {
  const { t } = useCeviri()
  const { kullanici: ben } = useOturum()
  const [durum, durumAyarla] = useState<Durum>({ tur: 'yukleniyor' })
  const [formAcik, formAcikAyarla] = useState(false)
  const [mesaj, mesajAyarla] = useState<{ ton: 'basari' | 'hata'; metin: string } | null>(null)

  useEffect(() => {
    kullaniciListesi().then((liste) => durumAyarla({ tur: 'hazir', liste }), (hata: unknown) => durumAyarla({ tur: 'hata', hata }))
  }, [])

  async function kapat(k: Kullanici) {
    try {
      await kullaniciPasiflestir(k.id)
      durumAyarla((d) => (d.tur === 'hazir' ? { tur: 'hazir', liste: d.liste.map((x) => (x.id === k.id ? { ...x, etkin: false } : x)) } : d))
      mesajAyarla({ ton: 'basari', metin: t('kullanici.kapatildi', { ad: k.ad_soyad }) })
    } catch (hata) {
      mesajAyarla({ ton: 'hata', metin: t(hataAnahtari(hata)) })
    }
  }

  async function sifirla(k: Kullanici, yeniSifre: string) {
    // Alan hatası (zayıf şifre) satırda gösterilir: fırlatılır; başarı buradan bildirilir
    await kullaniciSifreSifirla(k.id, yeniSifre)
    mesajAyarla({ ton: 'basari', metin: t('kullanici.sifirlandi', { ad: k.ad_soyad }) })
  }

  return (
    <Sayfa genislik="max-w-4xl">
      <SayfaBasligi
        baslik={t('kullanici.baslik')}
        altBaslik={durum.tur === 'hazir' ? t('kullanici.adet', { adet: durum.liste.length }) : undefined}
        sag={
          <button type="button" className="dugme-ana" onClick={() => formAcikAyarla(true)}>
            <Plus className="h-4 w-4" aria-hidden="true" />
            {t('kullanici.yeni')}
          </button>
        }
      />
      {mesaj && (
        <div className="mb-4">
          <Bildirim ton={mesaj.ton}>{mesaj.metin}</Bildirim>
        </div>
      )}
      {formAcik && (
        <div className="mb-6">
          <YeniKullaniciFormu
            vazgec={() => formAcikAyarla(false)}
            eklendi={(k) => {
              durumAyarla((d) => (d.tur === 'hazir' ? { tur: 'hazir', liste: [...d.liste, k] } : { tur: 'hazir', liste: [k] }))
              formAcikAyarla(false)
              mesajAyarla({ ton: 'basari', metin: t('kullanici.eklendi') })
            }}
          />
        </div>
      )}
      {durum.tur === 'yukleniyor' && <IskeletListe metin={t('genel.yukleniyor')} />}
      {durum.tur === 'hata' && <Bildirim ton="hata">{t(hataAnahtari(durum.hata))}</Bildirim>}
      {durum.tur === 'hazir' && (
        <div className="kart overflow-hidden">
          <div className="grid grid-cols-[1fr_auto_auto_auto] gap-4 border-b border-cizgi bg-slate-50 px-5 py-2.5 text-[12px] font-medium text-slate-500">
            <span>{t('kullanici.kisi')}</span>
            <span className="w-24">{t('kullanici.rol')}</span>
            <span className="w-20">{t('kullanici.durum')}</span>
            <span className="w-52 text-right">{t('kullanici.islemler')}</span>
          </div>
          <ul className="divide-y divide-slate-100">
            {durum.liste.map((k) => (
              <KullaniciSatiri key={k.id} k={k} benMi={k.kullanici_adi === ben?.kullanici_adi} kapat={kapat} sifirla={sifirla} />
            ))}
          </ul>
        </div>
      )}
    </Sayfa>
  )
}
