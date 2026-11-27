"""
Lisans kontrolü (T-31 2. parça, K-52) — saf: anahtar, kurulum numarası ve saat verilir; geçerli mi, değilse neden. Sıra:
lisans_yok → gecersiz (biçim ya da imza) → baska_kurulum → saat_geri_alinmis → henuz_baslamadi → suresi_doldu. Gün Türkiye günüdür,
bitiş günü dahil.
🔴 Saat: program gördüğü en ileri zamanı saklar (lisans_durumu.son_gorulen). Bilgisayarın saati bundan bir günden (SAAT_PAYI) fazla
gerideyse lisans geçersiz sayılır — yoksa saati geri alıp süreyi uzatmak mümkün olurdu. Saat sayacı (K-57; sayac_zamani, kapi.py):
program açıkken geçen gerçek süre ayarlanamayan saatle sayılır ve programın zamanını ilerletir — saat her gün biraz geri alınsa da
programın zamanı geri gitmez, fark bir günü geçince kapanır (eskiden her gün bir günden az geri alma birikip süreyi uzatıyordu).
Kalan açık: program kapalıyken (bilgisayar kapatılıp) geri alınan saatin o aradaki süresi sayılmaz; kesin çözüm internetten zaman.
Yeni anahtar kaydedilince saklanan zaman ve sayaç sıfırlanır (saat yanlışlıkla ileri gidip geri geldiyse çıkış yolu; anahtarı yalnız
Geliştirici üretir).
Kurulum numarası telefonda okunabilsin diye kısa: kurulum kimliğinin 100 biti, I / L / O / U'suz 32 harflik alfabe, dörtlü öbekler.
Teslim paketinde (T-41) numaranın son 7 harfi gizli paket izini örtülü taşır (iz.py); buradaki numara izsiz (geliştirme) numarasıdır.
Bitiş uyarısı anahtarın süresine göre (K-54, kısa süreli anahtar): sürenin son dörtte biri, en az UYARI_EN_AZ, en çok UYARI_GUNU gün —
aylık anahtarda son 7 gün, yıllıkta son 30 gün. 🔴 Sabit 30 gün aylık anahtarda uyarıyı her gün gösterirdi (uyarı anlamını yitirirdi).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import UUID

from ..donem.servis import TURKIYE
from . import imza

SAAT_PAYI = timedelta(days=1)
UYARI_GUNU = 30  # uyarının en erken başladığı gün (uzun anahtar); anahtar yokken ekrandaki eşik de bu
UYARI_EN_AZ = 3  # çok kısa anahtarda da uyarı en az bu kadar gün önce
ALFABE = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
HARF = 20


def kurulum_numarasi(kimlik: UUID) -> str:
    """Kurulum kimliğinden okunur numara (ör. 7K2M-Q9XD-…): 20 harf, dört öbek."""
    sayi = int.from_bytes(kimlik.bytes, "big") >> (128 - 5 * HARF)
    harfler = "".join(ALFABE[(sayi >> (5 * i)) & 31] for i in reversed(range(HARF)))
    return "-".join(harfler[i:i + 4] for i in range(0, HARF, 4))


def numara_duzelt(metin: str) -> str | None:
    """Elle yazılmış kurulum numarasını düzeltir (küçük harf, boşluk, tire; O → 0, I / L → 1); tanınmıyorsa None."""
    ham = "".join(metin.upper().split()).replace("-", "").translate(str.maketrans("OIL", "011"))
    if len(ham) != HARF or any(h not in ALFABE for h in ham):
        return None
    return "-".join(ham[i:i + 4] for i in range(0, HARF, 4))


def sayac_zamani(referans: tuple[float, datetime] | None, monoton: float) -> datetime | None:
    """Saat sayacının zamanı (K-57): referans (ayarlanamayan saatin okuması, o andaki program zamanı) ile şimdiki okuma arasındaki
    gerçek süre program zamanına eklenir. Referans yoksa (program yeni açıldı ya da anahtar yeni kaydedildi) None. Sayaç geri
    gitmez: okuma referanstan gerideyse (olmamalı) süre sıfır sayılır."""
    if referans is None:
        return None
    return referans[1] + timedelta(seconds=max(0.0, monoton - referans[0]))


def uyari_gunu(lisans: imza.Lisans) -> int:
    """Bitişe bu kadar gün (ve daha az) kalınca ekranda uyarı: sürenin (iki uç dahil) dörtte biri, en az 3, en çok 30 gün."""
    sure = (lisans.bitis - lisans.baslangic).days + 1
    return max(UYARI_EN_AZ, min(UYARI_GUNU, sure // 4))


@dataclass(frozen=True)
class Sonuc:
    neden: str | None  # None: geçerli
    lisans: imza.Lisans | None  # imzası tutan anahtar (geçersiz olsa da ekranda ne olduğu görünsün)
    kalan_gun: int | None  # bitişe kalan gün (bitiş günü 0, geçmişse eksi); imzası tutmayan anahtarda None

    @property
    def gecerli(self) -> bool:
        return self.neden is None

    @property
    def uyari_gunu(self) -> int:
        """Bu anahtarın uyarı eşiği; imzası tutan anahtar yoksa UYARI_GUNU."""
        return UYARI_GUNU if self.lisans is None else uyari_gunu(self.lisans)

    @property
    def uyari(self) -> bool:
        """Geçerli ve bitişe uyarı eşiği kadar ya da daha az gün kaldı (ekranın üstündeki bitiş uyarısı)."""
        return self.gecerli and self.kalan_gun is not None and self.kalan_gun <= self.uyari_gunu


def degerlendir(ham: str, acik_anahtar: str, kurulum: str, simdi: datetime, son_gorulen: datetime) -> Sonuc:
    """Anahtar bu kurulumda şu an geçerli mi. `simdi` ve `son_gorulen` saat dilimli (veritabanının saati)."""
    if not ham.strip():
        return Sonuc("lisans_yok", None, None)
    try:
        lisans = imza.coz(ham, acik_anahtar)
    except imza.LisansHatasi:
        return Sonuc("gecersiz", None, None)
    bugun = simdi.astimezone(TURKIYE).date()
    kalan = (lisans.bitis - bugun).days
    if lisans.kurulum != kurulum:
        return Sonuc("baska_kurulum", lisans, kalan)
    if simdi < son_gorulen - SAAT_PAYI:
        return Sonuc("saat_geri_alinmis", lisans, kalan)
    if bugun < lisans.baslangic:
        return Sonuc("henuz_baslamadi", lisans, kalan)
    if kalan < 0:
        return Sonuc("suresi_doldu", lisans, kalan)
    return Sonuc(None, lisans, kalan)
