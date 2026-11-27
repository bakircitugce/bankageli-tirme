"""
Karar servisi (T-7) — onayla / düzelt aynı yoldan geçer: satırlar doğrulanır (boş değil, hesap kodu var, tutar kuruşa kadar
Decimal, satırda ya borç ya alacak, borç = alacak — tutmayan kayıt YAZILMAZ, fail-closed), öneri kapanır (onaylandi /
duzeltildi), kayıt yazılır (kayitlar; T-8 aktarım okur), uygulanan kurala ve gölgedeki kurala geri bildirim gider, karşı
taraf → cari eşlemesi ve ana hesap için kural adayı öğrenilir (gölgede başlar; K-15). Ne öğrenildiği cevapta döner: ekran
söyler, kural 22 sayar.

Öğrenme kuralı: kural adayı = (karşı taraf, yön, kelimesiz) → kaydın ana hesabı (cari, KDV, tevkifat ve iskonto dışındaki
en büyük satır). Aynı anahtarda kural varsa: aynı hesabı diyorsa doğru sayılır; başka hesap diyorsa güçlü geçmişi varsa
(doğru − yanlış ≥ eşik) korunur — bir istisna köklü kuralı yeniden yazmaz —, zayıfsa son karara göre yeniden kurulur.
"""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from uuid import UUID

import psycopg

from ..hatalar import UygulamaHatasi
from ..mukellef import depo as mukellef_depo
from ..oneri import depo as oneri_depo
from ..oneri import kurallar
from ..oneri import servis as oneri_servis
from . import depo

gunluk = logging.getLogger("constat.onay")

ANA_DISI_KOKLER = {"120", "320", "191", "391", "360", "611"}  # cari, KDV, tevkifat, iskonto: ana hesap bunların dışındaki en büyük satır
_TUTAR = re.compile(r"^\d{1,13}(\.\d{1,2})?$")  # API tutarı: "12860.00" (ekran dilinden bağımsız, kural 5)


@dataclass(frozen=True)
class Satir:
    hesap_kodu: str
    hesap_adi: str
    borc: Decimal
    alacak: Decimal
    aciklama: str = ""
    yeni_hesap: bool = False

    @property
    def kok(self) -> str:
        return self.hesap_kodu.split(".")[0][:3]

    def sozluk(self) -> dict[str, object]:
        return {"hesap_kodu": self.hesap_kodu, "hesap_adi": self.hesap_adi, "borc": str(self.borc), "alacak": str(self.alacak),
                "aciklama": self.aciklama, "yeni_hesap": self.yeni_hesap}


def _tutar(deger: object, sira: int, alan: str) -> Decimal:
    metin = str(deger if deger is not None else "0").strip() or "0"
    if not _TUTAR.match(metin):
        raise UygulamaHatasi(400, "gecersiz_istek", f"Tutar '{metin}' okunamadı (örnek: 1234.56)", alan="satirlar", sira=sira, tutar_alani=alan)
    return Decimal(metin).quantize(Decimal("0.01"))


def satirlari_dogrula(ham: Sequence[Mapping[str, object]]) -> list[Satir]:
    """Kayıt satırlarını doğrular; tutmayan kayıt fırlatır (kayit_dengesiz). Çağıran 400 verir."""
    if not ham:
        raise UygulamaHatasi(400, "gecersiz_istek", "Kayıtta en az bir satır olmalı", alan="satirlar")
    satirlar: list[Satir] = []
    for sira, s in enumerate(ham):
        kod = str(s.get("hesap_kodu") or "").strip()
        if not kod or len(kod) > 30:
            raise UygulamaHatasi(400, "gecersiz_istek", "Hesap kodu boş ya da çok uzun", alan="satirlar", sira=sira)
        borc, alacak = _tutar(s.get("borc"), sira, "borc"), _tutar(s.get("alacak"), sira, "alacak")
        if borc and alacak:
            raise UygulamaHatasi(400, "gecersiz_istek", "Bir satırda ya borç ya alacak olur", alan="satirlar", sira=sira)
        if not borc and not alacak:
            raise UygulamaHatasi(400, "gecersiz_istek", "Satırda tutar yok", alan="satirlar", sira=sira)
        satirlar.append(Satir(kod, str(s.get("hesap_adi") or "").strip()[:120], borc, alacak, str(s.get("aciklama") or "")[:200], bool(s.get("yeni_hesap", False))))
    toplam_borc = sum((s.borc for s in satirlar), Decimal("0"))
    toplam_alacak = sum((s.alacak for s in satirlar), Decimal("0"))
    if toplam_borc != toplam_alacak:
        raise UygulamaHatasi(400, "kayit_dengesiz", "Borç ve alacak toplamları eşit değil", borc=str(toplam_borc), alacak=str(toplam_alacak))
    return satirlar


