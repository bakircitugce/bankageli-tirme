"""
Yevmiye defteri okuyucu (T-20) — muhasebe programının "yevmiye defteri" Excel dökümünü fişlere ayırır. Amaç mükellefin geçmiş
kayıtlarından carileri öğrenmek (defter/ogrenme.py); defter Constat'ta yeniden kurulmaz, tutarlar yalnız doğrulamaya girer.

Biçim (Luca dökümü; gerçek örnekten, değerler takma): üstte işletme, "Dönem :" ve "Tarih Aralığı :" satırları; her fiş
"MADDE-----FİŞ-----TÜR-----gg/aa/yyyy" başlığıyla açılır; ardından sütun başlığı HESAP KODU · HESAP ADI · AÇIKLAMA · DETAY · BORÇ ·
ALACAK (sütunlar başlık adından bulunur, konum sabit varsayılmaz). Ana hesap satırı (3 hane) tutarını BORÇ ya da ALACAK sütununda
taşır (grubun yönü); alt hesap satırları ("   320.01.001", girintili) tutarı DETAY sütununda; en alt kademe (yaprak) satırında
AÇIKLAMA. "FİŞ AÇIKLAMA :" ve "TOPLAM :" (borç, alacak) fişi kapatır.

Doğrulama iki yoldan (kural 5): her grubun yaprak tutarları toplamı = ana hesap tutarı; ana hesapların borç ve alacak toplamı =
TOPLAM satırı; TOPLAM borç = alacak. Tutmayan fiş reddedilmez, sorunlarıyla işaretlenir ve öğrenmeye alınmaz; hiçbir fiş tutmuyorsa
dosya bu biçimde değildir (açık hata). Tutarlar ekstre/tablo.py kapısından (float'ın girdiği tek yer).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation

from ..ekstre import tablo
from ..ekstre.model import OkumaHatasi
from ..ekstre.okuyucu import bicim_bul
from ..mizan.excel_okuyucu import anahtar

OKUYUCU = "yevmiye_luca/1"
SIFIR = Decimal("0.00")
_TOPLAM_ARTIGI = Decimal("0.000001")  # programın kayan nokta toplamındaki artık bundan küçükse kuruşa yuvarlanır (yalnız TOPLAM satırı)
_FIS_BASLIGI = re.compile(r"^\s*(\d+)-+(\d+)-+(.+?)-+(\d{2})/(\d{2})/(\d{4})\s*$")
_KOD = re.compile(r"^\d{3}(?:[.\s]+\d+)*$")
_SUTUNLAR = {"hesap kodu": "kod", "hesap adi": "ad", "aciklama": "aciklama", "detay": "detay", "borc": "borc", "alacak": "alacak"}


@dataclass(frozen=True)
class DefterSatiri:
    """Fişin yaprak hesap satırı (en alt kademe)."""

    kod: str
    ad: str
    yon: str  # B (borç) · A (alacak)
    tutar: Decimal
    aciklama: str


@dataclass
class Fis:
    madde: int
    fis_no: int
    tur: str
    tarih: date
    satir: int  # fiş başlığının dosyadaki satırı (1'den)
    satirlar: list[DefterSatiri] = field(default_factory=list)
    aciklama: str = ""
    toplam_borc: Decimal | None = None
    toplam_alacak: Decimal | None = None
    sorunlar: list[str] = field(default_factory=list)  # grup_tutmuyor · toplam_tutmuyor · denge_yok · toplam_yok · tutar_yok · kademe
    ana_tutarlar: list[tuple[str, Decimal]] = field(default_factory=list, repr=False)  # (yön, ana hesap tutarı): ikinci yol
    hesaplar: dict[str, str] = field(default_factory=dict, repr=False)  # fişte görülen bütün hesaplar (ana, ara, yaprak) → ad (T-24)

    @property
    def tutarli(self) -> bool:
        return not self.sorunlar


@dataclass
class Defter:
    okuyucu: str
    fisler: list[Fis]

    @property
    def donem_basi(self) -> date:
        return min(f.tarih for f in self.fisler)

    @property
    def donem_sonu(self) -> date:
        return max(f.tarih for f in self.fisler)


def _sutun_bul(satir: list[object]) -> dict[str, int] | None:
    sutun = {_SUTUNLAR[anahtar(h)]: i for i, h in enumerate(satir) if isinstance(h, str) and anahtar(h) in _SUTUNLAR}
    return sutun if len(sutun) == len(_SUTUNLAR) else None


def _hucre(satir: list[object], i: int) -> object:
    return satir[i] if i < len(satir) else None


class _Okuma:
    """Tek geçişte fiş ve grup durumu."""

    def __init__(self, bicim: str) -> None:
        self.bicim = bicim
        self.fisler: list[Fis] = []
        self.fis: Fis | None = None
        self.grup: list[tuple[str, str, Decimal | None, str]] = []  # (kod, ad, tutar, açıklama); ilk eleman ana hesap
        self.grup_yonu = ""

    def tutar(self, deger: object, satir_no: int) -> Decimal | None:
        try:
            return tablo.tutar_hucresi(deger, self.bicim)
        except OkumaHatasi as hata:
            raise OkumaHatasi(hata.kod, hata.mesaj, satir_no) from None

    def toplam(self, deger: object, satir_no: int) -> Decimal | None:
        """🔴 Gerçek defter (18.11.2026): program TOPLAM satırını kayan noktayla toplayıp yazıyor ("6013.3200000000006"). Bu satır
        kuruşa yuvarlanır (artık _TOPLAM_ARTIGI'ndan küçükse) ve ana hesapların bağımsız toplamıyla karşılaştırılır; yuvarlama bir
        hatayı gizleyemez, tutmayan fiş işaretlenir. Hesap satırlarının tutarları kesin kuraldan (tablo.py) geçer."""
        if isinstance(deger, tablo.HamSayi):
            try:
                ham = Decimal(deger.metin)
                kurus = ham.quantize(SIFIR)
            except InvalidOperation:
                raise OkumaHatasi("tutar", f"TOPLAM hücresi okunamadı: '{deger.metin[:30]}'", satir_no) from None
            if abs(ham - kurus) < _TOPLAM_ARTIGI:
                return kurus
        return self.tutar(deger, satir_no)

    def grubu_kapat(self) -> None:
        if self.fis is None or not self.grup:
            self.grup = []
            return
        for kod, ad, *_ in self.grup:
            self.fis.hesaplar.setdefault(kod, ad)
        kodlar = [k for k, *_ in self.grup]
        yapraklar = [g for g in self.grup if not any(o != g[0] and o.startswith(g[0] + ".") for o in kodlar)]
        ana_tutar = self.grup[0][2]
        if ana_tutar is None or not self.grup_yonu:
            self.fis.sorunlar.append("tutar_yok")
        elif sum((t or SIFIR for _, _, t, _ in yapraklar), SIFIR) != ana_tutar or any(t is None for _, _, t, _ in yapraklar):
            self.fis.sorunlar.append("grup_tutmuyor")
        for kod, ad, tutar, aciklama in yapraklar:
            self.fis.satirlar.append(DefterSatiri(kod, ad, self.grup_yonu, tutar or SIFIR, aciklama))
        self.fis.ana_tutarlar.append((self.grup_yonu, ana_tutar or SIFIR))
        self.grup = []

    def fisi_kapat(self) -> None:
        self.grubu_kapat()
        fis = self.fis
        if fis is None:
            return
        anlar = fis.ana_tutarlar
        if fis.toplam_borc is None or fis.toplam_alacak is None:
            fis.sorunlar.append("toplam_yok")
        else:
            if (sum((t for y, t in anlar if y == "B"), SIFIR) != fis.toplam_borc
                    or sum((t for y, t in anlar if y == "A"), SIFIR) != fis.toplam_alacak):
                fis.sorunlar.append("toplam_tutmuyor")
            if fis.toplam_borc != fis.toplam_alacak:
                fis.sorunlar.append("denge_yok")
        self.fis = None


def oku(icerik: bytes) -> Defter:
    """Yevmiye defteri Excel'i → fişler. Excel değilse OkumaHatasi("bicim"); fiş başlığı ya da sütun başlığı yoksa ("baslik");
    hiçbir fiş tutmuyorsa ("tutar")."""
    bicim_ = bicim_bul(icerik)
    if bicim_ != "xlsx":
        raise OkumaHatasi("bicim", f"yevmiye defteri Excel (.xlsx) olmalı; dosya {bicim_}")
    satirlar = tablo.satirlari_oku(icerik, "xlsx")
    sutun = next((s for s in (_sutun_bul(r) for r in satirlar) if s is not None), None)
    if sutun is None:
        raise OkumaHatasi("baslik", "yevmiye defteri tanınmadı: HESAP KODU · HESAP ADI · AÇIKLAMA · DETAY · BORÇ · ALACAK başlığı yok")
    tutar_sutunlari = (sutun["detay"], sutun["borc"], sutun["alacak"])
    o = _Okuma(tablo.tutar_bicimi_sec(_hucre(r, i) for r in satirlar for i in tutar_sutunlari))
    for satir_no, r in enumerate(satirlar, start=1):
        ilk = tablo.metin(_hucre(r, 0))
        baslik = _FIS_BASLIGI.match(ilk)
        if baslik:
            o.fisi_kapat()
            try:
                tarih = date(int(baslik.group(6)), int(baslik.group(5)), int(baslik.group(4)))
            except ValueError:
                raise OkumaHatasi("tarih", f"fiş başlığında geçersiz tarih: '{ilk[:40]}'", satir_no) from None
            o.fis = Fis(int(baslik.group(1)), int(baslik.group(2)), baslik.group(3).strip("- "), tarih, satir_no)
            o.fisler.append(o.fis)
            continue
        if o.fis is None or _sutun_bul(r) is not None:
            continue
        kod_yazisi = tablo.metin(_hucre(r, sutun["kod"]))
        if _KOD.match(kod_yazisi):
            kod = re.sub(r"[.\s]+", ".", kod_yazisi)
            ad = tablo.metin(_hucre(r, sutun["ad"]))
            aciklama = tablo.metin(_hucre(r, sutun["aciklama"]))
            if "." not in kod:  # ana hesap: yeni grup; yön tutarın durduğu sütundan
                o.grubu_kapat()
                borc, alacak = o.tutar(_hucre(r, sutun["borc"]), satir_no), o.tutar(_hucre(r, sutun["alacak"]), satir_no)
                o.grup_yonu = "B" if borc is not None and alacak is None else "A" if alacak is not None and borc is None else ""
                o.grup.append((kod, ad, borc if o.grup_yonu == "B" else alacak, aciklama))
            elif o.grup and kod.startswith(o.grup[0][0] + "."):
                o.grup.append((kod, ad, o.tutar(_hucre(r, sutun["detay"]), satir_no), aciklama))
            else:  # alt hesap ana hesabı olmadan geldi: düzen beklenenden farklı
                o.fis.sorunlar.append("kademe")
            continue
        etiket = anahtar(ilk)
        if etiket.startswith("toplam"):
            o.grubu_kapat()
            o.fis.toplam_borc = o.toplam(_hucre(r, sutun["borc"]), satir_no)
            o.fis.toplam_alacak = o.toplam(_hucre(r, sutun["alacak"]), satir_no)
        elif etiket.startswith("fis aciklama"):
            o.grubu_kapat()
            o.fis.aciklama = next((tablo.metin(h) for h in r[1:] if tablo.metin(h)), "")
    o.fisi_kapat()
    if not o.fisler:
        raise OkumaHatasi("baslik", "yevmiye defteri tanınmadı: fiş başlığı (MADDE-FİŞ-TÜR-gg/aa/yyyy) bulunamadı")
    if not any(f.tutarli for f in o.fisler):
        raise OkumaHatasi("tutar", f"{len(o.fisler)} fişin hiçbiri tutmadı (borç = alacak); dosya bu düzende değil")
    return Defter(OKUYUCU, o.fisler)
