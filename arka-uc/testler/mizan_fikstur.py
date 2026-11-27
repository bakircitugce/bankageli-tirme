"""
Sahte mizan Excel'i — gerçek biçimin birebir taklidi, uydurma firma ve adlarla (gerçek veri depoya girmez, kural 6).

Yapraklar verilir, üst hesaplar toplanarak türetilir; mizan her zaman tutar (dengeleyici yaprak eklenir). Biçim ayrıntıları
gerçek dosyadan: 2. satır "MİZAN", 3–5. satırlar etiket/":"/değer, başlık 7. satırda B sütunundan, para birimi E sütununda
yalnız yapraklarda, tutarlar metin ve sonda boşlukla, boş bakiye gerçekten boş, TOPLAM satırı ham ondalık sayı.
Varsayılan veri gerçek mizanın bütün tuhaflıklarını taşır: harf gruplu cari, 0001/00010 kırık numara, KDV alt kodları,
600.01 ile 600.99 ikili düzeni, 7/A yansıtma, maskeli ve uyuşmayan IBAN, uyuyan hesap, POS bakiyesi.
"""

from __future__ import annotations

import io
from collections import defaultdict
from decimal import Decimal

import openpyxl

from uygulama.iban import kontrol_haneleri
from uygulama.para import tutar_yaz

UST_ADLARI = {
    "1": "DÖNEN VARLIKLAR", "10": "HAZIR DEĞERLER", "100": "KASA", "100.01": "KASA", "102": "BANKALAR", "102.01": "BANKALAR",
    "108": "DİĞER HAZIR DEĞERLER", "108.01": "POS", "12": "TİCARİ ALACAKLAR", "120": "ALICILAR", "120.01": "A", "120.02": "B",
    "15": "STOKLAR", "153": "TİCARİ MALLAR", "153.01": "TİCARİ MALLAR", "18": "GELECEK AYLARA AİT GİDERLER", "180": "GELECEK AYLARA AİT GİDERLER",
    "180.01": "GELECEK AYLARA AİT GİDERLER", "19": "DİĞER DÖNEN VARLIKLAR", "191": "İNDİRİLECEK KATMA DEĞER VERGİSİ",
    "191.01": "İNDİRİLECEK KDV %1", "191.18": "İADE KDV", "2": "DURAN VARLIKLAR", "25": "MADDİ DURAN VARLIKLAR", "254": "TAŞITLAR",
    "254.01": "TAŞITLAR", "3": "KISA VADELİ YABANCI KAYNAKLAR", "32": "TİCARİ BORÇLAR",
    "320": "SATICILAR", "320.01": "A", "320.03": "C", "39": "DİĞER KISA VADELİ YABANCI KAYNAKLAR", "391": "HESAPLANAN KDV",
    "391.01": "HESAPLANAN KDV %01", "5": "ÖZ KAYNAKLAR", "50": "ÖDENMİŞ SERMAYE", "500": "SERMAYE", "500.01": "SERMAYE",
    "6": "GELİR TABLOSU HESAPLARI", "60": "BRÜT SATIŞLAR", "600": "YURTİÇİ SATIŞLAR", "600.01": "YURTİÇİ SATIŞLAR%01",
    "600.03": "YURTİÇİ SATIŞLAR%20", "600.99": "YURT İÇİ SATIŞLAR", "62": "SATIŞLARIN MALİYETİ", "621": "SATILAN TİCARİ MALLAR MALİYETİ (-)",
    "621.01": "SATILAN TİCARİ MALLAR MALİYETİ", "7": "MALİYET HESAPLARI (7/A SEÇENEĞİ)", "76": "PAZARLAMA SATIŞ VE DAĞITIM GİDERLERİ",
    "760": "PAZARLAMA SATIŞ VE DAĞITIM GİDERLERİ", "760.01": "PAZARLAMA SATIŞ VE DAĞITIM GİDERLERİ",
    "761": "PAZARLAMA SATIŞ VE DAĞITIM GİDERLERİ YANSITMA HESABI", "761.01": "YANSITMA", "77": "GENEL YÖNETİM GİDERLERİ",
    "770": "GENEL YÖNETİM GİDERLERİ", "770.01": "GENEL YÖNETİM GİDERLER", "770.02": "SGK",
}


