"""
Belge deposu — belgeler tablosu (göç 0004): mükellefe bağlı e-fatura / e-arşiv kayıtları. Çift emniyet: satır bazlı yalıtım
VE her sorguda açık buro_id süzgeci (K-13). Aynı mükellefte aynı ETTN ikinci kez eklenmez (mükerrer; ON CONFLICT DO NOTHING).
Özet sütunlar listeleme için; belgenin tamamı icerik (jsonb). T-51 (göç 0027): faturanın aslı (asil, gzip) ve görünüm şablonu
(belge_sablonlari, büro başına bir kez) — özet ve içerik sorguları bu sütunları okumaz (gövdeye bayt sızmaz).
"""

from __future__ import annotations

import gzip
from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

from .asil import Asil
from .model import Fatura

_OZET = ("id, tur, yon, ettn, numara, fatura_turu, tarih, karsi_taraf_kimlik, karsi_taraf_unvan, para_birimi, odenecek, kdv, "
         "tutarli, uyari_sayisi, kaynak_dosya, yuklendi")


def belge_ekle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, fatura: Fatura, yon: str, kaynak_dosya: str) -> UUID | None:
    """Ekler ve id döner; aynı ETTN zaten varsa None (mükerrer)."""
    karsi = fatura.alici if yon == "giden" else fatura.satici
    satir = bag.execute(
        "INSERT INTO belgeler (buro_id, mukellef_id, tur, yon, ettn, numara, fatura_turu, tarih, karsi_taraf_kimlik, karsi_taraf_unvan, "
        "para_birimi, odenecek, kdv, tutarli, uyari_sayisi, icerik, kaynak_dosya) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (mukellef_id, ettn) DO NOTHING RETURNING id",
        (str(buro_id), str(mukellef_id), fatura.belge_turu, yon, fatura.ettn, fatura.numara, fatura.tur, fatura.tarih, karsi.kimlik, karsi.unvan,
         fatura.para_birimi, fatura.toplamlar.odenecek, fatura.toplamlar.kdv, fatura.tutarli, len(fatura.uyarilar), Json(fatura.sozluk()), kaynak_dosya[:200]),
    ).fetchone()
    return satir[0] if satir else None


def numara_var_mi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, numara: str, karsi_kimlik: str) -> bool:
    """Aynı karşı taraftan aynı numaralı belge daha önce yüklenmiş mi (ETTN farklı olsa da şüpheli: numara_tekrar uyarısı)."""
    return bag.execute("SELECT 1 FROM belgeler WHERE buro_id = %s AND mukellef_id = %s AND numara = %s AND karsi_taraf_kimlik = %s LIMIT 1",
                       (str(buro_id), str(mukellef_id), numara, karsi_kimlik)).fetchone() is not None


def belgeler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, yon: str | None = None, tur: str | None = None) -> list[dict[str, object]]:
    kosullar, degerler = ["buro_id = %s", "mukellef_id = %s", "tur IN ('efatura', 'earsiv')"], [str(buro_id), str(mukellef_id)]  # Z raporu ayrı bölümde
    if yon:
        kosullar.append("yon = %s")
        degerler.append(yon)
    if tur:
        kosullar.append("tur = %s")
        degerler.append(tur)
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_OZET} FROM belgeler WHERE {' AND '.join(kosullar)} ORDER BY tarih DESC, numara DESC", degerler).fetchall()


def belge(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_id: UUID) -> dict[str, object] | None:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_OZET}, icerik, elle_kur FROM belgeler WHERE buro_id = %s AND mukellef_id = %s AND id = %s",
                             (str(buro_id), str(mukellef_id), str(belge_id))).fetchone()


def asil_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, a: Asil) -> bool:
    """T-51: faturanın aslı (sıkıştırılmış) ve şablonu (büro başına bir kez). Yalnız aslı henüz olmayan belgeye yazılır: yeni belge ya da
    bu özellikten önce yüklenip aynı dosyayla yeniden gelen belge. True: yazıldı."""
    if a.sablon is not None:
        bag.execute("INSERT INTO belge_sablonlari (buro_id, ozet, xslt) VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
                    (str(buro_id), a.sablon_ozeti, a.sablon))
    return bag.execute(
        "UPDATE belgeler SET asil = %s, sablon_ozeti = %s WHERE buro_id = %s AND mukellef_id = %s AND ettn = %s AND asil IS NULL RETURNING id",
        (gzip.compress(a.xml), a.sablon_ozeti, str(buro_id), str(mukellef_id), a.ettn)).fetchone() is not None


def gib_kaynagi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_id: UUID) -> tuple[bytes, bytes] | None:
    """T-51: GİB görünümünün kaynağı (faturanın aslı, şablonu); biri yoksa None."""
    satir = bag.execute(
        "SELECT b.asil, s.xslt FROM belgeler b JOIN belge_sablonlari s ON s.buro_id = b.buro_id AND s.ozet = b.sablon_ozeti "
        "WHERE b.buro_id = %s AND b.mukellef_id = %s AND b.id = %s AND b.asil IS NOT NULL",
        (str(buro_id), str(mukellef_id), str(belge_id))).fetchone()
    return (gzip.decompress(bytes(satir[0])), bytes(satir[1])) if satir else None


def gib_var_mi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_id: UUID) -> bool:
    return bag.execute(
        "SELECT 1 FROM belgeler b JOIN belge_sablonlari s ON s.buro_id = b.buro_id AND s.ozet = b.sablon_ozeti "
        "WHERE b.buro_id = %s AND b.mukellef_id = %s AND b.id = %s AND b.asil IS NOT NULL",
        (str(buro_id), str(mukellef_id), str(belge_id))).fetchone() is not None


def elle_kur_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, belge_id: UUID, kur: dict[str, object]) -> None:
    """T-16 c: müşavirin girdiği kur (belge içeriği değişmez)."""
    bag.execute("UPDATE belgeler SET elle_kur = %s WHERE buro_id = %s AND mukellef_id = %s AND id = %s",
                (Json(kur), str(buro_id), str(mukellef_id), str(belge_id)))


def belge_sayilari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object]:
    """Mükellef kartı için: toplam, gelen, giden, tutarsız sayısı ve toplam ödenecek (gelen/giden ayrı)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        satir = imlec.execute(
            "SELECT count(*) AS toplam, count(*) FILTER (WHERE yon = 'gelen') AS gelen, count(*) FILTER (WHERE yon = 'giden') AS giden, "
            "count(*) FILTER (WHERE NOT tutarli) AS tutarsiz, "
            "coalesce(sum(odenecek) FILTER (WHERE yon = 'gelen'), 0) AS gelen_tutar, coalesce(sum(odenecek) FILTER (WHERE yon = 'giden'), 0) AS giden_tutar "
            "FROM belgeler WHERE buro_id = %s AND mukellef_id = %s AND tur IN ('efatura', 'earsiv')", (str(buro_id), str(mukellef_id))).fetchone()
    assert satir is not None
    return {k: (v if not isinstance(v, Decimal) else v) for k, v in satir.items()}
