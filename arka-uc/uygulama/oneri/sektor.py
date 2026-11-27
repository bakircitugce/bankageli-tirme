"""
Sektöre göre sınıflandırma (T-28; K-48) — alış kaleminin hesabı mükellefin faaliyet konusuna (NACE kodları ve tanımları) göre:
(b) kalem mükellefin kendi faaliyet konusuna giriyorsa (kalemdeki bir kelime NACE tanımındaki bir kelimeyle örtüşüyorsa) demirbaş ya da
    gider değil, mal alışıdır: ticaret → ticari mal (153), imalat → ilk madde ve malzeme (150), hizmet → hizmet üretim maliyeti (740);
(c) kalem tanınmazsa sektör tipine göre varsayılan: ticaret 153 (bugünkü), imalat 150, hizmet 740 (K-42); öteki sektörlerde bugünkü 770.
Genel gider kelimeleri (kira, elektrik, telefon …) her sektörde 770'tir — (b) yalnız faaliyet örtüşmesinde onların önüne geçer
(bilgisayar satan firmanın bilgisayar alışı demirbaş değil maldır). Tuğçe'nin e-postası (19.11): aynı alış bir firmada mal, başkasında gider.
Bayrak SEKTOR_SINIFLANDIRMA kapalı başlar (K-48 d: her kural kapalı başlar, gerçek veriyle ölçülür).

Örtüşme: kelimeler küçültülür, sondaki çekim ve yapım ekleri atılır (gövde); iki gövde eşitse ya da kısası en az beş harfli ve uzunun
başıysa örtüşür ("bilgisayarların" = "bilgisayar"; "kuruyemiş" ↔ "yemiş" değil, "kuru yemiş" ↔ "yemiş"). Üç-dört harfli gövde yalnız
eşitlikte sayılır: "kara" taşıtı "kargo"yu, "yem" "yemek"i yakalamasın.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .metin import kucult
from .plan_secici import Plan, Secim, yaprak_sec

# Faaliyet tanımlarında işe değil kalıba ait kelimeler (eşleşmeye girmez)
_DURAK = frozenset("""
toptan perakende ticareti ticaret satışı satış imalatı imalat üretimi üretim hizmetleri hizmet faaliyetleri faaliyet diğer yerde almayan
başka sınıflandırılmamış belirli mala tahsis edilmemiş mağazalarda mağaza ürünleri ürünlerinin ürünler ürün malzemeleri malzeme
yapılan olarak dahil hariç için gibi ilgili amaçlı kullanılan çeşitli genel ağırlıklı olmak üzere sahip olunan kiralanan aracılık
komisyon ilişkin türleri parçaları aksesuarları işler işleri işlemleri yönetimi destek veya ile ve bir bu her olan olanlar olanları
uzmanlaşmamış işlenmiş işlenmemiş benzeri vb vs
""".split())
_HARF = re.compile(r"[a-zçğıöşü]+")
# Sondaki ekler (uzundan kısaya denenir; gövde en az üç harf kalır). Yapım ekleri ("tavukçuluk" → "tavuk") ve çekim ekleri.
_EKLER = tuple(sorted(set("""
çuluk çülük cılık cilik çılık çilik culuk cülük lerinin larının lerini larını lerin ların leri ları ler lar lık lik luk lük
nın nin nun nün ın in un ün sı si su sü cı ci cu cü çı çi çu çü lı li lu lü ı i u ü a e
""".split()), key=len, reverse=True))
TICARET = range(45, 48)
IMALAT = range(10, 34)
HIZMET = frozenset([*range(49, 54), *range(58, 100)])  # ulaştırma, bilgi-iletişim, finans, mesleki, idari, eğitim, sağlık … (konaklama-yemek 55–56 değil)
_MAL_KOKU = {"ticaret": "153", "imalat": "150", "hizmet": "740"}
_ONEK_ALT_SINIRI = 5


def sektor_tipi(nace_kodu: str | None) -> str | None:
    """NACE kodunun bölümünden sektör tipi: ticaret (45–47), imalat (10–33), hizmet (49–53, 58–99); öteki ya da bilinmeyen None."""
    if not nace_kodu or not nace_kodu[:2].isdigit():
        return None
    bolum = int(nace_kodu[:2])
    return "ticaret" if bolum in TICARET else "imalat" if bolum in IMALAT else "hizmet" if bolum in HIZMET else None


def govde(kelime: str) -> str:
    """Sondaki ekler atılmış gövde (en az üç harf kalır): "yemlerin" → "yem", "tavukçuluk" → "tavuk", "bilgisayarları" → "bilgisayar"."""
    for _ in range(3):  # ek üst üste gelebilir ("kasaplıkları"): en çok üç tur
        ek = next((e for e in _EKLER if kelime.endswith(e) and len(kelime) - len(e) >= 3), None)
        if ek is None:
            break
        kelime = kelime[: -len(ek)]
    return kelime


def govdeler(metin: str) -> frozenset[str]:
    """Metnin anlamlı kelimelerinin gövdeleri (en az üç harf, kalıp kelimeleri hariç)."""
    return frozenset(g for w in _HARF.findall(kucult(metin)) if len(w) >= 3 and w not in _DURAK and len(g := govde(w)) >= 3)


def ortusur(a: str, b: str) -> bool:
    """İki gövde aynı kelime mi: eşit ya da kısası en az beş harfli ve uzunun başı."""
    kisa, uzun = sorted((a, b), key=len)
    return kisa == uzun or (len(kisa) >= _ONEK_ALT_SINIRI and uzun.startswith(kisa))


@dataclass(frozen=True)
class Sektor:
    tip: str | None  # ana NACE kodunun sektör tipi
    kelimeler: frozenset[str]  # bütün NACE tanımlarının (ana + yan, meslek adlarıyla) gövdeleri

    def kendi_faaliyeti(self, kalem_adi: str, kategori_kelimeleri: tuple[str, ...] | None = None) -> bool:
        """Kalem mükellefin faaliyet konusuna mı giriyor (kalemin bir gövdesi tanımların bir gövdesiyle örtüşüyor mu). Kalem bir kelime
        kategorisine düştüyse (kategori_kelimeleri) örtüşen kelime o kategoriyi tetikleyen kelime olmalı: akaryakıt istasyonunda "taşıt bakım
        hizmeti" bakım gideridir — tanımla örtüşen "taşıt" bakımı tetikleyen kelime değil; bilgisayarcıda "bilgisayar" ise ikisi birden."""
        if self.tip is None:
            return False
        ortusen = [k for k in govdeler(kalem_adi) if any(ortusur(k, f) for f in self.kelimeler)]
        if kategori_kelimeleri is None:
            return bool(ortusen)
        tetik = govdeler(" ".join(kategori_kelimeleri))
        return any(ortusur(k, t) for k in ortusen for t in tetik)

    def mal_hesabi(self, plan: Plan | None) -> Secim:
        """Sektör tipinin mal / maliyet hesabı (planın en çok kullanılan yaprağı; yoksa üst ya da standart kod)."""
        return yaprak_sec(plan, _MAL_KOKU[str(self.tip)])


def sektor_kur(nace_kodlari: list[str], tanimlar: list[str]) -> Sektor | None:
    """Ana NACE kodu (ilk) ve bütün tanımlardan sektör; kod yoksa None (bugünkü davranış)."""
    if not nace_kodlari:
        return None
    return Sektor(sektor_tipi(nace_kodlari[0]), frozenset().union(*(govdeler(t) for t in tanimlar)) if tanimlar else frozenset())