def iban_uret(banka_kodu: str, hesap_no: int, bosluklu: bool = True) -> str:
    govde = f"{banka_kodu}0{hesap_no:016d}"
    iban = f"TR{kontrol_haneleri(govde)}{govde}"
    return " ".join(iban[i:i + 4] for i in range(0, 26, 4)) if bosluklu else iban


def varsayilan_yapraklar() -> list[tuple[str, str, str, str]]:
    """(kod, ad, borç, alacak) — tutarlar Türkçe metin."""
    ziraat, akbank, isb, teb = iban_uret("00001", 5001), iban_uret("00046", 1981825), iban_uret("00064", 44886), iban_uret("00032", 8714)
    cariler = [(f"120.01.{n:04d}", ad, b) for n, ad, b in (
        (1, "ALFA GIDA", "5.000,00"), (2, "ASLAN MARKET", "2.000,00"), (3, "AYDIN LOKANTA", "750,00"), (4, "AKIN DEPO", "1.200,00"),
        (5, "ARDA ŞARKÜTERİ", "900,00"), (6, "ATEŞ BÜFE", "300,00"), (7, "ARAS KASAP", "4.100,00"), (8, "ADA PASTANE", "650,00"), (9, "AKSU GIDA", "80,00"))]
    return [
        ("100.01.001", "MERKEZ KASA", "150.000,00", "90.000,00"),
        ("102.01.001", f"ZİRAAT BANKASI {ziraat}", "500.000,00", "480.000,00"),
        ("102.01.002", f"AKBANK T.A.Ş. {akbank}", "200.000,00", "200.000,00"),
        ("102.01.003", "Halkbank TR56000120000123******4455", "10,00", "10,00"),
        ("102.01.004", f"VAKIFBANK {isb}", "1.000,00", "0,00"),
        ("102.01.005", f"TEB {teb}", "0,30", "0,30"),
        ("108.01.001", "POS", "80.000,00", "50.000,00"),
        *[(kod, ad, b, "0,00") for kod, ad, b in cariler],
        ("120.01.00010", "AYAZ LOJİSTİK", "100,00", "0,00"),
        ("120.02.0001", "BETA TİCARET", "3.000,00", "0,00"),
        ("153.01.001", "TİCARİ MAL A", "300.000,00", "120.000,00"),
        ("254.01.001", "34 ABC 123 KAMYONET", "500.000,00", "0,00"),
        ("191.01.001", "%1 İndirilecek Kdv - Yurtiçi Tevkifatsız Alım", "3.000,00", "3.000,00"),
        ("191.01.010", "%10 İndirilecek KDV", "500,00", "500,00"),
        ("191.01.020", "%20 İndirilecek KDV", "2.000,00", "2.000,00"),
        ("191.18.001", "İADE KDV", "400,00", "400,00"),
        ("320.01.001", "ARI YEM SAN. LTD.", "50.000,00", "120.000,00"),
        ("320.01.002", "ATLAS NAKLİYAT", "0,00", "9.000,00"),
        ("320.03.001", "CAN AMBALAJ", "0,00", "4.000,00"),
        ("391.01.001", "HES.KDV %1", "1.200,00", "1.200,00"),
        ("391.01.020", "HESAPLANAN KDV %18", "100,00", "100,00"),
        ("600.01.001", "Y.İÇİ SATIŞLAR %1", "0,00", "400.000,00"),
        ("600.03.001", "Y.İÇİ SATIŞLAR % 20", "0,00", "50.000,00"),
        ("600.99.001", "%1  Kdv Li Satışlar", "0,00", "100.000,00"),
        ("621.01.001", "SATILAN TİCARİ MAL MALİYETİ", "120.000,00", "0,00"),
        ("760.01.005", "POS GİDERLERİ", "1.500,00", "1.500,00"),
        ("761.01.001", "PAZARLAMA YANSITMA", "1.500,00", "1.500,00"),
        ("770.01.001", "AKARYAKIT GİD.", "8.000,00", "0,00"),
        ("770.02.001", "SGK İŞVEREN PAYI", "3.000,00", "0,00"),
    ]


def _ust_kodlar(kod: str) -> list[str]:
    ustler: list[str] = []
    aday = kod
    while True:
        if "." in aday:
            aday = aday.rsplit(".", 1)[0]
        elif len(aday) > 1:
            aday = aday[:-1]
        else:
            break
        ustler.append(aday)
    return ustler


def _sirala(kod: str) -> tuple[tuple[int, int], ...]:
    return tuple((len(p), int(p)) for p in kod.split("."))


