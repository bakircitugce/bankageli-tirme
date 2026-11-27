"""
Luca fiş aktarım dosyası (T-8, sürücü #1) — onaylanan kayıtlardan Luca'nın "Fiş Aktarım Şablon" Excel'i. Şablon (Tuğçe 16.11):
tek sayfa, 15 sütun, başlık satırındaki biçimlerle (araştırma notu luca-sablonu-ve-tugce-ilkeleri-2026-11-18.md). Kararlar (Tuğçe
18.11): fiş türü mahsup (sütunu yok), Fiş No boş (Luca verir), belge türü Luca'nın kısa kodu (e-Fatura EF, e-Arşiv EA), hesap
kodu boş olmaz. Her kayıt kendi satırlarıyla; fiş açıklaması kaydı tanıtır (Luca "Toplu Fiş Böl" ile ayırabilsin).

Tutar Excel'e sayı olarak yazılır (Excel ikili sayı tutar). 🔴 İki yoldan doğrulama (kural 5): yazılan dosya ekstre/tablo.py ile
GERİ okunur; her satırın hesap kodu, tarihleri, borç ve alacağı kuruşu kuruşuna kaynakla, her kaydın borcu alacağıyla tutmalı.
Tutmazsa dosya üretilmez (AktarimHatasi). Açık sorular deneme mükellefinde görülecek: Fiş No boşken Luca satırları nasıl fişlere
ayırıyor; TC/Vergi No sayı mı metin mi (öndeki sıfır korunsun diye metin yazılıyor); TL'de Para Birimi boş mu.
"""

from __future__ import annotations

import io
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from openpyxl import Workbook

from ..ekstre import tablo
from ..ekstre.model import OkumaHatasi

SAYFA = "Fiş Aktarım Şablon"
SUTUNLAR = ("Fiş No", "Fiş Tarihi", "Fiş Açıklama", "Hesap Kodu", "Evrak No", "Evrak Tarihi", "Detay Açıklama", "Borç", "Alacak", "Miktar",
            "Belge Türü", "Para Birimi", "Kur", "Döviz Tutar", "TC/Vergi No")
BICIMLER = ("@", "dd/mm/yyyy", "@", "@", "@", "dd/mm/yyyy", "@", "#,##0.00", "#,##0.00", "#,##0.00000", "@", "@", "#,##0.00000000", "#,##0.00", "@")
BELGE_TURLERI = {"efatura": "EF", "earsiv": "EA", "z_raporu": "ZR"}  # ZR: Tuğçe, 18.11
SIFIR = Decimal("0.00")


class AktarimHatasi(ValueError):
    """Dosya doğrulanamadı: yazılan ile okunan tutmuyor (dosya üretilmez)."""


@dataclass(frozen=True)
class AktarimSatiri:
    kayit_id: str
    fis_tarihi: date
    fis_aciklama: str
    hesap_kodu: str
    evrak_no: str
    evrak_tarihi: date
    detay: str
    borc: Decimal
    alacak: Decimal
    belge_turu: str
    kimlik: str


def fis_aciklamasi(kayit: dict[str, object]) -> str:
    """"Alış faturası ABC… · Karşı taraf" ya da "Z raporu 42" — ters kayıtta başında "Ters kayıt:"."""
    if kayit.get("belge_turu") == "z_raporu":
        metin = f"Z raporu {kayit['numara']}"
    elif kayit.get("belge_turu") == "banka":  # T-9 c: banka günü fişi (numara = 102 hesabı)
        metin = f"Banka {kayit['numara']} · {kayit['karsi_taraf_unvan']}"
    else:
        tur = "Alış faturası" if kayit["yon"] == "gelen" else "Satış faturası"
        metin = f"{tur} {kayit['numara']} · {kayit['karsi_taraf_unvan']}"
    return (f"Ters kayıt: {metin}" if kayit["tur"] == "ters" else metin)[:150]


