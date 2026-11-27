"""
Eşleştirmenin veri tipleri (T-9) — hareket, belge, neden, eşleşme ve güvenden seviye. Motor.py'den ayrıldı (T-9 c ikinci kısım: motor 300
satırı geçmesin); tanımlar aynı. Motor bunları yeniden dışa verir (eski içe aktarmalar çalışır).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

# v2: cari türü (iş listesi 10) · v3: açıklamadaki fatura numarası (K-28 b) · v4: elle seçilen cariden öğrenme (K-28 a)
# · v5: karşı hesabı öğrenme, "hesap" türü (K-43) · v6: POS tahsilatı yalnız girişte · v7: kesintinin türü ve hesabı (T-49, bayrakla)
MOTOR_SURUMU = "v7"


@dataclass(frozen=True)
class Hareket:
    id: str
    tarih: date
    tutar: Decimal  # işaretli: + giriş, − çıkış
    aciklama: str
    detay: str = ""  # bankanın ikinci açıklama sütunu (cari, numara ve öğrenme yolları okur; tutar ve sınıf kuralları değişmesin)


@dataclass(frozen=True)
class Belge:
    id: str
    numara: str
    tarih: date
    yon: str  # gelen · giden
    odenecek: Decimal
    karsi_unvan: str
    karsi_kimlik: str


@dataclass
class Neden:
    kod: str
    ayrinti: dict[str, object] = field(default_factory=dict)

    def sozluk(self) -> dict[str, object]:
        return {"kod": self.kod, "ayrinti": self.ayrinti}


@dataclass
class Eslesme:
    hareket_id: str
    tur: str  # fatura · pos · banka_gideri · transfer · cari · hesap · yok
    belge_ids: list[str]
    guven: Decimal
    seviye: str
    nedenler: list[Neden]
    cari_kodu: str = ""  # tür "cari": önerilen ya da elle seçilen cari; "hesap": karşı hesap; "banka_gideri": kesintinin hesabı (T-49; boş olabilir)
    # (sütun adı tarihsel, göç 0014 / 0025)
    cari_adi: str = ""

    def sozluk(self) -> dict[str, object]:
        return {"hareket_id": self.hareket_id, "tur": self.tur, "belge_ids": list(self.belge_ids), "guven": str(self.guven), "seviye": self.seviye,
                "nedenler": [n.sozluk() for n in self.nedenler], "cari_kodu": self.cari_kodu, "cari_adi": self.cari_adi, "motor_surumu": MOTOR_SURUMU}


def seviye(guven: Decimal) -> str:
    return "yuksek" if guven >= Decimal("0.90") else "orta" if guven >= Decimal("0.70") else "dusuk"