def ana_hesap(satirlar: Sequence[Satir]) -> Satir | None:
    """Öğrenilecek hesap: cari, KDV, tevkifat ve iskonto dışındaki en büyük satır (eşitlikte kod sırası)."""
    adaylar = [s for s in satirlar if s.kok not in ANA_DISI_KOKLER]
    return max(adaylar, key=lambda s: (s.borc + s.alacak, s.hesap_kodu), default=None)


def cari_satiri(satirlar: Sequence[Satir]) -> Satir | None:
    return next((s for s in satirlar if s.kok in ("120", "320")), None)


def _sade(satirlar: Sequence[Mapping[str, object]]) -> list[tuple[str, str, str]]:
    return sorted((str(s.get("hesap_kodu", "")).strip(), str(Decimal(str(s.get("borc") or "0"))), str(Decimal(str(s.get("alacak") or "0")))) for s in satirlar)


def karar_ver(bag: psycopg.Connection, buro_id: UUID, oneri: Mapping[str, object], kim: str, esik: int,
              yeni_satirlar: Sequence[Mapping[str, object]] | None = None, tarihler: tuple[date, date] | None = None,
              kural_ogren: bool = True) -> dict[str, object]:
    """Onay (yeni_satirlar None) ya da düzeltme. Öneri bekliyor değilse 409 karar_verilmis; satırlar tutmuyorsa 400; belgenin
    geçerli kaydı zaten varsa 409 kayit_var (onaylı kayıt yerinde değişmez; önce ters kayıt, K-20). tarihler: (fiş tarihi,
    KDV dönemi) — T-17 açıkken uç doğrulayıp verir; kapalıyken boş kalır. kural_ogren False (geç gelen alış faturası, T-17 b): kurala
    geri bildirim ve kural adayı yok — 689 zamanlamadan gelir, hesabın niteliğinden değil; cari eşlemesi yine öğrenilir."""
    if oneri["durum"] != "bekliyor":
        raise UygulamaHatasi(409, "karar_verilmis", "Bu öneri için karar verilmiş", oneri_durumu=str(oneri["durum"]))
    eski = oneri["satirlar"]
    assert isinstance(eski, list)
    satirlar = satirlari_dogrula(yeni_satirlar if yeni_satirlar is not None else eski)
    degisti = yeni_satirlar is not None and _sade([s.sozluk() for s in satirlar]) != _sade(eski)
    durum, karar = ("duzeltildi", "duzeltme") if degisti else ("onaylandi", "onay")
    sozlukler = [s.sozluk() for s in satirlar]
    oneri_id, mukellef_id, belge_id = oneri["id"], oneri["mukellef_id"], oneri["belge_id"]
    assert isinstance(oneri_id, UUID) and isinstance(mukellef_id, UUID) and isinstance(belge_id, UUID)
    _cari_kodu_kapisi(bag, buro_id, mukellef_id, str(oneri.get("karsi_taraf_kimlik") or ""), cari_satiri(satirlar))
    if not depo.karar_yaz(bag, buro_id, oneri_id, durum, kim, sozlukler):
        raise UygulamaHatasi(409, "karar_verilmis", "Bu öneri için karar verilmiş")
    kayit_id = depo.kayit_yaz(bag, buro_id, mukellef_id, belge_id, oneri_id, karar, sozlukler, kim, *(tarihler or (None, None)))
    if kayit_id is None:
        raise UygulamaHatasi(409, "kayit_var", "Bu belgenin onaylanmış kaydı var; değiştirmek için önce ters kayıt yapılır")
    ogrenilen = _ogret(bag, buro_id, mukellef_id, oneri, satirlar, karar, kim, esik, kural_ogren)
    return {"kayit_id": str(kayit_id), "durum": durum, "karar": karar, "ogrenilen": ogrenilen}


