"""
Z raporu okuyucusu (iş listesi 6) — görüntüden okunan sayfadan (goruntu/satirlar.py) Z raporu alanlarının ADAYLARI; hangi adayın
doğru olduğunu kontroller seçer (cozucu.py). Okunamayan alan boş kalır.

Gerçek fotoğraflardan (Tuğçe'nin örnek paketi, 18.11.2026, maskeli ölçüm) çıkan kurallar:
- Motor etiketi (solda) ve tutarı (sağda) çoğu zaman AYRI satır sanıyor (aradaki boşluk, fişin hafif eğriliği): satıra güvenilmez;
  her etiket, sağındaki tutar öbeklerinden dikey olarak en yakın olanla (en çok bir satır boyu) eşlenir; bir öbek tek etikete gider.
- Etiketler bozuk okunabilir ("TOPLAN", "T0PLAM"): beş harften uzun sözcükte bir harf farkı tanınır.
- Etiketsiz kalan tutarlar KDV dağılımının adaylarıdır ("%" okunmadığı için oran tutarların matematiğinden bulunur, cozucu.py).
- Tarih gg-aa-yyyy (- . /), saat ss:dd; Z no ve fiş no etiketin ardındaki rakamlar (ayraçlar atılır); ÖKC sicil no iki harf + 8–10
  rakam (en alttaki; "VD" değil); VKN / TCKN 10–11 rakam, sağlaması tutan (kimlik.py).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from typing import Any

from .. import kimlik
from ..ekstre.pdf.metin import duz_yazi
from ..goruntu import hucre
from ..goruntu.satirlar import SayfaOkumasi, Satir
from .tutar import Obek, obekler, satir_boyu

TUTAR_ALANLARI = ("toplam", "topkdv", "nakit", "kredi_karti", "yemek_karti", "kumulatif_toplam", "kumulatif_kdv")
_HARF_DUZELT = str.maketrans("0158", "oisb")
ESLEME_PAYI = 1.5  # satır boyu katı: gerçek fotoğrafta (kıvrık fiş) tutar etiketin bir satır boyundan biraz fazla altında kalabiliyor


@dataclass
class ZAdaylari:
    tutarlar: dict[str, list[Decimal]] = field(default_factory=dict)  # alan → adaylar (ilki ana okuma)
    serbest: list[Obek] = field(default_factory=list)  # etiketsiz tutarlar: KDV dağılımı adayları
    tarih: date | None = None
    saat: str = ""
    z_no: str = ""
    fis_no: str = ""
    cihaz_no: str = ""
    vkn: str = ""
    mali_fis_sayisi: int | None = None


def _kelime(metin: str) -> str:
    return re.sub(r"[^a-z]", "", duz_yazi(metin).translate(_HARF_DUZELT))


def _uzaklik(a: str, b: str) -> int:
    onceki = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        simdiki = [i]
        for j, cb in enumerate(b, 1):
            simdiki.append(min(onceki[j] + 1, simdiki[j - 1] + 1, onceki[j - 1] + (ca != cb)))
        onceki = simdiki
    return onceki[-1]


def _benzer(kelime: str, hedef: str) -> bool:
    return kelime == hedef or (len(hedef) >= 5 and abs(len(kelime) - len(hedef)) <= 1 and _uzaklik(kelime, hedef) <= 1)


def _alan(kelimeler: list[str]) -> str | None:
    """Satırın harfli sözcüklerinden tutar alanı; tanınmazsa None. Sayılar (FİŞ SAYISI) ve oranlı toplamlar tutar alanı değildir."""
    var = lambda hedef: any(_benzer(k, hedef) for k in kelimeler)  # noqa: E731
    if var("sayisi") or var("adet"):
        return None
    kum = any(k.startswith("kum") for k in kelimeler)
    if var("topkdv") or (var("toplam") and "kdv" in kelimeler):
        return "kumulatif_kdv" if kum else "topkdv"
    if kum and "kdv" in kelimeler:
        return "kumulatif_kdv"
    if var("toplam"):
        return "kumulatif_toplam" if kum else ("toplam" if kelimeler == [k for k in kelimeler if _benzer(k, "toplam")] else None)
    if var("yemek"):
        return "yemek_karti"
    if var("nakit"):
        return "nakit"
    if any(_benzer(k, h) for k in kelimeler for h in ("karti", "kkarti", "krkarti", "kredi")):
        return "kredi_karti"
    return None


def _rakamlar(metin: str) -> str:
    return re.sub(r"\D", "", hucre.rakamlastir(metin))


def _sayi_etiketten(satirlar: list[Satir], etiket: tuple[str, ...]) -> str:
    """Etiket sözcüklerinin (ör. ("z", "no") ya da ("zno",)) ardındaki ilk rakamlı sözcük; yoksa ""."""
    for s in satirlar:
        kelimeler = [_kelime(w.metin) for w in s.sozcukler]
        for i in range(len(kelimeler)):
            n = len(etiket)
            if tuple(kelimeler[i:i + n]) == etiket or (n == 2 and kelimeler[i] == "".join(etiket)):
                atla = n if tuple(kelimeler[i:i + n]) == etiket else 1
                for w in s.sozcukler[i + atla:i + atla + 2]:
                    rakam = _rakamlar(w.metin)
                    if rakam:
                        return rakam.lstrip("0") or "0"
    return ""


def adaylar(sayfa: SayfaOkumasi, yeniden_oku: bool = True) -> ZAdaylari:
    satirlar = list(sayfa.satirlar)
    sonuc = ZAdaylari()
    boy = satir_boyu(satirlar)
    tutar_obekleri = obekler(satirlar, sayfa.resim, yeniden_oku)
    tum = [w for s in satirlar for w in s.sozcukler]
    sinir = min(w.sol for w in tum) + 0.45 * (max(w.sag for w in tum) - min(w.sol for w in tum)) if tum else 0
    etiketler: list[tuple[str, float, int]] = []  # (alan, dikey orta, sağ kenar)
    for s in satirlar:
        # 🔴 Etiket fişin sol yarısındaki harfli sözcüklerdir: gerçek fotoğrafta tutar sütununda harf sanılan leke ("a") etiketin sağ
        # kenarını tutarın ötesine taşıyor, tutar etikete bağlanmıyordu (18.11.2026, maskeli ölçüm)
        harfli = [w for w in s.sozcukler if re.search(r"[^\W\d_]", w.metin) and w.sol < sinir]
        alan = _alan([k for k in (_kelime(w.metin) for w in harfli) if k])
        if alan is not None and harfli:
            etiketler.append((alan, sum(w.ust + w.yuk / 2 for w in harfli) / len(harfli), max(w.sag for w in harfli)))
    ciftler = sorted(((abs(o.orta - orta), i, j) for i, (_, orta, sag) in enumerate(etiketler) for j, o in enumerate(tutar_obekleri)
                      if o.sol > sag and abs(o.orta - orta) <= ESLEME_PAYI * boy), key=lambda c: c[0])
    kullanilan_etiket, kullanilan_obek = set(), set()
    for _, i, j in ciftler:
        if i in kullanilan_etiket or j in kullanilan_obek or etiketler[i][0] in sonuc.tutarlar:
            continue
        kullanilan_etiket.add(i)
        kullanilan_obek.add(j)
        sonuc.tutarlar[etiketler[i][0]] = list(tutar_obekleri[j].adaylar)
    sonuc.serbest = [o for j, o in enumerate(tutar_obekleri) if j not in kullanilan_obek]
    _diger_alanlar(satirlar, sonuc)
    return sonuc


def _diger_alanlar(satirlar: list[Satir], sonuc: ZAdaylari) -> None:
    metinler = [s.metin for s in satirlar]
    for m in metinler:
        for e in re.finditer(r"(?<!\d)([0-3OolI]?[\dOolI])[-./]([01OolI]?[\dOolI])[-./]((?:19|20)[\dOolI]{2})(?!\d)", m):
            try:
                sonuc.tarih = date(int(_rakamlar(e.group(3))), int(_rakamlar(e.group(2))), int(_rakamlar(e.group(1))))
                break
            except ValueError:
                continue
        if sonuc.tarih:
            break
    saat = next((e for m in metinler for e in re.finditer(r"(?<!\d)([01]\d|2[0-3])[:.]([0-5]\d)(?!\d)", m)), None)
    sonuc.saat = f"{saat.group(1)}:{saat.group(2)}" if saat else ""
    sonuc.z_no = _sayi_etiketten(satirlar, ("z", "no"))
    sonuc.fis_no = _sayi_etiketten(satirlar, ("fis", "no"))
    for s in satirlar:
        kelimeler = [_kelime(w.metin) for w in s.sozcukler]
        if "mali" in kelimeler and any(_benzer(k, "sayisi") for k in kelimeler):
            rakam = _rakamlar(s.sozcukler[-1].metin)
            sonuc.mali_fis_sayisi = int(rakam) if rakam else None
    for m in reversed(metinler):
        e = re.search(r"\b(?!VD\b)([A-Z]{2})\s?(\d{8,10})\b", m)
        if e:
            sonuc.cihaz_no = e.group(1) + e.group(2)
            break
    for m in metinler:
        for aday in re.findall(r"(?<!\d)(\d{10,11})(?!\d)", m.replace(" ", "")):
            if kimlik.kimlik_turu(aday) is not None:
                sonuc.vkn = aday
                return


def birden_cok_rapor(sayfa: SayfaOkumasi) -> bool:
    """T-21 c (3): tek fotoğrafta birden çok Z raporu — "Z NO" etiketi taşıyan iki ya da daha çok satır (her raporda bir kez geçer)."""
    adet = 0
    for s in sayfa.satirlar:
        kelimeler = [_kelime(w.metin) for w in s.sozcukler]
        adet += any(a == "z" and b == "no" for a, b in zip(kelimeler, kelimeler[1:]))
    return adet >= 2


def ilk_adaylar(z: ZAdaylari) -> dict[str, Any]:
    """Kontrolsüz ilk okuma (her alanın ilk adayı) — çözülemeyen raporda ekrana bu gelir, müşavir düzeltir."""
    return {alan: adaylar_[0] for alan, adaylar_ in z.tutarlar.items() if adaylar_}
