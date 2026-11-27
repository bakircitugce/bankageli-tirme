"""
Mizan Excel okuyucu — ilk desteklenen biçim: muhasebe programının "MİZAN" dışa aktarımı.

Biçim (gerçek örnekten): 2. satır "MİZAN"; 3–5. satırlar İşletme / Dönem / Tarih Aralığı (etiket, ":", değer);
başlık satırı B sütunundan başlar: HESAP KODU · HESAP ADI · (para birimi sütunu, yalnız yaprak hesaplarda "TL") ·
BORÇ · ALACAK · BORÇ BAKİYESİ · ALACAK BAKİYESİ. Tutarlar metin ("12.345.678,90 " gibi), TOPLAM satırı ham ondalık sayı.
İkinci düzen (müşavirin programı, 19.11; bakiyeli ve açık mizan): A sütununda 1. satır "MİZAN", 2. satır işletme adı ETİKETSİZ,
"Dönem :" ve "Tarih Aralığı :" etiketle aynı hücrede, değer tek hücrede iki tarih ("01/07/2026-30/09/2026"), tutarlar sayı, son
satır "GENEL TOPLAM :". Tarih aralığı dönemden önce gelir (dönem mali yıldır; bitiş tarih aralığının sonudur).
Boş bakiye hücresi gerçekten boş. Sütunlar başlık adından bulunur, konum sabit varsayılmaz; başlık ilk 40 satırda aranır.
Okunamayan dosya açık hata verir (MizanOkumaHatasi); şüpheli durumlar (sayı olarak kaydedilmiş hesap kodu gibi)
`uyarilar` listesine yazılır, sessizce geçilmez.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import openpyxl

from ..para import TutarHatasi, tutar_oku

PARA_BIRIMLERI = {"TL", "TRY", "USD", "EUR", "GBP", "CHF"}
_KOD = re.compile(r"^\d+(?:\.\d+)*$")
_BASLIKLAR = {"hesap kodu": "kod", "hesap adi": "ad", "borc": "borc", "alacak": "alacak",
              "borc bakiyesi": "borc_bakiyesi", "alacak bakiyesi": "alacak_bakiyesi"}
_ZORUNLU = ("kod", "ad", "borc", "alacak")
_TARIH = re.compile(r"\d{1,2}[./]\d{1,2}[./]\d{4}|\d{4}-\d{2}-\d{2}")
_UST_ETIKETLER = ("isletme", "donem", "tarih", "sayfa", "mali yil", "mizan")  # başlık üstündeki etiketler (anahtar biçiminde)
_TOPLAM_SATIRI = ("toplam", "genel toplam")


class MizanOkumaHatasi(ValueError):
    """Dosya mizan olarak okunamadı (başlık yok, zorunlu sütun eksik, bozuk dosya)."""


@dataclass(frozen=True)
class MizanSatiri:
    kod: str
    ad: str
    para_birimi: str | None
    borc: Decimal
    alacak: Decimal
    borc_bakiyesi: Decimal
    alacak_bakiyesi: Decimal


@dataclass
class MizanBelgesi:
    isletme: str
    donem: str
    baslangic: date | None
    bitis: date | None
    satirlar: list[MizanSatiri]
    toplam_satiri: tuple[Decimal, Decimal, Decimal, Decimal] | None
    sayfa: str
    baslik_satiri: int
    uyarilar: list[str] = field(default_factory=list)


def anahtar(metin: object) -> str:
    """Türkçe harf ve büyük/küçük farkından bağımsız karşılaştırma anahtarı ("HESAP ADI" → "hesap adi")."""
    s = str(metin).strip().replace("İ", "i").replace("I", "ı").lower().replace("ı", "i")
    for a, b in (("ç", "c"), ("ğ", "g"), ("ö", "o"), ("ş", "s"), ("ü", "u")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s)


def oku(kaynak: bytes | Path) -> MizanBelgesi:
    """Dosyayı (bayt ya da yol) okur; başlığı olan ilk sayfayı kullanır."""
    try:
        kitap = openpyxl.load_workbook(io.BytesIO(kaynak) if isinstance(kaynak, bytes) else kaynak, read_only=True, data_only=True)
    except Exception as hata:  # openpyxl bozuk dosyada çeşitli türler fırlatır
        raise MizanOkumaHatasi(f"Excel dosyası açılamadı: {type(hata).__name__}") from None
    try:
        for sayfa in kitap.worksheets:
            satirlar = [list(r) for r in sayfa.iter_rows(values_only=True)]
            konum = _baslik_bul(satirlar)
            if konum is not None:
                return _sayfayi_oku(sayfa.title, satirlar, konum)
    finally:
        kitap.close()
    raise MizanOkumaHatasi("mizan başlığı bulunamadı (HESAP KODU · HESAP ADI · BORÇ · ALACAK)")


def _baslik_bul(satirlar: list[list[object]]) -> tuple[int, dict[str, int]] | None:
    for i, satir in enumerate(satirlar[:40]):
        sutunlar = {_BASLIKLAR[anahtar(v)]: j for j, v in enumerate(satir) if v is not None and anahtar(v) in _BASLIKLAR}
        if all(z in sutunlar for z in _ZORUNLU):
            return i, sutunlar
    return None


def _sayfayi_oku(sayfa: str, satirlar: list[list[object]], konum: tuple[int, dict[str, int]]) -> MizanBelgesi:
    baslik_i, sutun = konum
    uyarilar: list[str] = []
    isletme, donem, baslangic, bitis = _ust_bilgi(satirlar[:baslik_i])
    para_sutunlari = [j for j in range(sutun["ad"] + 1, sutun["borc"])]
    kayitlar: list[MizanSatiri] = []
    toplam: tuple[Decimal, Decimal, Decimal, Decimal] | None = None
    sayi_kod_var = False
    for i, satir in enumerate(satirlar[baslik_i + 1:], start=baslik_i + 2):
        satir = satir + [None] * (max(sutun.values()) + 1 - len(satir))
        ilk = next((v for v in satir if v is not None and str(v).strip()), None)
        if ilk is None:
            continue
        if isinstance(ilk, str) and anahtar(ilk).startswith(_TOPLAM_SATIRI):  # 🔴 ikinci düzende "GENEL TOPLAM :" (eskiden kod sanılıyordu)
            toplam = _tutarlar(satir, sutun, i, uyarilar)
            break
        ham_kod = satir[sutun["kod"]]
        if ham_kod is None or not str(ham_kod).strip():
            uyarilar.append(f"{i}. satırda hesap kodu yok, atlandı")
            continue
        if isinstance(ham_kod, float):
            sayi_kod_var = True
        kod = _kod_metni(ham_kod)
        if not _KOD.match(kod):
            uyarilar.append(f"{i}. satırda hesap kodu biçimi tanınmadı: {kod!r}, atlandı")
            continue
        ad = str(satir[sutun["ad"]]).strip() if satir[sutun["ad"]] is not None else ""
        para = next((str(satir[j]).strip().upper() for j in para_sutunlari
                     if satir[j] is not None and str(satir[j]).strip().upper() in PARA_BIRIMLERI), None)
        borc, alacak, bb, ab = _tutarlar(satir, sutun, i, uyarilar)
        kayitlar.append(MizanSatiri(kod, ad, para, borc, alacak, bb, ab))
    if sayi_kod_var:
        uyarilar.append("hesap kodları sayı olarak kaydedilmiş; 120.10 gibi kodlar 120.1'e dönüşmüş olabilir")
    if not kayitlar:
        raise MizanOkumaHatasi("başlık bulundu ama hiç hesap satırı okunamadı")
    return MizanBelgesi(isletme, donem, baslangic, bitis, kayitlar, toplam, sayfa, baslik_i + 1, uyarilar)


def _kod_metni(ham: object) -> str:
    if isinstance(ham, float) and ham.is_integer():
        return str(int(ham))
    return str(ham).strip()


def _tutarlar(satir: list[object], sutun: dict[str, int], satir_no: int, uyarilar: list[str]) -> tuple[Decimal, Decimal, Decimal, Decimal]:
    def oku_(ad: str) -> Decimal:
        j = sutun.get(ad)
        if j is None:
            return Decimal("0.00")
        try:
            deger = tutar_oku(satir[j])
        except TutarHatasi:
            uyarilar.append(f"{satir_no}. satırda {ad} tutarı çözülemedi: {satir[j]!r}, 0 sayıldı")
            return Decimal("0.00")
        return deger if deger is not None else Decimal("0.00")

    borc, alacak = oku_("borc"), oku_("alacak")
    if "borc_bakiyesi" in sutun and "alacak_bakiyesi" in sutun:
        return borc, alacak, oku_("borc_bakiyesi"), oku_("alacak_bakiyesi")
    fark = borc - alacak  # bakiye sütunu olmayan dökümde bakiye farktan türetilir
    return borc, alacak, (fark if fark > 0 else Decimal("0.00")), (-fark if fark < 0 else Decimal("0.00"))


def _ust_bilgi(ust: list[list[object]]) -> tuple[str, str, date | None, date | None]:
    isletme = donem = ""
    baslangic = bitis = None
    etiketsizler: list[str] = []
    for satir in ust:
        hucreler = [str(v).strip() for v in satir if v is not None and str(v).strip() and str(v).strip() != ":"]
        if not hucreler:
            continue
        etiket = anahtar(hucreler[0]).rstrip(" :")
        degerler = hucreler[1:]
        if etiket.startswith("isletme") and degerler:
            isletme = degerler[0]
        elif etiket.startswith("donem") and degerler:
            donem = degerler[0]
        elif etiket.startswith("tarih") and degerler:
            tarihler = _tarihler(" ".join(degerler))  # 🔴 ikinci düzen: iki tarih tek hücrede ("01/07/2026-30/09/2026")
            if tarihler:
                baslangic, bitis = tarihler[0], tarihler[-1]
        elif len(hucreler) == 1 and not etiket.startswith(_UST_ETIKETLER) and re.search(r"[a-z]", etiket):
            etiketsizler.append(hucreler[0])
    if not isletme and len(etiketsizler) == 1:  # ikinci düzen: işletme adı etiketsiz tek satır; birden çok aday varsa tahmin edilmez
        isletme = etiketsizler[0]
    if (baslangic is None or bitis is None) and donem:
        tarihler = _tarihler(donem)
        if len(tarihler) == 2:
            baslangic, bitis = tarihler
    return isletme, donem, baslangic, bitis


def _tarihler(metin: str) -> list[date]:
    """Metindeki tarihler, yazıldıkları sırayla ("01/07/2026-30/09/2026" → iki tarih)."""
    return [t for t in (_tarih(p) for p in _TARIH.findall(metin)) if t]


def _tarih(metin: str) -> date | None:
    for bicim in ("%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(metin.strip(), bicim).date()
        except ValueError:
            continue
    return None
