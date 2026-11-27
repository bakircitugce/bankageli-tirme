"""
Luca fiş aktarım dosyası (T-8): şablonun sayfa adı, 15 sütunu ve biçimleri; satırlar kayıtlardan (fiş ve evrak tarihi, hesap,
borç / alacak, belge türü EF / EA, kimlik öndeki sıfırıyla); ters kayıt açıklamasıyla tanınır; dosya geri okunup kaynakla
kuruşu kuruşuna karşılaştırılır — tutar, satır sayısı ya da kayıt dengesi tutmazsa AktarimHatasi (dosya üretilmez).
Kırılırsa: Luca'ya yanlış tutar, yanlış tarih ya da eksik satır gider ve kimse fark etmez.
"""

from __future__ import annotations

import io
from dataclasses import replace
from datetime import date
from decimal import Decimal

import openpyxl
import pytest

from uygulama.aktarim import luca

KAYIT = {
    "id": "k1", "tur": "olagan", "fis_tarihi": date(2026, 11, 3), "yon": "gelen", "numara": "YIL2026000000031", "karsi_taraf_unvan": "Yıldız Yem San. A.Ş.",
    "tarih": date(2026, 10, 5), "belge_turu": "efatura", "karsi_taraf_kimlik": "0123456789",
    "satirlar": [{"hesap_kodu": "153.01.001", "borc": "12860.00", "alacak": "0.00", "aciklama": "Piliç yemi"},
                 {"hesap_kodu": "191.01.020", "borc": "2572.00", "alacak": "0.00", "aciklama": "KDV %20"},
                 {"hesap_kodu": "320.03.001", "borc": "0.00", "alacak": "15432.00", "aciklama": ""}],
}
TERS = {**KAYIT, "id": "k2", "tur": "ters", "fis_tarihi": date(2026, 11, 18), "belge_turu": "earsiv",
        "satirlar": [{**s, "borc": s["alacak"], "alacak": s["borc"]} for s in KAYIT["satirlar"]]}


def test_sablon_ve_satirlar():
    satirlar = luca.satirlar([KAYIT, TERS])
    icerik = luca.dosya_yaz(satirlar)
    luca.dogrula(icerik, satirlar)
    sayfa = openpyxl.load_workbook(io.BytesIO(icerik)).worksheets[0]
    assert sayfa.title == "Fiş Aktarım Şablon"
    assert [h.value for h in sayfa[1]] == list(luca.SUTUNLAR) and len(luca.SUTUNLAR) == 15
    assert [sayfa.cell(row=2, column=i).number_format for i in (2, 6, 8, 9, 15)] == ["dd/mm/yyyy", "dd/mm/yyyy", "#,##0.00", "#,##0.00", "@"]
    ilk = [sayfa.cell(row=2, column=i).value for i in range(1, 16)]
    assert ilk[0] is None, "Fiş No boş: numarayı Luca verir"
    assert (ilk[1].date(), ilk[2], ilk[3], ilk[4], ilk[5].date(), ilk[6], ilk[7], ilk[8], ilk[10], ilk[14]) == (
        date(2026, 11, 3), "Alış faturası YIL2026000000031 · Yıldız Yem San. A.Ş.", "153.01.001", "YIL2026000000031", date(2026, 10, 5), "Piliç yemi",
        12860, None, "EF", "0123456789"), "kimlik metin: öndeki sıfır kaybolmaz"
    son = [sayfa.cell(row=7, column=i).value for i in (2, 3, 4, 8, 9, 11)]
    assert (son[0].date(), son[1], son[2], son[3], son[4], son[5]) == (date(2026, 11, 18), "Ters kayıt: Alış faturası YIL2026000000031 · Yıldız Yem San. A.Ş.",
                                                                       "320.03.001", 15432, None, "EA")
    assert sum((s.borc for s in satirlar), Decimal("0")) == sum((s.alacak for s in satirlar), Decimal("0")) == Decimal("30864.00")


@pytest.mark.parametrize("bozma", ["tutar", "satir", "tarih", "denge"])
def test_dogrulama_tutmayani_yakalar(bozma: str):
    satirlar = luca.satirlar([KAYIT])
    icerik = luca.dosya_yaz(satirlar)
    if bozma == "tutar":
        beklenen = [replace(satirlar[0], borc=satirlar[0].borc + Decimal("0.01")), *satirlar[1:]]
    elif bozma == "satir":
        beklenen = satirlar[:-1]
    elif bozma == "tarih":
        beklenen = [replace(satirlar[0], fis_tarihi=date(2026, 11, 4)), *satirlar[1:]]
    else:  # dosya kaynakla aynı ama kaynağın kendisi dengesiz: kayıt borç ≠ alacak
        dengesiz = luca.satirlar([{**KAYIT, "satirlar": [*KAYIT["satirlar"][:2], {**KAYIT["satirlar"][2], "alacak": "15431.99"}]}])
        icerik, beklenen = luca.dosya_yaz(dengesiz), dengesiz
    with pytest.raises(luca.AktarimHatasi):
        luca.dogrula(icerik, beklenen)


def test_buyuk_tutar_kurusu_korunur():
    buyuk = {**KAYIT, "satirlar": [{"hesap_kodu": "153.01.001", "borc": "99999999999.99", "alacak": "0.00", "aciklama": ""},
                                   {"hesap_kodu": "320.03.001", "borc": "0.00", "alacak": "99999999999.99", "aciklama": ""}]}
    satirlar = luca.satirlar([buyuk])
    luca.dogrula(luca.dosya_yaz(satirlar), satirlar)  # Excel ikili sayısı kuruşa en yakın sayı: geri okumada aynı kuruş
