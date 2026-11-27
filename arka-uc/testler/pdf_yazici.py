"""
Test yardımcısı (T-5 b): elle yazılmış en küçük PDF — Parity'nin testler/pdf_yazici.py'sinden (T-34e). Yazı tipi Helvetica, WinAnsi
(yalnız ASCII ve cp1252 harfleri): bankaların PDF düzenlerini ASCII harflerle taklit eden fikstürler için. Okuyucular etiketleri Türkçe
harflerden bağımsız (düzleştirilmiş) karşılaştırır; ASCII fikstür ile gerçek belge aynı kuraldan geçer. Gerçek banka PDF'leri depoya
girmez (gerçek veri).
Constat eki: her parça sayfada kendi yerine (x, y) çizilir ve çizim sırası korunur — gerçek tablo PDF'leri hücre hücre çizer; yerleşim
kipi sütunları konumdan, düz akış hareketi çizim sırasından okur. Parça listesi boş sayfa metin katmanı olmayan sayfadır.
"""

from __future__ import annotations

import io

import pypdf

Parca = tuple[float, float, str]  # x, y (pt; sol alt köşeden), yazı


def _kacis(s: str) -> str:
    return s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def pdf_yaz(sayfalar: list[list[Parca]], boyut: float = 7) -> bytes:
    """A4 sayfalar; her sayfa çizim sırasıyla (x, y, yazı) parçaları."""
    nesneler: list[bytes] = [b"", b"", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"]
    sayfa_nolari: list[int] = []
    for parcalar in sayfalar:
        govde = "\n".join(f"BT /F1 {boyut} Tf 1 0 0 1 {x:.2f} {y:.2f} Tm ({_kacis(yazi)}) Tj ET" for x, y, yazi in parcalar).encode("cp1252")
        nesneler.append(b"<< /Length " + str(len(govde)).encode() + b" >>\nstream\n" + govde + b"\nendstream")
        icerik_no = len(nesneler)
        nesneler.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> "
                        f"/Contents {icerik_no} 0 R >>".encode())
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


def sifrele(icerik: bytes, acilis_sifresi: str) -> bytes:
    """PDF'i RC4 ile şifreler (ek kütüphane istemez). Açılış şifresi boşsa yalnız sahip şifreli: açılır ama düzenleme kısıtlı."""
    yazici = pypdf.PdfWriter(clone_from=io.BytesIO(icerik))
    yazici.encrypt(user_password=acilis_sifresi, owner_password="sahip-sifresi", algorithm="RC4-128")
    cikti = io.BytesIO()
    yazici.write(cikti)
    return cikti.getvalue()
