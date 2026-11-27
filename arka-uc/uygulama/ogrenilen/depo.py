"""
Öğrenilenler ekranının sorguları (T-35 deneme). Çift emniyet: yalıtım politikası VE her sorguda açık buro_id (K-13). Cari eşlemesi
müşavirin onay kararlarından yazılır (onay/karar.py, göç 0006); karşı tarafın adı o karşı tarafın en son belgesinden okunur (eşleme
tablosu yalnız kimliği tutar). KDV dışı vergi türünün adı da faturadan: türün geçtiği en son belgedeki ad (öğrenme tablosu yalnız
kodu tutar).
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from psycopg.rows import dict_row


def cari_eslesmeleri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    """Karşı taraf (kimlik, en son belgedeki adı) → cari (kök, kod, ad), kaynak (onay · duzeltme), son güncelleme; kök ve koda göre."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            "SELECT c.karsi_taraf_kimlik, c.kok, c.hesap_kodu, c.hesap_adi, c.kaynak, c.guncellendi, "
            "(SELECT b.karsi_taraf_unvan FROM belgeler b WHERE b.buro_id = c.buro_id AND b.mukellef_id = c.mukellef_id "
            "AND b.karsi_taraf_kimlik = c.karsi_taraf_kimlik ORDER BY b.tarih DESC, b.id LIMIT 1) AS karsi_taraf_unvan "
            "FROM cari_eslesmeleri c WHERE c.buro_id = %s AND c.mukellef_id = %s ORDER BY c.kok, c.hesap_kodu, c.karsi_taraf_kimlik",
            (str(buro_id), str(mukellef_id))).fetchall()


def vergi_adlari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kodlar: list[str]) -> dict[str, str]:
    """Vergi türü kodu → türün geçtiği en son faturadaki adı (adı boş olan atlanır); yalnız verilen kodlar."""
    if not kodlar:
        return {}
    satirlar = bag.execute(
        "SELECT DISTINCT ON (v->>'tur_kodu') v->>'tur_kodu', v->>'ad' FROM belgeler b, jsonb_array_elements(CASE WHEN "
        "jsonb_typeof(b.icerik->'vergiler') = 'array' THEN b.icerik->'vergiler' ELSE '[]'::jsonb END) v "
        "WHERE b.buro_id = %s AND b.mukellef_id = %s AND v->>'tur_kodu' = ANY(%s) AND COALESCE(v->>'ad', '') <> '' "
        "ORDER BY v->>'tur_kodu', b.tarih DESC, b.id", (str(buro_id), str(mukellef_id), kodlar)).fetchall()
    return {str(kod): str(ad) for kod, ad in satirlar}
