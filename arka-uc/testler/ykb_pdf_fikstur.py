"""
Yapı Kredi "Hesap Hareketleri" PDF fikstürü (T-5 b) — gerçek örneğin (Tuğçe'nin paketi, 18.11; depoda değil) DÜZENİ, uydurma değerlerle:
ASCII harfler (fikstür yazı tipi WinAnsi; okuyucu etiketleri düzleştirerek karşılaştırır), sahte unvan, IBAN ve tutarlar.
Gerçek belgenin iki özelliği bilerek taklit edilir:
1. Sayfa altlığı (banka adı, sicil, Mersis, adres) içerik akışında sayfanın BAŞINDA çizilir ama sayfanın altında durur: yerleşim
   kipinde sona, düz akışta başa düşer.
2. Çok satırlı açıklamada ana satır (tarih, saat, işlem, kanal, tutar, bakiye) açıklamanın SON satırıyla aynı yükseklikte; öteki
   açıklama satırları onun üstünde. Çizim sırası: tarih, saat, işlem, kanal, açıklama satırları, tutar, bakiye.
Döküm yeniden eskiye yazılır (gerçek örnekte olduğu gibi). Her üretici bayt döner.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ekstre_fikstur import YKB_IBAN
from pdf_yazici import Parca, pdf_yaz

X = {"tarih": 20, "saat": 68, "islem": 110, "kanal": 165, "aciklama": 235, "tutar": 440, "bakiye": 510}
SATIR = 9  # satır yüksekliği, pt


@dataclass
class FHareket:
    tarih: str  # gg/aa/yyyy
    saat: str
    tutar: str  # Türkçe yazım, işaretli
    bakiye: str
    aciklama: list[str]  # satır satır; son satır ana satırda
    islem: str = "Diger"
    kanal: str = "Internet - Mobil"
    # Bu hareketten SONRA çizilecek parçalar (bozuk belge fikstürleri için): (x, ana satıra göre yükseklik farkı, yazı). −(SATIR + 3)
    # bir sonraki hareketin en üst satırıdır: yerleşimde o satıra karışır, düz akışta bu hareketin ardından gelir.
    ekler: list[Parca] = field(default_factory=list)


# Yeniden eskiye: 1. sayfa üç hareket (tek, iki, üç satırlı açıklama), 2. sayfa iki hareket. Eskiden yeniye zincir:
# açılış 10.000,00 → -1.250,00 → 8.750,00 → +3.000,00 → 11.750,00 → -45,90 → 11.704,10 → +500,00 → 12.204,10 → -2.204,10 → 10.000,00
SAYFA_1 = [
    FHareket("28/09/2026", "16:40:00", "-2.204,10", "10.000,00", ["KIRA ODEMESI EYLUL"], islem="Para Gonder"),
    FHareket("15/09/2026", "09:05:12", "500,00", "12.204,10", ["GELEN FAST ORNEK MUSTERI AS", "FATURA 2026-118"]),
    FHareket("20/08/2026", "11:30:00", "-45,90", "11.704,10", ["HESAP ISLETIM UCRETI", "AGUSTOS DONEMI", "BSMV DAHIL"], kanal="Diger"),
]
SAYFA_2 = [
    FHareket("10/07/2026", "14:00:00", "3.000,00", "11.750,00", ["GELEN EFT ORNEK TICARET LTD"]),
    FHareket("02/07/2026", "10:15:00", "-1.250,00", "8.750,00", ["GIDEN EFT ORNEK TEDARIK AS", "SIPARIS 4471"], islem="Para Gonder"),
]


def _altlik() -> list[Parca]:
    return [(20, 40, "Yapi ve Kredi Bankasi A.S."), (200, 40, "Ticaret Sicil Numarasi: 99999"), (380, 40, "Merkez Adresi: Ornek Mah. 1"),
            (20, 30, "www.yapikredi.com.tr"), (200, 30, "Mersis No: 0000000000000000"), (380, 30, "Yapi Kredi Plaza Istanbul")]


def _baslik(y: float) -> list[Parca]:
    return [(X["tarih"], y, "Tarih"), (X["saat"], y, "Saat"), (X["islem"], y, "Islem"), (X["kanal"], y, "Kanal"), (X["aciklama"], y, "Aciklama"),
            (X["tutar"], y, "Islem Tutari"), (X["bakiye"], y, "Bakiye")]


def _hareket(h: FHareket, ust: float) -> tuple[list[Parca], float]:
    """Hareketin parçaları (gerçek belgenin çizim sırasıyla) ve sonraki hareketin üst yüksekliği."""
    ana = ust - (len(h.aciklama) - 1) * SATIR
    parcalar: list[Parca] = [(X["tarih"], ana, h.tarih), (X["saat"], ana, h.saat), (X["islem"], ana, h.islem), (X["kanal"], ana, h.kanal)]
    parcalar += [(X["aciklama"], ust - i * SATIR, satir) for i, satir in enumerate(h.aciklama)]
    parcalar += [(X["tutar"], ana, f"{h.tutar} TL"), (X["bakiye"], ana, f"{h.bakiye} TL")]
    return parcalar + [(x, ana + fark, yazi) for x, fark, yazi in h.ekler], ana - SATIR - 3


def belge(sayfalar: list[list[FHareket]] | None = None, iban: str = YKB_IBAN, donem: str = "01/07/2026 - 30/09/2026",
          bekleyen: str = "0,00", etiketler: list[tuple[str, str]] | None = None) -> bytes:
    """Yeniden eskiye hareketlerle döküm; varsayılan iki sayfa (SAYFA_1, SAYFA_2)."""
    sayfalar = [SAYFA_1, SAYFA_2] if sayfalar is None else sayfalar
    etiketler = etiketler if etiketler is not None else [
        ("Musteri Adi Soyadi", "ORNEK GIDA SANAYI LTD STI"), ("Musteri Numarasi", "12345678"), ("Sube", "123-ORNEK SUBESI"),
        ("Hesap Adi", "Vadesiz TL Hesabi"), ("IBAN/Hesap No", iban), ("Kullanilabilir Bakiye", "9.999,99 TL"), ("Tarih Araligi", donem)]
    cikti: list[list[Parca]] = []
    for no, hareketler in enumerate(sayfalar, start=1):
        parcalar = _altlik() + [(250, 810, "Hesap Hareketleri")]
        y = 780
        if no == 1:
            for ad, deger in etiketler:
                parcalar += [(20, y, ad), (180, y, f": {deger}")]
                y -= SATIR + 2
            y -= 10
        parcalar += _baslik(y)
        y -= SATIR + 3
        if no == 1:
            parcalar += [(X["tarih"], y, "-"), (X["saat"], y, "-"), (X["islem"], y, "-"), (X["kanal"], y, "-"),
                         (X["aciklama"], y, "Diger Bekleyen Islemler"), (X["tutar"], y, f"{bekleyen} TL"), (X["bakiye"], y, "-")]
            y -= SATIR + 3
        for h in hareketler:
            hareket_parcalari, y = _hareket(h, y)
            parcalar += hareket_parcalari
        cikti.append(parcalar)
    return pdf_yaz(cikti)
