"""
Pano deposu (T-54; K-86) — yalnız okur: dönem ve önceki dönemde işlenen fatura (yüklenen e-fatura / e-arşiv) ve onaylanan fiş
(olağan kayıt: değişmeden onay da düzeltmeyle onay da; ters kayıt sayılmaz, sonradan ters çevrilen onay sayılır — o gün onaylandı)
sayıları; sıradaki belge (onay kuyruğunun ilk öğesi — onay ekranı da bu öğeyle açılır, sıra aynı: onay/depo.py kuyruk).
Zaman damgaları Türkiye günüyle süzülür (hesap.Donem.sinirlar). Çift emniyet: yalıtım politikası VE her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from uuid import UUID

import psycopg

from ..onay import depo as onay_depo
from .hesap import Donem

# 🔴 Sorgu metnine kullanıcıdan bir şey girmez: tablo, zaman sütunu ve koşul burada sabit; SQL'e yalnız değerler parametre olarak gider
AKISLAR = {
    "islenen_fatura": ("belgeler", "yuklendi", "tur IN ('efatura', 'earsiv')"),
    "onaylanan_fis": ("kayitlar", "olusturuldu", "tur = 'olagan'"),
}

SONRAKI_ALANLARI = ("id", "mukellef_id", "mukellef_unvan", "belge_id", "tur", "yon", "numara", "tarih", "karsi_taraf_unvan", "odenecek",
                    "para_birimi", "kdv", "vade", "seviye", "satirlar")


def akis_sayilari(bag: psycopg.Connection, buro_id: UUID, donem: Donem, adlar: tuple[str, ...]) -> dict[str, tuple[int, int]]:
    """Ad → (bu dönem, önceki dönem). Ad AKISLAR'dan."""
    onceki_bas, bas, son = donem.sinirlar()
    sonuc: dict[str, tuple[int, int]] = {}
    for ad in adlar:
        tablo, zaman, kosul = AKISLAR[ad]
        satir = bag.execute(
            f"SELECT count(*) FILTER (WHERE {zaman} >= %(bas)s), count(*) FILTER (WHERE {zaman} < %(bas)s) FROM {tablo} "
            f"WHERE buro_id = %(buro)s AND {kosul} AND {zaman} >= %(onceki_bas)s AND {zaman} < %(son)s",
            {"buro": str(buro_id), "bas": bas, "onceki_bas": onceki_bas, "son": son}).fetchone()
        assert satir is not None
        sonuc[ad] = (int(satir[0]), int(satir[1]))
    return sonuc


def sonraki(bag: psycopg.Connection, buro_id: UUID) -> dict[str, object] | None:
    """Onay kuyruğunun ilk öğesi, kartın gösterdiği alanlarla (bekleyen yoksa None)."""
    ilk = onay_depo.kuyruk(bag, buro_id, sinir=1)
    return {a: ilk[0][a] for a in SONRAKI_ALANLARI} if ilk else None
