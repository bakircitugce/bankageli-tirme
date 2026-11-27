"""
Banka kesintisinin türü ve hesabı (T-49; K-79'un 5. işi, K-82) — saf, veritabanına dokunmaz; motor çağırır, bağlamı çağıran kurar (bayrak
BANKA_KESINTI_HESABI). Tuğçe (23.11): bütün kesintiler yalnız "banka gideri" diye öneriliyor, hesabı görünmüyor; müşavirin seçtiği hesaba
da bakılmıyordu (motor kesinti kelimesini öğrenmeden önce uyguluyordu).

Tür — yalnız para çıkışı, motorun sınıf kuralı gibi açıklamadan (kelimeler.py):
  bsmv · faiz (kredi faizi, KKDF) · pos (POS'la ilgili her kesinti: komisyon, bakım, yazılım ücreti — açıklama ya da detayda POS / üye
  işyeri) · hizmet (öteki ücret, masraf, komisyon, hesap işletim, damga vergisi, aidat) · kart_borcu (kredi kartı borç ödemesi, ücret
  kelimesi yoksa: gider değil). 🔴 POS ücretleri hizmetten ayrı: gerçek defterde büro POS kesintilerini 760'a, banka ücretlerini 780'e
  yazıyordu; ikisi tek türdeyken hizmetin öğrendiği hesap 760'a kaydı (25.11 ölçümü, ilk gün 15 yanlış).
  Mevduat faizi (para girişi; stopajla bölünür) tür değildir: örnek veride yok, müşavire kalır.
Hesap sırası (K-82, Mehmet 25.11 "Evet, böyle": önce büronun kendi geçmişi, tablo yalnız geçmiş yoksa):
  1. açıklama öğrenmesi (ogrenme.py, K-59: ≥ 0,80 ve tek hesap; müşavirin kararları + geçmiş defterin banka izleri) — kökü 120 / 320 ise cari,
  2. tür belleği: büronun aynı türde kullandığı hesap — müşavirin kararı (son karar kazanır), yoksa geçmiş defter (tür başına çoğunluk,
     eşitlikte hiçbiri); türe uymayan hesap sayılmaz (gider türlerinde gider hesabı — gider_hesabi_mi —, kart borcunda 300 / 309); BSMV'nin kendi
     geçmişi yoksa banka ücretlerininki (hizmet),
  3. Tuğçe'nin tablosu (23.11; 7/A — 7/B karşılıkları Tuğçe'ye soruldu, S9; o gelene dek 770 → 794 / 793, 780 → 797, gider_hesabi ile aynı
     794): adında türün kelimesi geçen yaprak (en çok kullanılan); POS'ta tablo Tuğçe'nin ayrımıyla — komisyon 653 / 760, bakım / yazılım
     ücreti hizmet gibi 770,
  4. eski kural (T-9 c, oneri/banka.py): 780'in (7/B'de 797; kart borcunda 309) adında banka / komisyon / masraf geçen, yoksa en çok
     kullanılan yaprağı; yaprak yoksa üst hesap (planda yok: "kesinti_hesap_yok", hesap programda açılır).
Gider hesabına giden kesinti "banka_gideri", ötekiler (kart borcu, kasa …) "hesap" eşleşmesi olur; hesap cari_kodu / cari_adi'de.
BSMV 3 ya da 4 ile hesap aldıysa bağlı olduğu masrafın hesabını alır: aynı gün, ekstrede kendinden önceki en yakın banka gideri (Tuğçe:
"bağlı olduğu masrafla aynı gider hesabı").
Gerçek defter ölçümü (25.11, örnek paket, zaman ayrımlı; olcum/banka_kesinti_olcum.py, banka_kesinti_uygulama_olcum.py): docs/gorevler.md T-49.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal

from ..mizan.excel_okuyucu import anahtar
from ..oneri import plan_secici
from ..oneri.metin import kucult
from ..oneri.plan_secici import Hesap, Plan, Secim
from .kelimeler import GIDER_KELIMELERI
from .model import Eslesme, Hareket, Neden
from .ogrenme import CARI_KOKLERI, KENDILIGINDEN_YAZILMAZ, Ogrenilen, kok, ogrenilen_hesap

GIDER_TURLERI = ("bsmv", "faiz", "pos", "hizmet")
TURLER = (*GIDER_TURLERI, "kart_borcu")
_POS = ("pos ", " pos", "uye isyeri", "sanal pos")
_BANKA = ("banka", "masraf", "komisyon")
_KOMISYON = ("komisyon",)
# Tuğçe'nin tablosu (23.11) → (kök, adında aranan kelimeler) sırası; BSMV bağlı masrafı yoksa ve POS'un komisyon olmayanı hizmet gibi
TABLO: dict[str, dict[str, tuple[tuple[str, tuple[str, ...]], ...]]] = {
    "7A": {"hizmet": (("770", _BANKA), ("653", _KOMISYON)),
           "pos": (("653", _KOMISYON), ("760", ("pos", "komisyon"))),
           "faiz": (("780", ("faiz", "finansman", "kredi")),),
           "kart_borcu": (("309", ("kart",)), ("300", ("kart",)))},
    "7B": {"hizmet": (("794", _BANKA), ("793", _BANKA), ("653", _KOMISYON)),
           "pos": (("653", _KOMISYON), ("794", ("pos", "komisyon")), ("793", ("pos", "komisyon"))),
           "faiz": (("797", ("faiz", "finansman", "kredi")),),
           "kart_borcu": (("309", ("kart",)), ("300", ("kart",)))},
}
YEDEK_KOK = {"7A": "780", "7B": "797"}  # eski kural: banka giderinin kökü (kart borcunda 309)
_STANDART_ADLAR = {"780": "Finansman Giderleri", "797": "Finansman Giderleri", "309": "Diğer Mali Borçlar"}
TUR_NEDENLERI = ("banka_gideri", "kredi_faizi", "kart_borcu")  # türü söyleyen neden (ayrıntıda "kesinti")
HESAP_NEDENLERI = ("kesinti_ogrenildi", "kesinti_onaydan", "kesinti_defterden", "kesinti_tablodan", "kesinti_genel", "kesinti_bsmv",
                   "kesinti_hesap_yok")
_YEDEK_NEDENLER = ("kesinti_tablodan", "kesinti_genel", "kesinti_hesap_yok")  # geçmişten gelmeyen: BSMV bunlarda masrafını izler


@dataclass(frozen=True)
class TurHesabi:
    kod: str
    ad: str
    kaynak: str  # onay · defter


@dataclass(frozen=True)
class Baglam:
    """Motorun kesinti girdisi (çağıran veritabanından kurar): plan, maliyet seçeneği (7A / 7B), tür belleği, açıklama belleği."""
    plan: Plan | None
    maliyet: str | None = None
    tur_bellegi: Mapping[str, TurHesabi] = field(default_factory=dict)
    bellek: tuple[Ogrenilen, ...] = ()


def _gider_kelimesi(a: str) -> bool:
    return any(k in a for k in GIDER_KELIMELERI)


def turu(aciklama: str, tutar: Decimal, detay: str = "") -> str | None:
    """Para çıkışında kesinti türü (yukarıda); kesinti değilse None. Kesinti mi, hangi sınıf — açıklamadan (motorun banka gideri kuralı
    gibi); ücretin POS'a ait olduğu açıklama ya da detaydan (bankanın ikinci sütunu, sınıfı değiştirmez)."""
    if tutar >= 0:
        return None
    a = f" {anahtar(aciklama)} "
    if "bsmv" in a:
        return "bsmv"
    if ("faiz" in a and "faizsiz" not in a) or "kkdf" in a:
        return "faiz"
    if _gider_kelimesi(a) or "aidat" in a:
        tam = f" {anahtar(f'{aciklama} {detay}')} "
        return "pos" if any(k in tam for k in _POS) else "hizmet"
    return "kart_borcu" if "kredi kart" in a else None


