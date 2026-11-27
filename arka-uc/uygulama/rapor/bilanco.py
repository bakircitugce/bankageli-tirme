"""
Bilanço (özet, Tekdüzen) — mükellefin YÜKLÜ mizanından (mukellef_hesaplari yaprak bakiyeleri).

🟠 Neden canlı değil, yüklü mizandan: Bilanço dönem SONU bakiyesidir ve açılış bakiyesi (geçen yıldan devir) gerektirir.
Constat'ın dönem içi kayıtlarından kurulan canlı mizan açılış bakiyesi taşımaz → canlı veriyle bilanço yanıltıcı olur
(gelir tablosunun aksine; o 6xx dönem-akış hesabı olduğu için canlı doğrudur). Bu yüzden bilanço, müşavirin yüklediği
mizanın yaprak bakiyelerinden kurulur — SNAPSHOT: mizanın yüklendiği an itibarıyladır, canlı değildir. Mizan yoksa bilanço
üretilmez (uç mizan_yok döner; sahte bilanço gösterilmez).

Sınıf basamağına göre: 1 Dönen Varlıklar, 2 Duran Varlıklar = AKTİF; 3 Kısa Vadeli YK, 4 Uzun Vadeli YK, 5 Özkaynaklar = PASİF;
6 (dönem sonucu, henüz kapanmadıysa) özkaynağa eklenir. Aktif hesaplar borç-bakiyeli (net = borç_bak − alacak_bak), pasif
alacak-bakiyeli (net = alacak_bak − borç_bak). Denge: Toplam Aktif == Toplam Pasif (+dönem sonucu). Mizan 1-6'da dengeliyse
fark sıfırdır; 7/9 bakiyesi kalmışsa fark görünür (dürüst — uydurulmaz).
"""

from __future__ import annotations

from decimal import Decimal

from .kaynak import SIFIR

AKTIF = (("1", "donen_varliklar"), ("2", "duran_varliklar"))
PASIF = (("3", "kisa_vadeli_yk"), ("4", "uzun_vadeli_yk"), ("5", "ozkaynaklar"))


def _m(d: Decimal) -> str:
    return format(d, "f")


def hesapla(yapraklar: list[dict[str, object]]) -> dict[str, object]:
    """yapraklar: {kod, borc_bakiyesi, alacak_bakiyesi} (mukellef_hesaplari yaprak satırları)."""
    net: dict[str, Decimal] = {}  # sınıf basamağı → Σ(borç_bak − alacak_bak)
    for h in yapraklar:
        kok = str(h["kod"])[:1]
        net[kok] = net.get(kok, SIFIR) + (Decimal(str(h["borc_bakiyesi"])) - Decimal(str(h["alacak_bakiyesi"])))

    aktif: list[dict[str, object]] = []
    toplam_aktif = SIFIR
    for basamak, anahtar in AKTIF:
        tutar = net.get(basamak, SIFIR)
        aktif.append({"anahtar": anahtar, "tutar": _m(tutar)})
        toplam_aktif += tutar

    pasif: list[dict[str, object]] = []
    toplam_pasif = SIFIR
    for basamak, anahtar in PASIF:
        tutar = -net.get(basamak, SIFIR)  # pasif alacak-bakiyeli
        pasif.append({"anahtar": anahtar, "tutar": _m(tutar)})
        toplam_pasif += tutar
    donem = -net.get("6", SIFIR)  # 6xx dönem sonucu (kapanmadıysa): kâr → özkaynağa (+)
    pasif.append({"anahtar": "donem_sonucu", "tutar": _m(donem)})
    toplam_pasif += donem

    fark = toplam_aktif - toplam_pasif
    return {"aktif": aktif, "pasif": pasif, "toplam_aktif": _m(toplam_aktif), "toplam_pasif": _m(toplam_pasif),
            "dengeli": fark == SIFIR, "fark": _m(fark)}
