"""
Tevkifat tablosu (T-26; K-36, K-46): mükellefin planındaki hesap adlarından çıkarılır — 360 kırılımı orana göre, "sorumlu sıfatıyla"
indirilecek KDV KDV oranına göre, matrah hesabı tevkifat koduna göre, tevkifatlı satış ve hesaplanan KDV orana göre, izleme çifti
(136 / 392). Adlar gerçek bütün hesaplı mizandaki yazımla (yazım hataları dahil: "TEVKİFALI", "HESAAPLANAN"); kodlar ve tutarlar
uydurma. Kırılırsa: tevkifatlı fatura yanlış 360 kırılımına (beyannameye yanlış satırdan) ya da tek KDV satırına yazılır.
"""

from __future__ import annotations

from decimal import Decimal

from uygulama.oneri.plan_secici import Plan
from uygulama.oneri.tevkifat import onda_oran, tablo_cikar

_ADLAR = [
    ("136", "DİĞER ÇEŞİTLİ ALACAKLAR", None, False), ("136.01", "DİĞER ÇEŞİTLİ ALACAKLAR", "136", False),
    ("136.01.001", "TEVKİFATLI KDV ALACAĞI HS", "136.01", True),
    ("191", "İNDİRİLECEK KDV", None, False), ("191.108", "Yurtiçi Tevkifatsız Alımlar İçin Ödenen KDV", "191", False),
    ("191.108.20", "%20 İndirilecek KDV - Yurtiçi Tevkifatsız Alımlar İçin Ödenen", "191.108", True),
    ("191.109", "Sorumlu Sıfatıyla Alımlar İçin Ödenen KDV", "191", False),
    ("191.109.20", "%20 İndirilecek KDV - Sorumlu Sıfatıyla Alımlar İçin Ödenen", "191.109", True),
    ("191.109.10", "%10 İndirilecek KDV", "191.109", True),  # adında "sorumlu" yok ama üst hesabı sorumlu
    ("360", "ÖDENECEK VERGİ VE FONLAR", None, False), ("360.01", "ÖDENECEK VERGİ VE FONLAR", "360", False),
    ("360.01.002", "ÖDENECEK KDV", "360.01", True), ("360.01.008", "5/10 TEVKİFALI ÜRÜNLER", "360.01", True),
    ("360.01.010", "TEVKİFATLI KDV 3/10", "360.01", True), ("360.01.012", "ÖDENECEK 5/10 STOPAJ", "360.01", True),  # tevkif demiyor: alınmaz
    ("391", "HESAPLANAN KDV", None, False), ("391.01", "HESAPLANAN KDV", "391", False), ("391.01.008", "%20 KDV", "391.01", True),
    ("391.01.009", "HESAAPLANAN KDV 7/10 TEVKİFATLI", "391.01", True), ("391.01.011", "HESAPLANAN KDV  4/10 TEVKİFATLI", "391.01", True),
    ("392", "DİĞER KDV", None, False), ("392.01", "DİĞER KDV TEVKİFATLARDAN DOĞAN", "392", True),
    ("600", "YURTİÇİ SATIŞLAR", None, False), ("600.01", "YURTİÇİ SATIŞLAR", "600", False), ("600.01.008", "%20 SATIŞLAR", "600.01", True),
    ("600.01.009", "YURTİÇİ SATIŞLAR 7/10 TEVKİFATLI", "600.01", True), ("600.01.011", "YURTİÇİ SATIŞLAR 4/10 TEVKİFATLI", "600.01", True),
    ("740", "HİZMET ÜRETİM MALİYETİ", None, False), ("740.01", "HİZMET ÜRETİM MALİYETİ", "740", False),
    ("740.01.001", "DEMİR ÇELİK 627", "740.01", True),
    ("770", "GENEL YÖNETİM GİDERLERİ", None, False), ("770.01", "GENEL YÖNETİM GİDERLERİ", "770", False),
    ("770.01.027", "TEVKİFATLI İNTERNET REKLAM 625", "770.01", True), ("770.01.028", "KIRTASİYE", "770.01", True),
]


def plan_kur(ek: list[tuple[str, str, str | None, bool, str]] | None = None) -> Plan:
    """Adlardan plan; ek: (kod, ad, üst, yaprak, borç) — aynı anahtarda ikinci aday için."""
    satirlar = [{"kod": k, "ad": a, "ust": u, "yaprak": y, "borc": Decimal("100"), "alacak": Decimal("0")} for k, a, u, y in _ADLAR]
    satirlar += [{"kod": k, "ad": a, "ust": u, "yaprak": y, "borc": Decimal(b), "alacak": Decimal("0")} for k, a, u, y, b in (ek or [])]
    return Plan.satirlardan(satirlar, {"kdv": []})


def test_onda_oran():
    assert [onda_oran(a) for a in ("5/10 TEVKİFALI ÜRÜNLER", "TEVKİFATLI KDV 3/10", "10/10 tam", "15/10", "%20 KDV", "2 / 10")] == [50, 30, 100, None, None, 20]


def test_tablo_gercek_adlardan():
    t = tablo_cikar(plan_kur())
    assert {o: k.hesap.kod for o, k in t.kesinti.items()} == {50: "360.01.008", 30: "360.01.010"}, "adında tevkif demeyen 360 alınmaz"
    assert {o: k.hesap.kod for o, k in t.sorumlu.items()} == {20: "191.109.20", 10: "191.109.10"}, "üst hesabı 'sorumlu' diyen de sorumlu"
    assert t.sorumlu_kodlari == {"191.109.20", "191.109.10"}
    assert {kod: k.hesap.kod for kod, k in t.matrah.items()} == {"627": "740.01.001", "625": "770.01.027"}
    assert {o: k.hesap.kod for o, k in t.satis.items()} == {70: "600.01.009", 40: "600.01.011"}
    assert {o: k.hesap.kod for o, k in t.hesaplanan.items()} == {70: "391.01.009", 40: "391.01.011"}
    assert (t.izleme_alacak.hesap.kod, t.izleme_borc.hesap.kod) == ("136.01.001", "392.01")  # type: ignore[union-attr]
    assert not any(k.ikili for k in [*t.kesinti.values(), *t.sorumlu.values(), *t.matrah.values()])


def test_ayni_anahtarda_iki_hesap_en_cok_kullanilan_ve_ikili():
    t = tablo_cikar(plan_kur([("360.01.020", "TEVKİFAT 5/10 HİZMET", "360.01", True, "900")]))
    assert (t.kesinti[50].hesap.kod, t.kesinti[50].ikili) == ("360.01.020", True), "daha çok kullanılan seçilir, ikili işaretlenir"


def test_plan_yoksa_ya_da_ad_yoksa_tablo_bos():
    assert tablo_cikar(None).bos_mu()
    sade = Plan.satirlardan([{"kod": "360.01.001", "ad": "ÖDENECEK KDV", "ust": None, "yaprak": True, "borc": 1, "alacak": 0}], {})
    assert tablo_cikar(sade).bos_mu()


def test_tevkifatsiz_adlar_tevkifatli_sayilmaz():
    """"Yurtiçi Tevkifatsız Alımlar" olağan KDV hesabıdır (gerçek plan): adında "tevkif" geçse de tevkifatlı sayılmaz."""
    t = tablo_cikar(plan_kur([("600.01.030", "YURTİÇİ TEVKİFATSIZ SATIŞLAR 7/10", "600.01", True, "900")]))
    assert {o: k.hesap.kod for o, k in t.satis.items()} == {70: "600.01.009", 40: "600.01.011"}
