"""
Banka ve POS hesapları — 102 altındaki yapraklar: banka adı (addan ve IBAN'dan), IBAN durumu, hareket; 108 altındaki POS.

Bu liste ekstre eşleştirmesinin anahtarıdır (T-5/T-9): gelen ekstre hangi IBAN'a aitse o 102 alt hesabına gider.
Ad ile IBAN'ın bankası uyuşmuyorsa, IBAN maskeliyse ya da geçersizse, hesap uyuyorsa bulgu düşülür.
POS hesabında borç bakiyesi, bankaya henüz geçmemiş ya da ekstreyle eşleşmemiş tahsilat demektir; bilgi olarak raporlanır.
"""

from __future__ import annotations

import re
from collections import defaultdict
from decimal import Decimal

from ..iban import metinden_ibanlar
from ..para import tutar_yaz
from .bulgular import Bulgu
from .excel_okuyucu import anahtar
from .hesap_plani import Hesap, HesapPlani

UYUYAN_ESIGI = Decimal("100.00")

# Sıra önemli: "ziraat katilim" "ziraat"tan önce denenir. Anahtarlar `anahtar()` ile sadeleştirilmiş metinde kelime sınırıyla aranır.
BANKA_ANAHTARLARI: list[tuple[str, str]] = [
    ("ziraat katilim", "Ziraat Katılım"), ("vakif katilim", "Vakıf Katılım"), ("emlak katilim", "Emlak Katılım"),
    ("turkiye finans", "Türkiye Finans"), ("kuveyt", "Kuveyt Türk"), ("albaraka", "Albaraka Türk"),
    ("ziraat", "Ziraat Bankası"), ("vakif", "VakıfBank"), ("halk", "Halkbank"), ("is bankasi", "İş Bankası"),
    ("isbank", "İş Bankası"), ("is bank", "İş Bankası"), ("akbank", "Akbank"), ("garanti", "Garanti BBVA"),
    ("yapi kredi", "Yapı Kredi"), ("yapikredi", "Yapı Kredi"), ("ykb", "Yapı Kredi"), ("deniz", "DenizBank"),
    ("qnb", "QNB"), ("finansbank", "QNB"), ("fiba", "Fibabanka"), ("teb", "TEB"), ("hsbc", "HSBC"), ("ing", "ING"),
    ("seker", "Şekerbank"), ("odea", "Odeabank"), ("anadolubank", "Anadolubank"), ("alternatif", "Alternatif Bank"),
    ("burgan", "Burgan Bank"), ("icbc", "ICBC Turkey"), ("citi", "Citibank"),
]


def bankayi_tahmin(ad: str) -> str | None:
    """Sadeleştirilmiş adda anahtar kelime; bitişik "bank/banka/bankası" eki olabilir (HALKBANK, VAKIFBANK, DENİZBANK, FİBABANKA)."""
    sade = anahtar(ad)
    for anahtar_kelime, banka in BANKA_ANAHTARLARI:
        if re.search(rf"(?<![a-z0-9]){re.escape(anahtar_kelime)}(?:\s?bank(?:asi|a)?)?(?![a-z0-9])", sade):
            return banka
    return None


def banka_hesaplari(plan: HesapPlani) -> tuple[list[dict[str, object]], list[Bulgu]]:
    sonuc: list[dict[str, object]] = []
    bulgular: list[Bulgu] = []
    bankaya_gore: dict[str, list[str]] = defaultdict(list)
    for h in plan.yapraklar_altinda("102"):
        kayit = _banka_kaydi(h, bulgular)
        sonuc.append(kayit)
        if kayit["banka"]:
            bankaya_gore[str(kayit["banka"])].append(h.kod)
    for banka, kodlar in sorted(bankaya_gore.items()):
        if len(kodlar) > 1:
            bulgular.append(Bulgu("ayni_banka_cok_hesap", "bilgi", kodlar[0], f"{banka}: {len(kodlar)} hesap ({', '.join(kodlar)})", {"banka": banka, "hesaplar": kodlar}))
    return sonuc, bulgular


def _banka_kaydi(h: Hesap, bulgular: list[Bulgu]) -> dict[str, object]:
    ibanlar = metinden_ibanlar(h.ad)
    iban = ibanlar[0] if ibanlar else None
    banka_ad = bankayi_tahmin(h.ad)
    banka_iban = iban.banka if iban else None
    banka = banka_iban or banka_ad
    uyuyan = h.hareket < UYUYAN_ESIGI
    if iban is not None:
        if iban.maskeli:
            bulgular.append(Bulgu("iban_maskeli", "uyari", h.kod, f"{h.kod}: IBAN yıldızla maskelenmiş, ekstre eşleştirmede tam IBAN gerekir"))
        elif iban.gecerli is False:
            bulgular.append(Bulgu("iban_gecersiz", "uyari", h.kod, f"{h.kod}: IBAN sağlaması tutmuyor ({iban.iban})", {"iban": iban.iban}))
        if banka_ad and banka_iban and banka_ad != banka_iban:
            bulgular.append(Bulgu("banka_adi_iban_uyusmuyor", "uyari", h.kod, f"{h.kod}: ad {banka_ad} diyor, IBAN {banka_iban}'a ait",
                                  {"ad": banka_ad, "iban": banka_iban}))
    if banka is None:
        bulgular.append(Bulgu("banka_tanimsiz", "bilgi", h.kod, f"{h.kod} {h.ad}: banka adı ne addan ne IBAN'dan anlaşılıyor"))
    if uyuyan:
        bulgular.append(Bulgu("uyuyan_hesap", "bilgi", h.kod, f"{h.kod}: dönem hareketi {tutar_yaz(h.hareket)} TL, hesap uyuyor olabilir", {"hareket": str(h.hareket)}))
    return {"kod": h.kod, "ad": h.ad, "banka": banka, "banka_ad": banka_ad, "banka_iban": banka_iban,
            "iban": iban.iban if iban else None, "iban_maskeli": iban.maskeli if iban else None, "iban_gecerli": iban.gecerli if iban else None,
            "para_birimi": h.para_birimi, "borc": h.borc, "alacak": h.alacak, "borc_bakiyesi": h.borc_bakiyesi,
            "alacak_bakiyesi": h.alacak_bakiyesi, "hareket": h.hareket, "uyuyan": uyuyan}


def pos_hesaplari(plan: HesapPlani) -> tuple[list[dict[str, object]], list[Bulgu]]:
    """108 altındaki yapraklar (POS, kredi kartı slipleri); borç bakiyesi varsa bilgi."""
    sonuc: list[dict[str, object]] = []
    bulgular: list[Bulgu] = []
    for h in plan.yapraklar_altinda("108"):
        pos = bool(re.search(r"\bpos\b|kredi kart", anahtar(h.ad)))
        sonuc.append({"kod": h.kod, "ad": h.ad, "pos": pos, "borc": h.borc, "alacak": h.alacak, "borc_bakiyesi": h.borc_bakiyesi})
        if h.borc_bakiyesi > 0:
            bulgular.append(Bulgu("pos_bakiyesi", "bilgi", h.kod,
                                  f"{h.kod} {h.ad}: {tutar_yaz(h.borc_bakiyesi)} TL borç bakiyesi — bankaya geçmemiş ya da ekstreyle eşleşmemiş tahsilat",
                                  {"borc_bakiyesi": str(h.borc_bakiyesi)}))
    return sonuc, bulgular
