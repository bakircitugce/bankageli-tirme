"""
Aktarım deposu (göç 0011) — aktarılmayı bekleyen kayıtlar, aktarım dosyaları ve kayıt bağları. Çift emniyet: yalıtım politikası
VE her sorguda açık buro_id (K-13). Bekleyen = aktarım durumu "bekliyor", fiş tarihi olan (T-17) ve hiçbir etkin aktarımda
olmayan kayıt (olağan ya da ters; ters çevrilmiş asıl da gider: Luca'da iz kalsın, K-20). Fiş tarihi olmayan (T-17 öncesi) kayıt
"tarihsiz" sayılır, aktarılmaz. Durum geçişleri yalnız "hazir"dan (onayla / iptal); yarışta ikinci istek False alır.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

_KAYIT = ("k.id, k.tur, k.fis_tarihi, k.satirlar, k.olusturuldu, b.numara, b.tarih, b.tur AS belge_turu, b.yon, b.karsi_taraf_unvan, "
          "b.karsi_taraf_kimlik")
# "Bekleyen" tanımı tek yerde: mükellefin listesi (_BEKLEYEN) ve büronun mükellef başına sayımı (bekleyen_sayilari, T-34) aynı koşulu kullanır
_BEKLEYEN_KOSULU = "k.aktarim_durumu = 'bekliyor' AND NOT EXISTS (SELECT 1 FROM aktarim_kayitlari a WHERE a.kayit_id = k.id AND a.etkin)"
_BEKLEYEN = f"FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id WHERE k.buro_id = %s AND k.mukellef_id = %s AND {_BEKLEYEN_KOSULU}"
_OZET = ("id, durum, kayit_sayisi, satir_sayisi, borc_toplami, alacak_toplami, ilk_fis_tarihi, son_fis_tarihi, dosya_adi, parmak_izi, hazirlayan, "
         "hazirlandi, karar_veren, karar_zamani, gerekce")


def bekleyenler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, son_fis_tarihi: date | None = None) -> list[dict[str, object]]:
    kosul, degerler = "", [str(buro_id), str(mukellef_id)]
    if son_fis_tarihi is not None:
        kosul, degerler = " AND k.fis_tarihi <= %s", [*degerler, son_fis_tarihi]
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_KAYIT} {_BEKLEYEN} AND k.fis_tarihi IS NOT NULL{kosul} ORDER BY k.fis_tarihi, k.olusturuldu, k.id",
                             degerler).fetchall()


def sayilar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, int]:
    satir = bag.execute(f"SELECT count(*) FILTER (WHERE k.fis_tarihi IS NOT NULL), count(*) FILTER (WHERE k.fis_tarihi IS NULL) {_BEKLEYEN}",
                        (str(buro_id), str(mukellef_id))).fetchone()
    return {"bekleyen": int(satir[0]) if satir else 0, "tarihsiz": int(satir[1]) if satir else 0}


def bekleyen_sayilari(bag: psycopg.Connection, buro_id: UUID) -> dict[UUID, int]:
    """Mükellef başına aktarılmayı bekleyen kayıt (sayilar'daki bekleyen ile aynı: fiş tarihi olanlar; T-34 Bugün sayfası)."""
    return {s[0]: int(s[1]) for s in bag.execute(
        f"SELECT k.mukellef_id, count(*) FROM kayitlar k JOIN belgeler b ON b.id = k.belge_id WHERE k.buro_id = %s AND {_BEKLEYEN_KOSULU} "
        "AND k.fis_tarihi IS NOT NULL GROUP BY k.mukellef_id", (str(buro_id),)).fetchall()}


def aktarim_ekle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kayit_idleri: list[str], satir_sayisi: int, borc: Decimal,
                 alacak: Decimal, ilk: date, son: date, dosya: bytes, dosya_adi: str, parmak_izi: str, kim: str) -> UUID:
    satir = bag.execute(
        "INSERT INTO aktarimlar (buro_id, mukellef_id, kayit_sayisi, satir_sayisi, borc_toplami, alacak_toplami, ilk_fis_tarihi, son_fis_tarihi, dosya, "
        "dosya_adi, parmak_izi, hazirlayan) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (str(buro_id), str(mukellef_id), len(kayit_idleri), satir_sayisi, borc, alacak, ilk, son, dosya, dosya_adi, parmak_izi, kim)).fetchone()
    assert satir is not None
    with bag.cursor() as imlec:
        imlec.executemany("INSERT INTO aktarim_kayitlari (aktarim_id, kayit_id, buro_id) VALUES (%s, %s, %s)",
                          [(str(satir[0]), k, str(buro_id)) for k in kayit_idleri])
    return satir[0]


def aktarimlar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_OZET} FROM aktarimlar WHERE buro_id = %s AND mukellef_id = %s ORDER BY hazirlandi DESC LIMIT 100",
                             (str(buro_id), str(mukellef_id))).fetchall()


