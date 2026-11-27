"""
Genel arama deposu (T-55; K-86) — yalnız okur, her grupta en çok SINIR satır:
  mükellef: unvan içinde geçen (katlanmış) ya da VKN / TCKN ile başlayan;
  fatura: e-fatura / e-arşiv — numara ya da karşı tarafın unvanı içinde geçen, karşı tarafın VKN'si ile başlayan; yeniden eskiye; önerisi
    varsa kimliği ve durumu (ekran onay bekleyeni onay ekranında açar);
  hesap: mükellefin hesap planında kodu ile başlayan ya da adı içinde geçen; koda göre.
Çift emniyet: yalıtım politikası VE her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from .metin import basinda, icinde, katlama_sql

SINIR = 5


def mukellefler(bag: psycopg.Connection, buro_id: UUID, aranan: str) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            f"SELECT id, unvan, vkn FROM mukellefler WHERE buro_id = %s AND ({katlama_sql('unvan')} LIKE %s OR vkn LIKE %s) "
            "ORDER BY unvan LIMIT %s", (str(buro_id), icinde(aranan), basinda(aranan), SINIR)).fetchall()


def faturalar(bag: psycopg.Connection, buro_id: UUID, aranan: str) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            "SELECT b.id, b.mukellef_id, m.unvan AS mukellef, b.numara, b.tarih, b.karsi_taraf_unvan AS karsi_taraf, b.odenecek, b.para_birimi, "
            "b.yon, b.tur, o.id AS oneri_id, o.durum AS oneri_durumu FROM belgeler b JOIN mukellefler m ON m.id = b.mukellef_id "
            "LEFT JOIN kayit_onerileri o ON o.belge_id = b.id "
            f"WHERE b.buro_id = %s AND b.tur IN ('efatura', 'earsiv') AND ({katlama_sql('b.numara')} LIKE %s "
            f"OR {katlama_sql('b.karsi_taraf_unvan')} LIKE %s OR b.karsi_taraf_kimlik LIKE %s) ORDER BY b.tarih DESC, b.numara DESC LIMIT %s",
            (str(buro_id), icinde(aranan), icinde(aranan), basinda(aranan), SINIR)).fetchall()


def hesaplar(bag: psycopg.Connection, buro_id: UUID, aranan: str) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            "SELECT h.mukellef_id, m.unvan AS mukellef, h.kod, h.ad FROM mukellef_hesaplari h JOIN mukellefler m ON m.id = h.mukellef_id "
            f"WHERE h.buro_id = %s AND (h.kod LIKE %s OR {katlama_sql('h.ad')} LIKE %s) ORDER BY h.kod, m.unvan LIMIT %s",
            (str(buro_id), basinda(aranan), icinde(aranan), SINIR)).fetchall()
