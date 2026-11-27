"""
Öğrenilenler ekranının satırları (T-35 deneme; K-36 f, T-27 b sınırı e): öğrenme modüllerinin kendi yapıları ekranın düz satırlarına
çevrilir — saf, veritabanı yok. Tevkifat tablosu motorun kullandığı hâliyle (hesap adlarından, üstüne geçmiş defter, üstüne onay; her
satır kaynağıyla); KDV dışı vergi türü → hesap ("ana": ayrı satır yok, ana satıra katılır; türün adı faturadan, yoksa resmî listeden —
öneri ekranıyla aynı sıra); banka açıklama kalıbı → hesap (aynı kalıp ve hesap bir kez). Sıra sabit: ekran her açılışta aynı sırayı gösterir.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..efatura.kodlar import TEVKIFAT_KODLARI, VERGI_TURLERI, ad
from ..eslestirme.ogrenme import Ogrenilen as BankaOgrenilen
from ..oneri.tevkifat import Kayit, Ogrenilen, TevkifatTablosu
from ..oneri.vergi_ogrenme import ANA

ORANLI = ("kesinti", "sorumlu", "satis", "hesaplanan")  # anahtar: tevkifat oranı (%; 50 = 5/10) ya da KDV oranı (sorumlu)


def _satir(rol: str, anahtar: str, kayit: Kayit, etiket: str = "") -> dict[str, object]:
    return {"rol": rol, "anahtar": anahtar, "etiket": etiket, "hesap_kodu": kayit.hesap.kod, "hesap_adi": kayit.hesap.ad, "kaynak": kayit.kaynak,
            "ikili": kayit.ikili}


def tevkifat_satirlari(tablo: TevkifatTablosu | None) -> list[dict[str, object]]:
    """Kesinti, sorumlu, matrah, satış, hesaplanan (anahtar sırasıyla), sonra izleme hesapları. Matrahta etiket tevkifat kodunun adı."""
    if tablo is None:
        return []
    satirlar: list[dict[str, object]] = []
    for rol in ORANLI[:2]:
        satirlar += [_satir(rol, str(o), k) for o, k in sorted(getattr(tablo, rol).items())]
    satirlar += [_satir("matrah", kod, k, ad(TEVKIFAT_KODLARI, kod)) for kod, k in sorted(tablo.matrah.items())]
    for rol in ORANLI[2:]:
        satirlar += [_satir(rol, str(o), k) for o, k in sorted(getattr(tablo, rol).items())]
    for rol in ("izleme_alacak", "izleme_borc"):
        kayit = getattr(tablo, rol)
        if kayit is not None:
            satirlar.append(_satir(rol, "", kayit))
    return satirlar


def vergi_satirlari(tablo: Mapping[str, Ogrenilen], adlar: Mapping[str, str] | None = None) -> list[dict[str, object]]:
    """Vergi türü kodu sırasıyla; hesap kodu boşsa "ana satıra katılır" (ana: True). `adlar`: türün faturadaki adı (tür kodu → ad);
    yoksa resmî listedeki ad, o da yoksa kod (uydurma yok). 🔴 Resmî listede her kod yok (tarayıcıda "4071 4071" göründü)."""
    adlar = adlar or {}
    return [{"tur": kod, "tur_adi": adlar.get(kod) or ad(VERGI_TURLERI, kod), "hesap_kodu": o.hesap_kodu, "hesap_adi": o.hesap_adi, "ana": o.hesap_kodu == ANA,
             "kaynak": o.kaynak} for kod, o in sorted(tablo.items())]


def banka_satirlari(bellek: Sequence[BankaOgrenilen], sinir: int) -> tuple[list[dict[str, object]], int]:
    """(ilk `sinir` kalıp, kalıp sayısı): aynı açıklama kalıbı ve hesap bir kez, ilk görülme sırasıyla."""
    gorulen: dict[tuple[str, str], dict[str, object]] = {}
    for o in bellek:
        gorulen.setdefault((o.metin, o.kod), {"metin": o.metin, "hesap_kodu": o.kod, "hesap_adi": o.ad})
    satirlar = list(gorulen.values())
    return satirlar[:sinir], len(satirlar)
