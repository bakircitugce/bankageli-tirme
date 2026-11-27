"""
NACE arama — GET /api/nace?ara=tavuk&adet=20: kod öneki, NACE tanımı ya da meslek adında geçen metin; her satırda meslek ve
sektör etiketi (müşavir "tavuk" yazınca Tavukçuluk mesleğinin kodları gelir, tanımda kelime geçmese de).
Liste yüklenmemişse boş döner ve gövdede `yuklu: false` der (ekran "liste yüklenmemiş" gösterir, sessiz boş liste değil).
"""

from __future__ import annotations

import psycopg
from fastapi import APIRouter, Depends, Query

from ..kullanicilar import Kullanici
from ..oturum import gecerli_kullanici
from ..veritabani import BAGLANTI

yonlendirici = APIRouter()

_ARAMA = """
SELECT n.kod, n.tanim, m.meslek_kodu, m.meslek_tanim, m.sektor_kodu, m.sektor_tanim
FROM nace_kodlari n
LEFT JOIN nace_meslek nm ON nm.nace_kodu = n.kod
LEFT JOIN meslekler m ON m.meslek_kodu = nm.meslek_kodu
WHERE n.kod LIKE %s OR lower(n.tanim) LIKE %s OR lower(m.meslek_tanim) LIKE %s
ORDER BY n.kod
LIMIT %s
"""


@yonlendirici.get("/api/nace")
def nace_ara(ara: str = Query("", max_length=80), adet: int = Query(20, ge=1, le=100), _kullanici: Kullanici = Depends(gecerli_kullanici),
             bag: psycopg.Connection = BAGLANTI) -> dict[str, object]:
    yuklu = bag.execute("SELECT count(*) FROM nace_kodlari").fetchone()[0]
    if not yuklu:
        return {"yuklu": False, "kodlar": []}
    metin = ara.strip()
    if not metin:
        return {"yuklu": True, "kodlar": []}
    kalip = f"%{metin.lower()}%"  # kod önekiyle, NACE tanımıyla ya da meslek adıyla ("tavuk" → Tavukçuluk'un kodları)
    satirlar = bag.execute(_ARAMA, (f"{metin}%", kalip, kalip, adet)).fetchall()
    return {"yuklu": True, "kodlar": [
        {"kod": s[0], "tanim": s[1], "meslek_kodu": s[2], "meslek_tanim": s[3], "sektor_kodu": s[4], "sektor_tanim": s[5]} for s in satirlar
    ]}
