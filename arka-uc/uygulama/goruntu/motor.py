"""
Görüntü okuma motoru (T-18) — Tesseract'ı alt süreç olarak çalıştırır (Parity okuyucular/ocr.py `_tesseract`, T-53). Motor bilgisayarın
içinde ve internetsizdir; kurulum paketi onu Türkçe, İngilizce ve yön (osd) modelleriyle taşır (kutu/arka-uc.Dockerfile; K-22: müşteriye
ayrıca program kurdurulmaz). Motor yoksa okuma AÇIK hata verir ("motor_yok"); boş sonuç dönmez.

Motorun yeri: GORUNTU_MOTORU (tam yol ya da PATH'teki ad; verilmiş ama bulunamıyorsa motor yok sayılır, başka motora geçilmez) →
PATH'teki `tesseract` → Windows'ta Program Files. Modeller motorun kendi klasöründen (ya da motorun okuduğu TESSDATA_PREFIX'ten).

Hata kodları (GoruntuHatasi.kod): motor_yok · motor_calismadi (başlatılamadı ya da süre aşıldı) · motor_hata_verdi (sıfırdan farklı
çıkış) · dosya (görüntü ya da PDF açılamadı) · bicim (desteklenmeyen dosya türü) · cok_buyuk (sayfa ya da piksel sınırı; sayfa.py).
Motorun kendi (İngilizce) hata çıktısı yalnız günlüğe yazılır; mesaj sade Türkçe cümle (kural 18).
"""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from pathlib import Path

gunluk = logging.getLogger("constat.goruntu")

ZAMAN_ASIMI = 120  # saniye: tek görüntünün okunması (300 dpi A4 birkaç saniye sürer); aşan okuma açık hata
GEREKLI_MODELLER = ("tur", "eng", "osd")  # Türkçe okuma · rakam hücresi (beyaz liste, hucre.py) · yön tespiti (yon.py)
_WINDOWS = Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe")


class GoruntuHatasi(ValueError):
    """Görüntüden okunamadı. `kod`: modül başındaki liste; `mesaj`: kullanıcıya gidebilecek sade cümle (ayrıntı günlükte)."""

    def __init__(self, kod: str, mesaj: str) -> None:
        super().__init__(mesaj)
        self.kod, self.mesaj = kod, mesaj


def motor_komutu() -> str | None:
    """Motorun çalıştırılacak yolu; bulunamazsa None."""
    aday = os.environ.get("GORUNTU_MOTORU", "").strip()
    if aday:
        return aday if Path(aday).is_file() else shutil.which(aday)
    return shutil.which("tesseract") or (str(_WINDOWS) if _WINDOWS.is_file() else None)


def kullanilabilir() -> bool:
    return motor_komutu() is not None


def _calistir(argumanlar: list[str], girdi: bytes | None, sure: int) -> bytes:
    komut = motor_komutu()
    if komut is None:
        raise GoruntuHatasi("motor_yok", "Görüntü okuma motoru (Tesseract) bu bilgisayarda kurulu değil; kurulum paketinde hazır gelir")
    try:
        sonuc = subprocess.run([komut, *argumanlar], input=girdi, capture_output=True, timeout=sure, check=False)
    except subprocess.TimeoutExpired:
        gunluk.warning("görüntü motoru %d sn içinde bitmedi", sure)
        raise GoruntuHatasi("motor_calismadi", "Görüntü okuma süresi aşıldı") from None
    except OSError as hata:
        gunluk.warning("görüntü motoru başlatılamadı: %s", type(hata).__name__)
        raise GoruntuHatasi("motor_calismadi", "Görüntü okuma motoru çalıştırılamadı") from None
    if sonuc.returncode != 0:
        gunluk.warning("görüntü motoru %d koduyla çıktı: %s", sonuc.returncode, sonuc.stderr.decode("utf-8", "replace").strip()[:500])
        raise GoruntuHatasi("motor_hata_verdi", "Görüntü okuma motoru hata verdi")
    return sonuc.stdout


def oku(png: bytes, argumanlar: list[str], sure: int = ZAMAN_ASIMI) -> str:
    """PNG görüntüyü motora verir (`stdin stdout` + argümanlar); motorun çıktısı metin olarak."""
    return _calistir(["stdin", "stdout", *argumanlar], png, sure).decode("utf-8", "replace")


def diller() -> list[str]:
    """Motorun yüklü modelleri (ör. eng, osd, tur)."""
    satirlar = _calistir(["--list-langs"], None, 30).decode("utf-8", "replace").splitlines()
    return [s.strip() for s in satirlar[1:] if s.strip()]  # ilk satır başlık: "List of available languages …"


def eksik_modeller() -> list[str]:
    """GEREKLI_MODELLER'den motorda olmayanlar; motor yoksa ya da çalışmıyorsa hepsi. 🔴 Motorun bulunması yetmez: bu bilgisayardaki
    Parity motorunda Türkçe model yok, okuma "motor_hata_verdi" der (18.11.2026'da görüldü)."""
    if not kullanilabilir():
        return list(GEREKLI_MODELLER)
    try:
        yuklu = set(diller())
    except GoruntuHatasi:
        return list(GEREKLI_MODELLER)
    return [m for m in GEREKLI_MODELLER if m not in yuklu]
