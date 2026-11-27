"""
Tevkifatlı faturanın kayıt kararı (T-26; K-36 alış, K-46 satış) — tevkifat tablosundan (tevkifat.py) hangi hesaba ne yazılacağı. Motor
satırları yazar; burası yalnız karar verir (saf: plan ve belge alır, hesap ve tutar döner).

Alış (büronun defterindeki 19 fişin kalıbı): matrah tevkifat koduna özel hesaba (kural yoksa; tevkifatlı kalemler), indirilecek KDV iki
satır — tevkif edilmeyen kısım olağan 191'e, tevkif edilen kısım "sorumlu sıfatıyla" 191'e —, 360'ta tevkifat oranının kırılımı, cari
ödenecek tutar. Satış (müşavirin fişi ve mizandaki oranlar): alıcı ödenecek tutar, satış tevkifat oranının satış kırılımına, hesaplanan KDV
(tevkifata konu KDV − tevkifat) oranın hesaplanan KDV kırılımına, izleme çifti 136 borç / 392 alacak (tevkif edilen KDV).
Tabloda karşılığı olmayan parça uydurulmaz (K-36 c): motor o parçayı bugünkü gibi yazar, `tevkifat_tablo_yok` nedeni eksikleri sayar.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from .model import dagit
from .plan_secici import Secim
from .tevkifat import Kayit, TevkifatTablosu

_SIFIR = Decimal("0.00")


def _secim(k: Kayit) -> Secim:
    return Secim(k.hesap.kod, k.hesap.ad, "eslesti")


def _oran(deger: object) -> Decimal | None:
    return Decimal(str(deger)) if deger not in (None, "") else None


def tevkifatli_kalemler(f: dict) -> frozenset[int] | None:
    """Kalem düzeyinde tevkifat bilgisi olan kalemler; hiçbir kalemde bilgi yoksa None (bütün belge tevkifatlı sayılır)."""
    secilen = frozenset(i for i, k in enumerate(f["kalemler"]) if (o := _oran(k.get("tevkifat_orani"))) is not None and o > 0)
    return secilen or None


def tevkifat_kdv_orani(f: dict, kalemler: frozenset[int] | None) -> Decimal | None:
    """Tevkif edilen KDV'nin KDV oranı: tevkifatlı kalemlerin ortak oranı; kalem bilgisi yoksa belgenin tek KDV oranı; belirsizse None."""
    if kalemler is not None:
        oranlar = {o for i in kalemler if (o := _oran(f["kalemler"][i].get("kdv_orani"))) is not None}
    else:
        oranlar = {o for v in f["vergiler"] if v["tur_kodu"] == "0015" and Decimal(v["tutar"]) != 0 and (o := _oran(v.get("oran"))) is not None}
    return oranlar.pop() if len(oranlar) == 1 else None


@dataclass
class Karar:
    tevkif_edilen: Decimal
    kdv_orani: Decimal | None  # tevkif edilen KDV'nin KDV oranı
    kalemler: frozenset[int] | None  # tevkifatlı kalemler (None: hepsi)
    nedenler: list[tuple[str, dict[str, object]]] = field(default_factory=list)


@dataclass
class AlisKarari(Karar):
    kesintiler: list[tuple[Secim, Decimal]] = field(default_factory=list)  # 360; boşsa motor bugünkü yolla yazar
    sorumlu: Secim | None = None  # tevkif edilen KDV'nin 191 hesabı; yoksa KDV tek satır
    matrah: Secim | None = None  # tevkifatlı kalemlerin hesabı (tevkifat kodundan); yoksa olağan sıra


@dataclass
class SatisKarari(Karar):
    satis: Secim | None = None  # tevkifatlı satışın 600 kırılımı
    hesaplanan: Secim | None = None  # tevkifata konu KDV − tevkifat
    tevkifata_konu_kdv: Decimal = _SIFIR
    izleme: tuple[Secim, Secim] | None = None  # (136 borç, 392 alacak)


def _ortak(f: dict, tablo: TevkifatTablosu) -> tuple[Decimal, list[dict], frozenset[int] | None, Decimal | None, list[int]] | None:
    tevkifat = Decimal(f["toplamlar"]["tevkifat"])
    if tevkifat <= 0:
        return None
    tevkifatlar = list(f.get("tevkifatlar") or [])
    kalemler = tevkifatli_kalemler(f)
    oranlar = [int(o) for tv in tevkifatlar if (o := _oran(tv.get("oran"))) is not None]
    return tevkifat, tevkifatlar, kalemler, tevkifat_kdv_orani(f, kalemler), oranlar


