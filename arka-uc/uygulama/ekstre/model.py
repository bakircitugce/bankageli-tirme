"""
Ekstre modeli (T-5) — banka ekstresinin okunmuş hâli: hesap kimliği (IBAN, hesap no, banka, para birimi), dönem, açılış ve
kapanış, hareketler (işaretli tutar: + giriş / alacak, − çıkış / borç; işlem sonrası bakiye varsa), kodlu uyarılar.
Tutarlar Decimal; JSON'a metin. Okuyucu zorunlu bir alanı çıkaramazsa OkumaHatasi: değer tahminle doldurulmaz, hareket
sessizce atlanmaz (kural 9). Tutmayan belge reddedilmez; "tutarlı değil" diye saklanır ve uyarılarıyla insana düşer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

SIFIR = Decimal("0.00")


@dataclass(frozen=True)
class Kaynak:
    """Değerin belgedeki yeri; satır ve sütun 1'den başlar."""

    satir: int
    sutun: int


@dataclass
class Hareket:
    sira: int
    islem_tarihi: date
    valor: date | None
    aciklama: str
    referans: str
    tutar: Decimal  # işaretli: + giriş (alacak), − çıkış (borç)
    bakiye: Decimal | None  # işlem sonrası bakiye; belge yazmıyorsa None
    kaynak: Kaynak
    detay: str = ""  # iş listesi 10: bankanın ikinci açıklama sütunu (parmak izine girmez; eşleştirme açıklamayla birlikte okur)

    def sozluk(self) -> dict[str, object]:
        return {"sira": self.sira, "islem_tarihi": self.islem_tarihi.isoformat(), "valor": self.valor.isoformat() if self.valor else None,
                "aciklama": self.aciklama, "detay": self.detay, "referans": self.referans, "tutar": str(self.tutar),
                "bakiye": str(self.bakiye) if self.bakiye is not None else None, "satir": self.kaynak.satir}


@dataclass
class Uyari:
    kod: str
    seviye: str  # hata · uyari · bilgi
    ayrinti: dict[str, object] = field(default_factory=dict)

    def sozluk(self) -> dict[str, object]:
        return {"kod": self.kod, "seviye": self.seviye, "ayrinti": self.ayrinti}


@dataclass
class Ekstre:
    okuyucu: str  # "ad/sürüm" — hangi kural okudu
    bicim: str  # xlsx · csv · mt940 · pdf
    banka: str  # bilgi; hesap IBAN'la eşleşir
    iban: str  # boşluksuz; belge yazmıyorsa ""
    hesap_no: str  # bankanın kendi kimliği ya da maskeli IBAN; IBAN varsa boş olabilir
    para_birimi: str
    donem_basi: date
    donem_sonu: date
    acilis: Decimal | None
    kapanis: Decimal | None
    hareketler: list[Hareket]
    uyarilar: list[Uyari] = field(default_factory=list)
    kaynaklar: dict[str, int] = field(default_factory=dict)  # alan → belgedeki satır

    @property
    def borc_toplami(self) -> Decimal:
        return sum((-h.tutar for h in self.hareketler if h.tutar < 0), SIFIR)

    @property
    def alacak_toplami(self) -> Decimal:
        return sum((h.tutar for h in self.hareketler if h.tutar > 0), SIFIR)

    @property
    def tutarli(self) -> bool:
        return not any(u.seviye == "hata" for u in self.uyarilar)

    def uyar(self, kod: str, seviye: str, **ayrinti: object) -> None:
        self.uyarilar.append(Uyari(kod, seviye, {k: v for k, v in ayrinti.items() if v is not None}))

    def sozluk(self) -> dict[str, object]:
        return {"okuyucu": self.okuyucu, "bicim": self.bicim, "banka": self.banka, "iban": self.iban, "hesap_no": self.hesap_no,
                "para_birimi": self.para_birimi, "donem_basi": self.donem_basi.isoformat(), "donem_sonu": self.donem_sonu.isoformat(),
                "acilis": str(self.acilis) if self.acilis is not None else None, "kapanis": str(self.kapanis) if self.kapanis is not None else None,
                "hareket_sayisi": len(self.hareketler), "borc_toplami": str(self.borc_toplami), "alacak_toplami": str(self.alacak_toplami),
                "tutarli": self.tutarli, "uyarilar": [u.sozluk() for u in self.uyarilar], "hareketler": [h.sozluk() for h in self.hareketler],
                "kaynaklar": dict(self.kaynaklar)}


class OkumaHatasi(ValueError):
    """Belge ya da hücre okunamadı. `kod`: dosya · bicim · baslik · tutar · tarih · deger · iban · pdf_metinsiz · pdf_taninmadi.
    `satir`: biliniyorsa belgedeki satır (PDF'te sayfadaki satır; sayfa mesajda). `banka`: tanınmayan PDF'te tahmin edilen banka
    (T-5 c; yalnız sayım için, bilinmiyorsa None)."""

    def __init__(self, kod: str, mesaj: str, satir: int | None = None, *, banka: str | None = None) -> None:
        super().__init__(mesaj)
        self.kod, self.mesaj, self.satir, self.banka = kod, mesaj, satir, banka
