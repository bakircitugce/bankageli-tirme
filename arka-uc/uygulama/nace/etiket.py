"""NACE etiketi — koddan tanım, meslek ve sektör; listede yoksa alanlar boş kalır (sessizce uydurulmaz)."""

from __future__ import annotations

import psycopg

_SORGU = """
SELECT n.kod, n.tanim, m.meslek_kodu, m.meslek_tanim, m.sektor_kodu, m.sektor_tanim
FROM nace_kodlari n
LEFT JOIN nace_meslek nm ON nm.nace_kodu = n.kod
LEFT JOIN meslekler m ON m.meslek_kodu = nm.meslek_kodu
WHERE n.kod = %s
"""


def etiket(bag: psycopg.Connection, nace_kodu: str | None) -> dict[str, str | None]:
    bos = {"nace_kodu": nace_kodu, "nace_tanim": None, "meslek_kodu": None, "meslek_tanim": None, "sektor_kodu": None, "sektor_tanim": None}
    if not nace_kodu:
        return bos
    satir = bag.execute(_SORGU, (nace_kodu,)).fetchone()
    if satir is None:
        return bos
    return {"nace_kodu": satir[0], "nace_tanim": satir[1], "meslek_kodu": satir[2], "meslek_tanim": satir[3], "sektor_kodu": satir[4], "sektor_tanim": satir[5]}


def kod_var_mi(bag: psycopg.Connection, nace_kodu: str) -> bool:
    return bag.execute("SELECT 1 FROM nace_kodlari WHERE kod = %s", (nace_kodu,)).fetchone() is not None
