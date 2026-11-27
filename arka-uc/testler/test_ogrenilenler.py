"""
Öğrenilenler ekranının satırları (T-35 deneme), saf: tevkifat tablosu sabit sırayla (kesinti, sorumlu, matrah, satış, hesaplanan, izleme)
ve kaynağıyla, matrahta tevkifat kodunun adı; KDV dışı vergi türü sırasıyla, boş hesap "ana satıra", türün adı faturadan (yoksa resmî
listeden, o da yoksa kod); banka kalıbı ve hesabı bir kez,
sınırla ve toplam sayıyla.
Kırılırsa: ekran öğrenileni yanlış kaynakla ya da her açılışta farklı sırayla gösterir, aynı banka kalıbını tekrarlar ya da sınırsız uzar.
"""

from __future__ import annotations

from decimal import Decimal

from uygulama.eslestirme.ogrenme import Ogrenilen as BankaOgrenilen
from uygulama.ogrenilen.derle import banka_satirlari, tevkifat_satirlari, vergi_satirlari
from uygulama.oneri.plan_secici import Hesap
from uygulama.oneri.tevkifat import Kayit, Ogrenilen, TevkifatTablosu


def _k(kod: str, kaynak: str = "ad", ikili: bool = False) -> Kayit:
    return Kayit(Hesap(kod, f"AD {kod}", None, True, Decimal("0"), Decimal("0")), ikili=ikili, kaynak=kaynak)


def test_tevkifat_sirasi_ve_kaynagi():
    tablo = TevkifatTablosu(kesinti={90: _k("360.01.009"), 50: _k("360.01.005", "onay")}, sorumlu={20: _k("191.01.120", "defter")},
                            matrah={"627": _k("770.01.627", ikili=True)}, satis={50: _k("600.01.050")}, hesaplanan={50: _k("391.01.050")},
                            izleme_alacak=_k("136.01.001"), izleme_borc=_k("392.01.001"))
    satirlar = tevkifat_satirlari(tablo)
    assert [(s["rol"], s["anahtar"], s["hesap_kodu"], s["kaynak"]) for s in satirlar] == [
        ("kesinti", "50", "360.01.005", "onay"), ("kesinti", "90", "360.01.009", "ad"), ("sorumlu", "20", "191.01.120", "defter"),
        ("matrah", "627", "770.01.627", "ad"), ("satis", "50", "600.01.050", "ad"), ("hesaplanan", "50", "391.01.050", "ad"),
        ("izleme_alacak", "", "136.01.001", "ad"), ("izleme_borc", "", "392.01.001", "ad")]
    matrah = satirlar[3]
    assert matrah["etiket"] and matrah["ikili"] is True, "matrahta tevkifat kodunun adı; iki aday varsa işaretli"
    assert tevkifat_satirlari(None) == [] and tevkifat_satirlari(TevkifatTablosu()) == []


def test_vergi_tur_sirasi_ve_ana_satir():
    satirlar = vergi_satirlari({"8006": Ogrenilen("", "", "onay"), "4071": Ogrenilen("770.01.007", "MUHTELİF GİDERLER", "onay")})
    assert [(s["tur"], s["hesap_kodu"], s["ana"]) for s in satirlar] == [("4071", "770.01.007", False), ("8006", "", True)]
    adli = vergi_satirlari({"9999": Ogrenilen("770.01.007", "MUHTELİF GİDERLER", "onay"), "4080": Ogrenilen("689.01.001", "ÖİV", "onay"),
                            "4071": Ogrenilen("770.01.030", "VERGİ RESİM VE HARÇLAR", "onay")}, {"4071": "ELEKTRİK TÜKETİM VERGİSİ"})
    assert [s["tur_adi"] for s in adli] == ["ELEKTRİK TÜKETİM VERGİSİ", "Özel iletişim vergisi", "9999"], \
        "ad faturadan; faturada yoksa resmî listeden; o da yoksa kod (uydurma yok) — öneri ekranıyla aynı sıra"


def test_banka_kalibi_bir_kez_sinirla_ve_sayiyla():
    bellek = [BankaOgrenilen("100.01.001", "KASA", "ATM PARA CEKME"), BankaOgrenilen("361.01.001", "SGK", "SGK PRIM ODEMESI"),
              BankaOgrenilen("100.01.001", "KASA", "ATM PARA CEKME"), BankaOgrenilen("100.01.002", "KASA 2", "ATM PARA CEKME")]
    satirlar, sayi = banka_satirlari(bellek, 2)
    assert sayi == 3, "aynı kalıp + hesap bir kez; aynı kalıp başka hesapla ayrı satır"
    assert [(s["metin"], s["hesap_kodu"]) for s in satirlar] == [("ATM PARA CEKME", "100.01.001"), ("SGK PRIM ODEMESI", "361.01.001")]
