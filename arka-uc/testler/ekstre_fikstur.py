"""
Ekstre fikstürleri (T-5) — bankaların internet şubesi dökümlerine BENZEYEN sahte Excel/CSV/MT940 belgeleri (kişi, firma, IBAN uydurma;
IBAN'lar sağlamalı). Gerçek örnek gelince her banka için bu düzenler gerçeğiyle karşılaştırılır. Her üretici bayt döner.
"""

from __future__ import annotations

import io
from datetime import datetime

from openpyxl import Workbook

from mizan_fikstur import iban_uret
from uygulama.iban import gecerli

ZIRAAT_IBAN = iban_uret("00001", 5001, bosluklu=False)
TEB_IBAN = iban_uret("00032", 8714, bosluklu=False)
ISB_IBAN = iban_uret("00064", 44886, bosluklu=False)
YKB_IBAN = iban_uret("00067", 777, bosluklu=False)


def maskeye_uyan_iban(maske: str) -> str:
    """Yıldızlı IBAN deseninin (mizandaki gibi; takma "TR56000120000123******4455") sağlaması tutan bir açılımı; testler için."""
    konumlar = [i for i, k in enumerate(maske) if k == "*"]
    for sayi in range(10 ** len(konumlar)):
        rakamlar = f"{sayi:0{len(konumlar)}d}"
        aday = list(maske)
        for k, r in zip(konumlar, rakamlar):
            aday[k] = r
        iban = "".join(aday)
        if gecerli(iban):
            return iban
    raise ValueError("maskeye uyan geçerli IBAN bulunamadı")


def xlsx_bayt(satirlar: list[list[object]]) -> bytes:
    kitap = Workbook()
    sayfa = kitap.active
    for satir in satirlar:
        sayfa.append(satir)
    tampon = io.BytesIO()
    kitap.save(tampon)
    return tampon.getvalue()


def bosluklu(iban: str) -> str:
    return " ".join(iban[i:i + 4] for i in range(0, len(iban), 4))


def ziraat_gibi_xlsx(iban: str = ZIRAAT_IBAN, devir: str = "10.000,00", hareketler: list[tuple[str, str, str, str, str]] | None = None,
                     para: str = "TRY", donem: str = "01.10.2026-31.10.2026") -> bytes:
    """Etiket | Değer üst bilgi, "Tarih · Fiş No · Tutar · Bakiye · Açıklama" tablosu, Devir Bakiye satırı; tutarlar Türkçe metin, işaretli."""
    hareketler = hareketler if hareketler is not None else [
        ("05.10.2026", "F001", "-1.234,56", "8.765,44", "POS ÖDEMESİ"),
        ("07.10.2026", "F002", "+500,00", "9.265,44", "HAVALE GELEN"),
        ("12.10.2026", "F003", "-65,44", "9.200,00", "EFT ÜCRETİ"),
    ]
    satirlar: list[list[object]] = [["MÜŞTERİ VADESİZ MEVDUAT EKSTRESİ"], ["Ad/Soyad - Unvan", "ÖRNEK GIDA LTD."], ["Şube Adı", "CEYHAN"],
                                    ["IBAN", bosluklu(iban)], ["Döviz Cinsi", para], ["Dönem", donem], [],
                                    ["Tarih", "Fiş No", "Tutar", "Bakiye", "Açıklama"], ["Devir Bakiye", None, None, devir, None]]
    satirlar += [list(h) for h in hareketler]
    satirlar += [[], ["Bu belge bilgi amaçlıdır."]]
    return xlsx_bayt(satirlar)


def is_bankasi_gibi_xlsx(iban: str = ISB_IBAN) -> bytes:
    """Yeniden eskiye sıralı, sayı hücreli, "Tarih/Saat" gün/ay/yıl-saat yazımlı döküm; dönem "Sorgulama Kriterleri" cümlesinde."""
    satirlar: list[list[object]] = [
        ["HESAP ÖZETİ"], ["IBAN:", bosluklu(iban), "Belge Düzenleme Tarihi:", "01.11.2026"], ["Ürün-Döviz Tipi:", "Vadesiz Hesap"],
        ["Mevcut Bakiye:", "2.500,00 TL"], ["Sorgulama Kriterleri: Tarih Aralığı: 01.10.2026 08:00-31.10.2026 07:59"], [],
        ["Tarih/Saat", "Valör", "Kanal/Şube", "İşlem Tutarı*", "Bakiye", "Açıklama", "Referans"],
        ["20/10/2026-16:45:10", "20/10/2026", "İNTERNET", -300.0, 2500.0, "FATURA ÖDEMESİ", "R3"],
        ["10/10/2026-09:12:00", "10/10/2026", "ŞUBE", 1800.0, 2800.0, "HAVALE GELEN", "R2"],
        ["02/10/2026-11:00:00", "02/10/2026", "ATM", -200.0, 1000.0, "ATM PARA ÇEKME", "R1"],
        [], ["*İşlem tutarı eksi ise hesaptan çıkış"],
    ]
    return xlsx_bayt(satirlar)


