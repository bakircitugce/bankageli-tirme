"""
Test yardımcısı (Z raporu): uydurma bir Z raporu — sol etiket, sağa hizalı tutar (yazar kasa düzeni). İki kullanım:
- `sahte_sayfa`: motor olmadan, satırların sözcükleri eş aralıklı yazıdaki konumlarıyla (karakter başına SUTUN piksel); okuyucunun
  eşleme kuralları böyle sınanır. `kaydir` ile tutar sözcükleri dikeyde kaydırılır (gerçek fotoğraftaki gibi etiket ve tutar ayrı
  satır), `bol` ile tutar iki sözcüğe bölünür, `yildiz` ile "*" başka işaret okunur.
- `z_resmi`: aynı satırlar görüntüye çizilir (goruntu_fikstur.sayfa_ciz); gerçek motorla okuma kutuda sınanır.
Değerler uydurmadır: %1'de 101,00 (KDV 1,00), %20'de 1.200,00 (KDV 200,00); TOPLAM 1.301,00 = nakit 301,00 + kart 1.000,00.
"""

from __future__ import annotations

from PIL import Image

from efatura_fikstur import MUKELLEF_VKN
from goruntu_fikstur import sayfa_ciz
from uygulama.goruntu.satirlar import SayfaOkumasi, Satir, Sozcuk

GENISLIK_KARAKTER = 30
SUTUN, SATIR, SOL, UST = 25, 64, 100, 140
Z_SATIRLARI: list[tuple[str, str]] = [
    ("ORNEK GIDA LTD.", ""), ("VD " + MUKELLEF_VKN, ""), ("18-11-2026", "SAAT: 21:45"), ("FİŞ NO: 0007", ""), ("Z RAPORU", ""),
    ("Z NO: 0042", ""), ("%1", "*101,00"), ("KDV", "*1,00"), ("%20", "*1.200,00"), ("KDV", "*200,00"), ("TOPLAM", "*1.301,00"),
    ("TOPKDV", "*201,00"), ("NAKİT", "*301,00"), ("K.KARTI", "*1.000,00"), ("MALİ FİŞ SAYISI", "35"), ("KÜM. TOPLAM", "*123.456,78"),
    ("KÜM. TOPKDV", "*12.345,67"), ("AB 1234567890", ""),
]


def satir_metni(sol: str, sag: str) -> str:
    return sol.ljust(GENISLIK_KARAKTER - len(sag)) + sag if sag else sol


def sahte_sayfa(satirlar: list[tuple[str, str]] = Z_SATIRLARI, kaydir: int = 0, bol: bool = False, yildiz: str = "*",
                degistir: dict[str, str] | None = None) -> SayfaOkumasi:
    """Motor yerine: her satırın sözcükleri konumlarıyla. `degistir`: tutar yazımı → OCR'nin okuduğu yazım (ör. yanlış rakam)."""
    sonuc = []
    for no, (sol, sag) in enumerate(satirlar, start=1):
        y = UST + (no - 1) * SATIR
        metin = satir_metni(sol, sag)
        sozcukler: list[Sozcuk] = []
        i = 0
        for parca in metin.split(" "):
            if parca:
                tutar = parca == sag and "," in parca
                yazim = (degistir or {}).get(parca, parca).replace("*", yildiz) if tutar else parca
                x, dy = SOL + i * SUTUN, (kaydir if tutar else 0)
                if tutar and bol and "." in yazim:
                    bas, son = yazim.split(".", 1)
                    sozcukler += [Sozcuk(bas + ".", x, y + dy, (len(bas) + 1) * SUTUN, 30, 80.0),
                                  Sozcuk(son, x + (len(bas) + 1) * SUTUN, y + dy, len(son) * SUTUN, 30, 80.0)]
                else:
                    sozcukler.append(Sozcuk(yazim, x, y + dy, len(parca) * SUTUN, 30, 90.0))
            i += len(parca) + 1
        sonuc.append(Satir(1, no, tuple(sozcukler)))
    return SayfaOkumasi(1, Image.new("L", (SOL * 2 + GENISLIK_KARAKTER * SUTUN, UST * 2 + len(satirlar) * SATIR), 255), tuple(sonuc), 0, 90.0, ())


def z_resmi(satirlar: list[tuple[str, str]] = Z_SATIRLARI) -> Image.Image:
    """Fiş genişliğinde (80 mm kâğıt gibi dar) görüntü; eş aralıklı yazı, tutarlar sağa hizalı."""
    return sayfa_ciz([satir_metni(sol, sag) for sol, sag in satirlar], genislik=1100, yukseklik=UST * 2 + len(satirlar) * SATIR)
