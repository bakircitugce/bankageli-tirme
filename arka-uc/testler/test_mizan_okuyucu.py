"""
Mizan Excel okuyucu. Kırılırsa: sütunlar kayar (ilk denemede tam bu oldu: sıkıştırarak okuyunca boş bakiye hizayı bozdu),
tutarlar yanlış okunur ya da okunamayan dosya sessizce boş sonuç verir.
"""

from __future__ import annotations

import io
from datetime import date
from decimal import Decimal

import openpyxl
import pytest

from uygulama.mizan.excel_okuyucu import MizanOkumaHatasi, oku
from mizan_fikstur import mizan_calisma_kitabi, mizan_ikinci_duzen


def _satir(belge, kod):
    return next(s for s in belge.satirlar if s.kod == kod)


def test_ust_bilgi_ve_baslik_bulunur():
    belge = oku(mizan_calisma_kitabi())
    assert belge.isletme == "ÖRNEK GIDA SAN. VE TİC. LTD. ŞTİ."
    assert belge.donem == "01/01/2026 - 31/12/2026"
    assert (belge.baslangic, belge.bitis) == (date(2026, 1, 1), date(2026, 12, 31))
    assert belge.baslik_satiri == 7 and belge.sayfa == "mizan"
    assert belge.uyarilar == []


def test_tutarlar_sabit_sutundan_okunur_bos_bakiye_hizayi_bozmaz():
    belge = oku(mizan_calisma_kitabi())
    akbank = _satir(belge, "102.01.002")  # borç = alacak, iki bakiye de boş
    assert (akbank.borc, akbank.alacak, akbank.borc_bakiyesi, akbank.alacak_bakiyesi) == (Decimal("200000.00"), Decimal("200000.00"), Decimal("0.00"), Decimal("0.00"))
    assert akbank.para_birimi == "TL"
    ust = _satir(belge, "102")
    assert ust.para_birimi is None and ust.borc == Decimal("701010.30")


def test_toplam_satiri_ham_sayidan_kurusa_yuvarlanir():
    belge = oku(mizan_calisma_kitabi())
    assert belge.toplam_satiri is not None
    sinif_borc = sum(s.borc for s in belge.satirlar if len(s.kod) == 1)
    assert belge.toplam_satiri[0] == belge.toplam_satiri[1] == sinif_borc
    assert str(belge.toplam_satiri[0]).endswith((".00", ".30", ".60")) and belge.toplam_satiri[0].as_tuple().exponent == -2


def test_sayi_tutarlar_ve_bakiyesiz_dokum():
    belge = oku(mizan_calisma_kitabi(metin_tutar=False, bakiye_sutunlari=False, toplam_satiri=False))
    kasa = _satir(belge, "100.01.001")
    assert kasa.borc == Decimal("150000.00") and kasa.borc_bakiyesi == Decimal("60000.00") and kasa.alacak_bakiyesi == Decimal("0.00")
    assert belge.toplam_satiri is None


def test_baslik_baska_sutun_ve_satirda_da_bulunur():
    belge = oku(mizan_calisma_kitabi(baslik_satiri=12, baslangic_sutunu=1))
    assert belge.baslik_satiri == 12 and len(belge.satirlar) > 30


def test_sayi_olarak_kaydedilmis_kod_uyari_verir():
    belge = oku(mizan_calisma_kitabi(kodlar_sayi=True))
    assert any("sayı olarak" in u for u in belge.uyarilar)


def test_basliksiz_dosya_acik_hata():
    kitap = openpyxl.Workbook()
    kitap.active.cell(1, 1, "rastgele")
    tampon = io.BytesIO()
    kitap.save(tampon)
    with pytest.raises(MizanOkumaHatasi, match="başlığı bulunamadı"):
        oku(tampon.getvalue())


def test_excel_olmayan_dosya_acik_hata():
    with pytest.raises(MizanOkumaHatasi, match="açılamadı"):
        oku(b"bu bir excel degil")


def test_ikinci_duzen_isletme_tarih_araligi_ve_genel_toplam():
    """Müşavirin programının düzeni (T-24, gerçek bakiyeli ve açık mizandan): işletme adı etiketsiz, iki tarih tek hücrede, son satır
    "GENEL TOPLAM :". Kırılırsa: mizanın dönem sonu mali yıl sonu sanılır (eski hata: 30.09 yerine 31.12; mizan yaşı ve "eski mizan"
    uyarısı yanlış hesaplanır), GENEL TOPLAM hesap kodu sanılıp okuma uyarısı çıkar ve üçüncü toplam yolu kaybolur, işletme adı boş kalır."""
    belge = oku(mizan_ikinci_duzen())
    assert (belge.isletme, belge.donem) == ("ÖRNEK GIDA SAN. VE TİC. LTD. ŞTİ.", "01/01/2026-31/12/2026")
    assert (belge.baslangic, belge.bitis) == (date(2026, 1, 1), date(2026, 9, 30)), "bitiş tarih aralığının sonu, mali yıl sonu değil"
    assert belge.uyarilar == [] and belge.toplam_satiri is not None and belge.baslik_satiri == 6
    assert belge.toplam_satiri[0] == belge.toplam_satiri[1] and belge.toplam_satiri[0] > 0, "GENEL TOPLAM satırı okunur (sayı hücresi)"
    assert _satir(belge, "120.01.0001").borc == Decimal("5000.00"), "tutarlar sayı hücresinden"


def test_etiketsiz_ust_satir_birden_coksa_isletme_tahmin_edilmez():
    """İşletme adı ancak tek etiketsiz satır varsa alınır. Kırılırsa: başlığın üstündeki herhangi bir yazı (not, kullanıcı adı) işletme
    adı diye kaydedilir."""
    assert oku(mizan_ikinci_duzen(ek_ust_satir="HAZIRLAYAN MUHASEBE")).isletme == ""
    assert oku(mizan_ikinci_duzen(isletme=None)).isletme == ""