def halkbank_gibi_csv(iban: str, kodlama: str = "cp1254") -> bytes:
    """Noktalı virgüllü CSV, Windows-1254; Borç / Alacak sütunları, bakiye yok; para birimi "TL" etiketi."""
    metin = "\n".join([
        "Hesap No;1234567-5", f"IBAN;{iban}", "Para Birimi;TL", "",
        "Tarih;Açıklama;Borç;Alacak;Dekont No",
        "03.10.2026;POS TAHSİLAT;;1.500,00;D1",
        "04.10.2026;KİRA ÖDEMESİ;2.000,00;;D2",
        "09.10.2026;HAVALE GELEN - ÖRNEK MÜŞTERİ;;750,00;D3",
    ])
    return metin.encode(kodlama)


def ykb_gibi_xlsx(iban: str = YKB_IBAN) -> bytes:
    satirlar: list[list[object]] = [
        ["GÜNLÜK HESAP BİLDİRİM CETVELİ / DAILY STATEMENT"], ["Hesap Numarası / Account Number : 12345678 TL"], [f"IBAN : {bosluklu(iban)}"],
        ["Açılış Bakiyesi / Opening Balance", "+1.000,00"],
        ["İşlem Tarihi", "Valör Tarihi", "İşlem Açıklaması", "İşlem Tutarı", "Bakiye", "Dekont Numarası"],
        ["06/10/2026", "06/10/2026", "EFT GİDEN", "-250,00", "+750,00", "DK1"],
        ["08/10/2026", "09/10/2026", "HAVALE GELEN", "+1.250,00", "+2.000,00", "DK2"],
        ["Kapanış Bakiyesi / Closing Balance", "+2.000,00"],
    ]
    return xlsx_bayt(satirlar)


def ba_sutunlu_xlsx(iban: str = TEB_IBAN) -> bytes:
    """İşaretsiz tutar + "B/A" tür sütunu."""
    satirlar: list[list[object]] = [
        ["Hesap Hareketleri"], [f"IBAN: {iban}"], ["Döviz: TL"],
        ["Tarih", "Açıklama", "Tutar", "B/A", "Bakiye"],
        [datetime(2026, 10, 1), "KİRA", "100,00", "B", "900,00"],
        [datetime(2026, 10, 2), "TAHSİLAT", "50,00", "A", "950,00"],
    ]
    return xlsx_bayt(satirlar)


def isaretsiz_bakiyeli_xlsx(iban: str = TEB_IBAN, devir: str | None = "1.000,00") -> bytes:
    """İşaretsiz tutar, tür sütunu yok, bakiye var: yön bakiye farkından; devir yoksa ilk hareketin yönü belirsiz kalır."""
    satirlar: list[list[object]] = [[f"IBAN: {iban}"], ["Tarih", "Açıklama", "Tutar", "Bakiye"]]
    if devir is not None:
        satirlar.append(["Devir", None, None, devir])
    satirlar += [["01.10.2026", "KİRA", "100,00", "900,00"], ["02.10.2026", "TAHSİLAT", "50,00", "950,00"]]
    return xlsx_bayt(satirlar)


def mt940_metni(hesap: str = TEB_IBAN, bic: str = "TEBUTRIS", ikinci: bool = False) -> bytes:
    metin = "\n".join([
        f"{{1:F01{bic}AXXX0000000000}}{{2:I940{bic}XXXXN}}{{4:",
        ":20:STMT001", f":25:{hesap}", ":28C:1/1", ":60F:C261001TRY1000,00",
        ":61:2610051005D250,00NTRFREF1//X", ":86:EFT ÜCRETİ",
        ":61:2610101010C500,NTRFREF2", ":86:HAVALE GELEN ÖRNEK MÜŞTERİ",
        ":62F:C261031TRY1250,00", "-}",
    ] + ([
        "{4:", ":20:STMT002", ":25:9999-99999/81518844", ":28C:2/1", ":60F:D261001USD100,00",
        ":61:2610151015RC40,00NMSCREF3", ":86:TERS KAYIT", ":62F:D261031USD140,00", "-}",
    ] if ikinci else []))
    return metin.encode("utf-8")
