"""
Yevmiye defteri fikstürü (T-20) — muhasebe programının (Luca) "yevmiye defteri" Excel dökümüne BENZEYEN sahte defter. Düzen gerçek
örnekten (okuyucu.py başındaki tarif); değerler uydurma (firma, kişi, tutar). Tutarlar sayı hücresi (program öyle yazar); TOPLAM
satırı istenirse programın kayan nokta artığıyla. Fiş = yaprak satırlar; ana hesap ve ara kademe satırları buradan kurulur.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from ekstre_fikstur import xlsx_bayt

ANA_ADLAR = {"100": "KASA", "102": "BANKALAR", "120": "ALICILAR", "153": "TİCARİ MALLAR", "191": "İNDİRİLECEK KDV", "320": "SATICILAR",
             "391": "HESAPLANAN KDV", "600": "YURT İÇİ SATIŞLAR", "770": "GENEL YÖNETİM GİDERLERİ"}


@dataclass
class Fis:
    tarih: str  # "05/09/2026"
    satirlar: list[tuple[str, str, str, str, str]]  # (kod, ad, yön B/A, tutar "1234.56", açıklama)
    aciklama: str = ""
    tur: str = "MAHSUP"
    toplam_farki: str = "0"  # TOPLAM satırını bozmak için (borç tarafına eklenir)
    toplam_artigi: float = 0.0  # programın kayan nokta artığı (iki tarafa da)
    bozuk_yaprak: dict[str, str] = field(default_factory=dict)  # yaprak kodu → DETAY'a yazılacak (yanlış) tutar


def _sayi(tutar: Decimal) -> float | int:
    return int(tutar) if tutar == tutar.to_integral_value() else float(tutar)


def _fis_satirlari(no: int, fis: Fis) -> list[list[object]]:
    satirlar: list[list[object]] = [[f"{no:05d}-----{no:05d}-----{fis.tur}-----{fis.tarih}", "", "", "TL", "", ""],
                                    ["HESAP KODU", "HESAP ADI", "AÇIKLAMA", "DETAY", "BORÇ", "ALACAK"]]
    gruplar: dict[str, list[tuple[str, str, str, str, str]]] = {}
    for s in fis.satirlar:
        gruplar.setdefault(s[0][:3], []).append(s)
    borc = alacak = Decimal("0")
    for ana, yapraklar in gruplar.items():
        yon = yapraklar[0][2]
        toplam = sum((Decimal(s[3]) for s in yapraklar), Decimal("0"))
        borc, alacak = (borc + toplam, alacak) if yon == "B" else (borc, alacak + toplam)
        satirlar.append([ana, ANA_ADLAR.get(ana, "HESAP"), "    ", "", _sayi(toplam) if yon == "B" else None, _sayi(toplam) if yon == "A" else None])
        yazilan: set[str] = set()
        for kod, ad, _, tutar, aciklama in yapraklar:
            parcalar = kod.split(".")
            for derinlik in range(2, len(parcalar)):  # ara kademeler ("320.01"): altındaki yaprakların toplamı
                ara = ".".join(parcalar[:derinlik])
                if ara not in yazilan:
                    yazilan.add(ara)
                    ara_toplam = sum((Decimal(s[3]) for s in yapraklar if s[0].startswith(ara + ".")), Decimal("0"))
                    satirlar.append([f"{'   ' * (derinlik - 1)}{ara}", f"{ana} ALT {ara}", "    ", _sayi(ara_toplam), "", ""])
            yazilacak = Decimal(fis.bozuk_yaprak.get(kod, tutar))
            satirlar.append([f"{'   ' * (len(parcalar) - 1)}{kod}", ad, aciklama, _sayi(yazilacak), "", ""])
    satirlar.append(["FİŞ AÇIKLAMA : ", fis.aciklama, "", "", "", ""])
    satirlar.append(["TOPLAM :", "", "", "", float(borc + Decimal(fis.toplam_farki)) + fis.toplam_artigi, float(alacak) + fis.toplam_artigi])
    satirlar.append([None] * 6)
    return satirlar


def defter_xlsx(fisler: list[Fis]) -> bytes:
    satirlar: list[list[object]] = [["ÖRNEK GIDA"], ["ÖRNEK GIDA LTD.ŞTİ"], ["Dönem :", "01/09/2026-30/09/2026"],
                                    ["Tarih Aralığı :", "01/09/2026-30/09/2026"]]
    for no, fis in enumerate(fisler, start=1):
        satirlar += _fis_satirlari(no, fis)
    return xlsx_bayt(satirlar)


# Örnek defter: Yıldız Yem'in faturaları programda "CAN AMBALAJ" adlı 320.03.001 carisine işlenmiş (hesap adı başka, açıklama faturanın
# unvanı); satış faturası 120.01.0001'e; toplu ödeme fişi iki cariye (fiş açıklaması hiçbirine yazılmamalı).
ALIS = Fis("03/09/2026", [("153.01.001", "TİCARİ MAL A", "B", "1000.00", "FT YIL2026000000012 03/09 YILDIZ YEM SAN"),
                          ("191.01.020", "KDV %20", "B", "200.00", "FT YIL2026000000012 03/09 YILDIZ YEM SAN"),
                          ("320.03.001", "CAN AMBALAJ", "A", "1200.00", "FT YIL2026000000012 03/09 YILDIZ YEM SAN")],
           aciklama="YILDIZ YEM SANAYİ VE TİCARET A.Ş.")
SATIS = Fis("10/09/2026", [("120.01.0001", "AKDENİZ GIDA", "B", "2400.00", "FT ORN2026000000101 10/09 AKDENİZ GIDA"),
                           ("600.01", "YURT İÇİ SATIŞ", "A", "2000.00", ""), ("391.01.020", "KDV %20", "A", "400.00", "")], aciklama="AKDENİZ GIDA")
TOPLU_ODEME = Fis("20/09/2026", [("320.03.001", "CAN AMBALAJ", "B", "500.00", "ÖDEME"), ("320.01.002", "ATLAS NAKLİYAT", "B", "300.00", "ÖDEME"),
                                 ("102.01.001", "ZİRAAT BANKASI", "A", "800.00", "EFT")], aciklama="TOPLU ODEME BEREKET TARIM")
