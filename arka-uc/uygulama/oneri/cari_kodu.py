"""
Yeni cari kodu (T-6'da plan_secici.py'deydi; T-25, K-35'te ayrıldı ve düzeltildi) — planda bulunamayan karşı taraf için mükellefin
düzeniyle kod üretir. İki düzen: harf grubu (120.01 = A, 120.02 = B …: adın ilk harfinin grubunda sıradaki kod; grup yoksa düzene
göre yeni grup) ve düz sıra (cariler doğrudan kökün ya da bir ara grubun altında: aynı üst hesabın altında sıradaki kod).

🔴 Sıradaki numara yalnız plandan hesaplanmaz. Plan dışında bilinen kodlar da doludur (`dolu`: onaylanmış eşlemeler, onay bekleyen
öneriler, geçmiş defter); yoksa iki farklı yeni cari aynı kodu alır ve kayıtları muhasebe programında tek cariye yazılır — bunu
hiçbir toplam kontrolü yakalamaz. Boşluklar yeniden kullanılmaz: boş görünen numara, mizanda olmayan eski bir cariye ait olabilir.
🔴 Eskiden düz düzende kod hep kökün altına yazılıyordu: cariler 120.01.001 … iken yeni cari 120.004 çıkıyordu (yanlış basamak).
🔴 T-45 (K-80): mizan yokken eskiden her yeni cariye kökün kendisi (120 / 320) öneriliyordu; ikinci firma onayda "kod başka firmaya
verilmiş" (409) hatasına düşüyordu (Tuğçe'nin kabul denemesi, 23.11). Artık bilinen kodların üstünden sıralı kod verilir
(mizansiz_cari_kodu) ve öneride "mizan yok, kod programda dolu olabilir" uyarısı çıkar (kod_belirsizligi → mizan_yok).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Mapping
from datetime import date
from typing import TYPE_CHECKING

from .metin import ilk_harf

if TYPE_CHECKING:
    from .plan_secici import Hesap, Plan

# K-35: mizan bundan eskiyse sonradan programda açılan cariler bilinmez, önerilen yeni kod dolu olabilir. Bir aylık dönem + birkaç gün pay.
MIZAN_ESKI_GUN = 35
# T-45: mizan yokken ve hiç bilinen kod yokken carilerin açıldığı ara grup (en yaygın düzen: 120.01.001, 320.01.001).
VARSAYILAN_ARA_GRUP = "01"
# Harf grubu sırası: Türk alfabesi + yabancı unvanlar için Q, W, X; Ğ yok (hiçbir unvan Ğ ile başlamaz). Gerçek bir büro planı
# (A=01 B=02 D=05 … H=09 İ=11 … S=22 U=25 Y=30) tam bu sırayla numaralanmış: H=09 Ğ'nin olmadığını, S=22 Q'nun olduğunu gösterir.
ALFABE = "ABCÇDEFGHIİJKLMNOÖPQRSŞTUÜVWXYZ"


def _genislik(yapraklar: list[Hesap], varsayilan: int = 3) -> int:
    parcalar = [h.son_parca for h in yapraklar if h.son_parca.isdigit()]
    return Counter(len(p) for p in parcalar).most_common(1)[0][0] if parcalar else varsayilan


def _ust(kod: str) -> str:
    return kod.rsplit(".", 1)[0]


def _bos_kod(ust: str, yapraklar: list[Hesap], dolu: Mapping[str, str], varsayilan: int = 3) -> str:
    """`ust` altında sıradaki kod: plandaki ve plan dışında bilinen kodların en büyük numarası + 1."""
    bilinen = [k.rsplit(".", 1)[1] for k in dolu if "." in k and _ust(k) == ust and k.rsplit(".", 1)[1].isdigit()]
    plandaki = [h.son_parca for h in yapraklar if h.son_parca.isdigit()]
    genislik = _genislik(yapraklar, Counter(len(p) for p in bilinen).most_common(1)[0][0] if bilinen else varsayilan)
    return f"{ust}.{str(max((int(p) for p in (*plandaki, *bilinen)), default=0) + 1).zfill(genislik)}"


def _harf_gruplari(gruplar: list[Hesap]) -> list[tuple[str, int]]:
    """Tek harfli, sayı kodlu gruplar: (harf, numara). "120.99 DİĞER ALICILAR" gibi toplu gruplar dışarıda kalır."""
    return [(g.ad.strip().upper(), int(g.son_parca)) for g in gruplar
            if g.son_parca.isdigit() and len(g.ad.strip()) == 1 and g.ad.strip().upper() in ALFABE]


def _onerilmis_gruplar(kok: str, gruplar: list[Hesap], dolu: Mapping[str, str]) -> dict[str, str]:
    """Planda olmayan ama bilinen kodların (ör. onay bekleyen yeni cari) ima ettiği gruplar: grup kodu → carinin ilk harfi."""
    plandaki = {g.kod for g in gruplar}
    sonuc: dict[str, str] = {}
    for kod, ad in sorted(dolu.items()):
        grup = _ust(kod) if kod.count(".") >= 2 and kod.startswith(kok + ".") else ""
        if grup and grup not in plandaki and _ust(grup) == kok and grup.rsplit(".", 1)[1].isdigit():
            sonuc.setdefault(grup, ilk_harf(ad))
    return sonuc


def _yeni_grup_numarasi(gruplar: list[Hesap], harf: str, genislik: int, onerilmis: Collection[int] = ()) -> str:
    """
    Eksik harf grubuna numara. Harf grupları 1..n diye sıksa düzen sıra numarasıdır: sıradaki verilir. Aralıklıysa düzen
    alfabe konumudur (A=01, B=02, D=05 …): alfabede en yakın komşu harfin numarasından sayılır (N=16 → P=19, N=16 → M=15).
    O numara doluysa ya da komşuyu aşıyorsa önceki harften sonraki ilk boş numara (önce iki komşunun arası gelir); genişlik
    dolduysa sıradaki (genişlik büyür, kod gözle görülür). 🔴 Eskiden hep "en büyük + 1" idi: "120.99 DİĞER" grubu olan
    gerçek bir planda yeni grup 120.100 çıktı. `onerilmis`: başka harfler için önerilmiş, henüz planda olmayan grup numaraları (dolu).
    """
    harfliler = sorted(_harf_gruplari(gruplar), key=lambda c: c[1])
    dolu = {int(g.son_parca) for g in gruplar if g.son_parca.isdigit()} | set(onerilmis)
    siradaki = str(max(dolu, default=0) + 1).zfill(genislik)
    sik = [n for _, n in harfliler] == list(range(1, len(harfliler) + 1))
    if not harfliler or sik or len(harf) != 1 or harf not in ALFABE:
        return siradaki
    sira = ALFABE.index(harf)
    onceki = max(((h, n) for h, n in harfliler if ALFABE.index(h) < sira), key=lambda c: ALFABE.index(c[0]), default=None)
    sonraki = min(((h, n) for h, n in harfliler if ALFABE.index(h) > sira), key=lambda c: ALFABE.index(c[0]), default=None)
    alt, ust = (onceki[1] if onceki else 0), (sonraki[1] if sonraki else 10**genislik)
    komsular = sorted((k for k in (onceki, sonraki) if k is not None), key=lambda k: abs(ALFABE.index(k[0]) - sira))  # eşitse önceki
    for n in [n + sira - ALFABE.index(h) for h, n in komsular]:
        if alt < n < ust and n not in dolu:
            return str(n).zfill(genislik)
    for n in range(alt + 1, 10**genislik):
        if n not in dolu:
            return str(n).zfill(genislik)
    return siradaki


def yeni_cari_kodu(plan: Plan, kok: str, ad: str, dolu: Mapping[str, str] | None = None) -> tuple[str, bool]:
    """Mükellefin düzeniyle yeni cari kodu; (kod, grup_yeni). `dolu`: plan dışında bilinen cari kodları (kod → ad)."""
    dolu = dolu or {}
    gruplama = str(((plan.cozum.get("cari_gruplama") or {}).get(kok) or {}).get("gruplama", ""))  # type: ignore[union-attr]
    gruplar = plan.altindakiler(kok)
    if gruplama == "harf":
        harf = ilk_harf(ad)
        grup = next((g for g in gruplar if g.ad.strip().upper() == harf), None)
        if grup is not None:
            return _bos_kod(grup.kod, plan.altindakiler(grup.kod), dolu), False
        onerilmis = _onerilmis_gruplar(kok, gruplar, dolu)
        grup_kodu = next((g for g, h in onerilmis.items() if h == harf), None)  # aynı harfin önerilmiş yeni grubu varsa oraya
        if grup_kodu is None:
            numaralar = {int(g.rsplit(".", 1)[1]) for g in onerilmis}
            grup_kodu = f"{kok}.{_yeni_grup_numarasi(gruplar, harf, _genislik(gruplar, 2), numaralar)}"
        return _bos_kod(grup_kodu, [], dolu, _genislik(plan.yapraklar_altinda(kok))), True
    yapraklar = plan.yapraklar_altinda(kok) or gruplar
    ust = Counter(_ust(h.kod) for h in yapraklar).most_common(1)[0][0] if yapraklar else kok  # carilerin durduğu üst hesap
    return _bos_kod(ust, [h for h in yapraklar if _ust(h.kod) == ust], dolu), False


def mizansiz_cari_kodu(kok: str, dolu: Mapping[str, str]) -> str:
    """Mizan (ya da plandaki kök) yokken yeni cari kodu (T-45): bilinen kodların (onaylanmış eşlemeler, onay bekleyen öneriler, geçmiş
    defter, banka kararları) en kalabalık üst hesabının altında sıradaki kod; hiç bilinen kod yoksa `{kok}.01.001`. Kökün kendisi
    (eski hatalı onaylardan kalan "120") sayılmaz. Kod mükellefin planıyla karşılaştırılamaz: öneride uyarı çıkar (kod_belirsizligi)."""
    altlar = sorted(k for k in dolu if k.startswith(kok + "."))
    ust = Counter(_ust(k) for k in altlar).most_common(1)[0][0] if altlar else f"{kok}.{VARSAYILAN_ARA_GRUP}"
    return _bos_kod(ust, [], dolu)


def kod_belirsizligi(plan: Plan | None, bugun: date) -> dict[str, object] | None:
    """Önerilen yeni cari kodu programda dolu olabilir mi (K-35)? Mizan hiç yoksa (T-45), yalnız bakiyesi olan hesapları taşıyorsa
    (iki yoldan toplam tutmuyor) ya da eskiyse evet: {"neden": "mizan_yok"} / {"neden": "mizan_eksik"} / {"neden": "mizan_eski",
    "gun": n}; değilse None."""
    if plan is None:
        return {"neden": "mizan_yok"}
    toplamlar = plan.cozum.get("toplamlar")
    if isinstance(toplamlar, Mapping) and (toplamlar.get("yollar_tutarli") is False or toplamlar.get("yalniz_bakiyeli") is True):
        return {"neden": "mizan_eksik"}
    gun = (bugun - plan.yuklendi).days if plan.yuklendi is not None else 0
    return {"neden": "mizan_eski", "gun": gun} if gun > MIZAN_ESKI_GUN else None
