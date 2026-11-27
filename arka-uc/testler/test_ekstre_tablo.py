"""
Tablo katmanı ve eşleme: Excel sayı hücresi ham yazımdan kesin (kuruştan küçük hane açık hata), formül değeri yoksa hata, CSV ayracı
ve kodlama, tutar yazımı oylaması, tarih yazımları; IBAN → 102 hesabı (birebir, maskeli desen, bankanın tek hesabı, eşleşme yok).
Kırılırsa: float yuvarlaması kuruş kaybettirir ya da ekstre yanlış banka hesabına bağlanır.
"""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal

import pytest

from ekstre_fikstur import ISB_IBAN, TEB_IBAN, YKB_IBAN, ZIRAAT_IBAN, maskeye_uyan_iban, xlsx_bayt
from uygulama.ekstre import tablo
from uygulama.ekstre.eslesme import hesap_eslestir
from uygulama.ekstre.model import Ekstre, OkumaHatasi

D = Decimal


def test_excel_sayi_hucresi_ham_yazimdan():
    satirlar = tablo.satirlari_oku(xlsx_bayt([[4.35, 1234567.89, 7, "1.234,56"]]), "xlsx")
    hucreler = satirlar[0]
    assert isinstance(hucreler[0], tablo.HamSayi) and tablo.tutar_hucresi(hucreler[0], "tr") == D("4.35")
    assert tablo.tutar_hucresi(hucreler[1], "tr") == D("1234567.89") and tablo.tutar_hucresi(hucreler[2], "tr") == D("7.00")
    assert tablo.tutar_hucresi(hucreler[3], "tr") == D("1234.56")
    assert tablo.excel_ham_sayi("4.3499999999999996") == D("4.35"), "Excel'in 4,35 için yazdığı 17 haneli yazım"
    with pytest.raises(OkumaHatasi):
        tablo.excel_ham_sayi("100.001")
    assert tablo.excel_ham_sayi("12345678901234.5") == D("12345678901234.50"), "tam kuruş yazımında büyüklük sınırı yok"
    with pytest.raises(OkumaHatasi):
        tablo.excel_ham_sayi("12345678901234.567"), "10^13 üstünde kuruştan küçük hane: ikili sayı kuruşu ayırt edemez"


def test_formul_degeri_yoksa_hata():
    satirlar = tablo.satirlari_oku(xlsx_bayt([["=A2*2", 5]]), "xlsx")
    assert satirlar[0][0] is tablo.HESAPLANMAMIS
    with pytest.raises(OkumaHatasi):
        tablo.tutar_hucresi(satirlar[0][0], "tr")
    assert tablo.tutar_hucresi(None, "tr") is None, "boş hücre sıfır değil, yok"


def test_csv_ayrac_ve_kodlama():
    assert tablo.satirlari_oku("a;b;c\n1;2;3\n".encode("utf-8"), "csv") == [["a", "b", "c"], ["1", "2", "3"]]
    assert tablo.satirlari_oku("a,b\n1,2\n".encode("utf-8"), "csv") == [["a", "b"], ["1", "2"]]
    assert tablo.satirlari_oku("a\tb\n1\t2\nx\ty\n".encode("utf-8"), "csv")[1] == ["1", "2"]
    assert tablo.satirlari_oku("Açıklama;Tutar\nKİRA;1,00\n".encode("cp1254"), "csv")[1][0] == "KİRA"
    with pytest.raises(OkumaHatasi):
        tablo.satirlari_oku(b"\x00\x01", "csv")


def test_tutar_yazimi_oylamasi_ve_cozumu():
    assert tablo.tutar_bicimi_sec(["1.234,56", "-5,00", "1.000"]) == "tr"
    assert tablo.tutar_bicimi_sec(["1,234.56", "5.00"]) == "en"
    assert tablo.tutar_bicimi_sec(["1.234", "x", None]) == "belirsiz"
    with pytest.raises(OkumaHatasi):
        tablo.tutar_bicimi_sec(["1.234,56", "1,234.56"])
    assert tablo.tutar_coz("1.000", "tr") == D("1000.00") and tablo.tutar_coz("1,000", "en") == D("1000.00")
    assert tablo.tutar_coz("-1.234,56 TL", "tr") == D("-1234.56") and tablo.tutar_coz("(50,00)", "tr") == D("-50.00") and tablo.tutar_coz("12,5-", "tr") == D("-12.50")
    assert tablo.tutar_coz("1234.56", "belirsiz") == D("1234.56")
    with pytest.raises(OkumaHatasi):
        tablo.tutar_coz("1,234.567", "en")
    with pytest.raises(OkumaHatasi):
        tablo.tutar_coz("abc", "tr")


def test_tarih_yazimlari():
    assert tablo.tarih_hucresi("25.09.2026") == date(2026, 9, 25)
    assert tablo.tarih_hucresi("25/09/2026-14:30:08") == date(2026, 9, 25)
    assert tablo.tarih_hucresi("2026-09-25") == date(2026, 9, 25)
    assert tablo.tarih_hucresi(datetime(2026, 9, 25, 10, 0)) == date(2026, 9, 25)
    for bozuk in ("31.02.2026", "2026/09/25", "bugün", None):
        with pytest.raises(OkumaHatasi):
            tablo.tarih_hucresi(bozuk)
    assert tablo.metin(datetime(2026, 9, 25, 10, 5)) == "25.09.2026 10:05"


def _ekstre(iban: str = "", hesap_no: str = "", banka: str = "") -> Ekstre:
    return Ekstre("hareket_tablosu/1", "xlsx", banka, iban, hesap_no, "TRY", date(2026, 10, 1), date(2026, 10, 31), None, None, [])


HESAPLAR = [
    {"kod": "102.01.001", "ad": f"ZİRAAT BANKASI {ZIRAAT_IBAN}"}, {"kod": "102.01.002", "ad": "AKBANK T.A.Ş."},
    {"kod": "102.01.003", "ad": "Halkbank TR56000120000123******4455"}, {"kod": "102.01.004", "ad": f"VAKIFBANK {ISB_IBAN}"},
    {"kod": "102.01.005", "ad": f"TEB {TEB_IBAN}"}, {"kod": "108.01.001", "ad": "POS"},
]


def test_hesap_eslesmesi():
    assert hesap_eslestir(HESAPLAR, _ekstre(iban=ZIRAAT_IBAN)) == ("102.01.001", f"ZİRAAT BANKASI {ZIRAAT_IBAN}", "iban")
    halk = maskeye_uyan_iban("TR56000120000123******4455")
    assert hesap_eslestir(HESAPLAR, _ekstre(iban=halk))[0::2] == ("102.01.003", "iban_maskeli"), "plandaki maskeli IBAN'a uyan açık IBAN"
    assert hesap_eslestir(HESAPLAR, _ekstre(hesap_no=TEB_IBAN[:10] + "******" + TEB_IBAN[16:], banka="TEB"))[0::2] == ("102.01.005", "iban_maskeli"), "ekstredeki maskeli IBAN plandaki açığa uyar"
    assert hesap_eslestir(HESAPLAR, _ekstre(banka="Akbank"))[0::2] == ("102.01.002", "banka"), "IBAN yok ama bankanın tek hesabı var"
    assert hesap_eslestir(HESAPLAR, _ekstre(iban=YKB_IBAN, banka="Yapı Kredi")) is None, "planda olmayan banka: eşleşme yok, elle seçilir"
    assert hesap_eslestir(HESAPLAR, _ekstre(iban=ISB_IBAN)) == ("102.01.004", f"VAKIFBANK {ISB_IBAN}", "iban"), "ad yanıltsa da IBAN birebir"
