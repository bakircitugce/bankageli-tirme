"""
Ekstre okuma kapısı (T-5) — biçim İÇERİKTEN bulunur (uzantıya bakılmaz: ".xlsx" adlı düz metin "csv" çıkar), okuyucu seçilir,
belge okunur ve doğrulanır. Biçimler: xlsx (hareket tablosu), csv/txt (hareket tablosu ya da MT940), mt940, pdf (T-5 b: bayrak
EKSTRE_PDF açıksa tanınan banka düzenleri, pdf/kapi.py; kapalıysa eskisi gibi açık hata). Eski Excel (.xls) okunmaz: açık hata,
kullanıcı Excel'de "Farklı kaydet → .xlsx" yapar. Bir dosyada birden çok ekstre olabilir (MT940); tablo bir ekstredir.
"""

from __future__ import annotations

import io
import zipfile

from . import mt940
from .dogrulama import dogrula
from .hareket_tablosu import HareketTablosu
from .model import Ekstre, OkumaHatasi
from .pdf import kapi as pdf_kapi
from .tablo import metin_coz, satirlari_oku

OLE2 = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"


def bicim_bul(icerik: bytes) -> str:
    """xlsx · xls · pdf · mt940 · csv · bilinmiyor — içeriğe göre."""
    if icerik.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(icerik)) as arsiv:
                adlar = set(arsiv.namelist())
        except zipfile.BadZipFile:
            return "bilinmiyor"
        return "xlsx" if "xl/workbook.xml" in adlar or any(a.startswith("xl/worksheets/") for a in adlar) else "bilinmiyor"
    if icerik.startswith(OLE2):
        return "xls"
    if icerik.startswith(b"%PDF"):
        return "pdf"
    if mt940.mt940_mi(icerik):
        return "mt940"
    return "csv" if metin_coz(icerik) is not None else "bilinmiyor"


def oku(icerik: bytes, pdf_acik: bool = False) -> list[Ekstre]:
    """Belgedeki ekstreler, doğrulanmış. Okunamazsa OkumaHatasi (kod: bicim · dosya · baslik · tutar · tarih · deger · iban ·
    pdf_metinsiz · pdf_taninmadi). `pdf_acik`: EKSTRE_PDF bayrağı; kapalıyken PDF "bicim" hatasıdır (T-5 a davranışı)."""
    bicim = bicim_bul(icerik)
    if bicim == "xls":
        raise OkumaHatasi("bicim", "Eski Excel (.xls) bu sürümde okunmuyor; Excel'de 'Farklı kaydet → .xlsx' yapıp yeniden yükleyin")
    if bicim == "pdf":
        if not pdf_acik:
            raise OkumaHatasi("bicim", "PDF ekstre bu sürümde okunmuyor; bankanın Excel ya da CSV dökümünü yükleyin")
        return [dogrula(e) for e in pdf_kapi.oku(icerik)]
    if bicim == "bilinmiyor":
        raise OkumaHatasi("bicim", "Dosya Excel, CSV ya da MT940 olarak tanınmadı")
    if bicim == "mt940":
        return [dogrula(e) for e in mt940.oku(icerik)]
    satirlar = satirlari_oku(icerik, bicim)
    return [dogrula(HareketTablosu().oku(satirlar, bicim))]
