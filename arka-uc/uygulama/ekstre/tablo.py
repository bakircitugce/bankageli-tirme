"""
Tablo katmanı (T-5; Parity okuyucular/tablo.py'den) — Excel (xlsx) ve CSV dosyasını satır satır hücre değerlerine çevirir;
hücreden tutar ve tarih çıkarır. Float'ın girdiği tek kapı burasıdır (kural 5):
- Excel sayı hücresi dosyadaki HAM yazımıyla (sayfanın XML'indeki metin) okunur: tam kuruş yazımı olduğu gibi; kuruştan öte
  hane varsa yazımın ikili sayısı en yakın kuruş tutarının ikili sayısıyla birebir aynıysa o tutar (Excel'in 4,35 için yazdığı
  "4.3499999999999996"), değilse açık hata. 10^13 ve üstünde ondalıklı yazımda ikili sayı kuruşu ayırt edemez → açık hata.
- Formülün değeri dosyada kayıtlı değilse hücre boş SANILMAZ: HESAPLANMAMIS işareti, tutar istenirse açık hata.
- openpyxl'in açamadığı sade SpreadsheetML (bankaların e-posta eki) doğrudan XML'den okunur.
- CSV: UTF-8 (BOM'lu ya da değil) ya da Windows-1254; ayraç satırlardan bulunur (sekme ; ,).
- Metin tutarların yazımı (TR "1.234,56" / EN "1,234.56") belgenin tek anlamlı değerlerinden oylanır; belirsiz kalan değer
  tek tek tahmin edilmez.
- Tarih: Excel tarih hücresi, "25.09.2026", "25/09/2026" (bankalar gün/ay/yıl yazar), "2026-09-25"; sonundaki saat atılır.
"""

from __future__ import annotations

import csv
import io
import re
import zipfile
from collections.abc import Iterable
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from xml.etree import ElementTree

from openpyxl import load_workbook

from .. import para
from .model import OkumaHatasi

_XML_ANA = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_XML_ILISKI = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
_XML_PAKET_ILISKI = "{http://schemas.openxmlformats.org/package/2006/relationships}"
_HUCRE_ADI = re.compile(r"^([A-Z]+)(\d+)$")
_TARIHLER = (
    (re.compile(r"^(\d{2})[./](\d{2})[./](\d{4})(?:\D.*)?$"), (3, 2, 1)),  # 25.09.2026 · 25/09/2026 · "25.09.2026 14:30"
    (re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:\D.*)?$"), (1, 2, 3)),  # 2026-09-25
)
EXCEL_KESIN_SINIR = 10_000_000_000_000  # 10^13: üstünde çift duyarlıklı sayı kuruşu ayırt edemez
_KURUS = Decimal("0.01")


class _Hesaplanmamis:
    def __repr__(self) -> str:
        return "HESAPLANMAMIS"


HESAPLANMAMIS = _Hesaplanmamis()


class HamSayi:
    """Excel sayı hücresinin dosyadaki ham yazımı ("1234.56"): tutar olarak kesin kurallarla okunur, metin sanılmaz."""

    __slots__ = ("metin",)

    def __init__(self, metin: str) -> None:
        self.metin = metin

    def __str__(self) -> str:
        return self.metin

    def __repr__(self) -> str:
        return f"HamSayi({self.metin!r})"


def metin_coz(icerik: bytes) -> str | None:
    """Düz metinse çözülmüş hâli: önce UTF-8 (BOM'lu ya da değil), olmazsa Windows-1254; ikili içerik None."""
    if b"\x00" in icerik[:8192]:
        return None
    for kodlama in ("utf-8-sig", "cp1254"):
        try:
            return icerik.decode(kodlama)
        except UnicodeDecodeError:
            continue
    return None


def _sayfa_yollari(arsiv: zipfile.ZipFile) -> list[str]:
    try:
        kitap = ElementTree.fromstring(arsiv.read("xl/workbook.xml"))
        iliskiler = ElementTree.fromstring(arsiv.read("xl/_rels/workbook.xml.rels"))
    except (KeyError, ElementTree.ParseError):
        return []
    hedefler = {i.get("Id"): i.get("Target", "") for i in iliskiler.iter(f"{_XML_PAKET_ILISKI}Relationship")}
    yollar = []
    for sayfa in kitap.iter(f"{_XML_ANA}sheet"):
        hedef = hedefler.get(sayfa.get(f"{_XML_ILISKI}id")) or ""
        yol = hedef.lstrip("/") if hedef.startswith("/") else f"xl/{hedef}"
        if hedef and yol.startswith("xl/worksheets/"):
            yollar.append(yol)
    return yollar


