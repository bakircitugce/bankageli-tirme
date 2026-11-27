"""
Lisans incelemesi (T-52, K-85) — üçüncü taraf lisans dosyasından önce. Lisans METNİNDE kopyleft izi (GPL, LGPL, AGPL, MPL ya da "GNU …
General Public License") geçen her Python ve ekran kitaplığı burada incelenmiş olmalı: adı VE sürümüyle, nedeniyle. İncelenmemiş izli
kitaplık → LisansHatasi, paket yapılmaz (fail-closed; insan kararı — K-76 c'nin genişletilmesi). Sürüm değişince inceleme yenilenir: yeni
sürüm başka bir şey gömmüş olabilir.
Neden: lisans İFADESİ her şeyi söylemez. lxml'in ifadesi "BSD-3-Clause" ama resmî ikili paketi GNU libiconv'u (LGPL-2.1) statik bağlı
taşıyor; ifadeye bakan denetim (lisans_metinleri._gpl_mi) bunu görmedi — T-51'in paket denemesinde elle bulundu.
Kendisi LGPL olan ya da içine LGPL bileşen gömülü Python kitaplıkları mühürün dışında olmalı (kullanıcı kitaplığı değiştirip kullanabilsin;
K-76 b, K-85): MUHUR_DISI ↔ arka-uc/uygulama/lisans/muhur.py HARIC — test ikisini tutturur. Gömülü LGPL bileşenin notu lisans dosyasının
1. bölümünde (GOMULU_LGPL; metni lisans_metinleri.py).
"""

from __future__ import annotations

import re

from lisans_toplama import LisansHatasi

# Kelime sınırıyla: "IMPLIED", "SIMPLE" gibi kelimelerin içindeki harfler iz sayılmaz.
IZ = re.compile(r"\b(?:A?GPL|LGPL|MPL)(?:[-\s]?v?\d(?:\.\d)?)?\b|GNU\s+(?:Lesser\s+|Library\s+|Affero\s+)?General\s+Public\s+License"
                r"|Mozilla\s+Public\s+License", re.I)

# kitaplık==sürüm → neden. 25.11 imajında okundu (izlerin geçtiği metin parçaları tek tek; ekran kitaplıklarında iz yoktu).
INCELENDI: dict[str, str] = {
    "psycopg==3.3.6": "LGPL-3.0-only (kendisi): mühür dışı, lisans dosyasının 1. bölümü (K-76 b)",
    "psycopg-binary==3.3.6": "LGPL-3.0-only (kendisi): mühür dışı, lisans dosyasının 1. bölümü (K-76 b)",
    "psycopg-pool==3.3.3": "LGPL-3.0-only (kendisi): mühür dışı, lisans dosyasının 1. bölümü (K-76 b)",
    "lxml==6.1.3": ("BSD-3-Clause; ikili paketi GNU libiconv 1.18'i (LGPL-2.1 ya da sonrası) statik bağlı taşır (etree ve objectify "
                    "ikililerinde libiconv_open): mühür dışı, 1. bölüm (K-85). Lisans dosyasındaki 'test.py GPL' notu kaynak dağıtımındaki "
                    "test betiği için; pakette yok"),
    "pillow==11.3.0": ("MIT-CMU; izler gömülü FreeType'ın iki lisanslı notundan (FTL ya da GPLv2: FTL ile kullanılır) ve xz'nin notundan "
                       "(GPL / LGPL kısımlar xz'nin araçlarında; gömülü olan liblzma değil). fribidi gömülü değil: çalışırken sistemde aranır"),
    "pypdfium2==5.13.0": ("BSD-3-Clause / Apache-2.0; izler ICU'nun yalnız derlemede kullanılan aclocal.m4 makrosundan (Autoconf istisnalı "
                          "GPL), LLVM istisnasının GPLv2 uyumluluk cümlesinden ve FreeType'ın iki lisanslı notundan — ikiliye GPL kodu girmez"),
    "typing_extensions==4.16.0": "PSF-2.0; iz Python'un lisans geçmişi tablosundan (\"GPL-compatible\") — GPL kodu yok",
    "et_xmlfile==2.0.0": "MIT; iz LICENCE.python'daki Python lisans geçmişi tablosundan (\"GPL-compatible\") — GPL kodu yok",
}
# kitaplık==sürüm → içine gömülü LGPL bileşen. Lisans dosyasının 1. bölümünde anlatılır; "standart" lisans metni 6. bölümde olmalı.
GOMULU_LGPL: dict[str, dict[str, str]] = {
    "lxml==6.1.3": {"bilesen": "GNU libiconv 1.18", "lisans": "LGPL-2.1-or-later", "standart": "LGPL-2.1",
                    "telif": "Copyright (C) 1999-2024 Free Software Foundation, Inc.",  # libiconv deposu, v1.18, include/iconv.h.in
                    "kaynak": "https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.18.tar.gz"},
}
# Mühür dışı Python kitaplıkları (dağıtım adları): kendisi LGPL ya da içine LGPL gömülü. Klasörleri muhur.HARIC desenlerine uymalı (test).
MUHUR_DISI = frozenset({"psycopg", "psycopg-binary", "psycopg-pool", "lxml"})


def anahtar(kitaplik: dict) -> str:
    return f"{kitaplik['ad']}=={kitaplik['surum']}"


def izler(kitaplik: dict) -> list[str]:
    """Kitaplığın lisans metinlerinde geçen kopyleft izleri (büyük harfle, boşlukları teke inmiş, tekrarsız, sıralı)."""
    return sorted({" ".join(e.group(0).upper().split()) for m in kitaplik["metinler"] for e in IZ.finditer(m["metin"])})


def _lgpl_mi(kitaplik: dict) -> bool:
    return "LGPL" in kitaplik["lisans"].upper() or anahtar(kitaplik) in GOMULU_LGPL


def denetle(python: list[dict], ekran: list[dict]) -> None:
    """İnceleme tutmazsa LisansHatasi (bütün sorunlar birden): izli ama incelenmemiş kitaplık; LGPL'li (ifadesi ya da gömülü bileşeni)
    ama mühür dışı listesinde olmayan Python kitaplığı; mühür dışı listesinde olup bu sürümde LGPL bilgisi olmayan kitaplık."""
    sorunlar = [f"incelenmemiş: {anahtar(k)} ({', '.join(izler(k))})" for k in python + ekran if izler(k) and anahtar(k) not in INCELENDI]
    for k in python:
        if _lgpl_mi(k) and k["ad"] not in MUHUR_DISI:
            sorunlar.append(f"LGPL ama mühür dışı değil: {anahtar(k)}")
        elif k["ad"] in MUHUR_DISI and not _lgpl_mi(k):
            sorunlar.append(f"mühür dışı ama bu sürümün LGPL bilgisi yok: {anahtar(k)} (gömülü bileşen GOMULU_LGPL'e bu sürümle yazılır)")
    if sorunlar:
        raise LisansHatasi("lisans incelemesi tutmadı: " + "; ".join(sorunlar)
                           + " — paket yapılmaz; kitaplık incelenir, karar insanın (teslim/lisans_incelemesi.py, K-85)")


def gomulu_lgpl(python: list[dict]) -> list[tuple[dict, dict[str, str]]]:
    """İmajdaki kitaplıklardan içine LGPL bileşen gömülü olanlar: (kitaplık, bileşen bilgisi)."""
    return [(k, GOMULU_LGPL[anahtar(k)]) for k in python if anahtar(k) in GOMULU_LGPL]
