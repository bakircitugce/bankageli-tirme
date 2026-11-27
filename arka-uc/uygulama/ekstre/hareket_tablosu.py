"""
Hesap hareketleri tablosu okuyucusu (T-5) — bankaların internet şubesinden indirilen Excel/CSV "hesap hareketleri" dökümü.
Her banka başlıkları başka adlandırır; sütunlar başlık adından bulunur (BASLIK_ESLERI), konum sabit varsayılmaz. Başlığın
üstündeki satırlardan IBAN, hesap no, para birimi ve dönem; tablonun başındaki "Devir / Açılış Bakiyesi" satırından açılış okunur.
Hareketin yönü sırayla: Borç + Alacak sütunları · tür sütunu (B/A, Borç/Alacak, Giren/Çıkan) · işaretli Tutar (belgede eksi
işaret varsa) · bakiye farkı (bakiye sütunu varsa); hiçbiri yoksa OKUNAMADI (yön tahmin edilmez). Yeniden eskiye sıralı döküm
ters çevrilir (İş Bankası böyle yazar). İşlem sonrası bakiye varsa zincir denetlenir; tutmazsa hata uyarısı (belge saklanır,
"tutmuyor" diye insana düşer).
🔴 Gerçek örnek henüz yok (Tuğçe'nin ekstreleri gelince başlık listesi banka banka doğrulanır): tanınmayan tablo "baslik" hatasıyla
düşer, başlık sessizce tahmin edilmez.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from ..iban import IbanBulgusu, metinden_ibanlar
from ..mizan.bankalar import bankayi_tahmin
from ..mizan.excel_okuyucu import anahtar
from .model import Ekstre, Hareket, Kaynak, OkumaHatasi
from .tablo import bos_mu, metin, tarih_hucresi, tarih_mi, tutar_bicimi_sec, tutar_hucresi

AD, SURUM = "hareket_tablosu", 2  # 2: ikinci açıklama sütunu detay olarak okunur (iş listesi 10)
SIFIR = Decimal("0.00")
BASLIK_ESLERI: dict[str, tuple[str, ...]] = {
    "islem_tarihi": ("tarih", "islem tarihi", "tarih/saat", "islem tarihi/saat", "islem tarihi / saat", "transaction date", "date", "kayit tarihi"),
    "valor": ("valor", "valor tarihi", "value date"),
    "aciklama": ("aciklama", "islem aciklamasi", "islem aciklama", "description", "islem adi", "islem", "detay", "hareket aciklamasi"),
    "referans": ("dekont no", "dekont numarasi", "fis no", "fis numarasi", "referans", "referans no", "islem no", "reference", "makbuz no", "belge no", "islem referans no"),
    "tutar": ("tutar", "islem tutari", "miktar", "amount", "hareket tutari"),
    "borc": ("borc", "cikan", "debit", "cikis", "borc tutari", "cikan tutar"),
    "alacak": ("alacak", "giren", "credit", "giris", "alacak tutari", "giren tutar"),
    "bakiye": ("bakiye", "balance", "islem sonrasi bakiye", "kalan bakiye"),
    "islem_turu": ("islem turu", "islem tipi", "borc/alacak", "b/a", "yon", "tip"),
    "karsi_taraf": ("karsi taraf", "karsi hesap", "gonderen/alici", "alici/gonderen", "karsi taraf adi", "karsi hesap adi", "karsi unvan"),
    "para_birimi": ("para birimi", "doviz", "doviz cinsi", "currency", "pb"),
}
_ALAN_ADLARI = {ad: alan for alan, adlar in BASLIK_ESLERI.items() for ad in adlar}
_ETIKETLER = {"para birimi": "para_birimi", "doviz cinsi": "para_birimi", "doviz": "para_birimi", "currency": "para_birimi", "hesap para birimi": "para_birimi",
              "hesap no": "hesap_no", "hesap numarasi": "hesap_no", "account no": "hesap_no", "tarih araligi": "donem", "donem": "donem",
              "sorgu araligi": "donem", "sorgulama kriterleri": "donem"}
_DEVIR = ("devir", "devreden bakiye", "acilis bakiyesi", "onceki bakiye", "donem basi bakiyesi", "opening balance", "baslangic bakiyesi")
_TOPLAM = ("toplam", "total", "genel toplam", "kapanis bakiyesi", "donem sonu bakiyesi", "closing balance")
_BORC_ISARETLERI = {"b", "borc", "cikan", "cikis", "d", "debit", "gider", "odeme", "-"}
_ALACAK_ISARETLERI = {"a", "alacak", "giren", "giris", "c", "credit", "gelir", "tahsilat", "+"}
_TARIH = re.compile(r"\d{2}[./]\d{2}[./]\d{4}")


def _baslik_adi(h: object) -> str:
    return re.sub(r"\s*\(.*?\)\s*", " ", anahtar(metin(h)).replace("*", "")).strip(" :")


def baslik_bul(satirlar: list[list[object]]) -> tuple[int, dict[str, int]] | None:
    """Tarih ve (Tutar ya da Borç + Alacak) sütunlu ilk satır → (satır sırası, alan → sütun)."""
    for i, satir in enumerate(satirlar[:80]):
        alanlar: dict[str, int] = {}
        for k, h in enumerate(satir):
            alan = _ALAN_ADLARI.get(_baslik_adi(h))
            if alan and alan not in alanlar:
                alanlar[alan] = k
            elif alan == "aciklama" and "aciklama_2" not in alanlar:
                # 🔴 Gerçek VakıfBank dökümü: önce İŞLEM (yalnız işlem türü), en sağda AÇIKLAMA (karşı tarafın adı burada). İlk sütun
                # açıklama kalır (mükerrer parmak izi değişmesin), ikincisi detay olur; eşleştirme ikisini birlikte okur.
                alanlar["aciklama_2"] = k
        if "islem_tarihi" in alanlar and ("tutar" in alanlar or {"borc", "alacak"} <= alanlar.keys()):
            return i, alanlar
    return None


class HareketTablosu:
    ad, surum = AD, SURUM

    def uygun_mu(self, satirlar: list[list[object]]) -> bool:
        return baslik_bul(satirlar) is not None

    def oku(self, satirlar: list[list[object]], bicim: str) -> Ekstre:
        konum = baslik_bul(satirlar)
        if konum is None:
            raise OkumaHatasi("baslik", "hareket tablosunun başlığı bulunamadı (Tarih ve Tutar ya da Borç/Alacak sütunları gerekir)")
        baslik, kolon = konum
        ust = _ust_bilgi(satirlar[:baslik])
        govde_satirlari, devirler = _govde(satirlar, baslik, kolon)
        yazim = tutar_bicimi_sec(_tutar_hucreleri(govde_satirlari, kolon) + [d for _, d in devirler])
        hareketler, isaretli = _hareketler(govde_satirlari, kolon, yazim)
        notlar: list[tuple[str, str, dict[str, object]]] = []
        if not hareketler:
            notlar.append(("hareket_yok", "bilgi", {}))
        if len(hareketler) > 1 and hareketler[0].islem_tarihi > hareketler[-1].islem_tarihi and all(a.islem_tarihi >= b.islem_tarihi for a, b in zip(hareketler, hareketler[1:])):
            hareketler = [Hareket(i, h.islem_tarihi, h.valor, h.aciklama, h.referans, h.tutar, h.bakiye, h.kaynak) for i, h in enumerate(reversed(hareketler), start=1)]
            notlar.append(("sira_ters_cevrildi", "bilgi", {}))
        acilis = _devir(devirler, yazim)
        notlar += _yonleri_coz(hareketler, acilis, isaretli)
        bakiyeli = bool(hareketler) and all(h.bakiye is not None for h in hareketler)
        if acilis is None and bakiyeli:
            acilis = hareketler[0].bakiye - hareketler[0].tutar  # type: ignore[operator]
        if bakiyeli:
            kapanis = hareketler[-1].bakiye
        elif acilis is not None:
            kapanis = acilis + sum((h.tutar for h in hareketler), SIFIR)
        else:
            kapanis = None
        donem = ust.get("donem") or ((min(h.islem_tarihi for h in hareketler), max(h.islem_tarihi for h in hareketler)) if hareketler else None)
        if donem is None:
            raise OkumaHatasi("tarih", "belgede ne dönem ne hareket var; ekstrenin dönemi bilinmiyor")
        para_birimi = str(ust.get("para_birimi") or _sutundan_para_birimi(govde_satirlari, kolon))
        if not para_birimi:
            para_birimi = "TRY"
            notlar.append(("para_birimi_varsayildi", "bilgi", {"para_birimi": "TRY"}))
        iban_bulgusu = ust.get("iban")
        assert iban_bulgusu is None or isinstance(iban_bulgusu, IbanBulgusu)
        banka = (iban_bulgusu.banka if iban_bulgusu and iban_bulgusu.banka else None) or bankayi_tahmin(str(ust["metin"])) or ""
        e = Ekstre(f"{AD}/{SURUM}", bicim, banka, iban_bulgusu.iban if iban_bulgusu and not iban_bulgusu.maskeli else "",
                   (iban_bulgusu.iban if iban_bulgusu and iban_bulgusu.maskeli else "") or str(ust.get("hesap_no") or ""), para_birimi,
                   donem[0], donem[1], acilis, kapanis, hareketler, kaynaklar={"baslik": baslik + 1, **ust["kaynaklar"]})  # type: ignore[dict-item]
        if iban_bulgusu is None:
            e.uyar("iban_yok", "uyari")
        elif iban_bulgusu.maskeli:
            e.uyar("iban_maskeli", "uyari", iban=iban_bulgusu.iban)
        elif iban_bulgusu.gecerli is False:
            e.uyar("iban_gecersiz", "uyari", iban=iban_bulgusu.iban)
        if not banka:
            e.uyar("banka_tanimsiz", "bilgi")
        for kod, seviye, ayrinti in notlar:
            e.uyar(kod, seviye, **ayrinti)
        return e


def _ust_bilgi(satirlar: list[list[object]]) -> dict[str, object]:
    """Başlığın üstündeki satırlar: IBAN (önce maskesiz geçerli olan), etiketli değerler, bütün metin (banka adı için)."""
    tam = " ".join(metin(h) for s in satirlar for h in s if not bos_mu(h))
    bulgular = metinden_ibanlar(tam)
    iban = next((b for b in bulgular if not b.maskeli and b.gecerli), None) or next((b for b in bulgular if not b.maskeli), None) or (bulgular[0] if bulgular else None)
    sonuc: dict[str, object] = {"metin": tam, "iban": iban, "kaynaklar": {}}
    kaynaklar: dict[str, int] = sonuc["kaynaklar"]  # type: ignore[assignment]
    for i, satir in enumerate(satirlar):
        dolu = [metin(h) for h in satir if not bos_mu(h)]
        for sira, yazi in enumerate(dolu):
            etiket, _, ic_deger = yazi.partition(":")
            alan = _ETIKETLER.get(anahtar(etiket))
            if alan is None:
                continue
            deger = ic_deger.strip() or (dolu[sira + 1] if sira + 1 < len(dolu) else "")
            if not deger:
                continue
            if alan == "para_birimi":
                kod = {"TL": "TRY"}.get(deger.upper().split()[0], deger.upper().split()[0])
                if len(kod) == 3 and kod.isalpha() and kod.isascii():
                    sonuc["para_birimi"], kaynaklar["para_birimi"] = kod, i + 1
            elif alan == "donem":
                tarihler = _TARIH.findall(deger)
                if len(tarihler) >= 2 and tarih_mi(tarihler[0]) and tarih_mi(tarihler[1]):
                    sonuc["donem"], kaynaklar["donem"] = (tarih_hucresi(tarihler[0]), tarih_hucresi(tarihler[1])), i + 1
            elif alan == "hesap_no" and not metinden_ibanlar(deger):
                sonuc["hesap_no"] = deger[:40]
            break
    return sonuc


def _govde(satirlar: list[list[object]], baslik: int, kolon: dict[str, int]) -> tuple[list[tuple[int, list[object]]], list[tuple[int, object]]]:
    """Başlığın altı: hareket satırları (sarma satırı öncekine eklenir), devir satırları; toplam/dipnot atlanır."""
    hareket_satirlari: list[tuple[int, list[object]]] = []
    devirler: list[tuple[int, object]] = []
    for i in range(baslik + 1, len(satirlar)):
        satir = satirlar[i]
        dolu = [(k, h) for k, h in enumerate(satir) if not bos_mu(h)]
        if not dolu:
            if hareket_satirlari:
                break
            continue
        tarih_hucre = satir[kolon["islem_tarihi"]] if kolon["islem_tarihi"] < len(satir) else None
        if tarih_mi(tarih_hucre):
            hareket_satirlari.append((i, satir))
            continue
        ilk = anahtar(metin(dolu[0][1]))
        if any(ilk.startswith(d) for d in _DEVIR):
            deger = next((satir[kolon[a]] for a in ("bakiye", "tutar") if a in kolon and kolon[a] < len(satir) and not bos_mu(satir[kolon[a]])), dolu[-1][1])
            devirler.append((i, deger))
        elif any(ilk.startswith(t) for t in _TOPLAM):
            continue
        elif _tutar_var(satir, kolon):
            raise OkumaHatasi("tarih", f"{i + 1}. satırda tutar var ama tarih okunamadı: '{metin(tarih_hucre)[:30]}'", i + 1)
        elif hareket_satirlari and "aciklama" in kolon:  # tarihsiz, tutarsız satır: açıklamanın devamı (sarma)
            k, s = hareket_satirlari[-1]
            yeni = list(s) + [None] * max(0, kolon["aciklama"] + 1 - len(s))
            yeni[kolon["aciklama"]] = f"{metin(yeni[kolon['aciklama']])} {' '.join(metin(h) for _, h in dolu)}".strip()
            hareket_satirlari[-1] = (k, yeni)
    return hareket_satirlari, devirler


def _tutar_var(satir: list[object], kolon: dict[str, int]) -> bool:
    return any(a in kolon and kolon[a] < len(satir) and not bos_mu(satir[kolon[a]]) for a in ("tutar", "borc", "alacak"))


def _tutar_hucreleri(satirlar: list[tuple[int, list[object]]], kolon: dict[str, int]) -> list[object]:
    return [s[kolon[a]] for _, s in satirlar for a in ("tutar", "borc", "alacak", "bakiye") if a in kolon and kolon[a] < len(s)]


def _isaret_var(deger: object) -> bool:
    """Hücre yönünü kendisi söylüyor mu: eksi / artı işareti, parantez ya da negatif sayı."""
    if isinstance(deger, (int, float)) and not isinstance(deger, bool):
        return deger < 0
    y = metin(deger)
    return y.startswith(("-", "+", "(")) or y.endswith("-")


def _hareketler(satirlar: list[tuple[int, list[object]]], kolon: dict[str, int], yazim: str) -> tuple[list[Hareket], bool]:
    """(hareketler, yön belgeden mi): Borç/Alacak sütunu, tür sütunu ya da işaretli tutar varsa yön belgeden; yoksa bakiyeden çözülür."""
    hareketler: list[Hareket] = []
    isaretli = "tutar" not in kolon and {"borc", "alacak"} <= kolon.keys()
    for sira, (i, s) in enumerate(satirlar, start=1):
        hucre = lambda alan: s[kolon[alan]] if alan in kolon and kolon[alan] < len(s) else None  # noqa: E731
        try:
            tarih = tarih_hucresi(hucre("islem_tarihi"))
            valor = tarih_hucresi(hucre("valor")) if tarih_mi(hucre("valor")) else None
            tutar, yonu_belli = _tutar(s, kolon, yazim)
            bakiye = tutar_hucresi(hucre("bakiye"), yazim) if "bakiye" in kolon else None
        except OkumaHatasi as hata:
            raise OkumaHatasi(hata.kod, f"{i + 1}. satırdaki hareket okunamadı: {hata.mesaj}", i + 1) from None
        isaretli = isaretli or yonu_belli
        aciklama = metin(hucre("aciklama"))
        karsi = metin(hucre("karsi_taraf"))
        if karsi and karsi not in aciklama:
            aciklama = f"{aciklama} · {karsi}".strip(" ·")
        detay = metin(hucre("aciklama_2"))
        hareketler.append(Hareket(sira, tarih, valor, aciklama[:500], metin(hucre("referans"))[:100], tutar, bakiye,
                                  Kaynak(i + 1, kolon.get("tutar", kolon.get("borc", 0)) + 1), detay[:500] if detay != aciklama else ""))
    return hareketler, isaretli


def _tutar(s: list[object], kolon: dict[str, int], yazim: str) -> tuple[Decimal, bool]:
    """(işaretli tutar, yön belgeden mi). Yönü belirsiz değer pozitif döner; _yonleri_coz bakiyeden düzeltir."""
    hucre = lambda alan: s[kolon[alan]] if alan in kolon and kolon[alan] < len(s) else None  # noqa: E731
    if "tutar" not in kolon:
        borc, alacak = tutar_hucresi(hucre("borc"), yazim) or SIFIR, tutar_hucresi(hucre("alacak"), yazim) or SIFIR
        if borc and alacak:
            raise OkumaHatasi("deger", "satırda hem borç hem alacak var")
        if not borc and not alacak:
            raise OkumaHatasi("tutar", "satırda tutar yok")
        return abs(alacak) - abs(borc), True
    tutar = tutar_hucresi(hucre("tutar"), yazim)
    if tutar is None:
        raise OkumaHatasi("tutar", "hareket tutarı boş")
    tur = anahtar(metin(hucre("islem_turu"))) if "islem_turu" in kolon else ""
    if tur in _BORC_ISARETLERI:
        return -abs(tutar), True
    if tur in _ALACAK_ISARETLERI:
        return abs(tutar), True
    return tutar, _isaret_var(hucre("tutar"))


def _yonleri_coz(hareketler: list[Hareket], acilis: Decimal | None, isaretli: bool) -> list[tuple[str, str, dict[str, object]]]:
    """İşaretsiz belgede yön bakiye farkından (bakiye yoksa OKUNAMADI); bakiyeli belgede zincir her satırda denetlenir."""
    notlar: list[tuple[str, str, dict[str, object]]] = []
    if not hareketler:
        return notlar
    bakiyeli = all(h.bakiye is not None for h in hareketler)
    if not isaretli and not bakiyeli:
        raise OkumaHatasi("deger", "hareketlerin yönü anlaşılamıyor: ne işaret, ne Borç/Alacak sütunu, ne de bakiye var")
    if not bakiyeli:
        return notlar
    onceki = acilis
    yonden = 0
    for h in hareketler:
        assert h.bakiye is not None
        if onceki is None:
            if not isaretli:
                notlar.append(("ilk_hareket_yonu_belirsiz", "uyari", {"satir": h.kaynak.satir}))
        elif onceki + h.tutar != h.bakiye:
            if not isaretli and h.tutar > 0 and onceki - h.tutar == h.bakiye:
                h.tutar = -h.tutar
                yonden += 1
            else:
                notlar.append(("bakiye_zinciri_tutmuyor", "hata", {"satir": h.kaynak.satir, "onceki": str(onceki), "tutar": str(h.tutar), "bakiye": str(h.bakiye)}))
        onceki = h.bakiye
    if yonden:
        notlar.append(("yon_bakiyeden", "bilgi", {"adet": yonden}))
    return notlar


def _devir(devirler: list[tuple[int, object]], yazim: str) -> Decimal | None:
    if not devirler:
        return None
    i, deger = devirler[0]
    try:
        return tutar_hucresi(deger, yazim)
    except OkumaHatasi as hata:
        raise OkumaHatasi(hata.kod, f"{i + 1}. satırdaki devir bakiyesi okunamadı: {hata.mesaj}", i + 1) from None


def _sutundan_para_birimi(satirlar: list[tuple[int, list[object]]], kolon: dict[str, int]) -> str:
    if "para_birimi" not in kolon:
        return ""
    kodlar = {{"TL": "TRY"}.get(k, k) for k in (metin(s[kolon["para_birimi"]]).upper() for _, s in satirlar if kolon["para_birimi"] < len(s)) if k}
    return kodlar.pop() if len(kodlar) == 1 else ""


def tarih_araligi(hareketler: list[Hareket]) -> tuple[date, date] | None:
    return (min(h.islem_tarihi for h in hareketler), max(h.islem_tarihi for h in hareketler)) if hareketler else None
