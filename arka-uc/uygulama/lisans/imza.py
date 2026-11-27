"""
Lisans anahtarının biçimi ve imzası (T-31 2. parça, K-52) — saf, veritabanı yok. Anahtar tek satır metindir:
    CONSTAT-LISANS-1.<içerik>.<imza>
içerik: base64url JSON {no, buro, kurulum, baslangic, bitis, iz}; imza: Ed25519, "CONSTAT-LISANS-1.<içerik>" üzerinde. İmzayı yalnız
Geliştirici'nin gizli anahtarı atar (araclar/lisans/ — pakete girmez); program yalnız açık anahtarla DOĞRULAR. Anahtarın bir harfi
değişse imza tutmaz: süre uzatılamaz, başka kuruluma taşınamaz. Kendi şifrelememizi yazmayız (cryptography).
"""

from __future__ import annotations

import base64
import json
import re
from dataclasses import asdict, dataclass
from datetime import date

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

ONEK = "CONSTAT-LISANS-1"
_PARCA = re.compile(r"[A-Za-z0-9_-]+")  # base64url; 🔴 çözücü alfabe dışı harfi hata vermeden atar, burada reddedilir
_ACIK = re.compile(r"[A-Za-z0-9_-]{43}")  # 32 bayt


class LisansHatasi(ValueError):
    """Anahtar okunamadı ya da imzası tutmadı. `neden`: bicim · imza."""

    def __init__(self, neden: str, mesaj: str) -> None:
        super().__init__(mesaj)
        self.neden = neden


@dataclass(frozen=True)
class Lisans:
    no: str
    buro: str
    kurulum: str  # kurulum numarası (program ilk açılışta üretir)
    baslangic: date
    bitis: date
    iz: str = ""  # pakete özel gizli iz (T-31 4. parça); boş olabilir


def _b64(veri: bytes) -> str:
    return base64.urlsafe_b64encode(veri).decode("ascii").rstrip("=")


def _ac(metin: str) -> bytes:
    return base64.urlsafe_b64decode(metin + "=" * (-len(metin) % 4))


def imzala(lisans: Lisans, gizli: Ed25519PrivateKey) -> str:
    """Anahtar metni üretir (yalnız Geliştirici'nin aracı ve testler kullanır)."""
    govde = {**asdict(lisans), "baslangic": lisans.baslangic.isoformat(), "bitis": lisans.bitis.isoformat()}
    icerik = _b64(json.dumps(govde, ensure_ascii=False, sort_keys=True).encode("utf-8"))
    return f"{ONEK}.{icerik}.{_b64(gizli.sign(f'{ONEK}.{icerik}'.encode('ascii')))}"


def acik_anahtar_yazisi(gizli: Ed25519PrivateKey) -> str:
    """Açık anahtarın base64 yazısı (pakete gömülür)."""
    return _b64(gizli.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw))


def acik_anahtar_gecerli(metin: str) -> bool:
    """Açık anahtar yazısı 32 baytlık bir Ed25519 anahtarı mı (boş ya da bozuksa hayır)."""
    if not _ACIK.fullmatch(metin.strip()):
        return False
    try:
        Ed25519PublicKey.from_public_bytes(_ac(metin.strip()))
    except (ValueError, TypeError):
        return False
    return True


def coz(metin: str, acik_anahtar: str) -> Lisans:
    """Anahtarı doğrular ve çözer; biçim bozuksa ya da imza tutmazsa LisansHatasi. Süre ve kurulum denetimi çağıranın işi."""
    parcalar = "".join(metin.split()).split(".")
    if len(parcalar) != 3 or parcalar[0] != ONEK or not all(_PARCA.fullmatch(p) for p in parcalar[1:]):
        raise LisansHatasi("bicim", "Lisans anahtarı tanınmadı")
    try:
        anahtar = Ed25519PublicKey.from_public_bytes(_ac(acik_anahtar))
        anahtar.verify(_ac(parcalar[2]), f"{ONEK}.{parcalar[1]}".encode("ascii"))
    except InvalidSignature:
        raise LisansHatasi("imza", "Lisans anahtarının imzası tutmuyor") from None
    except (ValueError, TypeError):
        raise LisansHatasi("bicim", "Lisans anahtarı okunamadı") from None
    try:
        g = json.loads(_ac(parcalar[1]).decode("utf-8"))
        return Lisans(str(g["no"]), str(g["buro"]), str(g["kurulum"]), date.fromisoformat(g["baslangic"]), date.fromisoformat(g["bitis"]),
                      str(g.get("iz") or ""))
    except (ValueError, KeyError, TypeError, UnicodeDecodeError):
        raise LisansHatasi("bicim", "Lisans anahtarının içeriği okunamadı") from None
