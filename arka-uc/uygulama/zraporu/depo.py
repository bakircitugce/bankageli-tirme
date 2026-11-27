"""
Z raporu deposu (göç 0012) — z_raporlari (yüklenen dosyanın her sayfası bir satır: görüntü, alanlar, okuma bilgisi, kontroller) ve
tutarlı Z raporunun belgesi (belgeler.tur 'z_raporu'). Çift emniyet: satır bazlı yalıtım VE her sorguda açık buro_id süzgeci (K-13).
Aynı dosyanın aynı sayfası (parmak izi; sayfa_izi) aynı mükellefe ikinci kez eklenmez; aynı cihazın aynı Z no'su ikinci kez belge
olmaz (ETTN yerine "Z:cihaz:Zno" anahtarı).
"""

from __future__ import annotations

import hashlib
from datetime import date
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

from .model import ZRaporu

# Sayfa bilgisi okuma kaydından (T-21 c): çok sayfalı PDF'in her sayfası ayrı satırdır. Eski satırlarda "sayfa" yok: 1 sayılır.
_SAYFA = "COALESCE((z.okuma->>'sayfa')::int, 1)"
_OZET = ("z.id, z.durum, z.alanlar, z.kontroller, z.dosya_adi, z.gorsel_turu, z.belge_id, z.yukleyen, z.yuklendi, z.guncellendi, "
         f"{_SAYFA} AS sayfa, COALESCE((z.okuma->>'sayfa_sayisi')::int, 1) AS sayfa_sayisi, k.id AS kayit_id")
_KAYNAK = ("FROM z_raporlari z LEFT JOIN kayitlar k ON k.belge_id = z.belge_id AND k.tur = 'olagan' AND k.durum = 'gecerli' "
           "WHERE z.buro_id = %s AND z.mukellef_id = %s")


def parmak_izi(icerik: bytes) -> str:
    return hashlib.sha256(icerik).hexdigest()


def sayfa_izi(dosya_izi: str, sayfa: int) -> str:
    """Yüklenen dosyanın bir sayfasının parmak izi (T-21 c). 🔴 İlk sayfanınki dosyanınkidir: eski sürüm çok sayfalı PDF'in yalnız ilk
    sayfasını dosyanın iziyle kaydetti — aynı PDF yeniden yüklenince ilk sayfa "zaten var" sayılır, atlanmış sayfalar eklenir."""
    return dosya_izi if sayfa == 1 else f"{dosya_izi}:{sayfa}"


def ekle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, durum: str, alanlar: dict[str, object], okuma: dict[str, object],
         kontroller: list[dict[str, object]], gorsel: bytes, gorsel_turu: str, dosya_adi: str, yukleyen: str, iz: str) -> UUID | None:
    """Ekler ve id döner; aynı dosyanın aynı sayfası (iz) zaten varsa None."""
    satir = bag.execute(
        "INSERT INTO z_raporlari (buro_id, mukellef_id, durum, alanlar, okuma, kontroller, gorsel, gorsel_turu, dosya_adi, parmak_izi, yukleyen) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (mukellef_id, parmak_izi) DO NOTHING RETURNING id",
        (str(buro_id), str(mukellef_id), durum, Json(alanlar), Json(okuma), Json(kontroller), gorsel, gorsel_turu, dosya_adi[:200], iz, yukleyen)).fetchone()
    return satir[0] if satir else None


def guncelle(bag: psycopg.Connection, buro_id: UUID, z_id: UUID, durum: str, alanlar: dict[str, object], kontroller: list[dict[str, object]],
             belge_id: UUID | None) -> None:
    bag.execute("UPDATE z_raporlari SET durum = %s, alanlar = %s, kontroller = %s, belge_id = %s, guncellendi = now() WHERE buro_id = %s AND id = %s",
                (durum, Json(alanlar), Json(kontroller), str(belge_id) if belge_id else None, str(buro_id), str(z_id)))


