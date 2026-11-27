"""
Z raporu modeli (iş listesi 6) — yazar kasanın (ÖKC) gün sonu raporunun muhasebe için gerekli alanları. Tutarlar Decimal, JSON'a
metin; okunamayan alan boş kalır (None ya da ""), tahminle doldurulmaz (kural 9). Müşavirin düzelttiği alanlar da aynı modelden
geçer (`sozlukten`: biçimi tutmayan değer açık hata, ZAlanHatasi).

Ödemeler: nakit (100 Kasa), kredi_karti ve yemek_karti (108), diger. KDV dağılımı: oran (yüzde, tam sayı), KDV dahil satış (brüt),
KDV; matrah = brüt − KDV. Oranlar Türkiye'de kullanılmış KDV oranları (8 ve 18: 10.07.2023 öncesi Z raporları için).
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from .. import para

ODEME_TURLERI = ("nakit", "kredi_karti", "yemek_karti", "diger")
ORANLAR = (0, 1, 8, 10, 18, 20)
_EN_COK = Decimal("1000000000.00")


class ZAlanHatasi(ValueError):
    def __init__(self, alan: str, mesaj: str) -> None:
        super().__init__(mesaj)
        self.alan, self.mesaj = alan, mesaj


@dataclass
class KdvSatiri:
    oran: int
    brut: Decimal  # KDV dahil satış
    kdv: Decimal

    @property
    def matrah(self) -> Decimal:
        return self.brut - self.kdv


@dataclass
class ZRaporu:
    tarih: date | None = None
    saat: str = ""
    z_no: str = ""
    fis_no: str = ""
    cihaz_no: str = ""  # ÖKC sicil numarası: iki harf + rakamlar
    vkn: str = ""
    toplam: Decimal | None = None  # KDV dahil günlük satış
    topkdv: Decimal | None = None
    kdv_dagilimi: list[KdvSatiri] = field(default_factory=list)
    odemeler: dict[str, Decimal] = field(default_factory=dict)
    kumulatif_toplam: Decimal | None = None
    kumulatif_kdv: Decimal | None = None
    mali_fis_sayisi: int | None = None

    def sozluk(self) -> dict[str, object]:
        def m(d: Decimal | None) -> str | None:
            return None if d is None else format(d, "f")

        return {"tarih": self.tarih.isoformat() if self.tarih else None, "saat": self.saat, "z_no": self.z_no, "fis_no": self.fis_no,
                "cihaz_no": self.cihaz_no, "vkn": self.vkn, "toplam": m(self.toplam), "topkdv": m(self.topkdv),
                "kdv_dagilimi": [{"oran": s.oran, "brut": m(s.brut), "kdv": m(s.kdv)} for s in self.kdv_dagilimi],
                "odemeler": {k: m(v) for k, v in self.odemeler.items()}, "kumulatif_toplam": m(self.kumulatif_toplam),
                "kumulatif_kdv": m(self.kumulatif_kdv), "mali_fis_sayisi": self.mali_fis_sayisi}

    @classmethod
    def sozlukten(cls, veri: Mapping[str, object]) -> ZRaporu:
        """Ekrandan ya da veritabanından gelen alanlar (tutarlar "1234.56" metni). Geçersiz değer ZAlanHatasi; boş alan boş kalır."""
        dagilim = []
        for i, s in enumerate(_liste(veri.get("kdv_dagilimi"), "kdv_dagilimi")):
            oran = _tam_sayi(s.get("oran"), f"kdv_dagilimi.{i}.oran")
            if oran is None or oran not in ORANLAR:
                raise ZAlanHatasi(f"kdv_dagilimi.{i}.oran", f"KDV oranı {', '.join(map(str, ORANLAR))} olmalı")
            brut, kdv = _tutar(s.get("brut"), f"kdv_dagilimi.{i}.brut"), _tutar(s.get("kdv"), f"kdv_dagilimi.{i}.kdv")
            if brut is None or kdv is None:
                raise ZAlanHatasi(f"kdv_dagilimi.{i}", "KDV satırında tutar ve KDV birlikte yazılmalı")
            dagilim.append(KdvSatiri(oran, brut, kdv))
        odemeler: dict[str, Decimal] = {}
        ham_odemeler = veri.get("odemeler") or {}
        if not isinstance(ham_odemeler, Mapping):
            raise ZAlanHatasi("odemeler", "ödemeler sözlük olmalı")
        for tur, deger in ham_odemeler.items():
            if tur not in ODEME_TURLERI:
                raise ZAlanHatasi("odemeler", f"bilinmeyen ödeme türü: {tur}")
            tutar = _tutar(deger, f"odemeler.{tur}")
            if tutar is not None:
                odemeler[str(tur)] = tutar
        return cls(tarih=_tarih(veri.get("tarih")), saat=_desen(veri.get("saat"), "saat", r"\d{2}:\d{2}"),
                   z_no=_desen(veri.get("z_no"), "z_no", r"\d{1,6}"), fis_no=_desen(veri.get("fis_no"), "fis_no", r"\d{1,8}"),
                   cihaz_no=_desen(veri.get("cihaz_no"), "cihaz_no", r"[A-Z0-9]{4,16}"), vkn=_desen(veri.get("vkn"), "vkn", r"\d{10,11}"),
                   toplam=_tutar(veri.get("toplam"), "toplam"), topkdv=_tutar(veri.get("topkdv"), "topkdv"), kdv_dagilimi=dagilim,
                   odemeler=odemeler, kumulatif_toplam=_tutar(veri.get("kumulatif_toplam"), "kumulatif_toplam"),
                   kumulatif_kdv=_tutar(veri.get("kumulatif_kdv"), "kumulatif_kdv"),
                   mali_fis_sayisi=_tam_sayi(veri.get("mali_fis_sayisi"), "mali_fis_sayisi"))


def _liste(deger: object, alan: str) -> list[Mapping[str, object]]:
    if deger in (None, ""):
        return []
    if not isinstance(deger, list) or not all(isinstance(s, Mapping) for s in deger):
        raise ZAlanHatasi(alan, "liste olmalı")
    return deger  # type: ignore[return-value]


def _tutar(deger: object, alan: str) -> Decimal | None:
    if deger in (None, ""):
        return None
    if not isinstance(deger, str) or not re.fullmatch(r"\d{1,12}(\.\d{1,2})?", deger.strip()):
        raise ZAlanHatasi(alan, "tutar 1234.56 biçiminde, eksi olmadan yazılmalı")
    tutar = para.tutar_oku(deger.strip())
    assert tutar is not None
    if tutar > _EN_COK:
        raise ZAlanHatasi(alan, "tutar çok büyük")
    return tutar


def _tam_sayi(deger: object, alan: str) -> int | None:
    if deger in (None, ""):
        return None
    if isinstance(deger, bool) or not (isinstance(deger, int) or (isinstance(deger, str) and deger.strip().isdigit())):
        raise ZAlanHatasi(alan, "tam sayı olmalı")
    return int(deger)


def _tarih(deger: object) -> date | None:
    if deger in (None, ""):
        return None
    try:
        return date.fromisoformat(str(deger))
    except ValueError:
        raise ZAlanHatasi("tarih", "tarih YYYY-AA-GG biçiminde olmalı") from None


def _desen(deger: object, alan: str, desen: str) -> str:
    metin = "" if deger is None else str(deger).strip().upper()
    if metin and not re.fullmatch(desen, metin):
        raise ZAlanHatasi(alan, f"{alan} biçimi geçersiz")
    return metin
