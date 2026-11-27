"""
PDF ekstre kapısı (T-5 b) — Parity'nin okuyucular/pdf.py deseni: okuyucular sırayla sorulur, belgeyi tanıyan İLK okuyucu okur; tanıma
ve okuma aynı listeyi kullanır. Hiçbiri tanımazsa açık hata, tahmin yok:
- metin katmanı hiç yoksa "pdf_metinsiz" — taranmış görüntü. Parity'nin görüntüden okuma kolu (OCR) Tesseract ister; bu sürümde yok.
- metin var ama düzen bilinmiyorsa "pdf_taninmadi" — bankanın Excel/CSV dökümü yüklenebilir. Hatada tahmin edilen banka taşınır
  (T-5 c, banka_tahmini.py): tanınmayan PDF'ler bankaya göre sayılır (K-29).
Okuyucu belgeyi `Belge` olarak alır; düz akış ya da yerleşim kipini (ya da ikisini) kendisi ister.
Parity'nin 11 metinli PDF okuyucusu (kurumsal günlük ekstreler) taşınmadı: 18.11'de Tuğçe'nin gerçek PDF'inde hiçbiri belgeyi
tanımadı; taşınmaları Mehmet'in kararı (DURUM.md).
"""

from __future__ import annotations

from typing import Protocol

from ..model import Ekstre, OkumaHatasi
from .banka_tahmini import tahmin_et
from .metin import Belge


class PdfOkuyucu(Protocol):
    ad: str
    surum: int

    def uygun_mu(self, belge: Belge) -> bool: ...

    def oku(self, belge: Belge) -> list[Ekstre]: ...


def okuyucular() -> tuple[PdfOkuyucu, ...]:
    from .yapikredi_hesap_hareketleri import YAPIKREDI_HESAP_HAREKETLERI  # döngüsel içe aktarma olmasın diye burada

    return (YAPIKREDI_HESAP_HAREKETLERI,)


def oku(icerik: bytes) -> list[Ekstre]:
    """PDF'teki ekstreler (doğrulanmamış; doğrulamayı okuyucu.py yapar). Okunamazsa OkumaHatasi."""
    belge = Belge(icerik)
    for okuyucu in okuyucular():
        if okuyucu.uygun_mu(belge):
            return okuyucu.oku(belge)
    if not belge.akis:
        raise OkumaHatasi("pdf_metinsiz", "PDF'te metin yok (taranmış görüntü olabilir); görüntüden okuma bu sürümde yok. Bankanın metinli "
                                          "PDF, Excel ya da CSV dökümünü yükleyin")
    raise OkumaHatasi("pdf_taninmadi", "PDF'in düzeni tanınmadı (okunan PDF dökümleri: Yapı Kredi 'Hesap Hareketleri'); bankanın Excel "
                                       "ya da CSV dökümünü yükleyin", banka=tahmin_et(belge))
