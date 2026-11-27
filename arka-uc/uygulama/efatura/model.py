"""
e-Fatura / e-Arşiv belge modeli — okuyucunun ürettiği, depoya (jsonb) ve ekrana giden tek biçim.

Tutarlar Decimal (kural 5); JSON'a metin olarak çıkar ("1234.56"), ekran metin üzerinden biçimler. Uyarılar kodlu:
ekran kodu sözlükten çevirir (bulgu deseni). `tutarli`: "hata" seviyesinde uyarı yoksa; tutmayan belge kaydedilir ama
açıkça işaretlenir, sessiz "yaklaşık" değer yoktur (kural 9).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from decimal import Decimal


@dataclass
class Taraf:
    kimlik: str  # VKN (10) ya da TCKN (11); yoksa ''
    kimlik_turu: str | None  # 'vkn' | 'tckn' | None (sağlama tutmuyor ya da yok)
    unvan: str
    vergi_dairesi: str
    il: str
    ilce: str
    adres: str


@dataclass
class Kalem:
    sira: str
    ad: str
    aciklama: str
    miktar: Decimal
    birim: str  # UN/ECE kodu (C62, KGM…)
    birim_adi: str
    birim_fiyat: Decimal
    iskonto: Decimal  # satır iskontosu (tutara zaten yansımış)
    tutar: Decimal  # LineExtensionAmount: iskonto düşülmüş, vergisiz
    kdv_orani: Decimal | None
    kdv_tutari: Decimal
    diger_vergi: Decimal  # KDV dışı satır vergileri (ÖTV, konaklama…)
    tevkifat_orani: Decimal | None
    satici_kodu: str


@dataclass
class Vergi:
    tur_kodu: str  # 0015 KDV, 0071 ÖTV…
    ad: str
    oran: Decimal | None
    matrah: Decimal
    tutar: Decimal
    istisna_kodu: str
    istisna_nedeni: str


@dataclass
class Tevkifat:
    kod: str  # 601…627
    ad: str
    oran: Decimal | None  # yüzde (40 = 4/10)
    matrah: Decimal  # tevkifata konu KDV
    tutar: Decimal


@dataclass
class Toplamlar:
    mal_hizmet: Decimal  # LineExtensionAmount
    iskonto: Decimal  # belge düzeyi AllowanceTotalAmount
    ek_ucret: Decimal  # ChargeTotalAmount
    vergiler_haric: Decimal  # TaxExclusiveAmount
    vergi: Decimal  # bütün vergi alt toplamları (KDV + ÖTV…), tam tutar; başlıktaki tevkifat düşülmüş tutar değil (okuyucu.py)
    kdv: Decimal  # yalnız 0015
    vergiler_dahil: Decimal  # TaxInclusiveAmount
    tevkifat: Decimal  # WithholdingTaxTotal
    yuvarlama: Decimal  # PayableRoundingAmount
    odenecek: Decimal  # PayableAmount


@dataclass
class Odeme:
    yontem_kodu: str
    yontem: str
    vade: str  # ISO tarih ya da ''
    iban: str
    aciklama: str


@dataclass
class Uyari:
    kod: str
    seviye: str  # 'hata' | 'uyari' | 'bilgi'
    ayrinti: dict[str, object] = field(default_factory=dict)


@dataclass
class Kur:
    """Belge düzeyi kur (UBL PricingExchangeRate; T-16): 1 kaynak para = oran hedef para."""

    kaynak_para: str  # SourceCurrencyCode (belgenin para birimi olmalı)
    hedef_para: str  # TargetCurrencyCode (TRY olmalı)
    oran: Decimal  # CalculationRate; okunamazsa 0 (doğrulama kur_gecersiz der)
    tarih: str  # ISO ya da ''


@dataclass
class Referans:
    """İade faturasında iade edilen fatura (UBL BillingReference/InvoiceDocumentReference; T-23)."""

    numara: str
    tarih: str  # ISO ya da ''


@dataclass
class Fatura:
    belge_turu: str  # 'efatura' | 'earsiv'
    profil: str  # TEMELFATURA, TICARIFATURA, EARSIVFATURA, IHRACAT…
    tur: str  # SATIS, IADE, TEVKIFAT, ISTISNA, OZELMATRAH…
    ettn: str
    numara: str
    tarih: str  # ISO
    saat: str
    para_birimi: str
    satici: Taraf
    alici: Taraf
    kalemler: list[Kalem]
    vergiler: list[Vergi]
    tevkifatlar: list[Tevkifat]
    toplamlar: Toplamlar
    odeme: Odeme | None
    notlar: list[str]
    kaynak_dosya: str
    uyarilar: list[Uyari] = field(default_factory=list)
    kur: Kur | None = None  # T-16: dövizli faturada TL'ye çevirme kuru (yoksa None)
    iade_referanslari: list[Referans] = field(default_factory=list)  # T-23: iade edilen fatura(lar)

    @property
    def tutarli(self) -> bool:
        return not any(u.seviye == "hata" for u in self.uyarilar)

    def sozluk(self) -> dict[str, object]:
        """JSON'a hazır sözlük: Decimal → metin, uyarılar ve tutarlılık dahil."""
        govde = _json_uyumlu(asdict(self))
        govde["tutarli"] = self.tutarli
        return govde  # type: ignore[return-value]


def _json_uyumlu(deger: object) -> object:
    if isinstance(deger, Decimal):
        return format(deger, "f")
    if isinstance(deger, dict):
        return {k: _json_uyumlu(v) for k, v in deger.items()}
    if isinstance(deger, list):
        return [_json_uyumlu(v) for v in deger]
    return deger