def satirlar(kayitlar: Sequence[dict[str, object]]) -> list[AktarimSatiri]:
    """Kayıtlar (fiş tarihi, sonra oluşturma sırasıyla gelir) → dosya satırları; tutarlar metinden Decimal."""
    sonuc: list[AktarimSatiri] = []
    for k in kayitlar:
        aciklama = fis_aciklamasi(k)
        for s in k["satirlar"]:  # type: ignore[attr-defined]
            sonuc.append(AktarimSatiri(str(k["id"]), k["fis_tarihi"], aciklama, str(s["hesap_kodu"]), str(k["numara"]), k["tarih"],  # type: ignore[arg-type]
                                       str(s.get("aciklama") or "")[:150], Decimal(str(s.get("borc") or "0")).quantize(SIFIR),
                                       Decimal(str(s.get("alacak") or "0")).quantize(SIFIR), BELGE_TURLERI.get(str(k["belge_turu"]), ""),
                                       str(k.get("karsi_taraf_kimlik") or "")))
    return sonuc


def dosya_yaz(satirlar_: Sequence[AktarimSatiri]) -> bytes:
    kitap = Workbook()
    sayfa = kitap.active
    sayfa.title = SAYFA
    sayfa.append(list(SUTUNLAR))
    for sutun, bicim in enumerate(BICIMLER, start=1):
        sayfa.cell(row=1, column=sutun).number_format = bicim
    for s in satirlar_:
        sayfa.append([None, s.fis_tarihi, s.fis_aciklama, s.hesap_kodu, s.evrak_no, s.evrak_tarihi, s.detay, s.borc if s.borc else None,
                      s.alacak if s.alacak else None, None, s.belge_turu, None, None, None, s.kimlik])
        satir_no = sayfa.max_row
        for sutun, bicim in enumerate(BICIMLER, start=1):
            sayfa.cell(row=satir_no, column=sutun).number_format = bicim
    tampon = io.BytesIO()
    kitap.save(tampon)
    return tampon.getvalue()


def dogrula(icerik: bytes, beklenen: Sequence[AktarimSatiri]) -> None:
    """İkinci yol: dosya geri okunur, her satır kaynakla, her kayıt borç = alacak. Tutmazsa AktarimHatasi."""
    try:
        okunan = tablo.satirlari_oku(icerik, "xlsx")
    except OkumaHatasi as hata:
        raise AktarimHatasi(f"dosya geri okunamadı: {hata.mesaj}") from None
    if [tablo.metin(h) for h in okunan[0][:len(SUTUNLAR)]] != list(SUTUNLAR):
        raise AktarimHatasi("başlık satırı şablonla aynı değil")
    veri = [r for r in okunan[1:] if any(not tablo.bos_mu(h) for h in r)]
    if len(veri) != len(beklenen):
        raise AktarimHatasi(f"satır sayısı tutmuyor: yazılan {len(beklenen)}, okunan {len(veri)}")
    denge: dict[str, Decimal] = {}
    for sira, (r, b) in enumerate(zip(veri, beklenen), start=2):
        try:
            borc = tablo.tutar_hucresi(r[7], "belirsiz") or SIFIR
            alacak = tablo.tutar_hucresi(r[8], "belirsiz") or SIFIR
            fis, evrak = tablo.tarih_hucresi(r[1]), tablo.tarih_hucresi(r[5])
        except OkumaHatasi as hata:
            raise AktarimHatasi(f"{sira}. satır okunamadı: {hata.mesaj}") from None
        if (tablo.metin(r[3]), borc, alacak, fis, evrak, tablo.metin(r[4])) != (b.hesap_kodu, b.borc, b.alacak, b.fis_tarihi, b.evrak_tarihi, b.evrak_no):
            raise AktarimHatasi(f"{sira}. satır kaynakla tutmuyor")
        denge[b.kayit_id] = denge.get(b.kayit_id, SIFIR) + borc - alacak
    if any(fark != 0 for fark in denge.values()):
        raise AktarimHatasi("bir kaydın borcu alacağını tutmuyor")
