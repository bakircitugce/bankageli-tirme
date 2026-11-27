"""
Hücre yardımcıları (T-18; Parity ocr.py) — görüntüden okuyan okuyucuların (Z raporu, fiş, taranmış ekstre) ortak ihtiyacı:

- `hucre_oku`: sayfanın bir dikdörtgeni, yalnız izin verilen karakterlerle (beyaz liste) TEK SATIR olarak yeniden okunur — motorun sayıda
  yaptığı hatalar ('/' ya da boşluk) çoğunlukla böyle düzelir; düzelmeyen hücreyi okuyucu açık hata yapar (tahmin yok). Rakamlar dilden
  bağımsızdır; beyaz liste İngilizce modelde güvenilir çalışır (Parity'de ölçüldü: Türkçe modelde boş dönebiliyor).
- `rakamlastir`: sayı, tarih ve kimlik hücresinde motorun harfe benzettiği rakamlar geri çevrilir (O→0, l→1, S→5, B→8, Z→2).
- `sutun_sozcukleri`: sağa hizalı sayı sütununun hücresi — sağ kenarı başlığın sağ kenarına yakın sözcükler. Sütunlar arasındaki leke
  ('oo') hücreye karışmaz; motorun böldüğü sayının sol parçası alınır (Parity'de gerçek banka belgelerinde görülen desenler, T-52 ve T-117).
"""

from __future__ import annotations

import re
from typing import Any

from . import motor, sayfa
from .satirlar import Satir, Sozcuk

RAKAMLAR = "0123456789.,-"
SUTUN_PAYI = 40  # piksel (300 dpi): sağa hizalı sayının sağ kenarı başlığın sağ kenarından en çok bu kadar sapar
_KARISAN = str.maketrans({"O": "0", "o": "0", "I": "1", "l": "1", "|": "1", "S": "5", "B": "8", "Z": "2"})


def rakamlastir(yazi: str) -> str:
    """Sayı / tarih / kimlik hücresinde harfe benzeyen rakamlar geri çevrilir, boşluk atılır; başka harfe dokunulmaz."""
    return yazi.translate(_KARISAN).replace(" ", "")


def hucre_oku(resim: Any, sol: int, ust: int, sag: int, alt: int, karakterler: str = RAKAMLAR) -> str:
    """Görüntünün (sol, üst, sağ, alt) dikdörtgeni beyaz listeyle tek satır olarak yeniden okunur; boşluksuz metin."""
    pay = 6
    kirp = resim.crop((max(0, sol), max(0, ust - pay), max(sol + 1, sag), alt + pay))
    kirp = kirp.resize((kirp.width * 2, kirp.height * 2))  # küçük hücre büyütülünce motor rakamı daha iyi ayırır
    cikti = motor.oku(sayfa.png(kirp), ["-l", "eng", "--psm", "7", "-c", f"tessedit_char_whitelist={karakterler}"])
    return cikti.strip().replace(" ", "")


def hucre_yeniden_oku(resim: Any, parcalar: list[Sozcuk], karakterler: str = RAKAMLAR) -> str:
    """Hücrenin kendi sözcüklerinin kapladığı alan (biraz payla) beyaz listeyle yeniden okunur."""
    return hucre_oku(resim, min(w.sol for w in parcalar) - 6, min(w.ust for w in parcalar), max(w.sag for w in parcalar) + 6,
                     max(w.alt for w in parcalar), karakterler)


def sutun_sozcukleri(satir: Satir, hedef_sag: int, pay: int = SUTUN_PAYI) -> list[Sozcuk]:
    """Sağa hizalı sayı sütununun hücresi: sağ kenarı `hedef_sag`a `pay` piksel içinde olan sözcükler. Motor sayıyı böldüyse hemen soldaki
    parça da alınır — sol parça ayraçla ya da işaretle bitiyorsa ('-1,' / '-') ya da sağ parça ayraçla başlıyorsa (',400,000.00') ve sol
    parça işaret + rakam ya da binlik gruplu rakamsa ('-5,000'). Aradaki boşluk 12 pikseli aşarsa ayrı hücre sayılır."""
    sozcukler = sorted(satir.sozcukler, key=lambda w: w.sol)
    secilen = [w for w in sozcukler if abs(w.sag - hedef_sag) <= pay]
    if not secilen:
        return []
    ilk = sozcukler.index(secilen[0])
    while ilk > 0:
        komsu = sozcukler[ilk - 1]
        sol_parca = rakamlastir(komsu.metin)
        sag_parca = rakamlastir(secilen[0].metin)
        bolunmus = (sol_parca.endswith((",", ".")) or sol_parca in ("-", "+")
                    or (sag_parca.startswith((",", ".")) and re.fullmatch(r"[-+]?\d{1,3}(?:[,.]\d{3})*", sol_parca) is not None))
        if secilen[0].sol - komsu.sag > 12 or not bolunmus:
            break
        secilen.insert(0, komsu)
        ilk -= 1
    return secilen


def sutun_metni(satir: Satir, hedef_sag: int, pay: int = SUTUN_PAYI) -> tuple[str, list[Sozcuk]]:
    """Hücrenin sözcükleri (sutun_sozcukleri) boşluksuz birleştirilmiş metin ve parçaları."""
    parcalar = sutun_sozcukleri(satir, hedef_sag, pay)
    return "".join(w.metin for w in parcalar), parcalar
