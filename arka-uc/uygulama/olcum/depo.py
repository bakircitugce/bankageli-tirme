"""
Ölçüm deposu (T-11) — yalnız okur: kayıt önerilerinin kararları (seviye ve kaynak başına), belge başına süre (yüklemeden karara,
medyan), bekleyenler, sonradan ters çevrilen kayıtlar, banka eşleştirme önerilerinin hükmü, mükellef tablosu. Büro ya da tek mükellef;
dönem karar tarihine göre (Türkiye saati; bekleyen ve uygulanamaz sayıları "şu an"dır, döneme bağlı değil). Çift emniyet: yalıtım
politikası VE her sorguda açık buro_id (K-13).
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

_KARARLI = "o.durum IN ('onaylandi', 'duzeltildi')"


def _kosul(tablo: str, buro_id: UUID, mukellef_id: UUID | None, zaman: str | None, bas: date | None, bit: date | None) -> tuple[str, list[object]]:
    parca, deger = [f"{tablo}.buro_id = %s"], [str(buro_id)]
    if mukellef_id is not None:
        parca.append(f"{tablo}.mukellef_id = %s")
        deger.append(str(mukellef_id))
    if zaman and bas:
        parca.append(f"({tablo}.{zaman} AT TIME ZONE 'Europe/Istanbul')::date >= %s")
        deger.append(bas)
    if zaman and bit:
        parca.append(f"({tablo}.{zaman} AT TIME ZONE 'Europe/Istanbul')::date <= %s")
        deger.append(bit)
    return " AND ".join(parca), deger


def oneri(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID | None, bas: date | None, bit: date | None) -> dict[str, object]:
    """Seviye ve kaynak başına karar / değişmeden onay / ortalama güven; süre medyanı (saniye); bekleyen ve uygulanamaz (şu an)."""
    kosul, deger = _kosul("o", buro_id, mukellef_id, "karar_zamani", bas, bit)
    simdi, simdi_deger = _kosul("o", buro_id, mukellef_id, None, None, None)
    with bag.cursor(row_factory=dict_row) as imlec:
        seviyeler = imlec.execute(
            f"SELECT o.seviye, count(*) AS karar, count(*) FILTER (WHERE o.durum = 'onaylandi') AS onay, avg(o.guven) AS ort_guven "
            f"FROM kayit_onerileri o WHERE {kosul} AND {_KARARLI} GROUP BY o.seviye", deger).fetchall()
        kaynaklar = imlec.execute(
            f"SELECT o.kaynak, count(*) AS karar, count(*) FILTER (WHERE o.durum = 'onaylandi') AS onay "
            f"FROM kayit_onerileri o WHERE {kosul} AND {_KARARLI} GROUP BY o.kaynak ORDER BY count(*) DESC, o.kaynak", deger).fetchall()
        sure = imlec.execute(
            f"SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM (o.karar_zamani - b.yuklendi))) AS medyan "
            f"FROM kayit_onerileri o JOIN belgeler b ON b.id = o.belge_id AND b.buro_id = o.buro_id WHERE {kosul} AND {_KARARLI}", deger).fetchone()
        durum = imlec.execute(
            f"SELECT count(*) FILTER (WHERE o.durum = 'bekliyor') AS bekleyen, count(*) FILTER (WHERE o.durum = 'uygulanamaz') AS uygulanamaz "
            f"FROM kayit_onerileri o WHERE {simdi}", simdi_deger).fetchone()
    return {"seviyeler": seviyeler, "kaynaklar": kaynaklar, "sure": (sure or {}).get("medyan"), "durum": durum or {}}


def ters(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID | None, bas: date | None, bit: date | None) -> dict[str, int]:
    """Dönemde yazılan olağan kayıtlar ve bunlardan sonradan ters çevrilenler (K-8: sonradan çıkan hata)."""
    kosul, deger = _kosul("k", buro_id, mukellef_id, "olusturuldu", bas, bit)
    satir = bag.execute(f"SELECT count(*), count(*) FILTER (WHERE k.durum = 'ters_cevrildi') FROM kayitlar k WHERE {kosul} AND k.tur = 'olagan'", deger).fetchone()
    return {"kayit": int(satir[0]) if satir else 0, "ters": int(satir[1]) if satir else 0}


def eslesme(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID | None, bas: date | None, bit: date | None) -> list[dict[str, object]]:
    """Banka eşleştirme önerilerine verilen hüküm (oneri_karari), önerinin seviyesine göre."""
    kosul, deger = _kosul("e", buro_id, mukellef_id, "karar_zamani", bas, bit)
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            f"SELECT e.oneri_seviye AS seviye, count(*) AS karar, count(*) FILTER (WHERE e.oneri_karari = 'onay') AS onay "
            f"FROM banka_eslesmeleri e WHERE {kosul} AND e.oneri_seviye IS NOT NULL AND e.oneri_karari IS NOT NULL GROUP BY e.oneri_seviye", deger).fetchall()


def mukellefler(bag: psycopg.Connection, buro_id: UUID, bas: date | None, bit: date | None) -> list[dict[str, object]]:
    """Mükellef başına karar, değişmeden onay, bekleyen, süre medyanı; kararı ya da bekleyeni olmayan mükellef listelenmez."""
    donem, deger = _kosul("o", buro_id, None, "karar_zamani", bas, bit)
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            "SELECT m.id, m.unvan, "
            f"count(*) FILTER (WHERE {_KARARLI} AND {donem}) AS karar, "
            f"count(*) FILTER (WHERE o.durum = 'onaylandi' AND {donem}) AS onay, "
            "count(*) FILTER (WHERE o.durum = 'bekliyor') AS bekleyen, "
            f"percentile_cont(0.5) WITHIN GROUP (ORDER BY extract(epoch FROM (o.karar_zamani - b.yuklendi))) FILTER (WHERE {_KARARLI} AND {donem}) AS sure "
            "FROM mukellefler m JOIN kayit_onerileri o ON o.mukellef_id = m.id AND o.buro_id = m.buro_id "
            "JOIN belgeler b ON b.id = o.belge_id AND b.buro_id = o.buro_id "
            "WHERE m.buro_id = %s GROUP BY m.id, m.unvan "
            f"HAVING count(*) FILTER (WHERE ({_KARARLI} AND {donem}) OR o.durum = 'bekliyor') > 0 ORDER BY m.unvan",
            [*deger, *deger, *deger, str(buro_id), *deger]).fetchall()  # yer tutucu sırası: üç süzgeç, WHERE, HAVING


def taninmayan_pdf(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID | None, bas: date | None, bit: date | None) -> list[dict[str, object]]:
    """T-5 c (K-29): okunamayan PDF ekstreler banka ve neden başına — belge (ayrı dosya) ve yükleme denemesi; dönem ilk yüklemeye göre.
    En çok belgesi olan banka önce: hangi bankanın PDF okuyucusunun önce yazılacağını söyler."""
    kosul, deger = _kosul("t", buro_id, mukellef_id, "ilk_zaman", bas, bit)
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(
            f"SELECT t.banka, t.neden, count(*) AS belge, sum(t.deneme) AS deneme FROM ekstre_pdf_taninmayan t WHERE {kosul} "
            "GROUP BY t.banka, t.neden ORDER BY count(*) DESC, t.banka = '', t.banka, t.neden", deger).fetchall()
