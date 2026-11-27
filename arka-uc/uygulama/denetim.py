"""
Denetim kaydı — veriyi değiştiren her uç nokta, aynı işlem içinde buraya bir satır yazar (AGENTS kural 20).

Kayıt yalnız eklenir (göç 0002: tetikleyici güncellemeyi ve silmeyi engeller). `kim` oturum gelene kadar "arayuz"
(istek arayüz başlığıyla geldi) ya da "sistem" (kurulum, komut satırı). Şifre ve belirteç ayrıntıya yazılmaz.
"""

from __future__ import annotations

from uuid import UUID

import psycopg
from psycopg.types.json import Json


def yaz(bag: psycopg.Connection, islem: str, hedef: str, ayrinti: dict[str, object] | None = None,
        kim: str = "arayuz", buro_id: UUID | str | None = None) -> None:
    bag.execute(
        "INSERT INTO denetim_kaydi (buro_id, kim, islem, hedef, ayrinti) VALUES (%s, %s, %s, %s, %s)",
        (str(buro_id) if buro_id else None, kim, islem, hedef, Json(ayrinti or {})),
    )
