"""
Kutu testlerinin ortak yardımcıları (T-12 b, T-40): depo kökü ve kutu/ betiklerini modül olarak yükleme. Kutu betikleri bir paketin
parçası değil (kutuda /kutu altında düz betikler); testler onları dosya yolundan yükler.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

KOK = Path(__file__).resolve().parents[2]


def kutu_modulu(ad: str) -> ModuleType:
    """kutu/<ad>.py'yi yükler. baslat.py ve kurulum.py "import adresler" der (kutuda /kutu): kutu/ yola eklenir."""
    kutu = str(KOK / "kutu")
    if kutu not in sys.path:
        sys.path.insert(0, kutu)
    tanim = importlib.util.spec_from_file_location(f"kutu_{ad}", KOK / "kutu" / f"{ad}.py")
    assert tanim and tanim.loader
    modul = importlib.util.module_from_spec(tanim)
    tanim.loader.exec_module(modul)
    return modul
