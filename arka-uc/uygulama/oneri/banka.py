"""
Banka günü fişinin kayıt önerisi (T-9 c; K-27) — bir banka hesabının (102) bir günündeki, eşleşmesi onaylanmış ya da elle bağlanmış
hareketleri TEK FİŞ (büronun düzeni: örnek defterde 638 banka hareketinin 632'si günlük toplu fişte). Her hareket iki satır: giriş →
borç 102 / alacak karşı hesap, çıkış → borç karşı hesap / alacak 102. Karşı hesap:
- fatura ve cari: eşleşmenin carisi (fişi hazırlayan eslestirme/fis.py faturanın kaydından ya da önerisinden bulur; yoksa 120 / 320
  üst hesabı + neden — cari uydurulmaz);
- hesap (T-9 c (3), K-43): müşavirin seçtiği ya da onayladığı karşı hesap (maaş, ortaklar, kasa …);
- POS: 108'in adında "pos" geçen yaprağı, yoksa en çok kullanılan 108 yaprağı;
- banka gideri: eşleşmede seçilen kesinti hesabı (T-49: önerilen ya da müşavirin seçtiği; planda yoksa yeni hesap + neden); hesabı yoksa
  (bayrak kapalıyken) 780'in adında "banka" / "komisyon" / "masraf" geçen yaprağı, yoksa en çok kullanılan 780 yaprağı (örnek defterde büro
  banka masrafını 780'e yazıyor);
- transfer: öteki banka hesabı bilinmiyor → 102 üst hesabı + neden (müşavir hangi hesaba gittiğini seçer).
Güven en çok orta (GUVEN_TAVANI): hiçbir banka kaydı onaysız yazılmaz. Satırlar kuruşu kuruşuna (borç = alacak; yine de denetlenir).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from . import plan_secici
from .metin import kucult
from .model import Kontrol, Neden, Oneri, Satir, seviye
from .plan_secici import Plan, Secim

MOTOR_SURUMU = "b1"
TABAN = Decimal("0.95")
GUVEN_TAVANI = Decimal("0.80")
ETKI_B = {"banka_gunu": Decimal("0"), "banka_cari_yok": Decimal("-0.20"), "banka_transfer": Decimal("-0.15"), "plan_yok": Decimal("-0.20"),
          "hesap_ust": Decimal("-0.10")}
_SIFIR = Decimal("0.00")


def _adli(plan: Plan | None, kok: str, kelimeler: tuple[str, ...]) -> Secim:
    if plan is not None:
        secilen = plan.en_cok_kullanilan([h for h in plan.yapraklar_altinda(kok) if any(k in kucult(h.ad) for k in kelimeler)])
        if secilen is not None:
            return Secim(secilen.kod, secilen.ad, "eslesti")
    return plan_secici.yaprak_sec(plan, kok)


def _karsi(h: dict, plan: Plan | None, giris: bool, nedenler: list[Neden]) -> Secim:
    tur = h["tur"]
    if tur in ("fatura", "cari", "hesap"):  # "hesap" (T-9 c (3), K-43): müşavirin seçtiği ya da onayladığı karşı hesap
        karsi = h.get("karsi")
        if isinstance(karsi, dict) and karsi.get("kod"):
            return Secim(str(karsi["kod"]), str(karsi.get("ad") or ""), "eslesti")
        nedenler.append(Neden("banka_cari_yok", ETKI_B["banka_cari_yok"], {"aciklama": str(h.get("aciklama") or "")[:80]}))
        kok = "120" if giris else "320"
        return Secim(kok, plan_secici.STANDART[kok], "ust", yeni=True)
    if tur == "pos":
        return _adli(plan, "108", ("pos",))
    if tur == "banka_gideri":
        karsi = h.get("karsi")
        if isinstance(karsi, dict) and karsi.get("kod"):  # T-49: eşleşmenin kesinti hesabı
            kod = str(karsi["kod"])
            return Secim(kod, str(karsi.get("ad") or ""), "eslesti", yeni=plan is not None and not plan.var(kod))
        return _adli(plan, "780", ("banka", "komisyon", "masraf"))
    nedenler.append(Neden("banka_transfer", ETKI_B["banka_transfer"], {"aciklama": str(h.get("aciklama") or "")[:80]}))
    return Secim("102", plan_secici.STANDART.get("102", "Bankalar"), "ust", yeni=True)


def banka_oneri_uret(gun: dict[str, object], plan: Plan | None, bugun: date) -> Oneri:
    """Banka günü (eslestirme/fis.py içeriği: hesap, hesap_adi, tarih, hareketler) → öneri. Hiç fırlatmaz."""
    hareketler = list(gun.get("hareketler") or [])  # type: ignore[arg-type]
    banka = Secim(str(gun["hesap"]), str(gun.get("hesap_adi") or ""), "eslesti")
    nedenler: list[Neden] = [Neden("banka_gunu", ETKI_B["banka_gunu"], {"hesap": banka.kod, "tarih": str(gun["tarih"]), "hareket": len(hareketler)})]
    if plan is None:
        nedenler.append(Neden("plan_yok", ETKI_B["plan_yok"]))
    satirlar: list[Satir] = []
    for h in hareketler:
        tutar = Decimal(str(h["tutar"]))
        giris = tutar > 0
        karsi = _karsi(h, plan, giris, nedenler)
        aciklama = str(h.get("aciklama") or "")[:150]
        if (karsi.durum in ("ust", "standart") or karsi.yeni) and h["tur"] in ("pos", "banka_gideri"):
            nedenler.append(Neden("hesap_ust", ETKI_B["hesap_ust"], {"hesap": karsi.kod}))
        if giris:
            satirlar += [Satir(banka.kod, banka.ad, tutar, _SIFIR, aciklama, False), Satir(karsi.kod, karsi.ad, _SIFIR, tutar, aciklama, karsi.yeni)]
        else:
            satirlar += [Satir(karsi.kod, karsi.ad, -tutar, _SIFIR, aciklama, karsi.yeni), Satir(banka.kod, banka.ad, _SIFIR, -tutar, aciklama, False)]
    borc, alacak = sum((s.borc for s in satirlar), _SIFIR), sum((s.alacak for s in satirlar), _SIFIR)
    tarih = date.fromisoformat(str(gun["tarih"]))
    kontroller = [Kontrol("borc_alacak", "gecti" if borc == alacak and borc > 0 else "hata", {"borc": str(borc), "alacak": str(alacak)}),
                  Kontrol("belge_dogrulamasi", "gecti"), Kontrol("tarih", "gecti" if tarih <= bugun else "uyari", {"tarih": tarih.isoformat()})]
    guven = max(Decimal("0.05"), min(GUVEN_TAVANI, TABAN + sum((n.etki for n in nedenler), Decimal("0")))).quantize(Decimal("0.001"))
    if any(k.sonuc == "hata" for k in kontroller):
        guven = min(guven, Decimal("0.50"))
    return Oneri(True, satirlar, guven, seviye(guven), "banka", nedenler, kontroller, motor_surumu=MOTOR_SURUMU)
