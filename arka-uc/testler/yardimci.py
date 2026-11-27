"""
Testler için ortak yardımcılar: kurulum adımı (göçler + büro + ilk yönetici + sınırlı uygulama hesabı), çalışan uygulama
(gerçek açılış sırasıyla), giriş. Şifreler yalnız test değeridir; bcrypt maliyeti testte 4 (hızlı). calisan_uygulama varsayılan
olarak yönetici olarak giriş yapar; oturumsuz istemci için giris_yap=False.
🔴 T-12 b: çalışan uygulama veritabanına paketteki gibi SINIRLI hesapla bağlanır (süper kullanıcı yalıtım politikalarını atlar);
böylece bütün uç testleri satır bazlı yalıtım gerçekten açıkken koşar. Test doğrudan veritabanına bakarken göç (süper) hesabını kullanır.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from fastapi.testclient import TestClient

from uygulama import kurulum
from uygulama.ana import uygulama_olustur
from uygulama.ayarlar import Ayarlar

YONETICI = "yonetici"
YONETICI_SIFRE = "Test-Yonetici-2026!"
BASLIK = {"X-Istek-Kaynagi": "constat-arayuz"}
UYGULAMA_HESABI, UYGULAMA_SIFRESI = "constat_uygulama", "Test-Uygulama-2026"


def uygulama_adresi(url: str) -> str:
    """Aynı veritabanının sınırlı uygulama hesabıyla adresi (kurulum adımı bu hesabı açar)."""
    p = urlsplit(url)
    return urlunsplit(p._replace(netloc=f"{UYGULAMA_HESABI}:{UYGULAMA_SIFRESI}@{p.hostname}:{p.port}"))


def kur(url: str) -> int:
    """Kurulum adımını çalıştırır (göçler + büro + ilk yönetici + sınırlı uygulama hesabı); son şema sürümünü döner."""
    return kurulum.calistir({"VERITABANI_GOC_URL": url, "VERITABANI_URL": uygulama_adresi(url), "ILK_YONETICI_KULLANICI": YONETICI,
                             "ILK_YONETICI_SIFRE": YONETICI_SIFRE, "SIFRE_MALIYETI": "4"})


def giris(istemci: TestClient, kullanici_adi: str = YONETICI, sifre: str = YONETICI_SIFRE) -> Any:
    return istemci.post("/api/oturum/giris", json={"kullanici_adi": kullanici_adi, "sifre": sifre}, headers=BASLIK)


@contextmanager
def calisan_uygulama(url: str, giris_yap: bool = True, **ayar: object) -> Iterator[TestClient]:
    """Şemayı kurar, uygulamayı gerçek açılış sırasıyla başlatır (yaşam döngüsü dahil), yönetici olarak girer ve istemciyi verir."""
    kur(url)
    uyg = uygulama_olustur(Ayarlar(veritabani_url=uygulama_adresi(url), sifre_maliyeti=4, sinirli_hesap_zorunlu=True, **ayar))  # type: ignore[arg-type]
    with TestClient(uyg) as istemci:
        if giris_yap:
            cevap = giris(istemci)
            assert cevap.status_code == 200, cevap.text
        yield istemci
