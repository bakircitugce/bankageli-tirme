"""
Test yardımcısı (T-18): görüntü belge — satırları eş aralıklı yazı tipiyle A4 sayfaya (300 dpi) çizer; sayfayı metin katmanı olmayan PDF
ya da telefon fotoğrafı gibi JPEG olarak yazar. Parity'nin testler/goruntu_pdf.py'sinden (T-53, T-130). Değerler uydurmadır.

- `goruntu_pdf_yaz`: taramayı taklit eder (Pillow'un PDF'i görüntüyü JPEG yazar; JPEG gürültüsü gerçek taramaya benzer). `aci`: sayfa
  bu kadar döndürülür (Pillow: saat yönünün tersi) — ters (180°) ya da yan (90°) taranmış belge.
- `kayipsiz_pdf_yaz`: görüntü kayıpsız (Flate) — Parity'de ölçüldü: JPEG gürültüsü hücrenin beyaz listeyle yeniden okunuşunu bozabiliyor
  ('-250,50' → '-200,.20'); rakam hücresi testleri kayıpsız görüntüyle.
- `jpeg_yaz`: telefon fotoğrafı; `exif_yonu` verilirse EXIF yön etiketi yazılır (6: göstermek için 90° saat yönünde döndür).
Yazı tipi: Windows'ta Courier New, kutuda DejaVu Sans Mono (Dockerfile "deneme" aşaması kurar). İkisi de Türkçe harfleri taşır.
"""

from __future__ import annotations

import io
import zlib
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DPI = 300
GENISLIK, YUKSEKLIK = 2480, 3508  # A4 @ 300 dpi
_YAZI_TIPLERI = (Path(r"C:\Windows\Fonts\courbd.ttf"), Path(r"C:\Windows\Fonts\cour.ttf"),
                 Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"), Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"))


def _yazi_tipi(boyut: int) -> ImageFont.FreeTypeFont:
    for yol in _YAZI_TIPLERI:
        if yol.exists():
            return ImageFont.truetype(str(yol), boyut)
    raise RuntimeError("eş aralıklı TrueType yazı tipi bulunamadı (Courier New / DejaVu Sans Mono)")


def sayfa_ciz(satirlar: list[str], boyut: int = 42, satir_araligi: int = 64, sol: int = 100, ust: int = 140,
              genislik: int = GENISLIK, yukseklik: int = YUKSEKLIK) -> Image.Image:
    resim = Image.new("L", (genislik, yukseklik), 255)
    ciz = ImageDraw.Draw(resim)
    yazi = _yazi_tipi(boyut)
    for i, satir in enumerate(satirlar):
        ciz.text((sol, ust + i * satir_araligi), satir, fill=0, font=yazi)
    return resim


def goruntu_pdf_yaz(sayfalar: list[list[str]], aci: int = 0) -> bytes:
    resimler = [sayfa_ciz(s).rotate(aci, expand=True) for s in sayfalar]
    tampon = io.BytesIO()
    resimler[0].save(tampon, format="PDF", resolution=DPI, save_all=True, append_images=resimler[1:])
    return tampon.getvalue()


def kayipsiz_pdf_yaz(resimler: list[Image.Image]) -> bytes:
    """Gri görüntüler kayıpsız (Flate) PDF sayfası olur; metin katmanı yok."""
    nesneler: list[bytes] = [b"", b""]
    sayfa_nolari: list[int] = []
    for resim in resimler:
        gen, yuk = resim.size
        ham = zlib.compress(resim.convert("L").tobytes(), 9)
        nesneler.append(f"<< /Type /XObject /Subtype /Image /Width {gen} /Height {yuk} /ColorSpace /DeviceGray /BitsPerComponent 8 "
                        f"/Filter /FlateDecode /Length {len(ham)} >>\nstream\n".encode() + ham + b"\nendstream")
        en, boy = gen * 72 / DPI, yuk * 72 / DPI
        govde = f"q {en:.2f} 0 0 {boy:.2f} 0 0 cm /Im0 Do Q".encode()
        nesneler.append(f"<< /Length {len(govde)} >>\nstream\n".encode() + govde + b"\nendstream")
        nesneler.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {en:.2f} {boy:.2f}] /Resources << /XObject << /Im0 {len(nesneler) - 1} 0 R >> >> "
                        f"/Contents {len(nesneler)} 0 R >>".encode())
        sayfa_nolari.append(len(nesneler))
    nesneler[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    nesneler[1] = ("<< /Type /Pages /Kids [" + " ".join(f"{n} 0 R" for n in sayfa_nolari) + f"] /Count {len(sayfa_nolari)} >>").encode()
    cikti = bytearray(b"%PDF-1.4\n")
    ofsetler = []
    for i, n in enumerate(nesneler, 1):
        ofsetler.append(len(cikti))
        cikti += f"{i} 0 obj\n".encode() + n + b"\nendobj\n"
    xref = len(cikti)
    cikti += f"xref\n0 {len(nesneler) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in ofsetler)
    cikti += f"trailer\n<< /Size {len(nesneler) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(cikti)


def jpeg_yaz(resim: Image.Image, exif_yonu: int | None = None, kalite: int = 90) -> bytes:
    """Telefon gibi 72 dpi yazar (kâğıdın gerçek ölçüsü değil; katman bunu atmalı)."""
    tampon = io.BytesIO()
    if exif_yonu is None:
        resim.save(tampon, format="JPEG", quality=kalite, dpi=(72, 72))
    else:
        exif = Image.Exif()
        exif[0x0112] = exif_yonu  # Orientation
        resim.save(tampon, format="JPEG", quality=kalite, dpi=(72, 72), exif=exif.tobytes())
    return tampon.getvalue()