def liste(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        # aynı yüklemenin sayfaları aynı anda yazılır (tek işlem): kendi aralarında sayfa sırasıyla
        return imlec.execute(f"SELECT {_OZET} {_KAYNAK} ORDER BY z.yuklendi DESC, {_SAYFA}", (str(buro_id), str(mukellef_id))).fetchall()


def getir(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, z_id: UUID, kilitle: bool = False) -> dict[str, object] | None:
    kilit = " FOR UPDATE OF z" if kilitle else ""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT {_OZET}, z.okuma {_KAYNAK} AND z.id = %s{kilit}", (str(buro_id), str(mukellef_id), str(z_id))).fetchone()


def belgeden(bag: psycopg.Connection, buro_id: UUID, belge_id: UUID) -> dict[str, object] | None:
    """Belgenin Z raporu (onay kuyruğunda belge ayrıntısı için)."""
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT id, mukellef_id FROM z_raporlari WHERE buro_id = %s AND belge_id = %s", (str(buro_id), str(belge_id))).fetchone()


def gorsel(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, z_id: UUID) -> tuple[bytes, str] | None:
    satir = bag.execute("SELECT gorsel, gorsel_turu FROM z_raporlari WHERE buro_id = %s AND mukellef_id = %s AND id = %s",
                        (str(buro_id), str(mukellef_id), str(z_id))).fetchone()
    return (bytes(satir[0]), str(satir[1])) if satir else None


def sil(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, z_id: UUID) -> bool:
    """Yalnız belge olmamış Z raporu silinir (belgesi olanın kaydı / önerisi vardır)."""
    return bag.execute("DELETE FROM z_raporlari WHERE buro_id = %s AND mukellef_id = %s AND id = %s AND belge_id IS NULL",
                       (str(buro_id), str(mukellef_id), str(z_id))).rowcount == 1


def onceki(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, z: ZRaporu, haric: UUID) -> ZRaporu | None:
    """Aynı cihazın, Z no'su bundan küçük en büyük Z raporu (kümülatif zinciri için)."""
    if not z.cihaz_no or not z.z_no:
        return None
    satir = bag.execute(
        "SELECT alanlar FROM z_raporlari WHERE buro_id = %s AND mukellef_id = %s AND id <> %s AND alanlar->>'cihaz_no' = %s "
        "AND alanlar->>'z_no' ~ '^[0-9]+$' AND (alanlar->>'z_no')::bigint < %s ORDER BY (alanlar->>'z_no')::bigint DESC LIMIT 1",
        (str(buro_id), str(mukellef_id), str(haric), z.cihaz_no, int(z.z_no))).fetchone()
    return ZRaporu.sozlukten(satir[0]) if satir else None


def anahtar(z: ZRaporu) -> str:
    return f"Z:{z.cihaz_no or '-'}:{z.z_no}:{'' if z.cihaz_no else (z.tarih or date.min).isoformat()}"


def belge_yaz(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, z: ZRaporu, z_id: UUID, belge_id: UUID | None, dosya_adi: str) -> UUID | None:
    """Tutarlı Z raporunun belgesi: yoksa eklenir, varsa güncellenir. Aynı anahtarla başka belge varsa None (mükerrer Z raporu)."""
    kdv = z.topkdv or 0
    icerik = Json({"tur": "z_raporu", "z_raporu_id": str(z_id), **z.sozluk()})
    if belge_id is None:
        satir = bag.execute(
            "INSERT INTO belgeler (buro_id, mukellef_id, tur, yon, ettn, numara, tarih, odenecek, kdv, tutarli, uyari_sayisi, icerik, kaynak_dosya) "
            "VALUES (%s, %s, 'z_raporu', 'giden', %s, %s, %s, %s, %s, true, 0, %s, %s) ON CONFLICT (mukellef_id, ettn) DO NOTHING RETURNING id",
            (str(buro_id), str(mukellef_id), anahtar(z), z.z_no, z.tarih, z.toplam, kdv, icerik, dosya_adi[:200])).fetchone()
        return satir[0] if satir else None
    try:
        with bag.transaction():
            bag.execute("UPDATE belgeler SET ettn = %s, numara = %s, tarih = %s, odenecek = %s, kdv = %s, icerik = %s, tutarli = true "
                        "WHERE buro_id = %s AND id = %s",
                        (anahtar(z), z.z_no, z.tarih, z.toplam, kdv, icerik, str(buro_id), str(belge_id)))
    except psycopg.errors.UniqueViolation:
        return None
    return belge_id


def oneri_sil(bag: psycopg.Connection, buro_id: UUID, belge_id: UUID) -> None:
    """Belgesi tutarsızlaşan Z raporunun karara bağlanmamış önerisi kuyruktan çekilir (karar verilmiş öneriye dokunulmaz), belge
    tutarsız işaretlenir."""
    bag.execute("DELETE FROM kayit_onerileri WHERE buro_id = %s AND belge_id = %s AND durum = 'bekliyor'", (str(buro_id), str(belge_id)))
    bag.execute("UPDATE belgeler SET tutarli = false WHERE buro_id = %s AND id = %s", (str(buro_id), str(belge_id)))