def _hucre_konumu(ad: str) -> tuple[int, int] | None:
    e = _HUCRE_ADI.match(ad)
    if not e:
        return None
    sutun = 0
    for harf in e.group(1):
        sutun = sutun * 26 + (ord(harf) - 64)
    return int(e.group(2)), sutun


def _ham_sayilar(icerik: bytes) -> dict[tuple[int, int], str]:
    """İlk sayfanın sayı hücrelerinin ham yazımı: {(satır, sütun): "1234.56"}; yapı beklenmedikse boş."""
    try:
        with zipfile.ZipFile(io.BytesIO(icerik)) as arsiv:
            yollar = _sayfa_yollari(arsiv)
            if not yollar:
                return {}
            veri = arsiv.read(yollar[0])
    except (zipfile.BadZipFile, KeyError):
        return {}
    ham: dict[tuple[int, int], str] = {}
    try:
        for _, oge in ElementTree.iterparse(io.BytesIO(veri)):
            if oge.tag == f"{_XML_ANA}c":
                konum = _hucre_konumu(oge.get("r", ""))
                deger = oge.find(f"{_XML_ANA}v")
                if oge.get("t", "n") == "n" and konum and deger is not None and deger.text:
                    ham[konum] = deger.text.strip()
                oge.clear()
    except ElementTree.ParseError:
        return {}
    return ham


def satirlari_oku(icerik: bytes, bicim: str) -> list[list[object]]:
    """Dosyanın satırları (her satır hücre değerleri listesi). Açılamazsa OkumaHatasi("dosya")."""
    if bicim == "xlsx":
        return _excel_satirlari(icerik)
    if bicim in ("csv", "txt"):
        metin_ = metin_coz(icerik)
        if metin_ is None:
            raise OkumaHatasi("dosya", "metin dosyası çözülemedi (UTF-8 ya da Windows-1254 değil)")
        return _csv_satirlari(metin_)
    raise OkumaHatasi("bicim", f"bu okuyucu {bicim} biçimini okumaz")


def _excel_satirlari(icerik: bytes) -> list[list[object]]:
    """İlk sayfa. Sayı hücreleri ham yazımıyla (HamSayi), değeri kayıtlı olmayan formül HESAPLANMAMIS."""
    try:
        degerler = load_workbook(io.BytesIO(icerik), read_only=True, data_only=True)
        formuller = load_workbook(io.BytesIO(icerik), read_only=True, data_only=False)
    except Exception:  # bozuk ya da Excel olmayan dosya — ya da openpyxl'in açamadığı sade SpreadsheetML
        yalin = _yalin_xlsx_satirlari(icerik)
        if yalin is None:
            raise OkumaHatasi("dosya", "Excel dosyası açılamadı (bozuk ya da Excel değil)") from None
        return yalin
    try:
        ham = _ham_sayilar(icerik)
        satirlar: list[list[object]] = []
        for satir_no, (deger_satiri, formul_satiri) in enumerate(zip(degerler.worksheets[0].iter_rows(values_only=True),
                                                                   formuller.worksheets[0].iter_rows(values_only=True)), start=1):
            satir: list[object] = []
            for sutun_no, (d, f) in enumerate(zip(deger_satiri, formul_satiri), start=1):
                if d is None and isinstance(f, str) and f.startswith("="):
                    satir.append(HESAPLANMAMIS)
                elif isinstance(d, (int, float)) and not isinstance(d, bool) and (satir_no, sutun_no) in ham:
                    satir.append(HamSayi(ham[(satir_no, sutun_no)]))  # float'a değil, dosyadaki yazıma bakılır
                else:
                    satir.append(d)
            satirlar.append(satir)
        return satirlar
    finally:
        degerler.close()
        formuller.close()


