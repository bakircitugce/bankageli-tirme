"""
Gelir tablosu (Tekdüzen Hesap Planı) — Constat'ta ONAYLANAN dönem kayıtlarından 6xx hesap akışları.

🟢 Neden canlı veriyle DOĞRU (bilançonun aksine): 6xx hesapları dönem-akış (sonuç) hesabıdır, her hesap dönemi sıfırdan
başlar; açılış bakiyesi taşımaz. Bu yüzden Constat'ın dönem içi kayıtlarından kurulan canlı mizanın 6xx satırları, gelir
tablosunu eksiksiz ve doğru verir. (Bilanço 1-5xx dönem SONU bakiyesi ister → açılış bakiyesi gerektirir → canlı veriyle yapılmaz.)

Her hesabın kâra katkısı = alacak − borç (gelir alacakta +, gider/indirim borçta −). Dönem net kârı = bütün 6xx katkılarının
toplamı. Kapanış hesapları (690 Dönem Kârı/Zararı, 692 Dönem Net Kârı) HARİÇ (çift sayımı önler); 691 (vergi karşılığı) dahildir.
Bölümler Tekdüzen'e göre; ara toplam, kendinden önceki bölümlerin işaretli kümülatifidir. Saf: ucun doğruladığı mizan
satırlarından türetir — mizan SQL'e karşı ayrıca doğrulandığı için (rapor/api.py) gelir tablosu o bütünlüğü miras alır.
toplam_6xx, bütün sınıflandırmanın tutup tutmadığını uç _tutmali ile denetlesin diye döner (sınıflanmamış 6xx kök varsa rapor verilmez).
"""

from __future__ import annotations

from decimal import Decimal

from .kaynak import SIFIR

# (anahtar, işaret: +1 gelir / −1 gider-indirim, kökler)
BOLUMLER: tuple[tuple[str, int, tuple[str, ...]], ...] = (
    ("brut_satislar", 1, ("600", "601", "602")),
    ("satis_indirimleri", -1, ("610", "611", "612")),
    ("satis_maliyeti", -1, ("620", "621", "622", "623")),
    ("faaliyet_giderleri", -1, ("630", "631", "632")),
    ("diger_olagan_gelir", 1, ("640", "641", "642", "643", "644", "645", "646", "647", "648", "649")),
    ("diger_olagan_gider", -1, ("653", "654", "655", "656", "657", "658", "659")),
    ("finansman_giderleri", -1, ("660", "661")),
    ("olagandisi_gelir", 1, ("671", "679")),
    ("olagandisi_gider", -1, ("680", "681", "689")),
    ("vergi_karsiligi", -1, ("691",)),
)
# Hangi bölümden SONRA ara toplam çizilir → ara toplamın anahtarı
ARA_TOPLAMLAR: dict[str, str] = {
    "satis_indirimleri": "net_satislar",
    "satis_maliyeti": "brut_satis_kari",
    "faaliyet_giderleri": "faaliyet_kari",
    "finansman_giderleri": "olagan_kar",
    "olagandisi_gider": "donem_kari",
    "vergi_karsiligi": "donem_net_kari",
}
KAPANIS = {"690", "692"}  # dönem kârı/zararı ve net kârı: kapanış hesabı — gelir tablosunda ayrı satır değil


def _m(d: Decimal) -> str:
    return format(d, "f")


def hesapla(mizan_satirlar: list[dict[str, object]]) -> dict[str, object]:
    """Canlı mizanın kök (kademe 0) 6xx satırlarından Tekdüzen gelir tablosu. mizan_satirlar: rapor.mizan.mizan()'ın 'satirlar'ı."""
    katki: dict[str, Decimal] = {}
    toplam_6xx = SIFIR
    for s in mizan_satirlar:
        kod = str(s["kod"])
        if s.get("kademe") != 0 or not kod.startswith("6") or kod in KAPANIS:
            continue
        net = Decimal(str(s["alacak"])) - Decimal(str(s["borc"]))  # gelir +, gider −
        katki[kod] = katki.get(kod, SIFIR) + net
        toplam_6xx += net

    satirlar: list[dict[str, object]] = []
    kumulatif = SIFIR
    for anahtar, isaret, kokler in BOLUMLER:
        pay = sum((katki.get(k, SIFIR) for k in kokler), SIFIR)  # işaretli (gelir +, gider −)
        gorunen = pay if isaret == 1 else -pay  # ekranda gider pozitif büyüklük olarak; işaret etikette "(−)"
        satirlar.append({"anahtar": anahtar, "tur": "bolum", "isaret": isaret, "tutar": _m(gorunen)})
        kumulatif += pay
        ara = ARA_TOPLAMLAR.get(anahtar)
        if ara is not None:
            satirlar.append({"anahtar": ara, "tur": "sonuc" if ara == "donem_net_kari" else "ara_toplam", "tutar": _m(kumulatif)})

    return {"satirlar": satirlar, "donem_net_kari": _m(kumulatif), "toplam_6xx": _m(toplam_6xx), "kar": kumulatif >= SIFIR}