def gider_hesabi_mi(kod: str) -> bool:
    """Banka giderinin yazılabileceği gider hesabı mı: 63 / 65 / 66 / 68 grupları (ör. 653 komisyon, 660 borçlanma, 689 olağandışı), 7/A'nın
    ana gider hesapları (710 … 780; 7x1 yansıtma, 7x2 fark değil) ve 7/B'nin 790 … 797'si. 🔴 "6 / 7 ile başlayan" yetmez: satış (600),
    satılan malın maliyeti (621) ve yansıtma (761) da 6 / 7 ile başlar (tarayıcıda listede görüldü, 25.11). Ekran: kurallar.ts giderHesabiMi."""
    k = kok(kod)
    if len(k) != 3 or not k.isdigit():
        return False
    return (k[0] == "6" and k[1] in "3568") or (k[0] == "7" and ((k[1] in "12345678" and k[2] == "0") or "790" <= k <= "797"))


def _uygun(tur: str, kod: str) -> bool:
    """Tür öğrenmesine yalnız türe uyan yaprak girer: gider türlerinde gider hesabı, kart borcunda 300 / 309."""
    if "." not in kod:
        return False
    return kok(kod) in ("300", "309") if tur == "kart_borcu" else gider_hesabi_mi(kod)


def tur_bellegi(kararlar: Iterable[tuple[str, str, str, str, Decimal]], izler: Iterable[Ogrenilen] = ()) -> dict[str, TurHesabi]:
    """Tür → büronun kullandığı hesap. kararlar: müşavirin karşı hesap seçtiği (onaylanan ya da elle bağlanan) hareketler karar sırasıyla
    (hesap, ad, açıklama, detay, tutar) — son karar kazanır; izler: geçmiş defterin banka izleri (temizlenmiş açıklama, yönü yok: çıkış
    sayılır; türe uymayan hesap zaten elenir) — tür başına çoğunluk, eşitlikte hiçbiri. Müşavirin kararı defterin önüne geçer."""
    sayac: dict[str, Counter[str]] = defaultdict(Counter)
    adlar: dict[str, str] = {}
    for iz in izler:
        t = turu(iz.metin, Decimal("-1"))
        if t is not None and _uygun(t, iz.kod):
            sayac[t][iz.kod] += 1
            adlar[iz.kod] = iz.ad
    sonuc: dict[str, TurHesabi] = {}
    for t, c in sayac.items():
        enler = c.most_common(2)
        if len(enler) == 1 or enler[0][1] > enler[1][1]:
            sonuc[t] = TurHesabi(enler[0][0], adlar[enler[0][0]], "defter")
    for kod, ad, aciklama, detay, tutar in kararlar:
        t = turu(aciklama, tutar, detay)
        if t is not None and _uygun(t, kod):
            sonuc[t] = TurHesabi(kod, ad, "onay")
    return sonuc


