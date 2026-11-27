/** Hesabım — oturumdaki kişinin bilgileri (ad, kullanıcı adı, rol, büro) ve şifre değiştirme formu. */
import SifreFormu from '../bilesenler/hesap/SifreFormu'
import { Rozet, SayfaBasligi } from '../bilesenler/ortak'
import Sayfa from '../bilesenler/Sayfa'
import { basHarfler } from '../bicim/ad'
import { useCeviri } from '../i18n/DilSaglayici'
import { useOturum } from '../oturum/OturumSaglayici'

export default function Hesabim() {
  const { t } = useCeviri()
  const { kullanici } = useOturum()
  if (!kullanici) return null
  const satirlar = [
    { anahtar: 'hesap.adSoyad', deger: kullanici.ad_soyad },
    { anahtar: 'hesap.kullaniciAdi', deger: kullanici.kullanici_adi },
    { anahtar: 'hesap.buro', deger: kullanici.buro.ad },
  ] as const
  return (
    <Sayfa genislik="max-w-4xl">
      <SayfaBasligi baslik={t('hesap.baslik')} altBaslik={t('hesap.altBaslik')} />
      <div className="grid gap-5 lg:grid-cols-2">
        <section className="kart p-6">
          <div className="flex items-center gap-4">
            <span className="flex h-14 w-14 items-center justify-center rounded-full bg-gradient-to-br from-vurgu to-ana-acik text-base font-semibold text-white" aria-hidden="true">
              {basHarfler(kullanici.ad_soyad)}
            </span>
            <div>
              <div className="text-lg font-semibold text-slate-900">{kullanici.ad_soyad}</div>
              <Rozet ton={kullanici.rol === 'yonetici' ? 'vurgu' : 'notr'}>{t(`kullanici.rolAd.${kullanici.rol}`)}</Rozet>
            </div>
          </div>
          <dl className="mt-6 divide-y divide-slate-100 text-sm">
            {satirlar.map((s) => (
              <div key={s.anahtar} className="flex justify-between gap-4 py-2.5">
                <dt className="text-slate-500">{t(s.anahtar)}</dt>
                <dd className={`font-medium text-slate-800 ${s.anahtar === 'hesap.kullaniciAdi' ? 'kod text-slate-800' : ''}`}>{s.deger}</dd>
              </div>
            ))}
          </dl>
        </section>
        <SifreFormu />
      </div>
    </Sayfa>
  )
}
