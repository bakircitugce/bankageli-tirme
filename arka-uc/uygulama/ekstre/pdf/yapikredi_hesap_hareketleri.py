"""
Yapı Kredi "Hesap Hareketleri" PDF okuyucusu (T-5 b) — internet şubesinden bir dönem için alınan metinli PDF döküm. Gerçek örnek Tuğçe'nin
paketinde (Temmuz–Eylül 2026, 4 sayfa, 70 hareket; depoda değil). Parity'nin 11 metinli PDF okuyucusu bu belgeyi tanımıyor (18.11
denemesi; Parity'deki Yapı Kredi okuyucuları günlük e-posta cetveli ve "Hesap Hareket Detay" içindir, başka düzen). Desen Parity'den:
etiketler düz yazıyla (duz_yazi) aranır, hata sayfa ve satırıyla söylenir, tanınmayan satır OKUNAMADI (tahmin yok).

Belge:
- Her sayfada "Hesap Hareketleri" başlığı, banka adı ve sayfa altlığı (sicil, Mersis, adres); tablo başlığı "Tarih Saat İşlem Kanal
  Açıklama İşlem Tutarı Bakiye". 1. sayfada etiketler "Ad : değer": Müşteri Adı Soyadı, Müşteri Numarası, Şube, Hesap Adı,
  IBAN/Hesap No, Kullanılabilir Bakiye, Tarih Aralığı (gg/aa/yyyy - gg/aa/yyyy). Okunanlar: IBAN (IBAN değilse değer hesap no sayılır)
  ve dönem. "Kullanılabilir Bakiye" dökümün alındığı anın bakiyesidir, dönem sonunun değil (gerçek örnekte farklı): okunmaz.
- Başlığın altında bekleyen işlemler özeti ("Diğer Bekleyen İşlemler 0,00 TL"): sıfır değilse bilgi (bekleyen_islem) — bankada hesaba
  henüz geçmemiş tutar var, bu dökümde yok.
- Hareketler yeniden eskiye yazılır; satırlar iki bağımsız okumayla çıkarılır ve karşılaştırılır (yapikredi_satirlari.py).
- Açıklama: bankanın açıklaması; İşlem "Diğer" değilse sona " · <işlem>" eklenir ("… · Para Gönder"). Kanal (Internet - Mobil, Diğer)
  bilgi taşımadığı için yazılmaz. Saat saklanmaz (model taşımıyor); aynı saniyedeki hareketlerin sırası belgeden.
- Sıra: bakiye zinciri hangi yönde daha çok tutuyorsa (bankanın kendi bakiyeleri en güçlü işaret), eşitse zaman damgası; eskiden yeniye
  çevrilir (sira_ters_cevrildi). Açılış belgede yok: en eski hareketin bakiyesi − tutarı; kapanış en yeni hareketin bakiyesi. Zincir her
  geçişte denetlenir; tutmazsa "bakiye_zinciri_tutmuyor" (hata) — belge reddedilmez, "tutmuyor" diye saklanır (T-5 kuralı).
- Kaynak: satır = sayfadaki satır (yerleşim kipi), sütun = sayfa.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from ...iban import IbanBulgusu, metinden_ibanlar
from ..model import Ekstre, Hareket, Kaynak, OkumaHatasi
from ..tablo import tutar_coz
from . import yapikredi_satirlari as satirlar_
from .metin import Belge, Satir, duz_yazi
from .yapikredi_satirlari import ALTLIK, BASLIK, HamHareket

AD, SURUM = "yapikredi_hesap_hareketleri_pdf", 1
BANKA = "Yapı Kredi"
_IBAN_ETIKETI, _DONEM_ETIKETI = "iban/hesap no", "tarih araligi"


def _para_birimi(kod: str) -> str:
    return {"TL": "TRY"}.get(kod, kod)


def _tarih(gun: str, ay: str, yil: str, s: Satir) -> date:
    try:
        return date(int(yil), int(ay), int(gun))
    except ValueError:
        raise OkumaHatasi("tarih", f"sayfa {s.sayfa} satır {s.no}: tarih geçersiz ({gun}/{ay}/{yil})", s.no) from None


def _tutar(yazi: str, s: Satir) -> Decimal:
    try:
        return tutar_coz(yazi, "tr")
    except OkumaHatasi as hata:
        raise OkumaHatasi(hata.kod, f"sayfa {s.sayfa} satır {s.no}: {hata.mesaj}", s.no) from None


def _etiketler(akis: list[Satir]) -> dict[str, tuple[str, Satir]]:
    """1. sayfadaki "Ad : değer" etiketleri, tablo başlığına kadar: düz yazılı ad → (değer, satır)."""
    bulunan: dict[str, tuple[str, Satir]] = {}
    for s in akis:
        if duz_yazi(s.metin) == " ".join(BASLIK):
            break
        ad, ayrac, deger = s.metin.partition(":")
        if ayrac and duz_yazi(ad) not in bulunan:
            bulunan[duz_yazi(ad)] = (deger.strip(), s)
    return bulunan


def _donem(etiketler: dict[str, tuple[str, Satir]], hareketler: list[Hareket]) -> tuple[date, date]:
    """Dönem "Tarih Aralığı"ndan; yoksa hareketlerin ilk ve son günü (Excel okuyucusuyla aynı kural); ikisi de yoksa OKUNAMADI."""
    if _DONEM_ETIKETI in etiketler:
        deger, s = etiketler[_DONEM_ETIKETI]
        parcalar = deger.replace(" ", "").split("-")
        gunler = [p.split("/") for p in parcalar]
        if len(gunler) != 2 or any(len(g) != 3 for g in gunler):
            raise OkumaHatasi("tarih", f"'Tarih Aralığı' okunamadı (beklenen gg/aa/yyyy - gg/aa/yyyy): '{deger[:40]}'", s.no)
        return _tarih(*gunler[0], s), _tarih(*gunler[1], s)
    if hareketler:
        return min(h.islem_tarihi for h in hareketler), max(h.islem_tarihi for h in hareketler)
    raise OkumaHatasi("tarih", "belgede ne 'Tarih Aralığı' ne hareket var; ekstrenin dönemi bilinmiyor")


def _aciklama(h: HamHareket) -> str:
    metin = " ".join(h.aciklama)
    islem = " ".join(h.islem)
    if islem and duz_yazi(islem) != "diger":
        metin = f"{metin} · {islem}" if metin else islem
    return metin[:500]


def _hareketler(hamlar: list[HamHareket]) -> tuple[list[Hareket], bool]:
    """Eskiden yeniye hareketler ve döküm ters miydi. Sıra: bakiye zinciri hangi yönde daha çok tutuyorsa; eşitse zaman damgası."""
    hareketler = [Hareket(0, _tarih(*h.tarih, h.satir), None, _aciklama(h), "", _tutar(h.tutar, h.satir), _tutar(h.bakiye, h.satir),
                          Kaynak(h.satir.no, h.satir.sayfa)) for h in hamlar]
    ileri = sum(1 for a, b in zip(hareketler, hareketler[1:]) if a.bakiye is not None and b.bakiye == a.bakiye + b.tutar)
    geri = sum(1 for a, b in zip(hareketler, hareketler[1:]) if b.bakiye is not None and a.bakiye == b.bakiye + a.tutar)
    zaman = [(h.islem_tarihi, ham.saat) for h, ham in zip(hareketler, hamlar, strict=True)]
    ters = geri > ileri or (geri == ileri and len(zaman) > 1 and zaman[0] > zaman[-1])
    sirali = list(reversed(hareketler)) if ters else hareketler
    for sira, h in enumerate(sirali, start=1):
        h.sira = sira
    return sirali, ters


def _zincir(hareketler: list[Hareket]) -> list[tuple[str, str, dict[str, object]]]:
    notlar: list[tuple[str, str, dict[str, object]]] = []
    for a, b in zip(hareketler, hareketler[1:]):
        assert a.bakiye is not None and b.bakiye is not None
        if a.bakiye + b.tutar != b.bakiye:
            notlar.append(("bakiye_zinciri_tutmuyor", "hata", {"satir": b.kaynak.satir, "sayfa": b.kaynak.sutun, "onceki": str(a.bakiye),
                                                               "tutar": str(b.tutar), "bakiye": str(b.bakiye)}))
    return notlar


def _iban(etiketler: dict[str, tuple[str, Satir]]) -> tuple[IbanBulgusu | None, str]:
    """(IBAN bulgusu, ham değer). Etiket yoksa (None, "")."""
    if _IBAN_ETIKETI not in etiketler:
        return None, ""
    deger = etiketler[_IBAN_ETIKETI][0]
    bulgular = metinden_ibanlar(deger)
    return (bulgular[0] if bulgular else None), deger


class YapiKrediHesapHareketleri:
    ad, surum = AD, SURUM

    def uygun_mu(self, belge: Belge) -> bool:
        duzler = [duz_yazi(s.metin) for s in belge.akis[:80]]
        return "hesap hareketleri" in duzler and " ".join(BASLIK) in duzler and any(ALTLIK[0] in d for d in duzler)

    def oku(self, belge: Belge) -> list[Ekstre]:
        etiketler = _etiketler(belge.akis)
        hamlar, ozet = satirlar_.yerlesimden(belge.yerlesim)
        satirlar_.karsilastir(hamlar, satirlar_.akistan(belge.akis))
        hareketler, ters = _hareketler(hamlar)
        notlar: list[tuple[str, str, dict[str, object]]] = []
        kodlar = {_para_birimi(k) for h in hamlar for k in (h.para_birimi, h.bakiye_para_birimi)}
        if len(kodlar) > 1:
            raise OkumaHatasi("deger", f"hareketlerde birden çok para birimi var ({', '.join(sorted(kodlar))})")
        if not kodlar and ozet is not None:
            kodlar = {_para_birimi(ozet.para_birimi)}
        if not kodlar:
            kodlar = {"TRY"}
            notlar.append(("para_birimi_varsayildi", "bilgi", {"para_birimi": "TRY"}))
        para_birimi = kodlar.pop()
        if not hareketler:
            notlar.append(("hareket_yok", "bilgi", {}))
        if ters:
            notlar.append(("sira_ters_cevrildi", "bilgi", {}))
        if ozet is not None and _tutar(ozet.tutar, ozet.satir) != 0:
            notlar.append(("bekleyen_islem", "bilgi", {"tutar": str(_tutar(ozet.tutar, ozet.satir)), "para_birimi": para_birimi}))
        notlar += _zincir(hareketler)
        donem_basi, donem_sonu = _donem(etiketler, hareketler)
        bulgu, ham_deger = _iban(etiketler)
        acilis = hareketler[0].bakiye - hareketler[0].tutar if hareketler and hareketler[0].bakiye is not None else None
        kapanis = hareketler[-1].bakiye if hareketler else None
        kaynaklar = {ad: s.no for ad, (_, s) in etiketler.items() if ad in (_IBAN_ETIKETI, _DONEM_ETIKETI)}
        e = Ekstre(f"{AD}/{SURUM}", "pdf", (bulgu.banka if bulgu and bulgu.banka else None) or BANKA,
                   bulgu.iban if bulgu and not bulgu.maskeli else "",
                   (bulgu.iban if bulgu and bulgu.maskeli else "") or ("" if bulgu else ham_deger[:40]), para_birimi,
                   donem_basi, donem_sonu, acilis, kapanis, hareketler, kaynaklar=kaynaklar)
        if bulgu is None:
            e.uyar("iban_yok", "uyari")
        elif bulgu.maskeli:
            e.uyar("iban_maskeli", "uyari", iban=bulgu.iban)
        elif bulgu.gecerli is False:
            e.uyar("iban_gecersiz", "uyari", iban=bulgu.iban)
        for kod, seviye, ayrinti in notlar:
            e.uyar(kod, seviye, **ayrinti)
        return [e]


YAPIKREDI_HESAP_HAREKETLERI = YapiKrediHesapHareketleri()
