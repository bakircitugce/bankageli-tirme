"""
Gerçek mizan (veri/gercek/, git dışı) varsa bütün hat onunla da koşar; yoksa test atlanır (CI'da ve başka makinede yok).
Dosya adı ve mükellef adı koda yazılmaz. Kırılırsa: sahte örnekle geçen hat gerçek dökümde kırılıyor demektir.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from uygulama.mizan.cozumle import cozumle
from uygulama.mizan.excel_okuyucu import oku

GERCEK = sorted((Path(__file__).resolve().parent.parent.parent / "veri" / "gercek").glob("*.xlsx"))


@pytest.mark.skipif(not GERCEK, reason="gerçek mizan bu makinede yok")
def test_gercek_mizan_okunur_ve_cozumlenir():
    sonuc = cozumle(oku(GERCEK[0]))
    json.dumps(sonuc)
    assert sonuc["toplamlar"]["tutuyor"] is True and sonuc["toplamlar"]["yollar_tutarli"] is True
    assert sonuc["kayit_sayisi"] > 500 and sonuc["yaprak_sayisi"] > 400
    assert len(sonuc["bankalar"]) >= 10 and sonuc["maliyet_secenegi"] == "7A"
    assert sonuc["cari_gruplama"]["120"]["gruplama"] == "harf"
    kodlar = set(sonuc["bulgu_sayilari"])
    assert {"numaralandirma_kirik", "ikili_duzen", "pos_bakiyesi", "iban_maskeli", "uyuyan_hesap"} <= kodlar
    assert "mizan_tutmuyor" not in kodlar
