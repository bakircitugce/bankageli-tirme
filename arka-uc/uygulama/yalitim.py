"""
Satır bazlı yalıtım — her istek, oturumdaki kullanıcının bürosu bağlamında çalışır; bağlam veritabanı oturumuna `constat.buro_id`
olarak konur ve göç 0002'deki politikalar yalnız o büronun satırlarını gösterir/yazdırır. Ayar yoksa hiçbir satır görünmez (fail-closed).

T-13 ile büro oturumdan gelir (oturum.gecerli_kullanici): kullanıcı yoksa 401, dolayısıyla büro bağlamı hiç kurulmaz.
"""

from __future__ import annotations

from collections.abc import Iterator
from uuid import UUID

import psycopg
from fastapi import Depends, Request
from psycopg_pool import ConnectionPool

from .hatalar import UygulamaHatasi
from .kullanicilar import Kullanici
from .oturum import gecerli_kullanici

BURO_AYARI = "constat.buro_id"


def buro_ayarla(bag: psycopg.Connection, buro_id: UUID | str) -> None:
    """İşlem (transaction) süresince büro bağlamını kurar; işlem bitince ayar düşer."""
    bag.execute("SELECT set_config(%s, %s, true)", (BURO_AYARI, str(buro_id)))


def yalitimli_baglanti(istek: Request, kullanici: Kullanici = Depends(gecerli_kullanici)) -> Iterator[psycopg.Connection]:
    """Yönlendirici bağımlılığı: havuzdan bağlantı, tek işlem, kullanıcının bürosu bağlamda. İş biterse kaydedilir, hata olursa geri alınır."""
    havuz: ConnectionPool | None = istek.app.state.havuz
    if havuz is None:
        raise UygulamaHatasi(503, "veritabani_yok", "Veritabanı hazır değil")
    with havuz.connection() as bag:
        with bag.transaction():
            buro_ayarla(bag, kullanici.buro_id)
            istek.state.buro_id = kullanici.buro_id
            yield bag


# 🔴 scope="function": işlem cevaptan ÖNCE kaydedilir (bkz. veritabani.BAGLANTI). Yönlendiriciler `bag: psycopg.Connection = YALITIMLI_BAGLANTI` yazar.
YALITIMLI_BAGLANTI = Depends(yalitimli_baglanti, scope="function")
