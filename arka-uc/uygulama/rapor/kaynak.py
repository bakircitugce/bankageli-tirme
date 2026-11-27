"""
Defter görünümlerinin kaynağı (T-19, K-23) — mükellefin ONAYLANMIŞ kayıtları (olağan ve ters; T-17), fiş tarihine göre. Fiş tarihi olmayan
(T-17 öncesi onaylanmış) kayıt deftere tarihsiz giremez: sayılır, gösterilmez. Ters çevrilmiş asıl kayıt da defterde kalır (ters kaydı onu
sıfırlar) — gerçek yevmiye defteri gibi. Tutarlar Decimal (kural 5).

İkinci yol (kural 5, T-19 "tutarlar iki bağımsız yoldan"): aynı dönemin borç ve alacak toplamı veritabanında ayrıca (jsonb satırları SQL ile)
toplanır; görünümlerin Python'da kurduğu toplam bununla kuruşu kuruşuna tutmazsa rapor verilmez (api.py).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

SIFIR = Decimal("0.00")


@dataclass(frozen=True)
class FisSatiri:
    hesap_kodu: str
    hesap_adi: str
    borc: Decimal
    alacak: Decimal
    aciklama: str


@dataclass(frozen=True)
class Fis:
    kayit_id: str
    fis_tarihi: date
    olusturuldu: datetime
    tur: str  # olagan · ters
    durum: str  # gecerli · ters_cevrildi
    belge_turu: str  # efatura · earsiv · z_raporu
    yon: str  # gelen · giden
    numara: str
    karsi_taraf: str
    satirlar: tuple[FisSatiri, ...]

    @property
    def borc(self) -> Decimal:
        return sum((s.borc for s in self.satirlar), SIFIR)

    @property
    def alacak(self) -> Decimal:
        return sum((s.alacak for s in self.satirlar), SIFIR)


_KOSUL = "k.buro_id = %s AND k.mukellef_id = %s AND k.fis_tarihi IS NOT NULL"


def _donem(bas: date | None, bit: date | None) -> tuple[str, list[object]]:
    kosul, deger = "", []  # type: ignore[var-annotated]
    if bas is not None:
        kosul += " AND k.fis_tarihi >= %s"
        deger.append(bas)
    if bit is not None:
        kosul += " AND k.fis_tarihi <= %s"
        deger.append(bit)
    return kosul, deger


def fisler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, bas: date | None, bit: date | None) -> list[Fis]:
    """Dönemin fişleri; fiş tarihi, sonra oluşturma sırasıyla (yevmiye madde sırası)."""
    kosul, deger = _donem(bas, bit)
    with bag.cursor(row_factory=dict_row) as imlec:
        satirlar = imlec.execute(
            "SELECT k.id, k.fis_tarihi, k.olusturuldu, k.tur, k.durum, k.satirlar, b.tur AS belge_turu, b.yon, b.numara, b.karsi_taraf_unvan "
            f"FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id WHERE {_KOSUL}{kosul} ORDER BY k.fis_tarihi, k.olusturuldu, k.id",
            [str(buro_id), str(mukellef_id), *deger]).fetchall()
    return [Fis(str(s["id"]), s["fis_tarihi"], s["olusturuldu"], str(s["tur"]), str(s["durum"]), str(s["belge_turu"]), str(s["yon"]),
                str(s["numara"]), str(s["karsi_taraf_unvan"]),
                tuple(FisSatiri(str(x["hesap_kodu"]), str(x.get("hesap_adi") or ""), Decimal(str(x["borc"])), Decimal(str(x["alacak"])),
                                str(x.get("aciklama") or "")) for x in s["satirlar"])) for s in satirlar]


def sql_toplamlari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, bas: date | None, bit: date | None,
                   hesap: str | None = None) -> tuple[Decimal, Decimal]:
    """İkinci yol: dönemin (istenirse bir hesabın ve alt hesaplarının) borç ve alacak toplamı, satırlar veritabanında açılarak."""
    kosul, deger = _donem(bas, bit)
    if hesap:
        kosul += " AND (l->>'hesap_kodu' = %s OR l->>'hesap_kodu' LIKE %s)"
        deger += [hesap, f"{hesap}.%"]
    satir = bag.execute(
        "SELECT coalesce(sum((l->>'borc')::numeric), 0), coalesce(sum((l->>'alacak')::numeric), 0) "
        f"FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id, jsonb_array_elements(k.satirlar) l WHERE {_KOSUL}{kosul}",
        [str(buro_id), str(mukellef_id), *deger]).fetchone()
    assert satir is not None
    return Decimal(satir[0]).quantize(SIFIR), Decimal(satir[1]).quantize(SIFIR)


def tarihsiz_sayisi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> int:
    satir = bag.execute("SELECT count(*) FROM kayitlar WHERE buro_id = %s AND mukellef_id = %s AND fis_tarihi IS NULL",
                        (str(buro_id), str(mukellef_id))).fetchone()
    return int(satir[0]) if satir else 0


def hesap_adlari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, str]:
    """Mükellefin hesap planındaki adlar (mizandan, T-3): üst hesapların adı buradan gelir."""
    return {str(k): str(a) for k, a in bag.execute("SELECT kod, ad FROM mukellef_hesaplari WHERE buro_id = %s AND mukellef_id = %s",
                                                     (str(buro_id), str(mukellef_id))).fetchall()}
