"""
Dövizli fatura (T-16, T-16 b, T-16 c) — faturanın kuruyla (UBL PricingExchangeRate: 1 döviz = oran TL; efatura/okuyucu.py _kur; kur
yoksa müşavirin girdiği kur, belgeler.elle_kur) belge TL'ye çevrilir, motor TL faturası gibi çalışır. Çapa ödenecek tutardır: cari satırı
ödenecek × kur (büronun defterinde de böyle).

T-16 b (K-37) — tek KDV oranlı faturada TL tutarlar ödenecekten geriye, oranlarla kurulur: matrah = cari ÷ (1 + KDV oranı × (1 −
tevkifat oranı)); KDV = matrah × oran; tevkifat = KDV × tevkifat oranı; kalan kuruş matraha (nedeniyle). TL rakamlar kendi içinde tutar
(örnek paketin tek dövizli faturasında büronun fişinin dört satırı kuruşu kuruşuna; eski yol KDV'de +4, tevkifatta −22 kuruş şaşıyordu).
Birden çok KDV oranı, KDV dışı vergi, iskonto, ek ücret ya da kısmi / çok oranlı tevkifat taşıyan faturada bu hesap yetmez: eski yol
kalır (her tutar × kur, matrah farktan; doğrudan çevrilen matrahla fark nedende) ve nedeni yazılır.

Kur yoksa ya da geçersizse (kaynak ≠ belge para birimi, hedef ≠ TRY, oran ≤ 0) ya da ödenecek tutarda yuvarlama varsa (hangi para
biriminde yazıldığı belli değil) çevrilmez: öneri yok, müşavir kur girebilir (T-16 c).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

KURUS = Decimal("0.01")
_SIFIR = Decimal("0.00")


def elle_kurla(icerik: dict, elle_kur: dict | None) -> dict:
    """T-16 c (T-26 b'de servis.py'den taşındı): dövizli faturada kullanılabilir kur yoksa müşavirin girdiği kur faturanın kuru gibi kullanılır ("elle" işaretiyle; motor
    nedenini yazar). Faturanın kendi kuru varsa ona dokunulmaz."""
    if not elle_kur or (icerik.get("para_birimi") or "TRY") == "TRY" or gecerli_kur(icerik) is not None:
        return icerik
    return {**icerik, "kur": {"kaynak_para": icerik.get("para_birimi"), "hedef_para": "TRY", "oran": str(elle_kur.get("oran")),
                              "tarih": str(elle_kur.get("tarih") or ""), "elle": True}}


@dataclass(frozen=True)
class Cevrim:
    fatura: dict[str, object]  # TL'ye çevrilmiş belge (motorun okuduğu alanlar; para birimi TRY)
    para_birimi: str
    kur: Decimal
    tarih: str  # kurun tarihi (ISO ya da '')
    doviz_odenecek: Decimal
    matrah_farki: Decimal  # eski yol: farktan bulunan matrah − doğrudan çevrilen matrah
    geriye: bool = False  # K-37 yolu kullanıldı
    kalan: Decimal = _SIFIR  # K-37: matraha yazılan kalan kuruş
    engel: str | None = None  # K-37 yolu neden kullanılamadı (cok_oran, diger_vergi, iskonto, ek_ucret, tevkifat_orani, kismi_tevkifat, oran_yok)
    elle: bool = False  # kur müşavirin girdiği kur (T-16 c)


@dataclass
class DovizSonucu:
    fatura: dict[str, object] | None  # None: çevrilemedi, öneri yok
    nedenler: list[tuple[str, dict[str, object]]] = field(default_factory=list)


def gecerli_kur(f: dict) -> Decimal | None:
    """Belgenin kuru motorun kullanabileceği biçimdeyse oranı; değilse None (doğrulama aynı koşullarla kur_yok / kur_gecersiz der)."""
    kur = f.get("kur")
    if not isinstance(kur, dict) or kur.get("kaynak_para") != f.get("para_birimi") or kur.get("hedef_para") != "TRY":
        return None
    try:
        oran = Decimal(str(kur.get("oran")))
    except InvalidOperation:
        return None
    return oran if oran.is_finite() and oran > 0 else None


def _yuvarla(d: Decimal) -> Decimal:
    return d.quantize(KURUS, rounding=ROUND_HALF_UP)


def _geriye_engeli(f: dict) -> tuple[str | None, Decimal, Decimal]:
    """(engel, KDV oranı, tevkifat oranı) — engel None ise K-37 yolu uygulanır. Oranlar kesir (0,20; 0,5)."""
    t = f["toplamlar"]
    kdvler = [v for v in f["vergiler"] if v["tur_kodu"] == "0015"]
    if len(kdvler) > 1:
        return "cok_oran", _SIFIR, _SIFIR
    if any(v["tur_kodu"] != "0015" and Decimal(str(v["tutar"])) != 0 for v in f["vergiler"]):
        return "diger_vergi", _SIFIR, _SIFIR
    if Decimal(str(t["iskonto"])) != 0:
        return "iskonto", _SIFIR, _SIFIR
    if Decimal(str(t.get("ek_ucret") or "0")) != 0:
        return "ek_ucret", _SIFIR, _SIFIR
    if kdvler and kdvler[0].get("oran") is None:
        return "oran_yok", _SIFIR, _SIFIR
    kdv_orani = Decimal(str(kdvler[0]["oran"])) / 100 if kdvler else _SIFIR
    if Decimal(str(t["tevkifat"])) == 0:
        return None, kdv_orani, _SIFIR
    tevkifatlar = [tv for tv in f.get("tevkifatlar") or [] if Decimal(str(tv["tutar"])) != 0]
    oranlar = {str(tv.get("oran")) for tv in tevkifatlar}
    if len(oranlar) != 1 or None in {tv.get("oran") for tv in tevkifatlar}:
        return "tevkifat_orani", _SIFIR, _SIFIR
    if sum((Decimal(str(tv["matrah"])) for tv in tevkifatlar), _SIFIR) != Decimal(str(t["kdv"])):
        return "kismi_tevkifat", _SIFIR, _SIFIR  # KDV'nin yalnız bir kısmı tevkifata konu: formül bütün KDV'yi varsayar
    return None, kdv_orani, Decimal(oranlar.pop()) / 100


def _geriye(f: dict, oran: Decimal, kdv_orani: Decimal, tev_orani: Decimal) -> tuple[dict[str, object], Decimal]:
    """K-37: cari = ödenecek × kur; matrah, KDV, tevkifat oranlarla; kalan kuruş matraha."""
    t = f["toplamlar"]
    cari = _yuvarla(Decimal(str(t["odenecek"])) * oran)
    matrah = _yuvarla(cari / (1 + kdv_orani * (1 - tev_orani)))
    kdv = _yuvarla(matrah * kdv_orani)
    tevkifat = _yuvarla(kdv * tev_orani)
    kalan = cari - (matrah + kdv - tevkifat)
    matrah += kalan
    vergiler = [{**v, "matrah": str(matrah), "tutar": str(kdv)} for v in f["vergiler"] if v["tur_kodu"] == "0015"]
    tevkifatlar = [{**tv, "matrah": str(kdv), "tutar": str(tevkifat)} for tv in f.get("tevkifatlar") or [] if Decimal(str(tv["tutar"])) != 0]
    toplamlar = {**t, "mal_hizmet": str(matrah), "iskonto": "0.00", "ek_ucret": "0.00", "vergiler_haric": str(matrah), "vergi": str(kdv),
                 "kdv": str(kdv), "vergiler_dahil": str(matrah + kdv), "tevkifat": str(tevkifat), "yuvarlama": "0.00", "odenecek": str(cari)}
    kalemler = [{**k, "tutar": str(_yuvarla(Decimal(str(k["tutar"])) * oran))} for k in f["kalemler"]]  # motor yalnız oranlarını kullanır
    return {**f, "para_birimi": "TRY", "toplamlar": toplamlar, "vergiler": vergiler, "tevkifatlar": tevkifatlar, "kalemler": kalemler}, kalan


def tl_cevir(f: dict) -> Cevrim | None:
    """Dövizli belge → TL belgesi; çevrilemiyorsa None (motor öneri üretmez)."""
    oran = gecerli_kur(f)
    t = f["toplamlar"]
    if oran is None or Decimal(t.get("yuvarlama") or "0") != 0:
        return None
    kur = f["kur"]
    temel = {"para_birimi": str(f["para_birimi"]), "kur": oran, "tarih": str(kur.get("tarih") or ""), "doviz_odenecek": Decimal(str(t["odenecek"])),
             "elle": bool(kur.get("elle"))}
    engel, kdv_orani, tev_orani = _geriye_engeli(f)
    if engel is None:
        tl, kalan = _geriye(f, oran, kdv_orani, tev_orani)
        return Cevrim(tl, matrah_farki=_SIFIR, geriye=True, kalan=kalan, **temel)  # type: ignore[arg-type]

    def cevir(deger: object) -> Decimal:
        return _yuvarla(Decimal(str(deger)) * oran)

    vergiler = [{**v, "matrah": str(cevir(v["matrah"])), "tutar": str(cevir(v["tutar"]))} for v in f["vergiler"]]
    vergi = sum((Decimal(v["tutar"]) for v in vergiler), _SIFIR)
    kdv = sum((Decimal(v["tutar"]) for v in vergiler if v["tur_kodu"] == "0015"), _SIFIR)
    odenecek, tevkifat = cevir(t["odenecek"]), cevir(t["tevkifat"])
    matrah = odenecek - vergi + tevkifat  # borç (matrah + vergi) = alacak (ödenecek + tevkifat)
    tevkifatlar = [{**tv, "matrah": str(cevir(tv["matrah"])), "tutar": str(cevir(tv["tutar"]))} for tv in f.get("tevkifatlar") or []]
    fark = tevkifat - sum((Decimal(str(tv["tutar"])) for tv in tevkifatlar), _SIFIR)
    if tevkifatlar and fark and abs(fark) <= KURUS * len(tevkifatlar):  # yalnız kuruş farkı: büyük fark belgenin kendi tutarsızlığıdır, örtülmez
        en_buyuk = max(tevkifatlar, key=lambda tv: Decimal(str(tv["tutar"])))  # kalem kalem çevirmenin kuruş farkı toplamla tutsun
        en_buyuk["tutar"] = str(Decimal(str(en_buyuk["tutar"])) + fark)
    toplamlar = {**t, "mal_hizmet": str(cevir(t["mal_hizmet"])), "iskonto": str(cevir(t["iskonto"])), "ek_ucret": str(cevir(t["ek_ucret"])),
                 "vergiler_haric": str(matrah), "vergi": str(vergi), "kdv": str(kdv), "vergiler_dahil": str(matrah + vergi),
                 "tevkifat": str(tevkifat), "yuvarlama": "0.00", "odenecek": str(odenecek)}
    kalemler = [{**k, "tutar": str(cevir(k["tutar"]))} for k in f["kalemler"]]  # motor yalnız oranlarını kullanır (dağıtım)
    tl = {**f, "para_birimi": "TRY", "toplamlar": toplamlar, "vergiler": vergiler, "tevkifatlar": tevkifatlar, "kalemler": kalemler}
    return Cevrim(tl, matrah_farki=matrah - cevir(t["vergiler_haric"]), engel=engel, **temel)  # type: ignore[arg-type]


def oneri_icin(f: dict, doviz_acik: bool) -> DovizSonucu:
    """Motorun dövizli belge adımı: TL belgesi ve kodlu nedenler; çevrilemezse fatura None (öneri yok, neden doviz_kur_yok / doviz_v1_yok)."""
    cevrim = tl_cevir(f) if doviz_acik else None
    if cevrim is None:
        # 🔴 Dövizli faturanın tutarları TL değildir; kur olmadan kayıt önerilirse döviz tutarı TL gibi deftere girer (sessiz yanlış).
        return DovizSonucu(None, [("doviz_kur_yok" if doviz_acik else "doviz_v1_yok", {"para_birimi": str(f.get("para_birimi"))})])
    ayrinti = {"para_birimi": cevrim.para_birimi, "kur": str(cevrim.kur), "tarih": cevrim.tarih, "doviz_tutar": str(cevrim.doviz_odenecek),
               "tutar": str(cevrim.fatura["toplamlar"]["odenecek"])}  # type: ignore[index]
    nedenler: list[tuple[str, dict[str, object]]] = [("doviz_kur", ayrinti)]
    if cevrim.elle:
        nedenler.append(("doviz_kur_elle", {"para_birimi": cevrim.para_birimi, "kur": str(cevrim.kur), "tarih": cevrim.tarih}))
    if cevrim.geriye:
        nedenler.append(("doviz_geriye", {}))
        if cevrim.kalan != 0:
            nedenler.append(("doviz_kalan", {"tutar": str(cevrim.kalan)}))
    else:
        nedenler.append(("doviz_tutar_tutar", {"engel": str(cevrim.engel)}))
        if cevrim.matrah_farki != 0:
            nedenler.append(("doviz_yuvarlama", {"tutar": str(cevrim.matrah_farki)}))
    return DovizSonucu(cevrim.fatura, nedenler)
