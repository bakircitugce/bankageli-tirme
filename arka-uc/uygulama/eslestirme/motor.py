"""
Eşleştirme motoru (T-9) — saf: ekstre hareketleri + açık belgeler → hareket başına bir Eslesme. Dil modeli yok; kurallar açık,
nedenler kodlu, güven sayısal (K-8 ölçer).

Sıra, hareket başına:
1. Açıklama POS tahsilatı diyorsa (POS, üye işyeri, kredi kartı) ve para GİRİŞİyse → "pos" (belge yok; Z raporu gelince eşleşir).
   🔴 POS tahsilatı paradır, girer: çıkıştaki POS / kredi kartı kelimesi kredi kartı borcu ödemesi ya da POS gideridir (gerçek pakette
   26 çıkış hareketi yüksek güvenle POS tahsilatı deniyor, banka fişi 108'e yazıyordu; defterde 309 ve 760). Çıkış 2'ye ve sonrasına düşer.
2. Açıklama banka gideri diyorsa (ücret, komisyon, BSMV, masraf) ve para çıkışıysa → "banka_gideri".
3. Kendi hesapları arası (virman, hesaplar arası) → "transfer".
4. Fatura: para çıkışı gelen faturayı öder, para girişi giden faturayı tahsil eder. Aday: aynı yön, tutar kuruşuna eşit (ya da
   1 TL içinde: yuvarlama), belge tarihi hareketten en çok 3 gün sonra, 180 günden eski değil. Karşı taraf adı ya da VKN/TCKN
   açıklamada geçiyorsa "ad_eslesti" (güven tam), geçmiyorsa tutar tek adaysa "ad_yok" (−0,20). Birden çok aday ve ad ayırmıyorsa
   "birden_cok_aday" → yok, insana. Tek aday bulunamazsa karşı tarafı açıklamada geçen belgelerden 2–4'ünün toplamı tutuyorsa
   "toplu_odeme" (−0,10). Hiçbiri yoksa eşleşme "yok", ipucuyla: tutarı tutan ama tarihi pencerenin dışında kalan belge "tarih_disi"
   (avans ya da gecikmiş ödeme; motor bağlamaz, söyler), aynı karşı tarafın en yakın tutarlı belgesi "kismi_odeme_olabilir", hiçbiri "aday_yok".
5. Paylaşılan belge (Parity dersi "bir kaynak birden çok hedef"): bir belge birden çok hareketin tek adayıysa hiçbirine
   bağlanmaz; hepsi "belge_paylasilan" ile insana düşer. Onaylanmış bir belge yeniden aday olmaz (depo süzer).
6. İş listesi 10 (T-9 b; cariler verilirse — bayrak BANKA_CARI_ESLESTIRME): faturası bulunamayan harekette açıklama + detayda bir
   carinin adı bütünüyle geçiyorsa "cari" (cari.py; belge yok, cari_kodu / cari_adi): büro banka hareketini faturaya değil cariye
   yazar (gerçek defterde ölçüldü). İpucu nedenleri (kısmi ödeme, tarih dışı) korunur.
7. Açıklamadaki fatura numarası (T-9 c ikinci kısım, K-28 b; bayrak BANKA_FATURA_NUMARASI → fatura_numarasi): 4'ten ÖNCE, bütün
   hareketler için. Açıklama + detayda e-fatura numarası (3 harf / rakam + yıl + 9 rakam, bitişik) TAM geçiyor, faturanın yönü uyuyor
   ve karşı tarafın adı ya da VKN'si de açıklamada geçiyorsa o fatura: tutar tutuyorsa güçlü, tutmuyorsa orta (kısmi ödeme olabilir).
   Numarayla alınan fatura başka hareketin tutar adayı olmaz (numara tutardan güçlü kanıt; ölçümde böyle bir hareket "paylaşılan" diye
   insana düşüyordu); aynı faturayı iki hareket numarayla isterse ikisi de "belge_paylasilan". 🔴 Numara tek başına karşı tarafı
   kanıtlamaz: küçük firmalar aynı ön ekle fatura keser, iki firmanın numarası aynı olabilir — numaraya uyan faturalardan karşı tarafı
   açıklamada geçen TEK fatura yoksa kural uygulanmaz (tutar yolu).
8. Karşı hesabı öğrenme (T-9 c ikinci kısım (2)(3), K-28 a, K-43; bayrak BANKA_KARSI_HESAP → bellek): 6'da cari bulunamazsa temizlenmiş
   açıklama bellektekine (müşavirin kararları + geçmiş defterin banka fişleri) en az 0,80 benziyor ve tek hesap çıkıyorsa o hesap, orta
   güvenle (ogrenme.py): kökü 120 / 320 ise "cari", değilse "hesap"; ortaklar ve kasa ayrıca işaretli ("ortak_kasa", K-43 e).
9. Banka kesintisi (T-49, K-82; bayrak BANKA_KESINTI_HESABI → kesinti): para çıkışında 2'den ve fatura yollarından ÖNCE kesinti türü
   (kesinti.py: BSMV, kredi faizi, POS kesintisi, hizmet ücreti, kredi kartı borç ödemesi) ve hesabı — önce büronun geçmişi (açıklama
   öğrenmesi, sonra tür belleği), geçmiş yoksa Tuğçe'nin tablosu. Gider hesabındaysa "banka_gideri", değilse "hesap" (kart borcu 309).
Güven = taban − etkiler; yüksek ≥ 0,90 · orta ≥ 0,70 · düşük. Tutarlar Decimal.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import timedelta
from decimal import Decimal
from itertools import combinations

from ..mizan.excel_okuyucu import anahtar
from ..oneri.metin import kelimeler
from . import kesinti as kesinti_hesabi
from .cari import Cari, cari_bul, kelime_gecer
from .kelimeler import GIDER_KELIMELERI, POS_KELIMELERI, TRANSFER_KELIMELERI
from .model import MOTOR_SURUMU, Belge, Eslesme, Hareket, Neden, seviye  # noqa: F401 (dışa verilir)
from .ogrenme import CARI_KOKLERI, KENDILIGINDEN_YAZILMAZ, Ogrenilen, kok, ogrenilen_hesap

TABAN = Decimal("0.95")
TOLERANS = Decimal("1.00")
ONCESI_GUN, SONRASI_GUN, UZAK_GUN = 3, 180, 60
NUMARA_SONRASI_GUN, NUMARA_ONCESI_GUN = 365, 31  # numarayla: fatura hareketten en çok bir yıl önce, bir ay sonra
FATURA_NO = re.compile(r"(?<![A-Z0-9])[A-Z0-9]{3}20\d{2}\d{9}(?![A-Z0-9])")  # e-fatura numarası: ABC2026000000123
ETKI = {"ad_eslesti": Decimal("0"), "kimlik_eslesti": Decimal("0"), "ad_yok": Decimal("-0.20"), "yuvarlama": Decimal("-0.10"),
        "toplu_odeme": Decimal("-0.10"), "tarih_uzak": Decimal("-0.10"), "pos": Decimal("-0.05"), "banka_gideri": Decimal("-0.10"),
        "transfer": Decimal("-0.15"),
        # İş listesi 10: cari adı açıklamada; iki ve daha çok kelime yüksek güven, tek kelimelik ad ortada (ölçüm: 88'de 87, 10'da 10 doğru)
        "cari_adi_gecer": Decimal("-0.05"), "cari_adi_kisa": Decimal("-0.15"),
        "fatura_no_eslesti": Decimal("0"), "fatura_no_tutar_farkli": Decimal("-0.20"),  # K-28 b: tutar tutmuyorsa orta
        # K-28 a, K-43 c: öğrenilen cari ya da karşı hesap orta güvende (ölçüm: 104 önerinin 91'i doğru); ortak / kasa yalnız işaret (K-43 e)
        "cari_ogrenildi": Decimal("-0.20"), "hesap_ogrenildi": Decimal("-0.20"), "ortak_kasa": Decimal("0"),
        # T-49 (K-82): kesintinin türü ve hesabının kaynağı — büronun geçmişi orta güvende, tablo ve eski kural daha düşük, planda yoksa düşük
        "kredi_faizi": Decimal("-0.10"), "kart_borcu": Decimal("-0.10"), "kesinti_ogrenildi": Decimal("0"), "kesinti_onaydan": Decimal("0"),
        "kesinti_defterden": Decimal("-0.05"), "kesinti_tablodan": Decimal("-0.10"), "kesinti_genel": Decimal("-0.10"),
        "kesinti_bsmv": Decimal("-0.10"), "kesinti_hesap_yok": Decimal("-0.20")}
_RAKAMLAR = re.compile(r"\d{10,11}")


def _guven(nedenler: list[Neden]) -> Decimal:
    toplam = TABAN + sum((ETKI.get(n.kod, Decimal("0")) for n in nedenler), Decimal("0"))
    return max(Decimal("0.05"), min(Decimal("0.98"), toplam)).quantize(Decimal("0.001"))


def ad_gecer(aciklama: str, unvan: str) -> bool:
    """Karşı tarafın adı açıklamada geçiyor mu: unvanın (hukuki ekler atılmış) kelimelerinin en az yarısı açıklamada.
    İki taraf da ASCII'ye indirgenir: banka açıklamaları çoğunlukla büyük harf ve Türkçe harfsiz yazılır (MUSTERI A.S.)."""
    ku, ka = kelimeler(anahtar(unvan)), kelimeler(anahtar(aciklama))
    if not ku or not ka:
        return False
    ortak = sum(1 for x in ku if any(kelime_gecer(x, y) for y in ka))
    return ortak * 2 >= len(ku)


