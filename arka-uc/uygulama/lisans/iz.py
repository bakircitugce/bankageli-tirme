"""
Gizli paket izi (T-41, K-72) — her teslim paketine yapımda gömülen, büroya özel 5 harflik iz (paket.IZ; hangi büroya verildiği
Geliştirici'nin lisans aracındaki defterde yazılı, araclar/lisans/paket_izleri.py). İz ekranda görünmez, anahtara da yazılmaz:
kurulum numarasının içinde örtülü durur. Numaranın ilk 13 harfi kurulumun rastgele kimliğinden gelir (65 bit), son 7 harfi iz + 2
harflik sağlama — kimlikten türeyen bir örtüyle karıştırılmış: her kurulumda farklı görünür, sabit bir parça göstermez.
Lisans aracı numaradan izi çözer (numaradaki_iz) ve defterden paketin kime verildiğini bulur. Anahtar numaraya bağlı olduğu için yalnız
o pakette geçer: aynı veritabanı başka izli bir pakette açılırsa numara da değişir, eski anahtar "başka kurulum" olur.
🔴 İz gizli değil, örtülü: algoritmayı bilen numarayı çözebilir; koruma derlenmiş koddan gelir (K-71), amaç caydırmak ve kanıt.
Sağlama: rastgele (izsiz) bir numaranın iz taşıyor görünme olasılığı 1/1024; yanlış yazılmış numara da çoğunlukla izsiz çıkar.
İzsiz (geliştirme) kurulumda numara T-31'deki gibidir: kimliğin 100 biti (kontrol.kurulum_numarasi).
"""

from __future__ import annotations

import hashlib
import secrets
from uuid import UUID

from . import kontrol

IZ_HARF = 5
_RASTGELE = 13  # numaranın kurulum kimliğinden gelen harfleri (65 bit)
_IZ_BIT = 5 * IZ_HARF  # 25
_SAGLAMA_BIT = 10  # 2 harf
_GIZLI_HARF = kontrol.HARF - _RASTGELE  # 7 harf = 35 bit = iz + sağlama


def gecerli(iz: str) -> bool:
    """5 harf, kurulum numarasının alfabesinden (I / L / O / U yok)."""
    return len(iz) == IZ_HARF and all(h in kontrol.ALFABE for h in iz)


def yeni() -> str:
    """Yeni rastgele iz (lisans aracı defterine yazar; 32^5 ≈ 33 milyon olasılık)."""
    return "".join(secrets.choice(kontrol.ALFABE) for _ in range(IZ_HARF))


def _sayi(harfler: str) -> int:
    sayi = 0
    for harf in harfler:
        sayi = sayi * 32 + kontrol.ALFABE.index(harf)
    return sayi


def _harfler(sayi: int, uzunluk: int) -> str:
    return "".join(kontrol.ALFABE[(sayi >> (5 * i)) & 31] for i in reversed(range(uzunluk)))


def _bitler(metin: str, bit: int) -> int:
    """SHA-256 özetinin ilk `bit` biti."""
    return int.from_bytes(hashlib.sha256(metin.encode("ascii")).digest(), "big") >> (256 - bit)


def _ortu(rastgele: str) -> int:
    return _bitler(f"constat-iz-ortu:{rastgele}", _IZ_BIT + _SAGLAMA_BIT)


def _saglama(rastgele: str, iz: str) -> int:
    return _bitler(f"constat-iz-saglama:{rastgele}:{iz}", _SAGLAMA_BIT)


def kurulum_numarasi(kimlik: UUID, paket_izi: str = "") -> str:
    """Okunur kurulum numarası; paket izi verilirse son 7 harf izi örtülü taşır, verilmezse T-31'deki izsiz numara."""
    izsiz = kontrol.kurulum_numarasi(kimlik)
    if not paket_izi:
        return izsiz
    if not gecerli(paket_izi):
        raise ValueError("paket izi geçersiz: 5 harf, kurulum numarasının alfabesinden")
    rastgele = izsiz.replace("-", "")[:_RASTGELE]
    yuk = (_sayi(paket_izi) << _SAGLAMA_BIT) | _saglama(rastgele, paket_izi)
    harfler = rastgele + _harfler(yuk ^ _ortu(rastgele), _GIZLI_HARF)
    return "-".join(harfler[i:i + 4] for i in range(0, kontrol.HARF, 4))


def numaradaki_iz(numara: str) -> str | None:
    """Numaranın taşıdığı paket izi; izsiz (geliştirme paketi, eski sürüm), yanlış yazılmış ya da tanınmayan numarada None."""
    duz = kontrol.numara_duzelt(numara)
    if duz is None:
        return None
    harfler = duz.replace("-", "")
    rastgele = harfler[:_RASTGELE]
    yuk = _sayi(harfler[_RASTGELE:]) ^ _ortu(rastgele)
    iz = _harfler(yuk >> _SAGLAMA_BIT, IZ_HARF)
    return iz if (yuk & ((1 << _SAGLAMA_BIT) - 1)) == _saglama(rastgele, iz) else None