def _adli(plan: Plan | None, kok_: str, kelimeler: tuple[str, ...]) -> Hesap | None:
    if plan is None:
        return None
    return plan.en_cok_kullanilan([h for h in plan.yapraklar_altinda(kok_) if any(k in kucult(h.ad) for k in kelimeler)])


def tablo_hesabi(tur: str, plan: Plan | None, maliyet: str | None, metin: str = "") -> tuple[Secim, str]:
    """Geçmiş yokken hesap: Tuğçe'nin tablosu (3), yoksa eski kural (4); (seçim, neden kodu). metin: açıklama + detay (POS'ta komisyon mu)."""
    m = "7B" if maliyet == "7B" else "7A"
    satir = "hizmet" if tur == "pos" and "komisyon" not in anahtar(metin) else tur  # Tuğçe: POS bakım / yazılım ücreti hizmet gibi
    for kok_, kelimeler in TABLO[m].get(satir, TABLO[m]["hizmet"]):
        secilen = _adli(plan, kok_, kelimeler)
        if secilen is not None:
            return Secim(secilen.kod, secilen.ad, "eslesti"), "kesinti_tablodan"
    yedek = "309" if tur == "kart_borcu" else YEDEK_KOK[m]
    secilen = None if tur == "kart_borcu" else _adli(plan, yedek, _BANKA)
    if secilen is not None:
        return Secim(secilen.kod, secilen.ad, "eslesti"), "kesinti_genel"
    secim = plan_secici.yaprak_sec(plan, yedek)
    if not secim.yeni:
        return secim, "kesinti_genel"
    return Secim(secim.kod, _STANDART_ADLAR.get(secim.kod, secim.ad) if secim.ad == secim.kod else secim.ad, secim.durum, yeni=True), "kesinti_hesap_yok"


def _tur_nedeni(h: Hareket, tur: str) -> Neden:
    """Türün nedeni: kart borcu ve (motorun banka gideri saymadığı) kredi faizi kendi cümlesiyle, ötekiler banka gideri."""
    a = f" {anahtar(h.aciklama)} "
    kod = "kart_borcu" if tur == "kart_borcu" else "kredi_faizi" if tur == "faiz" and not _gider_kelimesi(a) else "banka_gideri"
    return Neden(kod, {"aciklama": h.aciklama[:80], "kesinti": tur})


def _eslesme_turu(tur: str, kod: str) -> str:
    """Gider hesabına giden kesinti "banka_gideri"; kart borcu ve gider olmayan öteki hesaplar "hesap" (banka fişi karşı hesabı yazar)."""
    return "banka_gideri" if tur in GIDER_TURLERI and gider_hesabi_mi(kod) else "hesap"