def _cari_kodu_kapisi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kimlik: str, cari: Satir | None) -> None:
    """🔴 T-25 (K-35), fail-closed: planda olmayan (yeni) bir cari kodu başka bir karşı tarafa verilmişse kayıt yazılmaz (409
    cari_kodu_baskasinda). Yoksa iki ayrı firmanın kaydı muhasebe programında tek cariye gider ve hiçbir toplam kontrolü bunu
    yakalamaz. Planda zaten olan cariyi seçmek serbesttir: müşavir iki karşı tarafı bilerek tek caride toplayabilir. T-45: cevapta
    kodun kime verildiği (hesap_adi) ve sıradaki boş kod (siradaki) da vardır — ekran ikisini müşavire söyler."""
    if cari is None or not kimlik:
        return
    sahibi = oneri_depo.cari_kodu_sahibi(bag, buro_id, mukellef_id, cari.kok, cari.hesap_kodu, kimlik)
    if sahibi is not None and not mukellef_depo.hesap_var_mi(bag, buro_id, mukellef_id, cari.hesap_kodu):
        gunluk.warning("onay reddedildi: yeni cari kodu başka karşı tarafa verilmiş (%s)", cari.hesap_kodu)
        siradaki = oneri_servis.siradaki_cari_kodu(bag, buro_id, mukellef_id, cari.kok, cari.hesap_adi, kimlik)
        raise UygulamaHatasi(409, "cari_kodu_baskasinda", "Bu cari kodu başka bir karşı tarafa verilmiş", hesap_kodu=cari.hesap_kodu,
                             hesap_adi=sahibi, siradaki=siradaki)


def _ogret(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, oneri: Mapping[str, object], satirlar: Sequence[Satir], karar: str, kim: str,
           esik: int, kural_ogren: bool = True) -> dict[str, object]:
    kimlik, yon = str(oneri.get("karsi_taraf_kimlik") or ""), str(oneri["yon"])
    # 🔴 T-17 b: geç gelen alış faturasında gider 689'a gider (zamanlama); buradan kural öğrenilirse satıcının sonraki yılın olağan
    # faturaları da 689'a önerilir, uygulanan kural da haksız yere "yanlış" sayılır. Kural tarafı atlanır, cari eşlemesi sürer.
    ana = ana_hesap(satirlar) if kural_ogren else None
    sonuc: dict[str, object] = {"kural_id": None, "kural": None, "kural_durumu": None, "cari": None, "geri_bildirim": []}
    bildirilen: set[str] = set()
    for alan in ("kural_id", "golge_kural_id") if kural_ogren else ():
        kid = oneri.get(alan)
        if not kid or str(kid) in bildirilen:
            continue
        k = kurallar.kural_getir(bag, buro_id, mukellef_id, kid)  # type: ignore[arg-type]
        if k is None:
            continue
        dogru = ana is not None and ana.hesap_kodu == k.hesap_kodu
        yeni = kurallar.geri_bildir(bag, buro_id, mukellef_id, kid, dogru, esik)  # type: ignore[arg-type]
        bildirilen.add(str(kid))
        sonuc["geri_bildirim"].append({"kural_id": str(kid), "dogru": dogru, "durum": yeni.durum if yeni else None})  # type: ignore[attr-defined]
    if ana is not None and kimlik:
        aday = kurallar.kural_ekle(bag, buro_id, mukellef_id, kimlik, yon, "", ana.hesap_kodu, ana.hesap_adi, "golge", karar, kim)
        if aday is None:
            mevcut = kurallar.kural_bul(bag, buro_id, mukellef_id, kimlik, yon, "")
            if mevcut is not None and mevcut.hesap_kodu == ana.hesap_kodu:
                aday = mevcut if str(mevcut.id) in bildirilen else kurallar.geri_bildir(bag, buro_id, mukellef_id, mevcut.id, True, esik)
            elif mevcut is not None and mevcut.dogru - mevcut.yanlis < esik:
                aday = kurallar.yeniden_ogret(bag, buro_id, mukellef_id, mevcut.id, ana.hesap_kodu, ana.hesap_adi, karar)
            else:
                aday = mevcut  # köklü kural korunur; bu karar yalnız yanlış sayıldı
        if aday is not None:
            sonuc.update(kural_id=str(aday.id), kural=aday.hesap_kodu, kural_durumu=aday.durum)
    cari = cari_satiri(satirlar)
    if cari is not None and kimlik:
        oneri_depo.cari_eslesme_yaz(bag, buro_id, mukellef_id, kimlik, cari.kok, cari.hesap_kodu, cari.hesap_adi, karar)
        sonuc["cari"] = cari.hesap_kodu
    return sonuc