def kimlik_gecer(aciklama: str, kimlik: str) -> bool:
    return bool(kimlik) and kimlik in _RAKAMLAR.findall(aciklama)


def _sinif(aciklama: str, tutar: Decimal) -> str | None:
    a = f" {anahtar(aciklama)} "
    if tutar > 0 and any(k in a for k in POS_KELIMELERI):  # 🔴 POS tahsilatı yalnız giriş (yukarıda 1)
        return "pos"
    if tutar < 0 and any(k in a for k in GIDER_KELIMELERI):
        return "banka_gideri"
    if any(k in a for k in TRANSFER_KELIMELERI):
        return "transfer"
    return None


def _adaylar(h: Hareket, belgeler: list[Belge]) -> list[Belge]:
    """Yönü ve tarih penceresi uyan belgeler (tutar bakılmaz; çağıran süzer)."""
    yon = "gelen" if h.tutar < 0 else "giden"
    return [b for b in belgeler if b.yon == yon and h.tarih - timedelta(days=SONRASI_GUN) <= b.tarih <= h.tarih + timedelta(days=ONCESI_GUN)]


def _tutar_uyar(b: Belge, mutlak: Decimal) -> str | None:
    if b.odenecek == mutlak:
        return "tam"
    return "yuvarlama" if abs(b.odenecek - mutlak) <= TOLERANS else None


