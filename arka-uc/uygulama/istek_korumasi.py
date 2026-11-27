"""
İstek koruması — durum değiştiren her API isteği (POST, PUT, PATCH, DELETE) `X-Istek-Kaynagi: constat-arayuz` başlığı ister.

Başka bir sitenin formu ya da bağlantısı bu başlığı ekleyemez (CSRF koruması); arayüz tek kapıdan (istemci.ts) her isteğe ekler.
Başlık yoksa 403 kaynak_yok, tek hata biçiminde. GET ve sağlık yoklaması serbesttir.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from .hatalar import hata_cevabi

KAYNAK_BASLIGI = "X-Istek-Kaynagi"
KAYNAK_DEGERI = "constat-arayuz"
_KORUNAN = {"POST", "PUT", "PATCH", "DELETE"}


class IstekKorumasi(BaseHTTPMiddleware):
    async def dispatch(self, istek: Request, sonraki: Callable[[Request], Awaitable[Response]]) -> Response:
        if istek.method in _KORUNAN and istek.url.path.startswith("/api/") and istek.headers.get(KAYNAK_BASLIGI) != KAYNAK_DEGERI:
            return hata_cevabi(403, "kaynak_yok", "İstek kaynağı tanınmadı")
        return await sonraki(istek)
