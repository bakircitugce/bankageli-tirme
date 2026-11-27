"""
Kurulumun lisans satırı (T-31 2. parça; göç 0024) — tek satır: kurulum kimliği, kayıtlı anahtar, görülen en ileri zaman (bilgisayarın
saati ya da saat sayacı, hangisi ilerideyse; K-57), son sonuç.
Satır yoksa ilk okumada açılır (kurulum kimliği o an rastgele üretilir). Saat veritabanınındır (uygulama ve veritabanı aynı
bilgisayarın saatini görür). 🔴 Yedeğe girmez (yedek/icerik.py YEDEGE_GIRMEZ); aynı kurulumda geri yüklemede canlı satır yeni
veritabanına aktarılır (aktar; yedek/degistir.py) — yedek başka bilgisayara yüklenirse orada yeni anahtar gerekir.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

import psycopg

TABLO = "lisans_durumu"


def oku(bag: psycopg.Connection, sayac: datetime | None = None) -> tuple[UUID, str, datetime, str | None, datetime]:
    """(kurulum kimliği, anahtar, görülen en ileri zaman, son sonuç, şimdi). Görülen en ileri zaman ileri alınır, geri gitmez. Saat
    sayacının zamanı (sayac; K-57: program açıkken geçen gerçek süre) verilirse o da sayılır ve saklanır: kilit program yeniden
    açılınca da sürer. (greatest NULL'u atlar: sayaç yokken yalnız saklanan zaman ve şimdi.)"""
    bag.execute("INSERT INTO lisans_durumu (id) VALUES (1) ON CONFLICT (id) DO NOTHING")
    satir = bag.execute("SELECT kurulum_kimligi, lisans, greatest(son_gorulen, %s::timestamptz), son_neden, now() FROM lisans_durumu "
                        "WHERE id = 1", (sayac,)).fetchone()
    assert satir is not None
    bag.execute("UPDATE lisans_durumu SET son_gorulen = greatest(son_gorulen, now(), %s::timestamptz) WHERE id = 1", (sayac,))
    return satir[0], satir[1], satir[2], satir[3], satir[4]


def sonucu_yaz(bag: psycopg.Connection, neden: str) -> None:
    bag.execute("UPDATE lisans_durumu SET son_neden = %s WHERE id = 1", (neden,))


def anahtari_yaz(bag: psycopg.Connection, anahtar: str) -> None:
    """Yeni anahtarı kaydeder; görülen en ileri zaman şimdiye çekilir (saat yanlışlıkla ileri gidip geri geldiyse çıkış yolu)."""
    bag.execute("UPDATE lisans_durumu SET lisans = %s, son_gorulen = now(), guncellendi = now() WHERE id = 1", (anahtar,))


def satir(bag: psycopg.Connection) -> tuple[object, ...] | None:
    """Satırın bütün sütunları (aktarmak için); tablo ya da satır yoksa None."""
    tablo = bag.execute("SELECT to_regclass('public.lisans_durumu')").fetchone()
    if tablo is None or tablo[0] is None:
        return None
    return bag.execute("SELECT kurulum_kimligi, lisans, son_gorulen, son_neden, guncellendi FROM lisans_durumu WHERE id = 1").fetchone()


def aktar(bag: psycopg.Connection, kaynak: tuple[object, ...] | None) -> None:
    """Canlı veritabanının satırını (satir) geri yüklenen veritabanına yazar; kaynak yoksa satır açılmaz (ilk okumada yeni kimlik)."""
    if kaynak is None:
        return
    bag.execute("DELETE FROM lisans_durumu")
    bag.execute("INSERT INTO lisans_durumu (id, kurulum_kimligi, lisans, son_gorulen, son_neden, guncellendi) VALUES (1, %s, %s, %s, %s, %s)", kaynak)
