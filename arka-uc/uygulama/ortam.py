"""
.env dosyası — geliştirmede ayarlar depo kökündeki .env'den gelir (git dışı; şablonu .env.example).

Bağımlılık yok: satırlar KEY=DEGER biçiminde okunur, # ile başlayan satırlar ve boş satırlar atlanır, tek ya da çift
tırnak kaldırılır. Ortamda zaten tanımlı bir değişken DEĞİŞTİRİLMEZ: ortam değişkeni dosyadan üstündür (compose ve
test ortamı böyle çalışır). Dosya yoksa sessizce 0 döner; eksik ayarın hatasını ayarlar.py verir.
"""

from __future__ import annotations

import os
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent.parent  # depo kökü (arka-uc/uygulama/ortam.py → constat/)


def env_dosyasini_yukle(yol: Path = KOK / ".env", ortam: dict[str, str] | None = None) -> int:
    """Dosyadaki değişkenleri ortama ekler; kaç değişkenin eklendiğini döner."""
    hedef = os.environ if ortam is None else ortam
    if not yol.is_file():
        return 0
    eklenen = 0
    for satir in yol.read_text(encoding="utf-8-sig").splitlines():
        satir = satir.strip()
        if not satir or satir.startswith("#") or "=" not in satir:
            continue
        ad, deger = satir.split("=", 1)
        ad, deger = ad.strip(), deger.strip()
        if len(deger) >= 2 and deger[0] == deger[-1] and deger[0] in ("'", '"'):
            deger = deger[1:-1]
        if ad and ad not in hedef:
            hedef[ad] = deger
            eklenen += 1
    return eklenen
