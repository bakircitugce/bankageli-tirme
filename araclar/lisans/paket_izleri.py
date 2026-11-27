"""
Paket izi defteri (T-41, K-72) — YALNIZ Geliştirici'de, depo DIŞINDA: gizli anahtarın yanındaki paket-izleri.json. Her büroya bir iz;
aynı büronun güncelleme paketi de aynı izle yapılır (iz değişirse kurulum numarası değişir, büronun anahtarı geçmez olur). İz → büro
eşlemesi müşteri bilgisidir: depoya girmez (K-11 gibi). Yazarken eski defter kaybolmaz: önce geçici dosya, sonra tek adımda yer değişimi.
İzin kendisi (5 harf, kurulum numarasının alfabesi) ve numaradan çözülmesi programda: arka-uc/uygulama/lisans/iz.py.
Deneme dağıtımı (T-44, K-75): bir iz "dağıtım" diye işaretlenebilir — Tuğçe'nin müşteri denemeleri için tek paket; herkese aynı paket
verilir, anahtar her müşterinin kendi büro adıyla üretilir (araç bu izde "başka büro" diye durmaz, ama hangi paket olduğunu söyler).
İşaret yalnız iz ilk açılırken konur; var olan bir izin işareti sessizce değişmez (açık hata).
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path

from uygulama.lisans import iz
from uygulama.oneri.metin import kucult

DOSYA_ADI = "paket-izleri.json"


class DefterHatasi(RuntimeError):
    """Açık hata: defter okunamıyor ya da büro adı boş."""


@dataclass(frozen=True)
class Kayit:
    iz: str
    buro: str
    tarih: str  # izin ilk verildiği gün (ISO)
    dagitim: bool = False  # T-44: deneme dağıtımı — herkese aynı paket, anahtar müşterinin adıyla


def defter_yolu(gizli: Path) -> Path:
    """Defter gizli anahtarın yanında durur (ikisi birlikte saklanır ve yedeklenir)."""
    return gizli.with_name(DOSYA_ADI)


def _anahtar(buro: str) -> str:
    return " ".join(kucult(buro).split())


def ayni_buro(bir: str, iki: str) -> bool:
    """Türkçe büyük / küçük harf (İSTANBUL = istanbul) ve fazla boşluk farkı sayılmaz."""
    return _anahtar(bir) == _anahtar(iki)


def oku(yol: Path) -> list[Kayit]:
    if not yol.exists():
        return []
    try:
        veri = json.loads(yol.read_text(encoding="utf-8"))
        kayitlar = [Kayit(k["iz"], k["buro"], k["tarih"], bool(k.get("dagitim", False))) for k in veri["izler"]]
    except (ValueError, KeyError, TypeError) as hata:
        raise DefterHatasi(f"{yol} okunamadı ({type(hata).__name__}): dosyaya elle dokunulmuş olabilir; yedeğinden geri alın") from None
    if any(not iz.gecerli(k.iz) for k in kayitlar):
        raise DefterHatasi(f"{yol} içinde geçersiz iz var: dosyaya elle dokunulmuş olabilir; yedeğinden geri alın")
    return kayitlar


def _yaz(yol: Path, kayitlar: list[Kayit]) -> None:
    yol.parent.mkdir(parents=True, exist_ok=True)
    gecici = yol.with_name(yol.name + ".yeni")
    gecici.write_text(json.dumps({"izler": [asdict(k) for k in kayitlar]}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
                      newline="\n")
    os.replace(gecici, yol)


def iz_al(yol: Path, buro: str, bugun: date, dagitim: bool = False) -> tuple[Kayit, bool]:
    """Büronun izi (kayıt, yeni mi): büronun izi varsa o (güncelleme paketi aynı izle), yoksa başka bir izle çakışmayan yeni iz yazılır.
    dagitim: deneme dağıtımı izi (T-44); var olan izin işareti farklıysa açık hata (sessizce değişmez)."""
    buro = " ".join(buro.split())
    if not buro:
        raise DefterHatasi("büro adı boş olamaz")
    kayitlar = oku(yol)
    for kayit in kayitlar:
        if ayni_buro(kayit.buro, buro):
            if kayit.dagitim != dagitim:
                raise DefterHatasi(f"'{kayit.buro}' izi zaten var ({kayit.iz}) ve "
                                   f"{'deneme dağıtımı' if kayit.dagitim else 'büroya özel'}; işaret değiştirilmez — gerekiyorsa başka adla yeni iz açın")
            return kayit, False
    kullanilan = {k.iz for k in kayitlar}
    yeni = iz.yeni()
    while yeni in kullanilan:
        yeni = iz.yeni()
    kayit = Kayit(yeni, buro, bugun.isoformat(), dagitim)
    _yaz(yol, [*kayitlar, kayit])
    return kayit, True


def bul(yol: Path, aranan: str) -> Kayit | None:
    return next((k for k in oku(yol) if k.iz == aranan), None)
