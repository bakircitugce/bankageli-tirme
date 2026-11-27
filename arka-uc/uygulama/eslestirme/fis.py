"""
Banka günü fişleri (T-9 c; K-27) — onaylanmış ya da elle bağlanmış eşleşmeler banka hesabı (102) ve gün başına toplanır, her gün bir
belge olur (belgeler.tur 'banka'; ETTN yerine "BANKA:<102 hesabı>:<gün>": aynı gün ikinci belge olmaz), öneri motoru (oneri/banka.py)
satırları yazar, öneri onay kuyruğuna düşer. Fişe altı tür girer: fatura, cari, karşı hesap (T-9 c (3)), POS, banka gideri, transfer;
"yok" girmez (müşaviredir).
Faturalı hareketin carisi faturanın onaylanmış kaydından (yoksa önerisinden) okunur: kaydın 120 / 320 satırı — cari uydurulmaz.
🔴 Onaylanmış fişi olan güne dokunulmaz (K-20): o güne sonradan karar verilen hareket "kilitli günde" diye sayılır, söylenir (ters kayıt
ve yeniden hazırlama müşavirin kararı). 102 hesabı seçilmemiş ekstrenin hareketleri fişe giremez: sayılır.
"""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

TURLER = ("fatura", "cari", "hesap", "pos", "banka_gideri", "transfer")
_KARARLI = """
SELECT e.id, e.tur, e.belge_ids, e.cari_kodu, e.cari_adi, h.id AS hareket_id, h.islem_tarihi, h.aciklama, h.tutar, k.hesap_kodu, k.hesap_adi, k.banka
FROM banka_eslesmeleri e JOIN ekstre_hareketleri h ON h.id = e.hareket_id JOIN ekstreler k ON k.id = h.ekstre_id
WHERE e.buro_id = %s AND e.mukellef_id = %s AND e.durum IN ('onaylandi', 'elle') AND e.tur = ANY(%s)
ORDER BY h.islem_tarihi, h.sira
"""


def _cari_satiri(satirlar: object) -> dict[str, str] | None:
    for s in satirlar if isinstance(satirlar, list) else []:
        kod = str(s.get("hesap_kodu") or "")
        if kod.startswith(("120", "320")):
            return {"kod": kod, "ad": str(s.get("hesap_adi") or "")}
    return None


def faturanin_carisi(bag: psycopg.Connection, buro_id: UUID, belge_ids: list[str]) -> dict[str, str] | None:
    """Faturanın onaylanmış kaydındaki (yoksa önerisindeki) cari satırı; bulunamazsa None."""
    for belge_id in belge_ids:
        kayit = bag.execute("SELECT satirlar FROM kayitlar WHERE buro_id = %s AND belge_id = %s AND tur = 'olagan' AND durum = 'gecerli' LIMIT 1",
                            (str(buro_id), belge_id)).fetchone()
        oneri = None if kayit else bag.execute("SELECT satirlar FROM kayit_onerileri WHERE buro_id = %s AND belge_id = %s", (str(buro_id), belge_id)).fetchone()
        cari = _cari_satiri((kayit or oneri or [None])[0])
        if cari is not None:
            return cari
    return None


def gunler(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> tuple[dict[tuple[str, str], dict[str, object]], int]:
    """(102 hesabı, gün) → gün içeriği; ve 102 hesabı seçilmemiş ekstredeki kararlı hareket sayısı."""
    with bag.cursor(row_factory=dict_row) as imlec:
        satirlar = imlec.execute(_KARARLI, (str(buro_id), str(mukellef_id), list(TURLER))).fetchall()
    sonuc: dict[tuple[str, str], dict[str, object]] = {}
    hesapsiz = 0
    gruplar: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for s in satirlar:
        if not s["hesap_kodu"]:
            hesapsiz += 1
            continue
        gruplar[(str(s["hesap_kodu"]), s["islem_tarihi"].isoformat())].append(s)
    for (hesap, tarih), liste in gruplar.items():
        hareketler = []
        for s in liste:
            karsi = None
            if s["tur"] == "fatura":
                karsi = faturanin_carisi(bag, buro_id, [str(b) for b in s["belge_ids"] or []])
            elif s["tur"] in ("cari", "hesap", "banka_gideri") and s["cari_kodu"]:  # "hesap" (K-43) ve kesinti (T-49): hesap cari_kodu'nda
                karsi = {"kod": str(s["cari_kodu"]), "ad": str(s["cari_adi"] or "")}
            hareketler.append({"hareket_id": str(s["hareket_id"]), "eslesme_id": str(s["id"]), "tur": s["tur"], "tutar": str(s["tutar"]),
                               "aciklama": s["aciklama"], "karsi": karsi})
        sonuc[(hesap, tarih)] = {"hesap": hesap, "hesap_adi": liste[0]["hesap_adi"], "banka": liste[0]["banka"], "tarih": tarih, "hareketler": hareketler}
    return sonuc, hesapsiz


def gun_belgesi_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, gun: dict[str, object]) -> tuple[UUID, bool]:
    """Günün belgesini yazar ya da günceller; (belge kimliği, onaylanmış kaydı var mı). Onaylı günün içeriğine dokunulmaz."""
    anahtar = f"BANKA:{gun['hesap']}:{gun['tarih']}"
    toplam = sum((abs(Decimal(str(h["tutar"]))) for h in gun["hareketler"]), Decimal("0"))  # type: ignore[attr-defined]  # fişin borç = alacak toplamı
    var = bag.execute("SELECT id FROM belgeler WHERE buro_id = %s AND mukellef_id = %s AND ettn = %s", (str(buro_id), str(mukellef_id), anahtar)).fetchone()
    if var is not None:
        kilitli = bag.execute("SELECT 1 FROM kayitlar WHERE buro_id = %s AND belge_id = %s AND tur = 'olagan' AND durum = 'gecerli'",
                              (str(buro_id), str(var[0]))).fetchone() is not None
        if not kilitli:
            bag.execute("UPDATE belgeler SET icerik = %s, odenecek = %s WHERE buro_id = %s AND id = %s", (Json(gun), toplam, str(buro_id), str(var[0])))
        return var[0], kilitli
    satir = bag.execute(
        "INSERT INTO belgeler (buro_id, mukellef_id, tur, yon, ettn, numara, tarih, karsi_taraf_unvan, odenecek, kdv, tutarli, uyari_sayisi, icerik, kaynak_dosya) "
        "VALUES (%s, %s, 'banka', 'giden', %s, %s, %s, %s, %s, 0, true, 0, %s, '') RETURNING id",
        (str(buro_id), str(mukellef_id), anahtar, str(gun["hesap"]), gun["tarih"], str(gun.get("banka") or gun.get("hesap_adi") or ""), toplam, Json(gun))).fetchone()
    return satir[0], False