def alis(f: dict, tablo: TevkifatTablosu) -> AlisKarari | None:
    """Tevkifatlı alış faturasının kararı; tevkifatsız belgede None."""
    ortak = _ortak(f, tablo)
    if ortak is None:
        return None
    tevkifat, tevkifatlar, kalemler, kdv_orani, oranlar = ortak
    karar = AlisKarari(tevkifat, kdv_orani, kalemler)
    eksik: list[str] = []
    kesintiler = [(tablo.kesinti[int(o)], Decimal(tv["tutar"])) for tv in tevkifatlar if (o := _oran(tv.get("oran"))) is not None and int(o) in tablo.kesinti]
    if tevkifatlar and len(kesintiler) == len(tevkifatlar) and sum((t for _, t in kesintiler), _SIFIR) == tevkifat:
        karar.kesintiler = [(_secim(k), t) for k, t in kesintiler]
    else:
        eksik.append("kesinti")
    if kdv_orani is None:
        eksik.append("kdv_orani")
    elif int(kdv_orani) in tablo.sorumlu:
        karar.sorumlu = _secim(tablo.sorumlu[int(kdv_orani)])
    else:
        eksik.append("sorumlu")
    kodlar = {str(tv.get("kod")) for tv in tevkifatlar}
    if len(kodlar) == 1 and (kod := next(iter(kodlar))) in tablo.matrah:
        karar.matrah = _secim(tablo.matrah[kod])
        karar.nedenler.append(("tevkifat_matrah", {"hesap": karar.matrah.kod, "ad": karar.matrah.ad, "kod": kod}))
    kullanilan = [k for k, _ in kesintiler] + ([tablo.sorumlu[int(kdv_orani)]] if karar.sorumlu and kdv_orani else [])
    _nedenler(karar, eksik, oranlar, kodlar, kullanilan, [tablo.matrah[next(iter(kodlar))]] if karar.matrah is not None else [])
    return karar


def satis(f: dict, tablo: TevkifatTablosu) -> SatisKarari | None:
    """Tevkifatlı satış faturasının kararı; tevkifatsız belgede None. Tek tevkifat oranlı belgede uygulanır; birden çok oran insana."""
    ortak = _ortak(f, tablo)
    if ortak is None:
        return None
    tevkifat, tevkifatlar, kalemler, kdv_orani, oranlar = ortak
    karar = SatisKarari(tevkifat, kdv_orani, kalemler, tevkifata_konu_kdv=sum((Decimal(tv["matrah"]) for tv in tevkifatlar), _SIFIR))
    eksik: list[str] = []
    oran = oranlar[0] if len(set(oranlar)) == 1 else None
    kayitlar: list[Kayit] = []
    if oran is None or kdv_orani is None or karar.tevkifata_konu_kdv < tevkifat:
        eksik.append("oran")
    else:
        for rol, sozluk in (("satis", tablo.satis), ("hesaplanan", tablo.hesaplanan)):
            if oran in sozluk:
                setattr(karar, rol, _secim(sozluk[oran]))
                kayitlar.append(sozluk[oran])
            else:
                eksik.append(rol)
    if tablo.izleme_alacak is not None and tablo.izleme_borc is not None:
        karar.izleme = (_secim(tablo.izleme_alacak), _secim(tablo.izleme_borc))
        kayitlar += [tablo.izleme_alacak, tablo.izleme_borc]
    else:
        eksik.append("izleme")
    _nedenler(karar, eksik, oranlar, {str(tv.get("kod")) for tv in tevkifatlar}, kayitlar)
    return karar


def _nedenler(karar: Karar, eksik: list[str], oranlar: list[int], kodlar: set[str], kayitlar: list[Kayit], ek: list[Kayit] | None = None) -> None:
    ayrinti: dict[str, object] = {"oran": "/".join(f"{o // 10}/10" for o in sorted(set(oranlar))) or "?", "kod": ",".join(sorted(kodlar))}
    if eksik:
        karar.nedenler.append(("tevkifat_tablo_yok", {**ayrinti, "eksik": ",".join(eksik)}))
    else:
        karar.nedenler.append(("tevkifat_tablo", ayrinti))
    if any(k.ikili for k in kayitlar):
        karar.nedenler.append(("tevkifat_ikili", {"hesap": ",".join(sorted({k.hesap.kod for k in kayitlar if k.ikili}))}))
    for kaynak, kod in (("onay", "tevkifat_onaydan"), ("defter", "tevkifat_defterden")):  # T-26 b: öğrenilen hesabın kaynağı (ad değil)
        hesaplar = sorted({k.hesap.kod for k in [*kayitlar, *(ek or [])] if k.kaynak == kaynak})
        if hesaplar:
            karar.nedenler.append((kod, {"hesap": ",".join(hesaplar)}))


def kalem_paylari(f: dict, tutar: Decimal, kalemler: frozenset[int] | None, secilen_kdv: Decimal | None = None) -> tuple[Decimal, Decimal]:
    """Tutarın (tevkifatlı, tevkifatsız) payları kalem tutarlarına oranla; kalem bilgisi yoksa hepsi tevkifatlı. secilen_kdv verilirse
    yalnız o KDV oranlı kalemler sayılır (satışta oran oran dağıtım)."""
    if kalemler is None:
        return tutar, _SIFIR
    tev = diger = _SIFIR
    for i, k in enumerate(f["kalemler"]):
        if secilen_kdv is not None and _oran(k.get("kdv_orani")) != secilen_kdv:
            continue
        if i in kalemler:
            tev += Decimal(k["tutar"])
        else:
            diger += Decimal(k["tutar"])
    if tev + diger == 0:
        return tutar, _SIFIR
    paylar = dagit(tutar, [tev, diger])
    return paylar[0], paylar[1]
