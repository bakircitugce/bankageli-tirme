"""
Derleme denetimi (T-40, K-71) — kutunun derleme aşamasında, derlemenin hemen ardından çalışır; tutmazsa yapım AÇIK hata verir ve paket
çıkmaz (fail-closed). `python derleme_denetimi.py <kaynak klasörü> <derlenmiş klasör> [lisans açık anahtarı] [paket izi]`

Üç şey denetlenir:
1. Çıktı tek derlenmiş modüldür (uygulama.cpython-…so); yanında kaynak kod (.py) ya da arayüz dosyası (.pyi) yoktur.
2. Kaynak ağacındaki HER modül derlenmiş modülün içindedir ve derlenmiş olarak içe aktarılır. Eksik modül paketi çalışırken (belki ilk
   kez o özellik kullanıldığında) ImportError ile düşürürdü.
3. Lisans: açık anahtar verildiyse derlenmiş modülde lisans zorunludur, aynı anahtar ve aynı gizli paket izi (T-41) gömülüdür;
   verilmediyse lisans zorunlu değildir, iz yoktur.
   🔴 paket.py derlemeden SONRA yazılsaydı teslim paketinde lisans sessizce zorunlu olmaz, iz gömülmezdi; bu denetim onu yakalar.
4. Mühür (T-43): teslim paketinde mühür listesi derlenmiş modülde ve mühürlenen beş klasörün her biri dolu; geliştirme paketinde boş.
   (Özetlerin calisma aşamasındaki dosyalarla tuttuğunu program açılırken denetler; derleme aşamasının dosyaları başkadır.)
Bu betik pakete girmez (yalnız derleme aşamasında).
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path


def kaynak_modulleri(kaynak: Path) -> list[str]:
    """Kaynak ağacındaki bütün modüllerin adları (uygulama, uygulama.goc, uygulama.yedek.__main__ …)."""
    adlar = []
    for dosya in sorted((kaynak / "uygulama").rglob("*.py")):
        parcalar = dosya.relative_to(kaynak).with_suffix("").parts
        adlar.append(".".join(parcalar[:-1] if parcalar[-1] == "__init__" else parcalar))
    return adlar


def denetle(kaynak: Path, derlenmis: Path, anahtar: str, iz: str = "") -> list[str]:
    """Bulunan sorunlar; boşsa derleme sağlam."""
    dosyalar = sorted(p.name for p in derlenmis.iterdir())
    if len(dosyalar) != 1 or not (dosyalar[0].startswith("uygulama.") and dosyalar[0].endswith(".so")):
        return [f"derleme çıktısı tek derlenmiş modül değil: {dosyalar}"]
    sys.path.insert(0, str(derlenmis))
    sorunlar = []
    adlar = kaynak_modulleri(kaynak)
    for ad in adlar:
        try:
            modul = importlib.import_module(ad)
        except ImportError as hata:
            sorunlar.append(f"{ad} derlenmiş modülde yok: {hata}")
            continue
        if not hasattr(modul, "__compiled__"):
            sorunlar.append(f"{ad} derlenmiş değil, kaynaktan geldi: {getattr(modul, '__file__', '?')}")
    if sorunlar:
        return sorunlar
    paket = importlib.import_module("uygulama.lisans.paket")
    beklenen = (True, anahtar, iz.strip().upper()) if anahtar else (False, "", "")
    muhur_listesi = importlib.import_module("uygulama.lisans.muhur_listesi")
    klasorler = getattr(importlib.import_module("uygulama.lisans.muhur"), "KLASORLER", ())
    if anahtar and (set(muhur_listesi.KLASORLER) != set(klasorler) or not all(muhur_listesi.KLASORLER.values())):
        sorunlar.append(f"teslim paketinde mühür eksik: {sorted(muhur_listesi.KLASORLER)} (beklenen {sorted(klasorler)})")
    if not anahtar and muhur_listesi.KLASORLER:
        sorunlar.append("geliştirme paketinde mühür olmamalı")
    if (paket.PAKET, paket.ACIK_ANAHTAR, paket.IZ) != beklenen:
        sorunlar.append(f"lisans sabitleri derlenmiş modülde beklenen gibi değil: PAKET={paket.PAKET} (beklenen {beklenen[0]}), "
                        f"gizli iz {'aynı' if paket.IZ == beklenen[2] else 'farklı ya da yok'}")
    if not sorunlar:
        print(f"derleme denetimi tamam: {len(adlar)} modülün hepsi derlenmiş, kaynak kod yok; lisans "
              f"{'her zaman zorunlu, gizli paket izi ve mühür gömülü (teslim paketi)' if anahtar else 'zorunlu değil (geliştirme paketi)'}")
    return sorunlar


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4, 5):
        sys.exit("kullanım: python derleme_denetimi.py <kaynak klasörü> <derlenmiş klasör> [lisans açık anahtarı] [paket izi]")
    bulunan = denetle(Path(sys.argv[1]), Path(sys.argv[2]), (sys.argv[3] if len(sys.argv) > 3 else "").strip(),
                      sys.argv[4] if len(sys.argv) > 4 else "")
    if bulunan:
        sys.exit("DERLEME DOĞRULANAMADI, paket yapılmadı:\n  " + "\n  ".join(bulunan))
