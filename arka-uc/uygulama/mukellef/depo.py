"""
Mükellef deposu — SQL burada; yönlendiriciler bu fonksiyonları çağırır.

Çift emniyet: satır bazlı yalıtım (göç 0002) VE her sorguda açık `buro_id` süzgeci. Yalıtım politikası süper kullanıcıya
ve tablo sahibine işlemez (testler, bakım bağlantısı); açık süzgeç o durumda da başka büronun satırını göstermez.
"""

from __future__ import annotations

from decimal import Decimal
from uuid import UUID

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

_KART = """
SELECT m.id, m.unvan, m.vkn, m.nace_kodu, m.yan_nace_kodlari, m.defter_tipi, m.program, m.notlar, m.olusturuldu, m.guncellendi,
       d.mukellef_id IS NOT NULL AS duzen_var, d.yuklendi AS duzen_yuklendi, d.kayit_sayisi, d.tutuyor, d.maliyet_secenegi,
       (SELECT count(*) FROM arac_kartlari a WHERE a.mukellef_id = m.id) AS arac_sayisi
FROM mukellefler m
LEFT JOIN mukellef_duzenleri d ON d.mukellef_id = m.id
WHERE m.buro_id = %s
"""


def mukellef_ekle(bag: psycopg.Connection, buro_id: UUID, unvan: str, vkn: str, nace_kodu: str | None, defter_tipi: str | None,
                  program: str, notlar: str) -> UUID:
    satir = bag.execute(
        "INSERT INTO mukellefler (buro_id, unvan, vkn, nace_kodu, defter_tipi, program, notlar) VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
        (str(buro_id), unvan, vkn, nace_kodu, defter_tipi, program, notlar),
    ).fetchone()
    return satir[0]


def faaliyet_guncelle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, nace_kodu: str | None, yan_kodlar: list[str]) -> None:
    """T-28: ana NACE kodu ve yan faaliyet kodları (listede oldukları uçta denetlenir)."""
    bag.execute("UPDATE mukellefler SET nace_kodu = %s, yan_nace_kodlari = %s, guncellendi = now() WHERE buro_id = %s AND id = %s",
                (nace_kodu, yan_kodlar, str(buro_id), str(mukellef_id)))


def gec_fatura_hesaplari(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, str]:
    """T-17 b (K-39 c): müşavirin geç gelen faturada seçtiği 689 hesapları {"gider": kod, "kdv": kod}; seçim yoksa boş."""
    satir = bag.execute("SELECT gec_fatura_hesaplari FROM mukellefler WHERE buro_id = %s AND id = %s", (str(buro_id), str(mukellef_id))).fetchone()
    return {str(k): str(v) for k, v in (satir[0] if satir and isinstance(satir[0], dict) else {}).items()}


def gec_fatura_hatirla(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, secim: dict[str, str]) -> None:
    """Seçimi var olanın üstüne yazar (yalnız verilen anahtarlar değişir)."""
    bag.execute("UPDATE mukellefler SET gec_fatura_hesaplari = gec_fatura_hesaplari || %s::jsonb, guncellendi = now() WHERE buro_id = %s AND id = %s",
                (Json(secim), str(buro_id), str(mukellef_id)))


def vkn_var_mi(bag: psycopg.Connection, buro_id: UUID, vkn: str) -> bool:
    return bag.execute("SELECT 1 FROM mukellefler WHERE buro_id = %s AND vkn = %s", (str(buro_id), vkn)).fetchone() is not None


def mukellefler(bag: psycopg.Connection, buro_id: UUID) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(_KART + " ORDER BY m.unvan", (str(buro_id),)).fetchall()


def mukellef(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object] | None:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(_KART + " AND m.id = %s", (str(buro_id), str(mukellef_id))).fetchone()


def duzen(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> dict[str, object] | None:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT kaynak_dosya, isletme, donem, baslangic, bitis, maliyet_secenegi, kayit_sayisi, tutuyor, cozum, yuklendi "
                             "FROM mukellef_duzenleri WHERE buro_id = %s AND mukellef_id = %s", (str(buro_id), str(mukellef_id))).fetchone()