def karsilik(h: Hareket, tur: str, baglam: Baglam) -> tuple[str, str, str, list[Neden]]:
    """Kesinti hareketinin karşılığı: (eşleşme türü, hesap, ad, nedenler). Sıra modülün başında (1–4)."""
    tur_nedeni = _tur_nedeni(h, tur)
    bulgu = ogrenilen_hesap(f"{h.aciklama} {h.detay}", baglam.bellek) if baglam.bellek else None
    if bulgu is not None:
        o, puan = bulgu
        ayrinti: dict[str, object] = {"kesinti": tur, "hesap": o.kod, "ad": o.ad, "metin": o.metin, "benzerlik": str(puan)}
        if kok(o.kod) in CARI_KOKLERI:
            return "cari", o.kod, o.ad, [tur_nedeni, Neden("cari_ogrenildi", ayrinti)]
        isaret = [Neden("ortak_kasa", {"hesap": o.kod})] if kok(o.kod) in KENDILIGINDEN_YAZILMAZ else []
        return _eslesme_turu(tur, o.kod), o.kod, o.ad, [tur_nedeni, Neden("kesinti_ogrenildi", ayrinti), *isaret]
    bilinen, hangi = baglam.tur_bellegi.get(tur), tur
    if bilinen is None and tur == "bsmv":  # BSMV'nin kendi geçmişi yoksa banka ücretlerininki: bağlı olduğu masraf çoğunlukla odur
        bilinen, hangi = baglam.tur_bellegi.get("hizmet"), "hizmet"
    if bilinen is not None:
        neden = "kesinti_onaydan" if bilinen.kaynak == "onay" else "kesinti_defterden"
        return (_eslesme_turu(tur, bilinen.kod), bilinen.kod, bilinen.ad,
                [tur_nedeni, Neden(neden, {"kesinti": hangi, "hesap": bilinen.kod, "ad": bilinen.ad})])
    secim, neden = tablo_hesabi(tur, baglam.plan, baglam.maliyet, f"{h.aciklama} {h.detay}")
    return _eslesme_turu(tur, secim.kod), secim.kod, secim.ad, [tur_nedeni, Neden(neden, {"kesinti": tur, "hesap": secim.kod, "ad": secim.ad})]


def hesap_nedeni(e: Eslesme) -> Neden | None:
    """Kesinti hesabının kaynağını söyleyen neden (yoksa None: kesinti değil ya da cariye öğrenilmiş)."""
    return next((n for n in e.nedenler if n.kod in HESAP_NEDENLERI), None)


def eslesmenin_turu(e: Eslesme) -> str | None:
    """Eşleşmenin kesinti türü (türün nedeninden: banka_gideri / kredi_faizi / kart_borcu); kesinti değilse ya da bayraksızsa None."""
    return next((str(n.ayrinti["kesinti"]) for n in e.nedenler if n.kod in TUR_NEDENLERI and "kesinti" in n.ayrinti), None)


def bsmv_bagla(hareketler: list[Hareket], sonuc: Mapping[str, Eslesme]) -> list[str]:
    """Tablo ya da eski kuralla hesap alan BSMV, bağlı olduğu masrafın (aynı gün, ekstrede kendinden önceki en yakın banka gideri) hesabını
    alır. hareketler ekstredeki sırayla; değişen hareketler döner (güvenini çağıran yeniden hesaplar)."""
    degisen: list[str] = []
    onceki: Eslesme | None = None
    gun = None
    for h in hareketler:
        if h.tarih != gun:
            onceki, gun = None, h.tarih
        e = sonuc.get(h.id)
        tur = eslesmenin_turu(e) if e is not None and e.tur == "banka_gideri" else None
        if e is None or tur is None:
            continue
        if tur != "bsmv":
            onceki = e
            continue
        neden = hesap_nedeni(e)
        if onceki is not None and neden is not None and neden.kod in _YEDEK_NEDENLER:
            e.cari_kodu, e.cari_adi = onceki.cari_kodu, onceki.cari_adi
            yeni = Neden("kesinti_bsmv", {"kesinti": "bsmv", "hesap": onceki.cari_kodu, "ad": onceki.cari_adi})
            e.nedenler = [yeni if n is neden else n for n in e.nedenler]
            degisen.append(h.id)
    return degisen


def sayim(eslesmeler: Iterable[Eslesme]) -> dict[str, int]:
    """Kural 22: kesinti hesabının kaynağı başına öneri sayısı (cevapta ve denetimde); cariye öğrenilen kesinti "cari"."""
    say: Counter[str] = Counter()
    for e in eslesmeler:
        neden = hesap_nedeni(e)
        if neden is not None:
            say[neden.kod.removeprefix("kesinti_")] += 1
        elif any(n.kod == "cari_ogrenildi" and "kesinti" in n.ayrinti for n in e.nedenler):
            say["cari"] += 1
    return dict(say)
