"""
Dosya tanıma (T-32 deneme, tek yükleme kutusu; Mehmet 22.11): dosyanın ADINA değil İÇİNE bakılır ve hangi belge olduğu söylenir —
hiçbir şey KAYDEDİLMEZ. Okuyucular sıkıdır: her tür kendi okuyucusuyla gerçekten okunur (mizan, yevmiye defteri, banka ekstresi,
e-fatura). Tek tür okursa "tanindi" (özetiyle: kullanıcı kaydetmeden önce programın ne anladığını görür); birden çok tür okursa ya da
tür yalnız biçimden biliniyorsa (fotoğraf, tanınmayan PDF) "sor" — program tahmin etmez, kullanıcı seçer; hiçbiri okumazsa "taninmadi".
Kullanıcı türü her durumda değiştirebilir: dosya o türün KENDİ yükleme ucuna gider ve orada yeniden sıkı denetlenir (yanlış türde dosya
sessizce kaydedilmez). Özelliği kapalı tür aday olmaz (kural 8). Görüntüden okuma (Z raporu) burada ÇALIŞTIRILMAZ: saniyeler sürer ve
yüklemede zaten yapılır; fotoğraf yalnız biçimden "Z raporu mu?" diye sorulur.
Okuyucuların yalnız kendi "okunamadı" hataları yakalanır (tür bu değil demektir); beklenmeyen hata yukarı çıkar (500, günlükte) —
okuyucudaki bir kusur "tanınmadı" diye örtülmez.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass, field

from ..defter import okuyucu as defter_okuyucu
from ..efatura.okuyucu import EFaturaOkumaHatasi, oku_hepsi, yon_belirle
from ..efatura.paket import PaketHatasi, paket_ac
from ..ekstre import mt940
from ..ekstre import okuyucu as ekstre_okuyucu
from ..ekstre.model import OkumaHatasi
from ..ekstre.tablo import metin_coz
from ..goruntu import sayfa as goruntu_sayfa
from ..mizan.excel_okuyucu import MizanOkumaHatasi
from ..mizan.excel_okuyucu import oku as mizan_oku

TURLER = ("efatura", "mizan", "defter", "ekstre", "z_raporu")


@dataclass(frozen=True)
class Acik:
    """Hangi belge türlerinin özelliği açık (bayraklar). Kapalı tür ne denenir ne aday olur."""
    efatura: bool = False
    mizan: bool = False
    defter: bool = False
    ekstre: bool = False
    ekstre_pdf: bool = False
    z_raporu: bool = False


@dataclass
class Sonuc:
    sonuc: str  # tanindi · sor · taninmadi
    bicim: str  # xlsx · xls · zip · xml · mt940 · csv · pdf · jpeg · png · bilinmiyor
    tur: str | None = None  # yalnız "tanindi"da
    adaylar: list[str] = field(default_factory=list)  # yalnız "sor"da; en olası önce
    ozet: dict[str, object] | None = None  # yalnız "tanindi"da: türe göre (ekranın "şunu okudum" cümlesi)
    neden: str | None = None  # "sor" ve "taninmadi"da: fotograf · pdf_metinsiz · pdf_taninmadi · pdf · birden_cok · xls · kapali · bicim · okunamadi

    def sozluk(self) -> dict[str, object]:
        return {"sonuc": self.sonuc, "bicim": self.bicim, "tur": self.tur, "adaylar": self.adaylar, "ozet": self.ozet, "neden": self.neden}


def bicim_bul(icerik: bytes) -> str:
    """Biçim içerikten (dosya adından değil). Office Excel de ZIP'tir: içinde çalışma kitabı varsa xlsx, yoksa zip (e-fatura paketi)."""
    if icerik.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(icerik)) as arsiv:
                adlar = arsiv.namelist()
        except zipfile.BadZipFile:
            return "bilinmiyor"
        return "xlsx" if "xl/workbook.xml" in adlar or any(a.startswith("xl/worksheets/") for a in adlar) else "zip"
    if icerik.startswith(ekstre_okuyucu.OLE2):
        return "xls"
    gorsel = goruntu_sayfa.bicim_bul(icerik)  # pdf · jpeg · png
    if gorsel is not None:
        return gorsel
    if metin_coz(icerik[:8192]) is None:
        return "bilinmiyor"
    if icerik.lstrip(b"\xef\xbb\xbf \t\r\n").startswith(b"<"):
        return "xml"
    return "mt940" if mt940.mt940_mi(icerik) else "csv"