def _taraf_nedeni(metin: str, b: Belge) -> Neden | None:
    """Belgenin karşı tarafı metinde geçiyor mu (VKN / TCKN, yoksa ad). Fatura ve sınıf kuralları yalnız açıklamayı verir; numara kuralı
    açıklama + detayı (v3)."""
    if kimlik_gecer(metin, b.karsi_kimlik):
        return Neden("kimlik_eslesti", {"kimlik": b.karsi_kimlik, "belge": b.numara})
    if ad_gecer(metin, b.karsi_unvan):
        return Neden("ad_eslesti", {"unvan": b.karsi_unvan, "belge": b.numara})
    return None


def _tek_aday(h: Hareket, adaylar: list[Belge]) -> tuple[list[Belge], list[Neden]] | None:
    """Tutarı tutan belgelerden biri: tek ise o; birden çoksa karşı tarafı açıklamada geçen tek belge; yoksa None (birden çok aday)."""
    mutlak = abs(h.tutar)
    tutanlar = [(b, u) for b in adaylar if (u := _tutar_uyar(b, mutlak))]
    if not tutanlar:
        return None
    tam = [(b, u) for b, u in tutanlar if u == "tam"] or tutanlar
    taraflilar = [(b, u, n) for b, u in tam if (n := _taraf_nedeni(h.aciklama, b))]
    secilen = taraflilar[0] if len(taraflilar) == 1 else ((tam[0][0], tam[0][1], None) if len(tam) == 1 else None)
    if secilen is None:
        return [b for b, _ in tam], [Neden("birden_cok_aday", {"belgeler": [b.numara for b, _ in tam], "adet": len(tam)})]
    b, uyum, taraf = secilen
    nedenler = [taraf or Neden("ad_yok", {"belge": b.numara, "unvan": b.karsi_unvan})]
    nedenler.insert(0, Neden("tutar_eslesti" if uyum == "tam" else "yuvarlama", {"belge": b.numara, "tutar": str(b.odenecek), "hareket": str(mutlak)}))
    if (h.tarih - b.tarih).days > UZAK_GUN:
        nedenler.append(Neden("tarih_uzak", {"gun": (h.tarih - b.tarih).days}))
    return [b], nedenler


