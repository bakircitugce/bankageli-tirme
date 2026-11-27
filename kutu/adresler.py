"""
Kutunun sırları ve veritabanı adresleri (T-12 b) — sırlar iki ayrı birimde durur:
  /sirlar          veritabanının süper şifresi; yalnız sirlar, db, kurulum ve yedek hizmetleri görür
  /uygulama-sirri  sınırlı uygulama hesabının şifresi ve ilk yönetici şifresi; arka uç kutusu yalnız bunu görür
Arka uç kutusu süper şifreyi hiç görmez: uygulama ele geçirilse bile satır bazlı yalıtımı atlayan hesaba ulaşılamaz.
"""

from __future__ import annotations

import sys
from pathlib import Path

SIRLAR, UYGULAMA_SIRRI = Path("/sirlar"), Path("/uygulama-sirri")
UYGULAMA_HESABI = "constat_uygulama"


def sir(yol: Path) -> str:
    if not yol.is_file() or not yol.read_text(encoding="utf-8").strip():
        sys.exit(f"kutu açılmadı: {yol} yok (sirlar hizmeti çalışmadı mı?)")
    return yol.read_text(encoding="utf-8").strip()


def goc_adresi() -> str:
    """Şema sahibi (süper) hesabın adresi: göçler, hesap açma, yedek. Arka uç kutusunda /sirlar bağlı değildir; orada çağrılırsa kutu açılmaz."""
    return f"postgresql://constat:{sir(SIRLAR / 'db_sifresi')}@db:5432/constat"


def uygulama_adresi() -> str:
    """Sınırlı uygulama hesabının adresi (hesabı kurulum hizmeti açar; uygulama_hesabi.py)."""
    return f"postgresql://{UYGULAMA_HESABI}:{sir(UYGULAMA_SIRRI / 'uygulama_sifresi')}@db:5432/constat"


def ilk_yonetici_sifresi() -> str:
    return sir(UYGULAMA_SIRRI / "yonetici_sifresi")