def _mizan(icerik: bytes) -> dict[str, object] | None:
    try:
        belge = mizan_oku(icerik)
    except MizanOkumaHatasi:
        return None
    # İşletme adı da söylenir: başka mükellefin mizanı yanlış karta bırakılırsa kullanıcı kaydetmeden görür
    return {"hesap": len(belge.satirlar), "isletme": belge.isletme, "bitis": belge.bitis.isoformat() if belge.bitis else None}


def _defter(icerik: bytes) -> dict[str, object] | None:
    try:
        defter = defter_okuyucu.oku(icerik)
    except OkumaHatasi:
        return None
    if not defter.fisler:
        return None
    return {"fis": len(defter.fisler), "tutmayan": sum(1 for f in defter.fisler if not f.tutarli),
            "ilk": defter.donem_basi.isoformat(), "son": defter.donem_sonu.isoformat()}


def _ekstre(icerik: bytes, pdf_acik: bool) -> tuple[dict[str, object] | None, str | None]:
    """(özet, None) ya da (None, okuyucunun neden kodu)."""
    try:
        ekstreler = ekstre_okuyucu.oku(icerik, pdf_acik=pdf_acik)
    except OkumaHatasi as hata:
        return None, hata.kod
    if not ekstreler:
        return None, "bos"
    return {"ekstre": len(ekstreler), "banka": ekstreler[0].banka, "iban": ekstreler[0].iban, "hareket": sum(len(e.hareketler) for e in ekstreler),
            "bas": min(e.donem_basi for e in ekstreler).isoformat(), "son": max(e.donem_sonu for e in ekstreler).isoformat()}, None


def _efatura(icerik: bytes, zip_mi: bool, mukellef_kimlik: str, tek_dosya_en_cok: int) -> dict[str, object] | None:
    """Faturalar yönleriyle sayılır (yükleme ucunun kuralı: satıcı mükellefse giden, alıcıysa gelen, ikisi de değilse ilgisiz —
    ilgisiz belge yüklemede EKLENMEZ; burada sayılır ki kullanıcı yüklemeden önce görsün)."""
    if zip_mi:
        try:
            dosyalar, atlananlar = paket_ac(icerik, tek_dosya_en_cok, tek_dosya_en_cok * 10)
        except PaketHatasi:
            return None
    else:
        dosyalar, atlananlar = [("", icerik)], []
    sayi = {"gelen": 0, "giden": 0, "ilgisiz": 0}
    okunamayan = len(atlananlar)
    for ad, bayt in dosyalar:
        try:
            faturalar = oku_hepsi(bayt, ad)
        except EFaturaOkumaHatasi:
            okunamayan += 1
            continue
        for fatura in faturalar:
            sayi[yon_belirle(fatura, mukellef_kimlik) or "ilgisiz"] += 1
    toplam = sum(sayi.values())
    return {"fatura": toplam, **sayi, "okunamayan": okunamayan} if toplam else None


def _secim(bicim: str, okunanlar: dict[str, dict[str, object]], denenen: bool) -> Sonuc:
    """Okuyucuların sonucundan karar: tek tür → tanindi; birden çok → sor (program seçmez); hiçbiri → taninmadi."""
    if len(okunanlar) == 1:
        tur, ozet = next(iter(okunanlar.items()))
        return Sonuc("tanindi", bicim, tur=tur, ozet=ozet)
    if okunanlar:
        return Sonuc("sor", bicim, adaylar=[t for t in TURLER if t in okunanlar], neden="birden_cok")
    return Sonuc("taninmadi", bicim, neden="okunamadi" if denenen else "kapali")


