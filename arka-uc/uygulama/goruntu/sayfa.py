"""
Belgeden gri görüntüye (T-18) — okuma motoru görüntü okur; PDF sayfası ya da fotoğraf önce görüntüye çevrilir.

- PDF: pypdfium2 ile 300 dpi gri çizim (Parity pdfium_kilidi.py, T-166). 🔴 PDFium iş parçacığına güvenli değil: uçlar paralel koşar, iki
  istek aynı anda PDF çizerse sunucu çökebilir ya da sayfa bozuk çizilir. Bütün PDFium çağrıları tek süreç kilidinin (PDFIUM_KILIDI)
  altında; sayfa ve belge kilidin içinde AÇIKÇA kapatılır — pypdfium2 5'te çöp toplayıcı onları başka iş parçacığında kilitsiz
  kapatıyordu (Parity'de ölçüldü: 40 kapanışın 35'i). Motor kilidin dışında koşar: okumalar paralel sürer, yalnız çizimler sıraya girer.
  PDFium'a dokunan yeni her yer bu kilidi alır.
- Fotoğraf (JPEG, PNG): Pillow; telefonun EXIF yön bilgisi uygulanır (yan tutulup çekilmiş fotoğraf dik olur), sonra gri. Dosyada yazan
  çözünürlük (dpi) atılır: telefonun yazdığı 72 dpi kâğıdın gerçek ölçüsünü söylemez; motor yazı boyundan kendisi kestirir.
- Sınırlar: en çok SAYFA_SINIRI sayfa, görüntü başına en çok PIKSEL_SINIRI piksel — açılınca devleşen dosya sunucuyu kilitlemesin; aşan
  belge "cok_buyuk". Türü tanınmayan dosya "bicim", açılamayan dosya "dosya": sessiz boş liste yok.
"""

from __future__ import annotations

import io
import threading
from typing import TYPE_CHECKING

from .motor import GoruntuHatasi, gunluk

if TYPE_CHECKING:
    from PIL.Image import Image

DPI = 300
SAYFA_SINIRI = 40
PIKSEL_SINIRI = 60_000_000  # telefon fotoğrafı (12–50 MP) ve 300 dpi A4 sayfa (8,7 MP) rahat sığar
PDFIUM_KILIDI = threading.RLock()  # RLock: aynı iş parçacığı kilit altındayken yeniden alabilir (iç içe çağrı kendini bekletmez)


def bicim_bul(icerik: bytes) -> str | None:
    """pdf · jpeg · png — içerikten (dosya adından değil); tanınmazsa None."""
    if icerik.startswith(b"%PDF"):
        return "pdf"
    if icerik.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if icerik.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    return None


def pdf_sayfalari(icerik: bytes, dpi: int = DPI) -> list[Image]:
    """PDF'in sayfaları gri görüntü olarak, sayfa sırasıyla. Açılamazsa (bozuk ya da açılış şifreli) "dosya"."""
    import pypdfium2 as pdfium  # noqa: PLC0415 — ağır bağımlılık yalnız gerektiğinde

    olcek = dpi / 72  # PDF noktası başına piksel
    with PDFIUM_KILIDI:
        try:
            belge = pdfium.PdfDocument(icerik)
        except pdfium.PdfiumError as hata:
            gunluk.warning("PDF görüntüye çevrilemedi: %s", hata)
            raise GoruntuHatasi("dosya", "PDF açılamadı (bozuk ya da şifreli)") from None
        try:
            if len(belge) > SAYFA_SINIRI:
                raise GoruntuHatasi("cok_buyuk", f"PDF {len(belge)} sayfa; görüntüden en çok {SAYFA_SINIRI} sayfa okunur")
            resimler = []
            for i in range(len(belge)):
                sayfa = belge[i]
                try:
                    en, boy = sayfa.get_size()
                    if en * olcek * boy * olcek > PIKSEL_SINIRI:
                        raise GoruntuHatasi("cok_buyuk", f"PDF'in {i + 1}. sayfası görüntüden okunamayacak kadar büyük")
                    resim = sayfa.render(scale=olcek, grayscale=True).to_pil().convert("L")  # convert: kopya, belge kapanabilir
                finally:
                    sayfa.close()  # 🔴 kilidin içinde, açıkça
                resim.info["dpi"] = (dpi, dpi)
                resimler.append(resim)
            return resimler
        except pdfium.PdfiumError as hata:
            gunluk.warning("PDF sayfası çizilemedi: %s", hata)
            raise GoruntuHatasi("dosya", "PDF sayfası görüntüye çevrilemedi") from None
        finally:
            belge.close()


def fotograf(icerik: bytes) -> Image:
    """Fotoğraf (JPEG, PNG) gri görüntü olarak, EXIF yönü uygulanmış. Açılamazsa "dosya", çok büyükse "cok_buyuk"."""
    from PIL import Image as Pil  # noqa: PLC0415
    from PIL import ImageOps, UnidentifiedImageError  # noqa: PLC0415

    try:
        with Pil.open(io.BytesIO(icerik)) as acik:
            if acik.width * acik.height > PIKSEL_SINIRI:  # yalnız başlık okundu; görüntü henüz açılmadı
                raise GoruntuHatasi("cok_buyuk", "Fotoğraf görüntüden okunamayacak kadar büyük")
            resim = ImageOps.exif_transpose(acik).convert("L")
    except (UnidentifiedImageError, OSError, Pil.DecompressionBombError) as hata:
        gunluk.warning("fotoğraf açılamadı: %s", type(hata).__name__)
        raise GoruntuHatasi("dosya", "Fotoğraf açılamadı (bozuk dosya)") from None
    resim.info.pop("dpi", None)
    return resim


def goruntuler(icerik: bytes) -> list[Image]:
    """Belgenin sayfaları gri görüntü olarak: PDF'in her sayfası ya da fotoğrafın kendisi."""
    bicim = bicim_bul(icerik)
    if bicim == "pdf":
        return pdf_sayfalari(icerik)
    if bicim in ("jpeg", "png"):
        return [fotograf(icerik)]
    raise GoruntuHatasi("bicim", "Görüntüden yalnız PDF, JPEG ve PNG okunur")


def png(resim: Image) -> bytes:
    """Motora verilecek PNG. Çözünürlüğü biliniyorsa (PDF'ten çizilen sayfa) dosyaya yazılır; motor yazı boyunu ona göre ölçer."""
    tampon = io.BytesIO()
    if "dpi" in resim.info:
        resim.save(tampon, format="PNG", compress_level=1, dpi=resim.info["dpi"])
    else:
        resim.save(tampon, format="PNG", compress_level=1)
    return tampon.getvalue()


def jpeg(resim: Image, kalite: int = 85) -> bytes:
    """Saklanacak ve ekranda gösterilecek sayfa görüntüsü (T-21 c): PDF'in tek sayfası insanın bakacağı kalitede, PNG'nin birkaçta biri
    boyutta. Motora bu verilmez (JPEG gürültüsü rakam okumayı bozabiliyor): motor için `png`."""
    tampon = io.BytesIO()
    resim.convert("L").save(tampon, format="JPEG", quality=kalite)
    return tampon.getvalue()
