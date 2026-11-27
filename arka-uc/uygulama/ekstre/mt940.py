"""
MT940 okuyucusu (T-5; Parity okuyucular/mt940.py'den) — bankaların standart ekstre biçimi (SWIFT MT940, düz metin).
  :20: ekstrenin başı (bir dosyada birden çok ekstre olabilir) · :25: hesap (IBAN ise sağlaması tutmalı; değilse bankanın hesap no'su)
  :60F:/:60M: açılış (C alacak +, D borç −; tarih YYAAGG; para birimi) · :61: hareket (valör, kayıt tarihi AAGG, C/D/RC/RD, tutar,
  işlem türü, referans; sonraki :86: açıklama) · :62F: kapanış (dönem sonu ve para birimi buradan).
Tutar yazımı MT940'ın kendi kuralı (ondalık virgül, binlik yok); başka yazım OKUNAMADI. Aynı alan bir ekstrede birden çok ve farklı
geçiyorsa OKUNAMADI (sonuncusu sessizce alınmaz). SWIFT zarfı varsa atlanır; gönderen BIC'ten banka adı.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from ..iban import BANKA_KODLARI, gecerli
from .model import Ekstre, Hareket, Kaynak, OkumaHatasi
from .tablo import metin_coz

AD, SURUM = "mt940", 1
_ETIKET = re.compile(r"^:(\d{2}[A-Z]?):(.*)$")
_BAKIYE = re.compile(r"^([CD])(\d{6})([A-Z]{3})(\S+)$")
_HAREKET = re.compile(r"^(\d{6})(\d{4})?(RC|RD|C|D)([A-Z]?)(\d[\d,]*)([NFS][A-Z0-9]{3})(.*)$")
_TUTAR = re.compile(r"^(\d+),(\d{0,2})$")
_BLOK1 = re.compile(r"\{1:F01([A-Z0-9]{12})")
BIC_BANKALARI = {"TCZBTR2A": "Ziraat Bankası", "TRHBTR2A": "Halkbank", "TVBATR2A": "VakıfBank", "AKBKTRIS": "Akbank", "TGBATRIS": "Garanti BBVA",
                 "ISBKTRIS": "İş Bankası", "YAPITRIS": "Yapı Kredi", "DENITRIS": "DenizBank", "HSBCTRIX": "HSBC", "FNNBTRIS": "QNB",
                 "TEBUTRIS": "TEB", "FBHLTRIS": "Fibabanka"}


@dataclass
class _Alan:
    etiket: str
    deger: str
    satir: int


@dataclass
class _Ham:
    satir: int
    alanlar: list[_Alan] = field(default_factory=list)


def mt940_mi(icerik: bytes) -> bool:
    m = metin_coz(icerik[:4000])
    return m is not None and ":20:" in m and (":25:" in m or ":60F:" in m)


def _tutar(yazi: str, satir: int) -> Decimal:
    e = _TUTAR.match(yazi)
    if not e:
        raise OkumaHatasi("tutar", f"satır {satir}: MT940 tutarı okunamadı: '{yazi[:20]}' (beklenen 1234,56)", satir)
    return Decimal(f"{e.group(1)}.{(e.group(2) + '00')[:2]}")


def _tarih(yyaagg: str, satir: int) -> date:
    try:
        return date(2000 + int(yyaagg[:2]), int(yyaagg[2:4]), int(yyaagg[4:6]))
    except ValueError:
        raise OkumaHatasi("tarih", f"satır {satir}: tarih okunamadı: '{yyaagg}'", satir) from None


def _bakiye(alan: _Alan) -> tuple[Decimal, date, str]:
    e = _BAKIYE.match(alan.deger.strip())
    if not e:
        raise OkumaHatasi("deger", f"satır {alan.satir}: :{alan.etiket}: bakiyesi okunamadı", alan.satir)
    tutar = _tutar(e.group(4), alan.satir)
    return (-tutar if e.group(1) == "D" else tutar), _tarih(e.group(2), alan.satir), e.group(3)


def _alanlar(yazi: str) -> tuple[list[_Ham], str]:
    blok = _BLOK1.search(yazi)
    bic = f"{blok.group(1)[:8]}" if blok else ""
    ekstreler: list[_Ham] = []
    son: _Alan | None = None
    for no, satir in enumerate(yazi.splitlines(), start=1):
        satir = satir.rstrip()
        if "{4:" in satir:
            satir = satir.split("{4:", 1)[1]
        if not satir or satir in ("-", "-}") or satir.startswith("{"):
            son = None
            continue
        e = _ETIKET.match(satir)
        if e:
            if e.group(1) == "20":
                ekstreler.append(_Ham(no))
            if not ekstreler:
                raise OkumaHatasi("deger", f"satır {no}: :20: olmadan :{e.group(1)}: alanı", no)
            son = _Alan(e.group(1), e.group(2), no)
            ekstreler[-1].alanlar.append(son)
        elif son is not None:
            son.deger += "\n" + satir
    return ekstreler, bic


def _hareket(alan: _Alan, sira: int) -> Hareket:
    ilk, _, ek = alan.deger.partition("\n")
    e = _HAREKET.match(ilk.strip())
    if not e:
        raise OkumaHatasi("deger", f"satır {alan.satir}: :61: hareket satırı okunamadı", alan.satir)
    valor = _tarih(e.group(1), alan.satir)
    kayit = None
    if e.group(2):
        ay = int(e.group(2)[:2])
        yil = valor.year - (1 if ay - valor.month > 6 else 0) + (1 if valor.month - ay > 6 else 0)
        kayit = _tarih(f"{yil % 100:02d}{e.group(2)}", alan.satir)
    tutar = _tutar(e.group(5), alan.satir)
    isaret = -1 if e.group(3) in ("D", "RC") else 1
    referans = e.group(7).split("//", 1)[0].strip()
    return Hareket(sira, kayit or valor, valor, " ".join(ek.split())[:500], referans[:100], isaret * tutar, None, Kaynak(alan.satir, 1))


def _tekil(ham: _Ham, etiketler: tuple[str, ...]) -> _Alan | None:
    gecisler = [a for a in ham.alanlar if a.etiket in etiketler]
    if len({a.deger.strip() for a in gecisler}) > 1:
        satirlar = ", ".join(f":{a.etiket}: satır {a.satir}" for a in gecisler)
        raise OkumaHatasi("deger", f"{'/'.join(':' + e + ':' for e in etiketler)} alanı ekstrede birden çok kez ve farklı ({satirlar})", gecisler[0].satir)
    return gecisler[0] if gecisler else None


def _hesap_kimligi(hesap: _Alan) -> tuple[str, str]:
    """:25: → (IBAN, hesap no): IBAN gibi görünen değer sağlamadan geçmeli; başka değer bankanın hesap kimliğidir."""
    ham = hesap.deger.replace(" ", "").split("\n")[0]
    aday = ham.rsplit("/", 1)[-1].upper()
    if aday.startswith("TR") and len(aday) == 26 and aday[2:].isdigit():
        if not gecerli(aday):
            raise OkumaHatasi("iban", f"satır {hesap.satir}: IBAN sağlaması tutmuyor ({aday})", hesap.satir)
        return aday, ""
    if not ham:
        raise OkumaHatasi("deger", f"satır {hesap.satir}: :25: hesap alanı boş", hesap.satir)
    return "", ham.upper()[:40]


def _ekstre(ham: _Ham, bic: str) -> Ekstre:
    hesap, acilis_alani, kapanis_alani = _tekil(ham, ("25",)), _tekil(ham, ("60F", "60M")), _tekil(ham, ("62F",))
    for alan, ad in ((hesap, ":25: hesap"), (acilis_alani, ":60F: açılış"), (kapanis_alani, ":62F: kapanış")):
        if alan is None:
            raise OkumaHatasi("deger", f"satır {ham.satir}'deki ekstrede {ad} yok", ham.satir)
    assert hesap and acilis_alani and kapanis_alani
    iban, hesap_no = _hesap_kimligi(hesap)
    acilis, acilis_tarihi, acilis_pb = _bakiye(acilis_alani)
    kapanis, tarih, para_birimi = _bakiye(kapanis_alani)
    if acilis_pb != para_birimi:
        raise OkumaHatasi("deger", f"açılış ({acilis_pb}) ile kapanış ({para_birimi}) para birimi farklı", kapanis_alani.satir)
    hareketler: list[Hareket] = []
    for alan in ham.alanlar:
        if alan.etiket == "61":
            hareketler.append(_hareket(alan, len(hareketler) + 1))
        elif alan.etiket == "86" and hareketler and not hareketler[-1].aciklama:
            hareketler[-1].aciklama = " ".join(alan.deger.split())[:500]
    banka = (BANKA_KODLARI.get(iban[4:9]) if iban else None) or BIC_BANKALARI.get(bic, "")
    e = Ekstre(f"{AD}/{SURUM}", "mt940", banka, iban, hesap_no, para_birimi, min(acilis_tarihi, tarih), tarih, acilis, kapanis, hareketler,
               kaynaklar={"hesap": hesap.satir, "acilis": acilis_alani.satir, "kapanis": kapanis_alani.satir})
    if not iban:
        e.uyar("iban_yok", "uyari", hesap_no=hesap_no)
    if not banka:
        e.uyar("banka_tanimsiz", "bilgi")
    return e


def oku(icerik: bytes) -> list[Ekstre]:
    """Dosyadaki bütün MT940 ekstreleri; okunamayan alan varsa OkumaHatasi (yarım okuma yok)."""
    yazi = metin_coz(icerik)
    if yazi is None:
        raise OkumaHatasi("dosya", "MT940 metni çözülemedi (UTF-8 ya da Windows-1254 değil)")
    ekstreler, bic = _alanlar(yazi)
    if not ekstreler:
        raise OkumaHatasi("deger", "MT940 belgesinde ekstre (:20:) yok")
    return [_ekstre(e, bic) for e in ekstreler]