def _yalin_xlsx_satirlari(icerik: bytes) -> list[list[object]] | None:
    """openpyxl'in açamadığı sade SpreadsheetML: ilk sayfanın hücreleri doğrudan XML'den. Yapı çözülemezse None."""
    try:
        with zipfile.ZipFile(io.BytesIO(icerik)) as arsiv:
            yollar = _sayfa_yollari(arsiv)
            yol = yollar[0] if yollar else next((a for a in arsiv.namelist() if a.startswith("xl/worksheets/sheet") and a.endswith(".xml")), None)
            if yol is None:
                return None
            sayfa = ElementTree.fromstring(arsiv.read(yol))
            dizeler: list[str] = []
            if "xl/sharedStrings.xml" in arsiv.namelist():
                dizeler = ["".join(t.text or "" for t in si.iter(f"{_XML_ANA}t")) for si in ElementTree.fromstring(arsiv.read("xl/sharedStrings.xml")).iter(f"{_XML_ANA}si")]
    except (zipfile.BadZipFile, KeyError, ElementTree.ParseError):
        return None
    satirlar: list[list[object]] = []
    for satir in sayfa.iter(f"{_XML_ANA}row"):
        satir_no = int(satir.get("r")) if satir.get("r", "").isdigit() else len(satirlar) + 1
        while len(satirlar) < satir_no - 1:
            satirlar.append([])
        hucreler: list[object] = []
        for hucre in satir.findall(f"{_XML_ANA}c"):
            yer = _hucre_konumu(hucre.get("r", ""))
            if yer is not None:
                while len(hucreler) < yer[1] - 1:
                    hucreler.append(None)
            tur = hucre.get("t", "n")
            v = hucre.find(f"{_XML_ANA}v")
            if tur == "inlineStr":
                deger: object = "".join(t.text or "" for t in hucre.iter(f"{_XML_ANA}t"))
            elif v is None or v.text is None:
                deger = None
            elif tur == "s":
                deger = dizeler[int(v.text)] if v.text.isdigit() and int(v.text) < len(dizeler) else None
            elif tur == "n":
                deger = HamSayi(v.text.strip())
            elif tur == "b":
                deger = v.text.strip() == "1"
            else:
                deger = v.text
            hucreler.append(deger)
        satirlar.append(hucreler)
    return satirlar