def mizan_calisma_kitabi(
    yapraklar: list[tuple[str, str, str, str]] | None = None, isletme: str = "ÖRNEK GIDA SAN. VE TİC. LTD. ŞTİ.",
    donem: str = "01/01/2026 - 31/12/2026", toplam_satiri: bool = True, metin_tutar: bool = True, bakiye_sutunlari: bool = True,
    kodlar_sayi: bool = False, baslik_satiri: int = 7, baslangic_sutunu: int = 2, dengele: bool = True,
) -> bytes:
    """Mizan Excel'ini bayt olarak üretir."""
    yapraklar = list(yapraklar if yapraklar is not None else varsayilan_yapraklar())
    borc = defaultdict(lambda: Decimal("0"))
    alacak = defaultdict(lambda: Decimal("0"))
    adlar: dict[str, str] = {}
    para: set[str] = set()
    for kod, ad, b, a in yapraklar:
        bd, ad_ = Decimal(b.replace(".", "").replace(",", ".")), Decimal(a.replace(".", "").replace(",", "."))
        adlar[kod] = ad
        para.add(kod)
        for k in [kod, *_ust_kodlar(kod)]:
            borc[k] += bd
            alacak[k] += ad_
    if dengele:
        fark = sum(borc[k] for k in para) - sum(alacak[k] for k in para)
        if fark > 0:
            yapraklar.append(("500.01.001", "SERMAYE", "0,00", tutar_yaz(fark)))
        elif fark < 0:
            yapraklar.append(("180.01.001", "GELECEK AYLARA AİT GİDERLER", tutar_yaz(-fark), "0,00"))
        if fark != 0:  # borç fazlaysa alacak tarafına sermaye, alacak fazlaysa borç tarafına gider yazılır
            kod = yapraklar[-1][0]
            adlar[kod] = yapraklar[-1][1]
            para.add(kod)
            for k in [kod, *_ust_kodlar(kod)]:
                borc[k] += max(-fark, Decimal("0"))
                alacak[k] += max(fark, Decimal("0"))
    kitap = openpyxl.Workbook()
    sayfa = kitap.active
    sayfa.title = "mizan"
    s = baslangic_sutunu
    sayfa.cell(2, s, "MİZAN")
    sayfa.cell(3, s, "İşletme"); sayfa.cell(3, s + 1, ":"); sayfa.cell(3, s + 2, isletme)
    sayfa.cell(4, s, "Dönem"); sayfa.cell(4, s + 1, ":"); sayfa.cell(4, s + 2, donem)
    parcalar = [p.strip() for p in donem.split("-")]
    sayfa.cell(5, s, "Tarih Aralığı"); sayfa.cell(5, s + 1, ":"); sayfa.cell(5, s + 2, parcalar[0]); sayfa.cell(5, s + 3, "-"); sayfa.cell(5, s + 4, parcalar[-1])
    basliklar = ["HESAP KODU", "HESAP ADI", None, None, None, None, None, "BORÇ", "ALACAK"] + (["BORÇ BAKİYESİ", "ALACAK BAKİYESİ"] if bakiye_sutunlari else [])
    for j, b in enumerate(basliklar):
        if b:
            sayfa.cell(baslik_satiri, s + j, b)
    satir = baslik_satiri + 1

    def yaz(j: int, deger: Decimal | None) -> None:
        if deger is None or deger == 0 and j >= 9:
            return
        sayfa.cell(satir, s + j, (tutar_yaz(deger) + " ") if metin_tutar else float(deger))

    for kod in sorted(borc, key=_sirala):
        sayfa.cell(satir, s, float(kod) if kodlar_sayi and "." in kod and kod.count(".") == 1 else kod)
        sayfa.cell(satir, s + 1, adlar.get(kod) or UST_ADLARI.get(kod) or f"HESAP {kod}")
        if kod in para:
            sayfa.cell(satir, s + 3, "TL")
        yaz(7, borc[kod]); yaz(8, alacak[kod])
        if bakiye_sutunlari:
            fark = borc[kod] - alacak[kod]
            yaz(9, fark if fark > 0 else None); yaz(10, -fark if fark < 0 else None)
        satir += 1
    if toplam_satiri:
        siniflar = [k for k in borc if "." not in k and len(k) == 1]
        sayfa.cell(satir, s, "TOPLAM : ")
        sayfa.cell(satir, s + 7, float(sum(borc[k] for k in siniflar)) + 1e-7)
        sayfa.cell(satir, s + 8, float(sum(alacak[k] for k in siniflar)) - 1e-7)
    tampon = io.BytesIO()
    kitap.save(tampon)
    return tampon.getvalue()