def tani(icerik: bytes, acik: Acik, mukellef_kimlik: str, tek_dosya_en_cok: int) -> Sonuc:
    """Dosyanın türü. Hiçbir şey yazmaz; yalnız okuyucuları çalıştırır."""
    bicim = bicim_bul(icerik)
    if bicim == "xls":
        return Sonuc("taninmadi", bicim, neden="xls")  # eski Excel hiçbir okuyucuda yok: "Farklı kaydet → .xlsx"
    if bicim in ("jpeg", "png"):
        # Görüntüden okuma burada çalıştırılmaz: fotoğrafın Z raporu olduğu bilinemez, kullanıcıya sorulur
        return Sonuc("sor", bicim, adaylar=["z_raporu"], neden="fotograf") if acik.z_raporu else Sonuc("taninmadi", bicim, neden="kapali")
    if bicim == "pdf":
        return _pdf(icerik, acik)
    if bicim == "bilinmiyor":
        return Sonuc("taninmadi", bicim, neden="bicim")
    okunanlar: dict[str, dict[str, object]] = {}
    denenen = False
    if bicim == "xlsx":
        # 🔴 Mizan okuyucusu yevmiye defterini de okur (defterin sütun başlığında HESAP KODU · HESAP ADI · BORÇ · ALACAK var; sahte
        # defterle denendi, 22.11). Defter okuyucusu daha sıkıdır (fiş başlıkları, AÇIKLAMA, DETAY — mizanda hiç yok): bu yüzden defter
        # okuyucusu bayrağı kapalıyken de denenir; defter okunduysa mizan sayılmaz, defter özelliği kapalıysa dosya tanınmaz.
        defter = _defter(icerik)
        if defter is not None:
            if not acik.defter:
                return Sonuc("taninmadi", bicim, neden="kapali")
            okunanlar["defter"], denenen = defter, True
        elif acik.mizan:
            denenen = True
            if (ozet := _mizan(icerik)) is not None:
                okunanlar["mizan"] = ozet
        denenen = denenen or acik.defter
    if bicim in ("xml", "zip") and acik.efatura:
        denenen = True
        if (ozet := _efatura(icerik, bicim == "zip", mukellef_kimlik, tek_dosya_en_cok)) is not None:
            okunanlar["efatura"] = ozet
    if bicim in ("xlsx", "xml", "csv", "mt940") and acik.ekstre:
        denenen = True
        if (ozet := _ekstre(icerik, False)[0]) is not None:
            okunanlar["ekstre"] = ozet
    return _secim(bicim, okunanlar, denenen)


def _pdf(icerik: bytes, acik: Acik) -> Sonuc:
    """Metinli ve tanınan banka dökümüyse ekstre. Değilse sor: taranmış PDF (yazısız) çoğunlukla Z raporudur ama taranmış banka dökümü de
    olabilir; yazılı ama tanınmayan PDF başka bankanın dökümü olabilir — program seçmez."""
    neden = "pdf"
    if acik.ekstre and acik.ekstre_pdf:
        ozet, kod = _ekstre(icerik, True)
        if ozet is not None:
            return Sonuc("tanindi", "pdf", tur="ekstre", ozet=ozet)
        neden = kod if kod in ("pdf_metinsiz", "pdf_taninmadi") else "pdf"
    adaylar = [t for t, a in (("z_raporu", acik.z_raporu), ("ekstre", acik.ekstre and acik.ekstre_pdf)) if a]
    if neden == "pdf_taninmadi":
        adaylar.reverse()  # yazılı PDF: önce banka dökümü (henüz tanımadığımız bir banka) olasılığı
    return Sonuc("sor", "pdf", adaylar=adaylar, neden=neden) if adaylar else Sonuc("taninmadi", "pdf", neden="kapali")
