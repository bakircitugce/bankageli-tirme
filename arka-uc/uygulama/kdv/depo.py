"""
KDV durumu deposu (T-30 ilk kısım; K-50) — yalnız okur. Onaylanan kayıtlar KDV dönemine göre: olağan ve ters, ters çevrilen asıl da (ters
kaydı onu sıfırlar); KDV dönemi boş kayıt (T-17 öncesi onaylanmış ya da KDV düzeltmesi bekleyen ters kayıt) hiçbir aya girmez. İkinci yol
(kural 5): aynı ayın toplamları SQL ile jsonb satırlardan. Ayrıca onay bekleyen belge sayısı ve mizandaki 190 (devreden KDV) bakiyesi ile
mizanın bitiş tarihi. Çift emniyet: yalıtım politikası VE her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row


def mukellefler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID | None) -> list[dict[str, object]]:
    kosul, deger = ("buro_id = %s", [str(buro_id)]) if mukellef_id is None else ("buro_id = %s AND id = %s", [str(buro_id), str(mukellef_id)])
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT id, unvan, kapanmis_ay FROM mukellefler WHERE {kosul} ORDER BY unvan", deger).fetchall()


def kayitlar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, bit: date) -> list[tuple[date, list[dict[str, object]]]]:
    """KDV dönemi verilen aya (dahil) kadar olan onaylı kayıtlar: (KDV dönemi, satırlar)."""
    satirlar = bag.execute("SELECT kdv_donemi, satirlar FROM kayitlar WHERE buro_id = %s AND mukellef_id = %s AND kdv_donemi IS NOT NULL "
                           "AND kdv_donemi <= %s ORDER BY kdv_donemi, olusturuldu", (str(buro_id), str(mukellef_id), bit)).fetchall()
    return [(d, list(s)) for d, s in satirlar]


def sql_toplamlari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, ay: date, kesinti: frozenset[str]) -> tuple[Decimal, Decimal, Decimal]:
    """İkinci yol: ayın hesaplanan (391), bütün 191 (sorumlu dahil) ve 2 No'lu (360 kesinti) toplamları, veritabanında."""
    satir = bag.execute(
        "SELECT coalesce(sum((s->>'alacak')::numeric - (s->>'borc')::numeric) FILTER (WHERE left(s->>'hesap_kodu', 3) = '391'), 0), "
        "coalesce(sum((s->>'borc')::numeric - (s->>'alacak')::numeric) FILTER (WHERE left(s->>'hesap_kodu', 3) = '191'), 0), "
        "coalesce(sum((s->>'alacak')::numeric - (s->>'borc')::numeric) FILTER (WHERE s->>'hesap_kodu' = ANY(%s)), 0) "
        "FROM kayitlar k CROSS JOIN LATERAL jsonb_array_elements(k.satirlar) s WHERE k.buro_id = %s AND k.mukellef_id = %s AND k.kdv_donemi = %s",
        (sorted(kesinti), str(buro_id), str(mukellef_id), ay)).fetchone()
    assert satir is not None
    return Decimal(satir[0]), Decimal(satir[1]), Decimal(satir[2])


def bekleyen(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, bit: date) -> int:
    """Belge tarihi ayın sonuna kadar olan, kaydı henüz yazılmamış belgeler (onay bekleyen ya da önerisi çıkmayan): rakam eksik olabilir."""
    satir = bag.execute("SELECT count(*) FROM kayit_onerileri o JOIN belgeler b ON b.id = o.belge_id WHERE o.buro_id = %s AND o.mukellef_id = %s "
                        "AND o.durum IN ('bekliyor', 'uygulanamaz') AND b.tarih <= %s", (str(buro_id), str(mukellef_id), bit)).fetchone()
    return int(satir[0]) if satir else 0


def mizan_190(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> tuple[date | None, Decimal]:
    """Mizanın bitiş tarihi ve 190 (devreden KDV) borç bakiyesi; mizanda 190 yoksa bakiye sıfır. Mizan yoksa (None, 0)."""
    duzen = bag.execute("SELECT bitis FROM mukellef_duzenleri WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()
    if duzen is None:
        return None, Decimal("0.00")
    satir = bag.execute("SELECT borc_bakiyesi - alacak_bakiyesi FROM mukellef_hesaplari WHERE buro_id = %s AND mukellef_id = %s AND kod = '190'",
                        (str(buro_id), str(mukellef_id))).fetchone()
    return duzen[0], Decimal(satir[0]) if satir else Decimal("0.00")
