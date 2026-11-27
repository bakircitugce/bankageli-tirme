"""
PDF metin katmanı (T-5 b) — Parity'nin okuyucular/pdf_metin.py'sinden (T-34e). pypdf ile (saf Python, internetsiz) her sayfanın metni
satır satır çıkarılır. İki kip: düz akış (çizim sırası; bir hareketin parçaları art arda gelir) ve yerleşim (sayfadaki konuma göre;
sütunlar boşlukla hizalı). Okuyucu hangisini (ya da ikisini) isterse onu kullanır; her kip ilk istendiğinde bir kez çıkarılır (Belge).

Constat ekleri: (1) yerleşim kipinde satırın soldaki boşluğu (`girinti`) saklanır — sütun konumu buradan okunur (Parity satırı
kırpıyordu); (2) yalnız sahip şifreli (açmak için şifre istemeyen, düzenlemeyi kısıtlayan) PDF boş şifreyle açılır; açılış şifresi
isteyen PDF açık hata. PDF açılamıyorsa OkumaHatasi("dosya"). Metin katmanı yoksa (taranmış görüntü) satır listesi boş döner; kararı
kapı verir (kapi.py: "pdf_metinsiz").

Karşılaştırma yazımı `duz_yazi`: küçük harf, Türkçe harfler düzleştirilmiş (ş→s, ğ→g, ı/İ→i, ö→o, ü→u, ç→c), boşluklar tek — aynı
etiket PDF'te yazı tipine göre farklı kodlanabilir, test fikstürü de ASCII yazar; ikisi aynı kurala düşer.
"""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass

import pypdf

from ..model import OkumaHatasi

gunluk = logging.getLogger("constat.ekstre.pdf")
_TURKCE = str.maketrans({"ş": "s", "ğ": "g", "ı": "i", "ö": "o", "ü": "u", "ç": "c", "â": "a", "î": "i", "û": "u"})


def duz_yazi(yazi: str) -> str:
    """Etiket karşılaştırma yazımı: küçük harf, Türkçe harfler düz, tek boşluk."""
    for harf in ("İ", "I"):
        yazi = yazi.replace(harf, "i")
    return " ".join(yazi.casefold().translate(_TURKCE).split())


@dataclass(frozen=True)
class Satir:
    sayfa: int  # 1'den
    no: int  # sayfadaki satır numarası (1'den; boş satırlar sayılır, listeye alınmaz)
    metin: str  # kırpılmış
    girinti: int = 0  # yerleşim kipinde metnin başladığı sütun; düz akışta 0

    @property
    def ham(self) -> str:
        """Satır, soldaki boşluğuyla: sütun konumları bununla kesilir."""
        return " " * self.girinti + self.metin


class Belge:
    """Bir PDF'in metin okumaları. Açılamayan ya da açılış şifresi isteyen PDF hemen OkumaHatasi("dosya")."""

    def __init__(self, icerik: bytes) -> None:
        try:
            self._pdf = pypdf.PdfReader(io.BytesIO(icerik))
            sifreli = self._pdf.is_encrypted
        except Exception as hata:  # bozuk ya da PDF olmayan içerik (pypdf birçok özel hata türü fırlatır)
            gunluk.warning("PDF açılamadı: %s", type(hata).__name__)
            raise OkumaHatasi("dosya", "PDF açılamadı (bozuk ya da PDF değil)") from None
        if sifreli and not self._bos_sifreyle_acildi():
            raise OkumaHatasi("dosya", "PDF şifreli; bankadan şifresiz kopya alın")
        self._kipler: dict[bool, list[Satir]] = {}

    def _bos_sifreyle_acildi(self) -> bool:
        try:
            return self._pdf.decrypt("") != pypdf.PasswordType.NOT_DECRYPTED
        except Exception as hata:  # şifreleme türü desteklenmiyor (ör. AES için ek kütüphane gerekir)
            gunluk.warning("şifreli PDF boş şifreyle açılamadı: %s", type(hata).__name__)
            return False

    @property
    def akis(self) -> list[Satir]:
        return self._kip(yerlesim=False)

    @property
    def yerlesim(self) -> list[Satir]:
        return self._kip(yerlesim=True)

    def _kip(self, yerlesim: bool) -> list[Satir]:
        if yerlesim not in self._kipler:
            self._kipler[yerlesim] = _satirlar(self._pdf, yerlesim)
        return self._kipler[yerlesim]


def _satirlar(pdf: pypdf.PdfReader, yerlesim: bool) -> list[Satir]:
    """Dolu satırlar sayfa sırasıyla; metin katmanı yoksa boş liste."""
    cikti: list[Satir] = []
    try:
        for sayfa_no, sayfa in enumerate(pdf.pages, start=1):
            metin = (sayfa.extract_text(extraction_mode="layout") if yerlesim else sayfa.extract_text()) or ""
            for no, satir in enumerate(metin.splitlines(), start=1):
                if satir.strip():
                    girinti = len(satir) - len(satir.lstrip()) if yerlesim else 0
                    cikti.append(Satir(sayfa_no, no, satir.strip(), girinti))
    except Exception as hata:  # sayfa içeriği bozuk (pypdf metni çıkarırken de özel hata fırlatabilir)
        gunluk.warning("PDF metni çıkarılamadı: %s", type(hata).__name__)
        raise OkumaHatasi("dosya", "PDF'in metni okunamadı (bozuk sayfa)") from None
    return cikti