def _numarayla(h: Hareket, belgeler: list[Belge]) -> tuple[Belge, list[Neden]] | None:
    """K-28 b: açıklama + detayda numarası TAM geçen, yönü uyan ve karşı tarafı (ad / VKN) da metinde geçen TEK fatura; yoksa None.
    Aynı numara iki firmanın faturasındaysa açıklamada adı geçen ayırır."""
    metin = f"{h.aciklama} {h.detay}"
    numaralar = set(FATURA_NO.findall(anahtar(metin).upper()))
    yon = "gelen" if h.tutar < 0 else "giden"
    tarafli = [(b, t) for b in belgeler if numaralar and b.numara.upper() in numaralar and b.yon == yon
               and h.tarih - timedelta(days=NUMARA_SONRASI_GUN) <= b.tarih <= h.tarih + timedelta(days=NUMARA_ONCESI_GUN)
               and (t := _taraf_nedeni(metin, b)) is not None]
    if len(tarafli) != 1:
        return None
    (b, taraf), mutlak = tarafli[0], abs(h.tutar)
    uyum = _tutar_uyar(b, mutlak)
    tutar = (Neden("fatura_no_tutar_farkli", {"belge": b.numara, "belge_tutari": str(b.odenecek), "hareket": str(mutlak)}) if uyum is None
             else Neden("tutar_eslesti" if uyum == "tam" else "yuvarlama", {"belge": b.numara, "tutar": str(b.odenecek), "hareket": str(mutlak)}))
    nedenler = [Neden("fatura_no_eslesti", {"belge": b.numara}), tutar, taraf]
    if (h.tarih - b.tarih).days > UZAK_GUN:
        nedenler.append(Neden("tarih_uzak", {"gun": (h.tarih - b.tarih).days}))
    return b, nedenler


def _toplu(h: Hareket, adaylar: list[Belge]) -> tuple[list[Belge], list[Neden]] | None:
    """Karşı tarafı açıklamada geçen belgelerden 2–4'ünün toplamı tutuyorsa (tek bileşim) toplu ödeme."""
    mutlak = abs(h.tutar)
    taraflilar = [b for b in adaylar if _taraf_nedeni(h.aciklama, b) is not None]
    bulunan: list[tuple[Belge, ...]] = []
    for n in range(2, min(4, len(taraflilar)) + 1):
        bulunan += [k for k in combinations(taraflilar, n) if sum((b.odenecek for b in k), Decimal("0")) == mutlak]
        if bulunan:
            break
    if len(bulunan) != 1:
        return None
    secilen = list(bulunan[0])
    taraf = _taraf_nedeni(h.aciklama, secilen[0])
    assert taraf is not None
    return secilen, [Neden("toplu_odeme", {"belgeler": [b.numara for b in secilen], "adet": len(secilen), "tutar": str(mutlak)}), taraf]