def plan_disi_hesaplar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, aktarim_id: UUID) -> list[dict[str, object]] | None:
    """Dosyadaki, mükellefin planında (son mizanda) olmayan hesaplar (T-25, K-35): muhasebe programına almadan önce açılmaları
    gerekir. Plan hiç yoksa None (bilinmiyor). `cari`: 120 / 320 altındaki yeni cari mi."""
    if bag.execute("SELECT 1 FROM mukellef_hesaplari WHERE buro_id = %s AND mukellef_id = %s LIMIT 1", (str(buro_id), str(mukellef_id))).fetchone() is None:
        return None
    satirlar = bag.execute(
        "SELECT s->>'hesap_kodu', max(s->>'hesap_adi') FROM aktarim_kayitlari a JOIN kayitlar k ON k.id = a.kayit_id "
        "CROSS JOIN LATERAL jsonb_array_elements(k.satirlar) s WHERE a.buro_id = %s AND a.aktarim_id = %s AND k.buro_id = %s AND k.mukellef_id = %s "
        "AND NOT EXISTS (SELECT 1 FROM mukellef_hesaplari h WHERE h.buro_id = k.buro_id AND h.mukellef_id = k.mukellef_id AND h.kod = s->>'hesap_kodu') "
        "GROUP BY 1 ORDER BY 1", (str(buro_id), str(aktarim_id), str(buro_id), str(mukellef_id))).fetchall()
    return [{"kod": str(kod), "ad": str(ad or ""), "cari": str(kod)[:4] in ("120.", "320.")} for kod, ad in satirlar]


def dosya(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, aktarim_id: UUID) -> tuple[bytes, str] | None:
    satir = bag.execute("SELECT dosya, dosya_adi FROM aktarimlar WHERE buro_id = %s AND mukellef_id = %s AND id = %s",
                        (str(buro_id), str(mukellef_id), str(aktarim_id))).fetchone()
    return (bytes(satir[0]), str(satir[1])) if satir else None


def karar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, aktarim_id: UUID, durum: str, kim: str, gerekce: str = "") -> bool:
    """hazir → aktarildi (kayıtlar "aktarildi") ya da hazir → iptal (bağlar etkisiz: kayıtlar serbest). Yalnız hazırdan."""
    satir = bag.execute("UPDATE aktarimlar SET durum = %s, karar_veren = %s, karar_zamani = now(), gerekce = %s WHERE buro_id = %s AND mukellef_id = %s "
                        "AND id = %s AND durum = 'hazir' RETURNING id", (durum, kim, gerekce, str(buro_id), str(mukellef_id), str(aktarim_id))).fetchone()
    if satir is None:
        return False
    if durum == "aktarildi":
        bag.execute("UPDATE kayitlar SET aktarim_durumu = 'aktarildi' WHERE buro_id = %s AND id IN (SELECT kayit_id FROM aktarim_kayitlari "
                    "WHERE aktarim_id = %s)", (str(buro_id), str(aktarim_id)))
    else:
        bag.execute("UPDATE aktarim_kayitlari SET etkin = false WHERE buro_id = %s AND aktarim_id = %s", (str(buro_id), str(aktarim_id)))
    return True
