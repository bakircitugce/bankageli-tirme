/**
 * Banka günü fişinin hareketleri (T-9 c) — onay panelinde "Belgeyi göster": fişe giren her hareket (açıklama, eşleşme türü, tutar).
 * Belge içeriği sunucunun yazdığı gün içeriğidir (eslestirme/fis.py): fatura gibi değil, bu yüzden ayrı ve sade bir liste.
 */
import { tutarYaz } from '../../bicim/tutar'
import { useCeviri } from '../../i18n/DilSaglayici'

export interface BankaGunu {
  hesap: string
  tarih: string
  hareketler: { hareket_id: string; tur: 'fatura' | 'cari' | 'pos' | 'banka_gideri' | 'transfer'; tutar: string; aciklama: string }[]
}

export default function BankaFisiOzeti({ gun }: { gun: BankaGunu }) {
  const { t, dil } = useCeviri()
  return (
    <table className="w-full text-sm">
      <tbody className="divide-y divide-slate-100">
        {gun.hareketler.map((h) => (
          <tr key={h.hareket_id}>
            <td className="py-1.5 pr-3 text-slate-700">{h.aciklama}</td>
            <td className="py-1.5 pr-3 text-xs text-slate-500">{t(`eslesme.tur.${h.tur}`)}</td>
            <td className={`py-1.5 text-right tabular-nums ${Number(h.tutar) < 0 ? 'text-hata' : 'text-slate-800'}`}>{tutarYaz(h.tutar, dil)}</td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}
