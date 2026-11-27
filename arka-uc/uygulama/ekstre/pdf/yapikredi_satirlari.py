"""
Yapı Kredi "Hesap Hareketleri" PDF'inin hareket satırları (T-5 b) — iki bağımsız okuma ve karşılaştırması. Belgenin tamamı ve ekstrenin
kurulması: yapikredi_hesap_hareketleri.py.

- Yerleşim kipi (`yerlesimden`): sütunlar her sayfanın tablo başlığındaki konumlardan kesilir (sayfadan sayfaya kayar). Hücre = tek
  boşlukla bağlı kelimeler; iki ve daha çok boşluk hücre sınırıdır. Ana satır tarih sütununda tarih + saatle başlar ve "tutar PB bakiye PB"
  ile biter; açıklamanın sarılan satırları ana satırın ÜSTÜNDE durur (gerçek örnekte ana satır açıklamanın son parçasını taşır). Tablo
  başlığından önceki satırlar (sayfa başı, etiketler) atlanır; tarih/saat sütunlarında başlayan satır sayfa altlığıysa sayfanın kalanı
  atlanır, değilse OKUNAMADI. Başlıktaki "- - - - <ad> <tutar> PB -" satırı bekleyen işlemler özetidir.
- Düz akış (`akistan`): hareket, tarih + saatle başlayan satırdan "tutar PB bakiye PB" ile biten satıra kadar toplanır (çizim sırası:
  hareketin parçaları art arda gelir; sayfa başı ve altlık hareketlerin arasında kalır).
- `karsilastir`: iki okuma her harekette tarih, saat, tutar, bakiye ve metin (boşluksuz) bakımından aynı olmalı; değilse OKUNAMADI.
  🔴 18.11 gerçek örnek: yerleşim kipi sayfa altlığını bir sonraki sayfanın ilk hareketine yapıştırdı (üç hareket); düz akış farkı
  gösterdi, altlık kuralı o gün eklendi.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..model import OkumaHatasi
from .metin import Satir, duz_yazi

SUTUNLAR = ("tarih", "saat", "islem", "kanal", "aciklama", "tutar", "bakiye")
BASLIK = ("tarih", "saat", "islem", "kanal", "aciklama", "islem", "tutari", "bakiye")  # başlığın kelimeleri (duz_yazi), sırayla
_TUTAR = r"-?\d{1,3}(?:\.\d{3})*,\d{2}"
ANA = re.compile(r"^(\d{2})/(\d{2})/(\d{4})\s+(\d{2}:\d{2}:\d{2})(?=\s|$)")
_SON = re.compile(rf"({_TUTAR})\s+([A-Z]{{2,3}})\s+({_TUTAR})\s+([A-Z]{{2,3}})$")
_OZET = re.compile(rf"^-\s+-\s+-\s+-\s+(.*?)\s+({_TUTAR})\s+([A-Z]{{2,3}})\s+-$")
_HUCRE = re.compile(r"\S+(?: \S+)*")
ALTLIK = ("yapi ve kredi bankasi", "www.yapikredi.com.tr", "ticaret sicil", "mersis no", "merkez adresi")
_PAY = 2  # hücre, yerleşim kipinin yuvarlamasıyla sütun başından bu kadar solda başlayabilir


@dataclass
class HamHareket:
    """Bir hareket, metin hâliyle (tutarlar henüz çözülmedi). `satir`: ana satır (kaynak)."""

    tarih: tuple[str, str, str]  # gün, ay, yıl
    saat: str
    tutar: str
    para_birimi: str
    bakiye: str
    bakiye_para_birimi: str
    satir: Satir
    islem: list[str] = field(default_factory=list)
    kanal: list[str] = field(default_factory=list)
    aciklama: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Ozet:
    """Başlığın altındaki bekleyen işlemler satırı ("Diğer Bekleyen İşlemler 0,00 TL")."""

    ad: str
    tutar: str
    para_birimi: str
    satir: Satir


def konum(s: Satir) -> dict[str, int] | None:
    """Tablo başlığı satırıysa sütunların başladığı yerler, değilse None."""
    kelimeler = [(e.start(), duz_yazi(e.group(0))) for e in re.finditer(r"\S+", s.ham)]
    if tuple(k for _, k in kelimeler) != BASLIK:
        return None
    return dict(zip(SUTUNLAR, (kelimeler[i][0] for i in (0, 1, 2, 3, 4, 5, 7)), strict=True))


def _sutun(bas: int, konumlar: dict[str, int]) -> str:
    """Hücrenin sütunu: başladığı yerin solunda kalan son sütun başı (pay ile)."""
    ad = SUTUNLAR[0]
    for sutun in SUTUNLAR:
        if bas + _PAY >= konumlar[sutun]:
            ad = sutun
    return ad


def _yer(s: Satir) -> str:
    return f"sayfa {s.sayfa} satır {s.no}"


def yerlesimden(satirlar: list[Satir]) -> tuple[list[HamHareket], Ozet | None]:
    """Yerleşim kipinden hareketler (belge sırasıyla) ve varsa bekleyen işlemler özeti."""
    hareketler: list[HamHareket] = []
    ozet: Ozet | None = None
    bekleyen: list[tuple[str, str]] = []  # ana satırdan önce gelen sarılmış hücreler: (sütun, yazı)
    konumlar: dict[str, int] | None = None
    sayfa, altlikta = 0, False
    for s in satirlar:
        if s.sayfa != sayfa:
            sayfa, konumlar, altlikta = s.sayfa, None, False
        if konumlar is None:
            konumlar = konum(s)
            continue
        if altlikta:
            continue
        ilk_sutun = _sutun(s.girinti, konumlar)
        ozet_e = _OZET.match(s.metin)
        if ilk_sutun == "tarih" and ANA.match(s.metin):
            hareketler.append(_ana_satir(s, konumlar, bekleyen))
            bekleyen = []
        elif ilk_sutun == "tarih" and ozet_e:
            ozet = Ozet(ozet_e.group(1), ozet_e.group(2), ozet_e.group(3), s)
        elif ilk_sutun in ("tarih", "saat"):
            if not any(a in duz_yazi(s.metin) for a in ALTLIK):
                raise OkumaHatasi("deger", f"{_yer(s)} tanınmadı (tablo bölgesinde hareket, açıklama devamı ya da sayfa altlığı değil)", s.no)
            altlikta = True
        else:
            for e in _HUCRE.finditer(s.ham):
                sutun = _sutun(e.start(), konumlar)
                if sutun not in ("islem", "kanal", "aciklama"):
                    raise OkumaHatasi("deger", f"{_yer(s)}: {sutun} sütununda beklenmeyen yazı (açıklama devamı sanılan satır)", s.no)
                bekleyen.append((sutun, e.group(0)))
    if bekleyen:
        raise OkumaHatasi("deger", "son hareketten sonra sahipsiz açıklama satırı var")
    return hareketler, ozet


def _ana_satir(s: Satir, konumlar: dict[str, int], bekleyen: list[tuple[str, str]]) -> HamHareket:
    ana, son = ANA.match(s.metin), _SON.search(s.ham)
    assert ana is not None
    if son is None:
        raise OkumaHatasi("tutar", f"{_yer(s)}: hareketin sonunda 'tutar PB bakiye PB' yok", s.no)
    h = HamHareket((ana.group(1), ana.group(2), ana.group(3)), ana.group(4), son.group(1), son.group(2), son.group(3), son.group(4), s)
    hucreler = bekleyen + [(_sutun(e.start(), konumlar), e.group(0)) for e in _HUCRE.finditer(s.ham[:son.start()])]
    for sutun, yazi in hucreler:
        if sutun in ("islem", "kanal", "aciklama"):
            getattr(h, sutun).append(yazi)
        elif sutun in ("tutar", "bakiye"):
            raise OkumaHatasi("deger", f"{_yer(s)}: {sutun} sütununda tutardan önce beklenmeyen yazı", s.no)
    return h


def akistan(satirlar: list[Satir]) -> list[tuple[tuple[str, str, str], str, str, str, str, str, str]]:
    """Düz akıştan hareketler: (tarih, saat, metin, tutar, PB, bakiye, PB). Bitmeden yenisi başlayan ya da hiç bitmeyen hareket
    OKUNAMADI."""
    gruplar: list[tuple[tuple[str, str, str], str, str, str, str, str, str]] = []
    acik: list[str] | None = None
    bas: re.Match[str] | None = None
    for s in satirlar:
        e = ANA.match(s.metin)
        if e:
            if acik is not None:
                raise OkumaHatasi("deger", f"{_yer(s)}: önceki hareket bitmeden yeni hareket başladı (düz akış)", s.no)
            acik, bas = [s.metin[e.end():]], e
        elif acik is not None:
            acik.append(s.metin)
        else:
            continue  # hareketlerin dışı: sayfa başı, etiketler, tablo başlığı, özet, altlık
        son = _SON.search(acik[-1])
        if son and bas is not None:
            acik[-1] = acik[-1][:son.start()]
            gruplar.append(((bas.group(1), bas.group(2), bas.group(3)), bas.group(4), " ".join(acik), *son.groups()))
            acik = None
    if acik is not None:
        raise OkumaHatasi("deger", "son hareketin tutarı ve bakiyesi bulunamadı (düz akış)")
    return gruplar


def karsilastir(yer: list[HamHareket], akis: list[tuple[tuple[str, str, str], str, str, str, str, str, str]]) -> None:
    """İki okuma aynı hareketleri aynı sırayla vermeli; ilk farkta OKUNAMADI (hangi satır söylenir)."""
    if len(yer) != len(akis):
        raise OkumaHatasi("deger", f"PDF'in iki okuması çelişiyor: yerleşimde {len(yer)}, düz akışta {len(akis)} hareket")
    bosluksuz = re.compile(r"\s+")
    for h, (tarih, saat, metin, tutar, pb, bakiye, pb_bakiye) in zip(yer, akis, strict=True):
        ayni = (h.tarih, h.saat, h.tutar, h.para_birimi, h.bakiye, h.bakiye_para_birimi) == (tarih, saat, tutar, pb, bakiye, pb_bakiye)
        if not ayni or bosluksuz.sub("", "".join(h.islem + h.kanal + h.aciklama)) != bosluksuz.sub("", metin):
            raise OkumaHatasi("deger", f"PDF'in iki okuması {_yer(h.satir)}'deki harekette çelişiyor (düzen beklenenden farklı)", h.satir.no)