def mizan_ikinci_duzen(
    yapraklar: list[tuple[str, str, str, str]] | None = None, isletme: str | None = "ÖRNEK GIDA SAN. VE TİC. LTD. ŞTİ.",
    donem: str = "01/01/2026-31/12/2026", tarih_araligi: str = "01/01/2026-30/09/2026", yalniz_bakiyeli: bool = False,
    atla: tuple[str, ...] = (), ek_ust_satir: str | None = None,
) -> bytes:
    """Müşavirin programının mizan düzeni (T-24; 19.11 gerçek bakiyeli ve açık mizandan, değerler uydurma): A sütununda 1. satır
    "MİZAN", 2. satır işletme adı ETİKETSİZ, "Dönem :" ve "Tarih Aralığı :" etiketle aynı hücrede, değer tek hücrede iki tarih; başlık
    6. satırda A sütunundan; para birimi C'de yalnız yapraklarda; tutarlar SAYI (sıfır boş); son satır "GENEL TOPLAM :".
    yalniz_bakiyeli: bakiyesi sıfır olan hesaplar (yaprak ve üst) listelenmez, üstlerin tutarları yine BÜTÜN alt hesapları kapsar
    (bakiyeli mizan). atla: listelenmeyecek kodlar (bakiyesi olsa da: bozuk döküm). ek_ust_satir: başlığın üstüne ikinci etiketsiz satır."""
    yapraklar = list(yapraklar if yapraklar is not None else varsayilan_yapraklar())
    borc: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    alacak: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))
    adlar: dict[str, str] = {}
    for kod, ad, b, a in yapraklar:
        adlar[kod] = ad
        for k in [kod, *_ust_kodlar(kod)]:
            borc[k] += Decimal(b.replace(".", "").replace(",", "."))
            alacak[k] += Decimal(a.replace(".", "").replace(",", "."))
    fark = sum(borc[k] for k in adlar) - sum(alacak[k] for k in adlar)
    if fark:  # mizan her zaman tutar: dengeleyici yaprak
        kod = "500.01.001" if fark > 0 else "180.01.001"
        adlar[kod] = "SERMAYE" if fark > 0 else "GELECEK AYLARA AİT GİDERLER"
        for k in [kod, *_ust_kodlar(kod)]:
            borc[k] += max(-fark, Decimal("0"))
            alacak[k] += max(fark, Decimal("0"))
    kitap = openpyxl.Workbook()
    sayfa = kitap.active
    sayfa.append(["MİZAN"])
    sayfa.append([isletme])
    sayfa.append(["Dönem :", donem])
    sayfa.append(["Tarih Aralığı :", tarih_araligi])
    sayfa.append([ek_ust_satir])
    sayfa.append(["HESAP KODU", "HESAP ADI", None, "BORÇ", "ALACAK", "BORÇ BAKİYESİ", "ALACAK BAKİYESİ"])

    def sayi(d: Decimal) -> float | None:
        return float(d) if d else None

    for kod in sorted(borc):
        net = borc[kod] - alacak[kod]
        if kod in atla or (yalniz_bakiyeli and net == 0):
            continue
        sayfa.append([kod, adlar.get(kod) or UST_ADLARI.get(kod) or f"HESAP {kod}", "TL" if kod in adlar else None, sayi(borc[kod]),
                      sayi(alacak[kod]), sayi(max(net, Decimal("0"))), sayi(max(-net, Decimal("0")))])
    siniflar = [k for k in borc if "." not in k and len(k) == 1]
    toplam_borc, toplam_alacak = sum(borc[k] for k in siniflar), sum(alacak[k] for k in siniflar)
    bakiye_borc = sum(max(borc[k] - alacak[k], Decimal("0")) for k in siniflar)
    bakiye_alacak = sum(max(alacak[k] - borc[k], Decimal("0")) for k in siniflar)
    sayfa.append(["GENEL TOPLAM :", None, None, float(toplam_borc), float(toplam_alacak), float(bakiye_borc), float(bakiye_alacak)])
    tampon = io.BytesIO()
    kitap.save(tampon)
    return tampon.getvalue()
