"""
Öneri veri tipleri (T-6; T-22'de motor.py'den ayrıldı, motor 300 satırı aşmasın) — satır, neden, kontrol, öneri; güven seviyesi ve
kuruşa tam dağıtım. Fatura önerisi (motor.py) ve Z raporu önerisi (z_raporu.py) bunları üretir, depo (depo.py) yazar.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import ROUND_HALF_UP, Decimal

MOTOR_SURUMU = "v1"
KURUS = Decimal("0.01")


@dataclass
class Satir:
    hesap_kodu: str
    hesap_adi: str
    borc: Decimal
    alacak: Decimal
    aciklama: str = ""
    yeni_hesap: bool = False


@dataclass
class Neden:
    kod: str
    etki: Decimal
    ayrinti: dict[str, object] = field(default_factory=dict)


@dataclass
class Kontrol:
    kod: str
    sonuc: str  # gecti · uyari · hata
    ayrinti: dict[str, object] = field(default_factory=dict)


@dataclass
class Oneri:
    uygulanabilir: bool
    satirlar: list[Satir]
    guven: Decimal
    seviye: str
    kaynak: str  # kural · gecmis (T-22) · kelime · varsayilan · yok · z_raporu
    nedenler: list[Neden]
    kontroller: list[Kontrol]
    kural_id: str | None = None
    golge_kural_id: str | None = None
    golge_hesap: str = ""
    motor_surumu: str = MOTOR_SURUMU

    def sozluk(self) -> dict[str, object]:
        return _json(asdict(self))  # type: ignore[return-value]


def _json(deger: object) -> object:
    if isinstance(deger, Decimal):
        return format(deger, "f")
    if isinstance(deger, dict):
        return {k: _json(v) for k, v in deger.items()}
    if isinstance(deger, list):
        return [_json(v) for v in deger]
    return deger


def seviye(guven: Decimal) -> str:
    return "yuksek" if guven >= Decimal("0.90") else "orta" if guven >= Decimal("0.70") else "dusuk"


def dagit(toplam: Decimal, paylar: list[Decimal]) -> list[Decimal]:
    """Toplamı paylara oranla kuruşa tam dağıtır; kalan kuruş en büyük paya."""
    payda = sum(paylar, Decimal("0"))
    if payda == 0 or not paylar:
        return [Decimal("0.00")] * len(paylar)
    sonuc = [(toplam * p / payda).quantize(KURUS, rounding=ROUND_HALF_UP) for p in paylar]
    fark = toplam - sum(sonuc, Decimal("0"))
    if fark:
        en_buyuk = max(range(len(paylar)), key=lambda i: paylar[i])
        sonuc[en_buyuk] += fark
    return sonuc
