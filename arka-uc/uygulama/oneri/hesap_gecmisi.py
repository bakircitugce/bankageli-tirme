"""
Satıcının geçmiş alış hesabı (T-22) — geçmiş defterden öğrenilen alış izleri (defter/alis_ogrenme.py; depo alis_gecmisi: cari ve
hesap başına fiş sayısı) üstünden: bu satıcı carisinin alışları hangi hesaba yazılmış? Baskın hesap: en az EN_AZ_FIS fiş ve fişlerin
en az PAY_ESIGI'si aynı hesapta. Yoksa None: tek fişlik ya da dağınık geçmişte program tahmin etmez, motor kalem kelimesine ya da
varsayılana düşer. Güçlü geçmiş (en az GUCLU_FIS fiş ve pay GUCLU_PAY ve üstü) güvenden düşmez; az fişli ya da karışık geçmiş
düşer (motor.py ETKI hesap_gecmis / hesap_gecmis_zayif). Eşikler gerçek defterle ölçüldü (T-22, zaman ayrımlı): güçlü 34 öneride 33
doğru, zayıf 5 öneride 3 doğru; tek fişlik geçmiş 10 öneride 7 doğru — kural sayılmadı.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from decimal import Decimal

PAY_ESIGI = Decimal("0.60")
GUCLU_PAY = Decimal("0.80")
GUCLU_FIS = 3
EN_AZ_FIS = 2


@dataclass(frozen=True)
class Baskin:
    hesap_kodu: str
    hesap_adi: str
    fis: int  # bu hesaba yazılan alış fişi
    toplam: int  # carinin bütün alış fişi

    @property
    def pay(self) -> Decimal:
        return Decimal(self.fis) / Decimal(self.toplam)

    @property
    def guclu(self) -> bool:
        return self.fis >= GUCLU_FIS and self.pay >= GUCLU_PAY


class HesapGecmisi:
    """satirlar: depo alis_gecmisi satırları (cari_kodu, hesap_kodu, hesap_adi, fis)."""

    def __init__(self, satirlar: Iterable[Mapping[str, object]]) -> None:
        self._cariler: dict[str, list[tuple[int, str, str]]] = {}
        for s in satirlar:
            self._cariler.setdefault(str(s["cari_kodu"]), []).append((int(str(s["fis"])), str(s["hesap_kodu"]), str(s["hesap_adi"] or "")))

    def baskin(self, cari_kodu: str) -> Baskin | None:
        hesaplar = self._cariler.get(cari_kodu)
        if not hesaplar:
            return None
        toplam = sum(n for n, _, _ in hesaplar)
        fis, kod, ad = max(hesaplar)  # PAY_ESIGI yarıdan büyük: eşit sayılı iki hesap eşiği geçemez
        sonuc = Baskin(kod, ad, fis, toplam)
        return sonuc if fis >= EN_AZ_FIS and sonuc.pay >= PAY_ESIGI else None

    def baskin_sayisi(self) -> int:
        """Baskın hesabı olan satıcı sayısı (defter özeti)."""
        return sum(1 for cari in self._cariler if self.baskin(cari) is not None)
