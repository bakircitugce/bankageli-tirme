"""
Bağlantı bağımlılığı işlemi cevap gönderilmeden ÖNCE kaydeder. FastAPI'de yield'lı bir bağımlılığın çıkış kodu (burada commit)
varsayılan olarak cevaptan SONRA çalışır; o zaman yazan isteğin hemen ardındaki istek yazılanı göremez. 🔴 04.11.2026 canlıda
görüldü: şifre değiştikten hemen sonra eski şifreyle giriş geçti, girişten hemen sonra oturum bulunamadı. Çözüm scope="function"
(veritabani.BAGLANTI, yalitim.YALITIMLI_BAGLANTI). Kırılırsa: bu sessiz yarış geri gelir; testler yeşil kalır, kullanıcı ara sıra
"oturum bulunamadı" ya da eksik liste görür.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

import psycopg
from fastapi.testclient import TestClient

from yardimci import BASLIK, calisan_uygulama, giris


def _cevap_baslarken_sayan(uygulama: Any, url: str, sorgular: dict[str, str], gorulen: dict[str, int]) -> Callable[..., Awaitable[None]]:
    """ASGI sarıcı: cevabın ilk baytı gönderilirken (http.response.start) ayrı bir bağlantıdan tabloyu sayar."""

    async def sarici(scope: dict[str, Any], receive: Any, send: Any) -> None:
        async def gozetleyen_send(mesaj: dict[str, Any]) -> None:
            if mesaj["type"] == "http.response.start" and scope.get("path") in sorgular:
                with psycopg.connect(url) as bag:
                    gorulen[scope["path"]] = bag.execute(sorgular[scope["path"]]).fetchone()[0]
            await send(mesaj)

        await uygulama(scope, receive, gozetleyen_send)

    return sarici


def test_yazma_cevap_gonderilmeden_once_kaydedilir(bos_veritabani: str):
    sorgular = {"/api/kullanicilar": "SELECT count(*) FROM kullanicilar", "/api/mukellefler": "SELECT count(*) FROM mukellefler",
                "/api/oturum/giris": "SELECT count(*) FROM oturumlar WHERE cikis IS NULL"}
    gorulen: dict[str, int] = {}
    with calisan_uygulama(bos_veritabani, giris_yap=False) as dis:
        sarili = TestClient(_cevap_baslarken_sayan(dis.app, bos_veritabani, sorgular, gorulen))
        assert giris(sarili).status_code == 200
        assert gorulen["/api/oturum/giris"] == 1, "giriş cevabı giderken oturum satırı kaydedilmiş olmalı"
        yeni = sarili.post("/api/kullanicilar", json={"kullanici_adi": "ayse", "ad_soyad": "Ayşe Yılmaz", "sifre": "Ayse-2026-gizli", "rol": "personel"}, headers=BASLIK)
        assert yeni.status_code == 201, yeni.text
        assert gorulen["/api/kullanicilar"] == 2, "kullanıcı cevabı giderken satır kaydedilmiş olmalı (yönetici + yeni)"
        mukellef = sarili.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": "1234567890"}, headers=BASLIK)
        assert mukellef.status_code == 201, mukellef.text
        assert gorulen["/api/mukellefler"] == 1, "mükellef cevabı giderken satır kaydedilmiş olmalı (yalıtımlı bağlantı da)"
