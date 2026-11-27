"""
Şifreli yedek dosyasıyla çalışma (T-12 c; K-24) — yedek aracının iki ucu:
- yedek alındıktan ve açık arşivle geri yükleme provası tuttuktan sonra: anahtar kaydı varsa arşiv şifrelenir (".sifreli"), şifreli dosya
  baştan sona geri açılarak doğrulanır, ancak o zaman açık arşiv silinir. Şifreleme ya da doğrulama tutmazsa açık arşiv yerinde kalır ve
  hata döner: yedek kaybolmaz, ama "şifreli" diye de sayılmaz (ikinci yere kopyalanmaz).
- doğrulama ve geri yükleme: şifreli dosya parola YA DA kurtarma koduyla (ortamdan: YEDEK_PAROLASI / YEDEK_KURTARMA_KODU; yoksa sorulur)
  geçici bir açık arşive açılır, iş bitince geçici dosya silinir.
Anahtar kaydı yoksa (parola henüz belirlenmedi) yedek eskisi gibi açık kalır; araç bunu her seferinde söyler.
"""

from __future__ import annotations

import getpass
import os
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from . import sifreleme
from .arsiv import YedekHatasi
from .sifreleme import AnahtarKaydi, SifreHatasi

UZANTI = ".sifreli"


def sifreli_ad(acik: Path) -> Path:
    return acik.with_suffix(UZANTI)


def sifrele_ve_dogrula(acik: Path, kayit: AnahtarKaydi) -> Path:
    """Açık arşivi şifreler, şifreli dosyayı geri açarak doğrular, açık arşivi siler. Tutmazsa şifreli dosya silinir, YedekHatasi."""
    hedef = sifreli_ad(acik)
    yarim = hedef.with_name(hedef.name + ".yarim")
    try:
        sonuc = sifreleme.sifrele(acik, yarim, kayit)
        sifreleme.dogrula(yarim, sonuc)
        os.replace(yarim, hedef)
    except (SifreHatasi, OSError, ValueError) as hata:
        yarim.unlink(missing_ok=True)
        raise YedekHatasi(f"yedek şifrelenemedi ya da şifreli dosya doğrulanamadı ({hata}); açık yedek yerinde kaldı: {acik.name}") from None
    acik.unlink()
    return hedef


def _gizliler() -> tuple[str | None, str | None]:
    parola, kod = os.environ.get("YEDEK_PAROLASI") or None, os.environ.get("YEDEK_KURTARMA_KODU") or None
    if parola or kod:
        return parola, kod
    if not sys.stdin.isatty():
        raise YedekHatasi("yedek şifreli: parolayı (YEDEK_PAROLASI) ya da kurtarma kodunu (YEDEK_KURTARMA_KODU) verin")
    parola = getpass.getpass("Yedek parolası (bilmiyorsanız boş bırakın): ") or None
    if parola is None:
        kod = getpass.getpass("Kurtarma kodu (kâğıda yazdığınız 25 karakter): ") or None
    return parola, kod


@contextmanager
def acik_arsiv(dosya: Path, guncel: AnahtarKaydi | None) -> Iterator[Path]:
    """Dosya şifreliyse geçici açık arşivi verir (iş bitince silinir); değilse dosyanın kendisini."""
    if not sifreleme.sifreli_mi(dosya):
        yield dosya
        return
    parola, kod = _gizliler()
    gecici = dosya.with_name(dosya.name + ".acik.zip")
    try:
        try:
            sifreleme.coz(dosya, gecici, parola, kod, guncel)
        except SifreHatasi as hata:
            raise YedekHatasi(str(hata)) from None
        yield gecici
    finally:
        gecici.unlink(missing_ok=True)