def _yok(h: Hareket, adaylar: list[Belge], belgeler: list[Belge]) -> tuple[list[Belge], list[Neden]]:
    """Eşleşme yok; insana ipucu ve (varsa) gösterilecek belge. Sıra: tutarı tutan ama tarihi pencerenin dışında kalan ve karşı tarafı
    açıklamada geçen belge → "tarih_disi"; aynı karşı taraftan en yakın tutarlı belge → "kismi_odeme_olabilir"; tutarı tutan ama
    tarihi dışarıda kalan herhangi bir belge → "tarih_disi" (avans ya da gecikmiş ödeme olabilir; motor bağlamaz, söyler); hiçbiri
    yoksa "aday_yok". "Bu tutarda fatura yok" ancak gerçekten yoksa denir."""
    mutlak = abs(h.tutar)
    yon = "gelen" if h.tutar < 0 else "giden"
    pencerede = {b.id for b in adaylar}
    disarida = sorted((b for b in belgeler if b.yon == yon and b.odenecek == mutlak and b.id not in pencerede), key=lambda b: abs((b.tarih - h.tarih).days))
    taraflilar = [b for b in adaylar if _taraf_nedeni(h.aciklama, b) is not None]
    adli = [b for b in disarida if _taraf_nedeni(h.aciklama, b) is not None]
    if adli or (disarida and not taraflilar):
        b = (adli or disarida)[0]
        return [b], [Neden("tarih_disi", {"belge": b.numara, "tarih": b.tarih.isoformat(), "gun": (b.tarih - h.tarih).days, "unvan": b.karsi_unvan})]
    if taraflilar:
        yakin = min(taraflilar, key=lambda b: abs(b.odenecek - mutlak))
        return [], [Neden("kismi_odeme_olabilir", {"belge": yakin.numara, "belge_tutari": str(yakin.odenecek), "hareket": str(mutlak), "unvan": yakin.karsi_unvan})]
    return [], [Neden("aday_yok", {"yon": yon, "tutar": str(mutlak)})]


def _cari_yolu(h: Hareket, cariler: list[Cari], bellek: list[Ogrenilen]) -> tuple[str, str, str, list[Neden]] | None:
    """Faturasız hareketin karşılığı: önce açıklamada adı geçen cari (6), yoksa bellekten öğrenilen hesap (8); (tür, kod, ad, nedenler)."""
    metin = f"{h.aciklama} {h.detay}"
    bulgu = cari_bul(metin, h.tutar, cariler) if cariler else None
    if bulgu is not None:
        kod = "cari_adi_gecer" if len(bulgu.kelimeler) >= 2 else "cari_adi_kisa"
        return "cari", bulgu.cari.kod, bulgu.cari.ad, [Neden(kod, {"hesap": bulgu.cari.kod, "ad": bulgu.cari.ad, "kelimeler": " ".join(bulgu.kelimeler)})]
    ogrenilen = ogrenilen_hesap(metin, bellek) if bellek else None
    if ogrenilen is None:
        return None
    o, puan = ogrenilen
    ayrinti: dict[str, object] = {"hesap": o.kod, "ad": o.ad, "metin": o.metin, "benzerlik": str(puan)}
    if kok(o.kod) in CARI_KOKLERI:
        return "cari", o.kod, o.ad, [Neden("cari_ogrenildi", ayrinti)]
    isaret = [Neden("ortak_kasa", {"hesap": o.kod})] if kok(o.kod) in KENDILIGINDEN_YAZILMAZ else []
    return "hesap", o.kod, o.ad, [Neden("hesap_ogrenildi", ayrinti), *isaret]


