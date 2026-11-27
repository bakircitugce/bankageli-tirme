"""
Teslim araçlarının (teslim/, T-42) testlerinin ortak yardımcısı: depo kökü ve teslim/ betiklerini modül olarak yükleme. Betikler birbirini
düz adla içe aktarır (`import paket_dosyasi`): teslim/ yola eklenir, modüller kendi adlarıyla yüklenir.
🔴 Kutuda (kutu/arka-uc.Dockerfile, deneme aşaması) teslim/ bilerek yok: hiçbir imaja girmez (.dockerignore) — testler orada atlanır.
Depoda teslim/ yoksa atlanmaz: yükleme açık hata verir.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType

import pytest

KOK = Path(__file__).resolve().parents[2]
TESLIM = KOK / "teslim"


def teslim_modulu(ad: str) -> ModuleType:
    """teslim/<ad>.py'yi kendi adıyla yükler (kutuda — depo yokken — modülün bütün testleri atlanır)."""
    if not TESLIM.exists() and not (KOK / ".git").exists():
        pytest.skip("teslim araçları kutuda yok (bilerek: teslim/ hiçbir imaja girmez)", allow_module_level=True)
    if str(TESLIM) not in sys.path:
        sys.path.insert(0, str(TESLIM))
    return importlib.import_module(ad)
