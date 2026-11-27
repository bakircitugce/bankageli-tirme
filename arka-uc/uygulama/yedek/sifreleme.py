"""
Yedek şifrelemesi (T-12 c; K-24) — yedek bütün mükellef verisini taşır ve bilgisayarın dışına kopyalanmak için alınır: açık olmamalı.
Kendi şifrelememizi yazmayız: X25519, HKDF-SHA256, AES-256-GCM (cryptography) ve scrypt (hashlib).

Anahtar düzeni:
- Kurulumda bir kez X25519 anahtar çifti. Açık anahtar açıkta durur: günlük yedek PAROLA SORMADAN şifrelenir (K-24 "her yedekte sormaz"),
  şifrelemek için gizli bir şey gerekmez. Gizli anahtar iki kez sarılır: parolayla ve kurtarma koduyla (scrypt → AES-256-GCM). Parola da
  kurtarma kodu da hiçbir yerde açık durmaz.
- Her yedek: geçici X25519 anahtarı + açık anahtar → ortak sır → HKDF → veri anahtarı; arşiv 1 MiB'lık parçalar hâlinde AES-256-GCM.
  Her parçanın ek verisinde başlığın özeti, parça sırası ve son parça işareti var: parça atlanamaz, yer değiştiremez, dosya kesilemez,
  başlık değiştirilemez. Başlık gizli anahtarın o günkü iki sarılmış kopyasını taşır: dosya başka bilgisayarda yalnız parola YA DA
  kurtarma koduyla açılır.
- Parola değişince gizli anahtar aynı kalır, yeni parolayla yeniden sarılır: eski yedekler kurtarma koduyla her yerde, bu bilgisayarda
  yeni parolayla da açılır (veritabanındaki kayıtla). İkisi birden kaybolursa yedek açılamaz — bu bilerek böyle (sıfırlama yok).
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
import struct
from collections.abc import Iterator
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import BinaryIO

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

IMZA = b"CONSTAT-YEDEK-SIFRELI-1\n"
PARCA = 1 << 20
SCRYPT = {"n": 1 << 15, "r": 8, "p": 1}
_ALFABE = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"  # Crockford base32: I, L, O, U yok (kâğıttan okunurken karışmasın)
_HAM = serialization.Encoding.Raw


class SifreHatasi(ValueError):
    """Parola ya da kurtarma kodu yanlış, dosya şifreli bir Constat yedeği değil ya da bozuk. Metni kullanıcıya olduğu gibi gösterilir."""


def _b64(veri: bytes) -> str:
    return base64.b64encode(veri).decode("ascii")


def _ac64(metin: str) -> bytes:
    return base64.b64decode(metin.encode("ascii"))


def kurtarma_kodu_uret() -> str:
    """25 karakter (125 bit), beşerli gruplar: kâğıda yazılır, deneme yanılmayla bulunamaz (K-24)."""
    ham = "".join(secrets.choice(_ALFABE) for _ in range(25))
    return "-".join(ham[i:i + 5] for i in range(0, 25, 5))


def kod_duzle(kod: str) -> str:
    """Elle yazılan kod: büyük harf, tire ve boşluksuz; kâğıttan okunurken karışan harfler düzeltilir (O → 0, I / L → 1)."""
    duz = "".join(kod.split()).replace("-", "").upper().translate(str.maketrans("OIL", "011"))
    if len(duz) != 25 or any(h not in _ALFABE for h in duz):
        raise SifreHatasi("kurtarma kodu 25 karakter olmalı (beşerli beş grup)")
    return duz


def _kek(gizli: str, tuz: bytes, sc: dict[str, int]) -> bytes:
    return hashlib.scrypt(gizli.encode("utf-8"), salt=tuz, n=sc["n"], r=sc["r"], p=sc["p"], maxmem=1 << 26, dklen=32)


@dataclass(frozen=True)
class Sarili:
    tuz: str
    nonce: str
    veri: str


@dataclass(frozen=True)
class AnahtarKaydi:
    acik: str  # X25519 açık anahtarı (base64)
    parola: Sarili  # gizli anahtar, parolayla sarılı
    kurtarma: Sarili  # gizli anahtar, kurtarma koduyla sarılı
    scrypt: dict[str, int]

    def sozluk(self) -> dict[str, object]:
        return asdict(self)

    @classmethod
    def sozlukten(cls, s: dict[str, object]) -> AnahtarKaydi:
        try:
            return cls(str(s["acik"]), Sarili(**s["parola"]), Sarili(**s["kurtarma"]), {k: int(v) for k, v in s["scrypt"].items()})  # type: ignore[arg-type, union-attr]
        except (KeyError, TypeError, AttributeError, ValueError) as hata:
            raise SifreHatasi(f"yedek anahtarı kaydı okunamadı ({type(hata).__name__})") from None


def _sar(gizli_ham: bytes, gizli: str, sc: dict[str, int]) -> Sarili:
    tuz, nonce = secrets.token_bytes(16), secrets.token_bytes(12)
    return Sarili(_b64(tuz), _b64(nonce), _b64(AESGCM(_kek(gizli, tuz, sc)).encrypt(nonce, gizli_ham, b"constat-yedek-anahtari")))


def _coz_sarili(s: Sarili, gizli: str, sc: dict[str, int]) -> bytes | None:
    try:
        return AESGCM(_kek(gizli, _ac64(s.tuz), sc)).decrypt(_ac64(s.nonce), _ac64(s.veri), b"constat-yedek-anahtari")
    except InvalidTag:
        return None


def anahtar_olustur(parola: str) -> tuple[AnahtarKaydi, str]:
    """Yeni anahtar çifti; gizli anahtar parolayla ve yeni üretilen kurtarma koduyla sarılır. (kayıt, kurtarma kodu) — kod bir kez gösterilir."""
    gizli = X25519PrivateKey.generate()
    ham = gizli.private_bytes(_HAM, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    kod = kurtarma_kodu_uret()
    acik = gizli.public_key().public_bytes(_HAM, serialization.PublicFormat.Raw)
    return AnahtarKaydi(_b64(acik), _sar(ham, parola, SCRYPT), _sar(ham, kod_duzle(kod), SCRYPT), dict(SCRYPT)), kod


def gizli_anahtar(kayit: AnahtarKaydi, parola: str | None = None, kurtarma: str | None = None) -> X25519PrivateKey:
    """Parola YA DA kurtarma koduyla gizli anahtar; ikisi de tutmazsa SifreHatasi."""
    ham = None
    if parola:
        ham = _coz_sarili(kayit.parola, parola, kayit.scrypt)
    if ham is None and kurtarma:
        ham = _coz_sarili(kayit.kurtarma, kod_duzle(kurtarma), kayit.scrypt)
    if ham is None:
        raise SifreHatasi("parola ya da kurtarma kodu yanlış")
    return X25519PrivateKey.from_private_bytes(ham)


def parolayi_degistir(kayit: AnahtarKaydi, yeni_parola: str, parola: str | None = None, kurtarma: str | None = None) -> AnahtarKaydi:
    """Eski parola ya da kurtarma koduyla açılır, aynı gizli anahtar yeni parolayla sarılır (kurtarma kodu değişmez: eski yedekler açılır)."""
    ham = gizli_anahtar(kayit, parola, kurtarma).private_bytes(_HAM, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    return AnahtarKaydi(kayit.acik, _sar(ham, yeni_parola, kayit.scrypt), kayit.kurtarma, kayit.scrypt)


def _veri_anahtari(ortak: bytes, gecici_acik: bytes, acik: bytes) -> bytes:
    return HKDF(algorithm=hashes.SHA256(), length=32, salt=gecici_acik + acik, info=b"constat-yedek-v1").derive(ortak)


def _ek_veri(baslik_ozeti: bytes, sira: int, son: bool) -> bytes:
    return baslik_ozeti + struct.pack(">Q?", sira, son)


def _parcalar(akis: BinaryIO) -> Iterator[tuple[bytes, bool]]:
    parca = akis.read(PARCA)
    while True:
        sonraki = akis.read(PARCA)
        yield parca, not sonraki
        if not sonraki:
            return
        parca = sonraki


@dataclass(frozen=True)
class Sifreleme:
    ozet: str  # açık metnin sha256'sı
    veri_anahtari: bytes  # yalnız bellekte: yedeği alan parça şifreli dosyayı gizli anahtar olmadan doğrular (dogrula), saklanmaz


def sifrele(kaynak: Path, hedef: Path, kayit: AnahtarKaydi) -> Sifreleme:
    """Arşivi açık anahtarla şifreler (parola gerekmez)."""
    acik = _ac64(kayit.acik)
    gecici = X25519PrivateKey.generate()
    gecici_acik = gecici.public_key().public_bytes(_HAM, serialization.PublicFormat.Raw)
    veri_anahtari = _veri_anahtari(gecici.exchange(X25519PublicKey.from_public_bytes(acik)), gecici_acik, acik)
    anahtar = AESGCM(veri_anahtari)
    baslik = json.dumps({"gecici_acik": _b64(gecici_acik), "taban_nonce": _b64(secrets.token_bytes(4)), "anahtar": kayit.sozluk()},
                        sort_keys=True).encode("utf-8")
    ozet_b, taban, ozet = hashlib.sha256(baslik).digest(), _ac64(json.loads(baslik)["taban_nonce"]), hashlib.sha256()
    with kaynak.open("rb") as gir, hedef.open("wb") as cik:
        cik.write(IMZA + struct.pack(">I", len(baslik)) + baslik)
        for sira, (parca, son) in enumerate(_parcalar(gir)):
            ozet.update(parca)
            sifreli = anahtar.encrypt(taban + struct.pack(">Q", sira), parca, _ek_veri(ozet_b, sira, son))
            cik.write(struct.pack(">I", len(sifreli)) + sifreli)
    return Sifreleme(ozet.hexdigest(), veri_anahtari)


def sifreli_mi(dosya: Path) -> bool:
    with dosya.open("rb") as gir:
        return gir.read(len(IMZA)) == IMZA


def _baslik(gir: BinaryIO) -> tuple[dict[str, object], bytes]:
    if gir.read(len(IMZA)) != IMZA:
        raise SifreHatasi("dosya şifreli bir Constat yedeği değil")
    (uzunluk,) = struct.unpack(">I", gir.read(4))
    ham = gir.read(uzunluk)
    try:
        return json.loads(ham.decode("utf-8")), hashlib.sha256(ham).digest()
    except ValueError:
        raise SifreHatasi("şifreli yedeğin başlığı bozuk") from None


def _coz_akis(kaynak: Path, cik: BinaryIO | None, gizli: X25519PrivateKey | None, veri_anahtari: bytes | None = None) -> str:
    with kaynak.open("rb") as gir:
        baslik, ozet_b = _baslik(gir)
        gecici_acik, taban = _ac64(str(baslik["gecici_acik"])), _ac64(str(baslik["taban_nonce"]))
        if veri_anahtari is None:
            assert gizli is not None
            acik = gizli.public_key().public_bytes(_HAM, serialization.PublicFormat.Raw)
            veri_anahtari = _veri_anahtari(gizli.exchange(X25519PublicKey.from_public_bytes(gecici_acik)), gecici_acik, acik)
        anahtar, ozet, sira, son = AESGCM(veri_anahtari), hashlib.sha256(), 0, False
        while boy := gir.read(4):
            if son:
                raise SifreHatasi("şifreli yedek bozuk: son parçadan sonra veri var")
            (uzunluk,) = struct.unpack(">I", boy)
            sifreli = gir.read(uzunluk)
            for son_mu in (False, True):  # son parça işareti ek veride; ikisi de denenir, tutan doğrudur
                try:
                    parca = anahtar.decrypt(taban + struct.pack(">Q", sira), sifreli, _ek_veri(ozet_b, sira, son_mu))
                    break
                except InvalidTag:
                    parca = None
            if parca is None:
                raise SifreHatasi(f"şifreli yedek bozuk ya da değiştirilmiş (parça {sira + 1})")
            son = son_mu
            ozet.update(parca)
            if cik is not None:
                cik.write(parca)
            sira += 1
        if not son:
            raise SifreHatasi("şifreli yedek eksik: dosya kesilmiş")
    return ozet.hexdigest()


def anahtar_kaydi(kaynak: Path) -> AnahtarKaydi:
    """Şifreli dosyanın başlığındaki anahtar kaydı (o günkü sarılmış kopyalar)."""
    with kaynak.open("rb") as gir:
        return AnahtarKaydi.sozlukten(_baslik(gir)[0]["anahtar"])  # type: ignore[arg-type]


def coz(kaynak: Path, hedef: Path, parola: str | None = None, kurtarma: str | None = None, kayit: AnahtarKaydi | None = None) -> str:
    """Şifreli yedeği açar (zip olarak hedefe). Anahtar dosyanın başlığından; olmazsa verilen kayıttan (bu bilgisayardaki güncel kayıt:
    parola değiştiyse yeni parola eski yedeği de açar). Açık metnin sha256'sını döner."""
    try:
        gizli = gizli_anahtar(anahtar_kaydi(kaynak), parola, kurtarma)
    except SifreHatasi:
        if kayit is None or kayit.acik != anahtar_kaydi(kaynak).acik:
            raise
        gizli = gizli_anahtar(kayit, parola, kurtarma)
    with hedef.open("wb") as cik:
        return _coz_akis(kaynak, cik, gizli)


def dogrula(kaynak: Path, s: Sifreleme) -> None:
    """Yazılan şifreli dosya baştan sona açılır (diske yazılmadan, şifrelemedeki veri anahtarıyla); açık metnin özeti kaynakla
    tutmazsa SifreHatasi — "şifreledim" = geri açılabildiği görüldü."""
    if _coz_akis(kaynak, None, None, s.veri_anahtari) != s.ozet:
        raise SifreHatasi("şifreli yedek açıldı ama içerik kaynakla tutmuyor")