def _csv_satirlari(metin_: str) -> list[list[object]]:
    dolu = [s for s in metin_.splitlines() if s.strip()][:50]
    if sum(1 for s in dolu if "\t" in s) >= 2:
        ayrac = "\t"
    else:
        ayrac = next((a for a in (";", ",") if sum(1 for s in dolu if a in s) >= max(1, len(dolu) // 2)), ";")
    try:
        return [list(satir) for satir in csv.reader(io.StringIO(metin_), delimiter=ayrac)]
    except csv.Error:
        raise OkumaHatasi("dosya", "metin dosyası tablo olarak çözülemedi") from None


def bos_mu(deger: object) -> bool:
    return deger is None or (isinstance(deger, str) and not deger.strip())


def metin(deger: object) -> str:
    """Hücrenin yazısı; boş → ""."""
    if bos_mu(deger) or deger is HESAPLANMAMIS:
        return ""
    if isinstance(deger, datetime):
        return deger.strftime("%d.%m.%Y %H:%M")
    if isinstance(deger, date):
        return deger.strftime("%d.%m.%Y")
    return str(deger).strip()


def excel_ham_sayi(yazim: str) -> Decimal:
    """Sayı hücresinin dosyadaki ham yazımı → kuruş kesinliğinde Decimal (Parity GPT Z1/Z3 kuralları)."""
    try:
        ham = Decimal(yazim)
        kurus = ham.quantize(_KURUS) if ham.is_finite() else None
    except InvalidOperation:
        raise OkumaHatasi("tutar", f"sayı hücresinin yazımı okunamadı: '{yazim[:30]}'") from None
    if kurus is None:
        raise OkumaHatasi("tutar", "sayı hücresi sonsuz ya da sayı değil")
    if kurus == ham:
        return kurus
    if abs(ham) >= EXCEL_KESIN_SINIR:
        raise OkumaHatasi("tutar", f"sayı hücresi {EXCEL_KESIN_SINIR:,} ve üstünde, kuruştan küçük hane var; tutar metin olarak verilmeli")
    if float(kurus) != float(ham):  # hücrenin ikili sayısı hiçbir kuruş tutarının sayısı değil: gerçek fazla hane
        raise OkumaHatasi("tutar", f"sayı hücresinde kuruştan küçük hane var ('{yazim[:30]}'); tutar metin olarak verilmeli")
    return kurus


def excel_sayisi(deger: float) -> Decimal:
    if abs(deger) >= EXCEL_KESIN_SINIR:
        raise OkumaHatasi("tutar", f"sayı hücresi {EXCEL_KESIN_SINIR:,} ve üstünde; tutar metin olarak verilmeli")
    return excel_ham_sayi(repr(deger))


def tutar_bicimi_sec(degerler: Iterable[object]) -> str:
    """Metin tutarların yazımı (tr/en), belgenin tek anlamlı değerlerinden. Çelişirse açık hata; ipucu yoksa "belirsiz"."""
    oylar: set[str] = set()
    for deger in degerler:
        if not isinstance(deger, str) or not deger.strip():
            continue
        yazi = _isaretsiz(deger)
        if not re.fullmatch(r"[0-9][0-9.,]*", yazi):
            continue
        son = max(yazi.rfind("."), yazi.rfind(","))
        if son >= 0 and len(yazi) - son - 1 in (1, 2):
            oylar.add("tr" if yazi[son] == "," else "en")
        elif yazi.count(".") > 1 or yazi.count(",") > 1:
            oylar.add("tr" if "." in yazi and "," not in yazi else "en" if "," in yazi and "." not in yazi else "")
    oylar.discard("")
    if len(oylar) > 1:
        raise OkumaHatasi("tutar", "belgede hem Türkçe hem İngilizce tutar yazımı var")
    return oylar.pop() if oylar else "belirsiz"


def _isaretsiz(deger: str) -> str:
    yazi = deger.strip()
    for isaret in ("TL", "TRY", "₺", "USD", "EUR", "$", "€"):
        yazi = yazi.replace(isaret, "")
    return yazi.replace(" ", "").replace(" ", "").strip("+-() ")


def tutar_coz(yazi: str, bicim: str) -> Decimal:
    """Metin tutar → Decimal; `bicim` tr/en ise o yazımla, "belirsiz" ise para.tutar_oku kuralıyla. Kuruştan öte hane açık hata."""
    ham = yazi.strip()
    negatif = ham.startswith("-") or ham.endswith("-") or (ham.startswith("(") and ham.endswith(")"))
    govde = _isaretsiz(ham)
    if not govde:
        raise OkumaHatasi("tutar", f"tutar okunamadı: '{yazi[:30]}'")
    if bicim == "tr":
        govde = govde.replace(".", "").replace(",", ".")
    elif bicim == "en":
        govde = govde.replace(",", "")
    else:
        try:
            sonuc = para.tutar_oku(govde)
        except para.TutarHatasi:
            raise OkumaHatasi("tutar", f"tutar okunamadı: '{yazi[:30]}'") from None
        assert sonuc is not None
        return -sonuc if negatif else sonuc
    try:
        sayi = Decimal(govde)
    except InvalidOperation:
        raise OkumaHatasi("tutar", f"tutar okunamadı: '{yazi[:30]}'") from None
    if sayi != sayi.quantize(_KURUS):
        raise OkumaHatasi("tutar", f"tutarda kuruştan küçük hane var: '{yazi[:30]}'")
    sayi = sayi.quantize(_KURUS)
    return -sayi if negatif else sayi


def tutar_hucresi(deger: object, bicim: str) -> Decimal | None:
    """Hücreden tutar: boş → None (boş bakiye sıfır değildir); sayı hücresi kesin; metin `bicim`le."""
    if deger is HESAPLANMAMIS:
        raise OkumaHatasi("tutar", "formülün değeri dosyada kayıtlı değil")
    if bos_mu(deger):
        return None
    if isinstance(deger, bool):
        raise OkumaHatasi("tutar", "tutar yerine doğru/yanlış değeri var")
    if isinstance(deger, HamSayi):
        return excel_ham_sayi(deger.metin)
    if isinstance(deger, int):
        return Decimal(deger).quantize(_KURUS)
    if isinstance(deger, float):
        return excel_sayisi(deger)
    if isinstance(deger, Decimal):
        return excel_ham_sayi(format(deger, "f"))
    if isinstance(deger, str):
        return tutar_coz(deger, bicim)
    raise OkumaHatasi("tutar", f"hücrede tutar yerine {type(deger).__name__} var")


def tarih_hucresi(deger: object) -> date:
    """Hücreden tarih: Excel tarihi, "25.09.2026", "25/09/2026", "2026-09-25" (sonunda saat olabilir); başka yazım hata."""
    if deger is HESAPLANMAMIS:
        raise OkumaHatasi("tarih", "formülün değeri dosyada kayıtlı değil")
    if isinstance(deger, datetime):
        return deger.date()
    if isinstance(deger, date):
        return deger
    yazi = str(deger).strip() if deger is not None else ""
    for desen, sira in _TARIHLER:
        e = desen.match(yazi)
        if e:
            try:
                return date(*(int(e.group(i)) for i in sira))
            except ValueError:
                break
    raise OkumaHatasi("tarih", f"tarih okunamadı: '{yazi[:30]}' (beklenen 25.09.2026, 25/09/2026 ya da 2026-09-25)")


def tarih_mi(deger: object) -> bool:
    try:
        tarih_hucresi(deger)
        return True
    except OkumaHatasi:
        return False
