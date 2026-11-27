"""
Dönem deposu (göç 0010) — mükellefin kapanmış ayı, dönem olayları (kapat / aç: kim, ne zaman, gerekçe) ve dönem sayıları.
Çift emniyet: yalıtım politikası VE her sorguda açık buro_id (K-13).
🔴 Kayıt yazılırken kapanmış ay paylaşımlı kilitle okunur (kilitle=True → FOR SHARE); kapatma ve açma aynı satırı günceller
(özel kilit). "Ayı kapat" ile "kaydı onayla" aynı anda gelirse biri ötekini bekler: kapanan aya sessizce kayıt düşmez.
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

import psycopg
from psycopg.rows import dict_row


def kapanmis_ay(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kilitle: bool = False) -> date | None:
    satir = bag.execute("SELECT kapanmis_ay FROM mukellefler WHERE buro_id = %s AND id = %s" + (" FOR SHARE" if kilitle else ""),
                        (str(buro_id), str(mukellef_id))).fetchone()
    return satir[0] if satir else None


def ay_degistir(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, islem: str, onceki: date | None, yeni: date | None, kim: str,
                gerekce: str = "") -> bool:
    """Kapanmış ayı yalnız beklenen eski değerdeyse değiştirir (yarışta ikinci istek False alır) ve olayı yazar."""
    satir = bag.execute("UPDATE mukellefler SET kapanmis_ay = %s, guncellendi = now() WHERE buro_id = %s AND id = %s AND kapanmis_ay IS NOT DISTINCT FROM %s "
                        "RETURNING id", (yeni, str(buro_id), str(mukellef_id), onceki)).fetchone()
    if satir is None:
        return False
    bag.execute("INSERT INTO donem_olaylari (buro_id, mukellef_id, islem, onceki_ay, yeni_ay, kim, gerekce) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (str(buro_id), str(mukellef_id), islem, onceki, yeni, kim, gerekce))
    return True


def olaylar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, sinir: int = 10) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT islem, onceki_ay, yeni_ay, kim, gerekce, zaman FROM donem_olaylari WHERE buro_id = %s AND mukellef_id = %s "
                             "ORDER BY zaman DESC LIMIT %s", (str(buro_id), str(mukellef_id), sinir)).fetchall()


def bekleyen_sayisi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, ay: date | None) -> int:
    """Belge tarihi `ay` ve öncesine düşen, onay bekleyen öneri sayısı (kapanan aya düşen iş: tarihi insan seçecek)."""
    if ay is None:
        return 0
    satir = bag.execute("SELECT count(*) FROM kayit_onerileri o JOIN belgeler b ON b.id = o.belge_id WHERE o.buro_id = %s AND o.mukellef_id = %s "
                        "AND o.durum = 'bekliyor' AND b.tarih < (%s::date + interval '1 month')", (str(buro_id), str(mukellef_id), ay)).fetchone()
    return int(satir[0]) if satir else 0


def sayilar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, int]:
    """Ölçüm (kural 22): ters kayıt sayısı ve KDV düzeltmesi işaretli ters kayıt sayısı."""
    satir = bag.execute("SELECT count(*) FILTER (WHERE tur = 'ters'), count(*) FILTER (WHERE tur = 'ters' AND kdv_duzeltmesi) FROM kayitlar "
                        "WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()
    return {"ters_kayit": int(satir[0]) if satir else 0, "kdv_duzeltmesi": int(satir[1]) if satir else 0}