def eslestir(hareketler: list[Hareket], belgeler: list[Belge], cariler: Iterable[Cari] = (), fatura_numarasi: bool = False,
             bellek: Iterable[Ogrenilen] = (), kesinti: kesinti_hesabi.Baglam | None = None) -> list[Eslesme]:
    """Hareket başına bir eşleşme. Belgeler açık (daha önce onaylanmış eşleşmede kullanılmamış) olmalı; çağıran süzer. Cariler
    verilmezse cari yolu hiç çalışmaz (bayrak kapalı); fatura_numarasi kapalıyken numara kuralı hiç çalışmaz (v2 davranışı); bellek
    boşsa öğrenme yolu hiç çalışmaz (bayrak BANKA_KARSI_HESAP kapalı); kesinti verilmezse kesintinin türüne ve hesabına bakılmaz (v6
    davranışı, bayrak BANKA_KESINTI_HESABI kapalı). Hareketler ekstredeki sırayla gelir (BSMV bağlı olduğu masrafı ondan bulur)."""
    cari_listesi, bellek_listesi = list(cariler), list(bellek)
    sonuc: dict[str, Eslesme] = {}
    tekil: dict[str, tuple[Belge, list[Neden]]] = {}  # hareket → tek aday
    kullanim: dict[str, list[str]] = {}  # belge → o belgeyi tek aday sayan hareketler
    kesintiler = {h.id: t for h in hareketler if kesinti is not None and _sinif(h.aciklama, h.tutar) in (None, "banka_gideri")
                  and (t := kesinti_hesabi.turu(h.aciklama, h.tutar, h.detay)) is not None}
    numarali = {h.id: n for h in hareketler if fatura_numarasi and _sinif(h.aciklama, h.tutar) is None and h.id not in kesintiler
                and (n := _numarayla(h, belgeler))}
    alinan = {b.id for b, _ in numarali.values()}
    belgeler = [b for b in belgeler if b.id not in alinan]  # numarayla alınan fatura başka hareketin tutar adayı olmaz
    for h in sorted(hareketler, key=lambda x: (x.tarih, x.id)):
        if kesinti is not None and h.id in kesintiler:  # 9 (T-49): kesintinin türü ve hesabı; belge bağlanmaz
            tur, kod, ad, kesinti_nedenleri = kesinti_hesabi.karsilik(h, kesintiler[h.id], kesinti)
            g = _guven(kesinti_nedenleri)
            sonuc[h.id] = Eslesme(h.id, tur, [], g, seviye(g), kesinti_nedenleri, kod, ad)
            continue
        sinif = _sinif(h.aciklama, h.tutar)
        if sinif is not None:
            nedenler = [Neden(sinif, {"aciklama": h.aciklama[:80]})]
            g = _guven(nedenler)
            sonuc[h.id] = Eslesme(h.id, sinif, [], g, seviye(g), nedenler)
            continue
        if h.id in numarali:
            tekil[h.id] = numarali[h.id]
            kullanim.setdefault(numarali[h.id][0].id, []).append(h.id)
            continue
        adaylar = _adaylar(h, belgeler)
        tek = _tek_aday(h, adaylar)
        if tek is not None and len(tek[0]) == 1 and tek[1][0].kod != "birden_cok_aday":
            tekil[h.id] = (tek[0][0], tek[1])
            kullanim.setdefault(tek[0][0].id, []).append(h.id)
            continue
        if tek is not None:  # birden çok aday, ad ayırmadı
            sonuc[h.id] = Eslesme(h.id, "yok", [b.id for b in tek[0]], Decimal("0"), "dusuk", tek[1])
            continue
        toplu = _toplu(h, adaylar)
        if toplu is not None:
            g = _guven(toplu[1])
            sonuc[h.id] = Eslesme(h.id, "fatura", [b.id for b in toplu[0]], g, seviye(g), toplu[1])
            continue
        ipucu_belgeleri, nedenler = _yok(h, adaylar, belgeler)
        karsi = _cari_yolu(h, cari_listesi, bellek_listesi)
        if karsi is not None:  # 🔴 belge bağlanmaz: onaylanan cari eşleşmesi faturayı kilitlememeli (ödendi sanılır)
            tur, kod, ad, karsi_nedenleri = karsi
            karsi_nedenleri = [*karsi_nedenleri, *nedenler]
            g = _guven(karsi_nedenleri)
            sonuc[h.id] = Eslesme(h.id, tur, [], g, seviye(g), karsi_nedenleri, kod, ad)
            continue
        sonuc[h.id] = Eslesme(h.id, "yok", [b.id for b in ipucu_belgeleri], Decimal("0"), "dusuk", nedenler)
    for hid in kesinti_hesabi.bsmv_bagla(hareketler, sonuc) if kesinti is not None else []:  # BSMV bağlı olduğu masrafın hesabını aldı
        sonuc[hid].guven = _guven(sonuc[hid].nedenler)
        sonuc[hid].seviye = seviye(sonuc[hid].guven)
    kullanilan: set[str] = {b for e in sonuc.values() if e.tur == "fatura" for b in e.belge_ids}
    for hid, (b, nedenler) in tekil.items():
        ortaklar = kullanim[b.id]
        if len(ortaklar) > 1 or b.id in kullanilan:
            sonuc[hid] = Eslesme(hid, "yok", [b.id], Decimal("0"), "dusuk", [Neden("belge_paylasilan", {"belge": b.numara, "hareket_adedi": len(ortaklar)})])
            continue
        g = _guven(nedenler)
        sonuc[hid] = Eslesme(hid, "fatura", [b.id], g, seviye(g), nedenler)
    return [sonuc[h.id] for h in hareketler]
