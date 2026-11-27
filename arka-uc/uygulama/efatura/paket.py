"""
ZIP paketi — entegratörden indirilen toplu fatura paketini açar: içindeki .xml dosyalarını (ad, bayt) olarak verir,
XML olmayanları (pdf, html, iç içe zip) atlanan listesine yazar. Fail-closed sınırlar: dosya sayısı, tek dosya ve toplam
açılmış boyut (zip bombası), şifreli giriş. Sınır aşımı sessizce kesilmez, PaketHatasi'dır.
"""

from __future__ import annotations

import io
import zipfile

EN_COK_DOSYA = 2000
_ZIP_IMZASI = b"PK\x03\x04"


class PaketHatasi(ValueError):
    """ZIP açılamadı ya da sınırı aştı."""


def zip_mi(bayt: bytes) -> bool:
    return bayt[:4] == _ZIP_IMZASI


def paket_ac(bayt: bytes, tek_dosya_en_cok: int, toplam_en_cok: int) -> tuple[list[tuple[str, bytes]], list[str]]:
    """(xml dosyaları, atlananlar). Boyutlar bayt; açılmış (sıkıştırılmamış) boyuta bakılır."""
    try:
        arsiv = zipfile.ZipFile(io.BytesIO(bayt))
    except zipfile.BadZipFile as hata:
        raise PaketHatasi(f"ZIP açılamadı: {hata}") from None
    with arsiv:
        girisler = [g for g in arsiv.infolist() if not g.is_dir()]
        if len(girisler) > EN_COK_DOSYA:
            raise PaketHatasi(f"pakette {len(girisler)} dosya var; en çok {EN_COK_DOSYA}")
        dosyalar: list[tuple[str, bytes]] = []
        atlananlar: list[str] = []
        toplam = 0
        for giris in girisler:
            if giris.flag_bits & 0x1:
                raise PaketHatasi(f"şifreli giriş: {giris.filename}")
            if not giris.filename.lower().endswith(".xml"):
                atlananlar.append(giris.filename)
                continue
            if giris.file_size > tek_dosya_en_cok:
                raise PaketHatasi(f"{giris.filename} çok büyük ({giris.file_size} bayt)")
            toplam += giris.file_size
            if toplam > toplam_en_cok:
                raise PaketHatasi("paketin açılmış boyutu sınırı aşıyor")
            try:
                dosyalar.append((giris.filename, arsiv.read(giris)))
            except (zipfile.BadZipFile, RuntimeError) as hata:
                raise PaketHatasi(f"{giris.filename} okunamadı: {hata}") from None
    return dosyalar, atlananlar