def duzen_kaydet(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kaynak_dosya: str, cozum: dict[str, object]) -> None:
    """Düzeni ve hesap planını yazar; önceki mizan yüklemesinin satırları silinir (son yükleme geçerlidir)."""
    toplamlar = cozum["toplamlar"]  # type: ignore[index]
    bag.execute(
        "INSERT INTO mukellef_duzenleri (mukellef_id, buro_id, kaynak_dosya, isletme, donem, baslangic, bitis, maliyet_secenegi, kayit_sayisi, tutuyor, cozum) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) "
        "ON CONFLICT (mukellef_id) DO UPDATE SET kaynak_dosya = EXCLUDED.kaynak_dosya, isletme = EXCLUDED.isletme, donem = EXCLUDED.donem, "
        "baslangic = EXCLUDED.baslangic, bitis = EXCLUDED.bitis, maliyet_secenegi = EXCLUDED.maliyet_secenegi, kayit_sayisi = EXCLUDED.kayit_sayisi, "
        "tutuyor = EXCLUDED.tutuyor, cozum = EXCLUDED.cozum, yuklendi = now()",
        (str(mukellef_id), str(buro_id), kaynak_dosya, cozum["isletme"], cozum["donem"], cozum["baslangic"], cozum["bitis"],
         cozum["maliyet_secenegi"], cozum["kayit_sayisi"], toplamlar["tutuyor"], Json(cozum)),  # type: ignore[index]
    )
    bag.execute("UPDATE mukellefler SET guncellendi = now() WHERE id = %s AND buro_id = %s", (str(mukellef_id), str(buro_id)))


def hesaplari_kaydet(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, hesaplar: list[dict[str, object]]) -> int:
    """Planı baştan yazar (son yükleme geçerlidir). `kaynak` verilmeyen satır mizandandır; T-24: geçmiş defterden eklenen 'defter'."""
    bag.execute("DELETE FROM mukellef_hesaplari WHERE mukellef_id = %s AND buro_id = %s", (str(mukellef_id), str(buro_id)))
    with bag.cursor() as imlec:
        imlec.executemany(
            "INSERT INTO mukellef_hesaplari (mukellef_id, buro_id, kod, ad, kademe, derinlik, ust, yaprak, para_birimi, borc, alacak, borc_bakiyesi, "
            "alacak_bakiyesi, kaynak) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            [(str(mukellef_id), str(buro_id), h["kod"], h["ad"], h["kademe"], h["derinlik"], h["ust"], h["yaprak"], h["para_birimi"],
              Decimal(str(h["borc"])), Decimal(str(h["alacak"])), Decimal(str(h["borc_bakiyesi"])), Decimal(str(h["alacak_bakiyesi"])),
              h.get("kaynak", "mizan")) for h in hesaplar],
        )
    return len(hesaplar)


def cozum_guncelle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, cozum: dict[str, object]) -> None:
    """Düzeni (çözüm gövdesini) yeniler; mizanın kimliği ve yüklenme zamanı değişmez (T-24: plan geçmiş defterle tamamlanınca)."""
    bag.execute("UPDATE mukellef_duzenleri SET maliyet_secenegi = %s, cozum = %s WHERE buro_id = %s AND mukellef_id = %s",
                (cozum["maliyet_secenegi"], Json(cozum), str(buro_id), str(mukellef_id)))


def hesaplar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, yaprak: bool | None = None, kok: str | None = None) -> list[dict[str, object]]:
    kosullar, degerler = ["buro_id = %s", "mukellef_id = %s"], [str(buro_id), str(mukellef_id)]
    if yaprak is not None:
        kosullar.append("yaprak = %s")
        degerler.append(yaprak)  # type: ignore[arg-type]
    if kok:
        kosullar.append("(kod = %s OR kod LIKE %s)")
        degerler.extend([kok, f"{kok}.%"])
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute(f"SELECT kod, ad, kademe, derinlik, ust, yaprak, para_birimi, borc, alacak, borc_bakiyesi, alacak_bakiyesi, kaynak "
                             f"FROM mukellef_hesaplari WHERE {' AND '.join(kosullar)} ORDER BY kod", degerler).fetchall()


def hesap_var_mi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, kod: str) -> bool:
    """Hesap mükellefin planında (son yüklenen mizanda) var mı?"""
    return bag.execute("SELECT 1 FROM mukellef_hesaplari WHERE buro_id = %s AND mukellef_id = %s AND kod = %s",
                       (str(buro_id), str(mukellef_id), kod)).fetchone() is not None


def arac_ekle(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, plaka: str, tur: str, aciklama: str) -> UUID:
    return bag.execute("INSERT INTO arac_kartlari (mukellef_id, buro_id, plaka, tur, aciklama) VALUES (%s, %s, %s, %s, %s) RETURNING id",
                       (str(mukellef_id), str(buro_id), plaka, tur, aciklama)).fetchone()[0]


def arac_var_mi(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID, plaka: str) -> bool:
    return bag.execute("SELECT 1 FROM arac_kartlari WHERE buro_id = %s AND mukellef_id = %s AND plaka = %s", (str(buro_id), str(mukellef_id), plaka)).fetchone() is not None


def araclar(bag: psycopg.Connection, buro_id: UUID, mukellef_id: UUID) -> list[dict[str, object]]:
    with bag.cursor(row_factory=dict_row) as imlec:
        return imlec.execute("SELECT id, plaka, tur, aciklama, olusturuldu FROM arac_kartlari WHERE buro_id = %s AND mukellef_id = %s ORDER BY plaka",
                             (str(buro_id), str(mukellef_id))).fetchall()
