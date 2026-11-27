"""
Test veritabanı — gerçek PostgreSQL üzerinde (göçler ve sorgular sahte veritabanıyla sınanmaz).

- TEST_VERITABANI_URL tanımlıysa o sunucu kullanılır (ör. kutu/compose.yaml'daki geliştirme veritabanı).
- Yoksa Docker ile geçici `postgres:16-alpine` başlatılır (yalnız 127.0.0.1'e, rastgele kapıya), oturum sonunda silinir.
- Docker da yoksa testler AÇIK HATA verir; sessizce atlanmaz.
- Her test kendi boş veritabanını alır (`bos_veritabani`), test bitince silinir.

Görüntü okuma motoru isteyen testler (T-18, `@pytest.mark.goruntu_motoru`): motor (Tesseract) ve modelleri (tur, eng, osd) kurulum
paketinde gelir; geliştirme bilgisayarında motor ya da modeli yoksa bu testler GEREKÇESİYLE atlanır ve kutuda koşar (AGENTS.md §4: docker
build --target deneme). Kutuda GORUNTU_MOTORU_ZORUNLU verilir: motor ya da model yoksa test atlanmaz, AÇIK hata verir — paketten motor ya
da model düşerse fark edilir.

Derlenmiş kod (T-40, K-71): kutuda (`--target deneme`) uygulama makine koduna derlenmiş tek modüldür ve testler onunla koşar — paket neyse
o sınanır. Kutu DERLENMIS_KOD verir: içe aktarılan uygulama derlenmiş değilse (kaynak kod sızmış ya da yol karışmış) koşu hiç başlamaz.
"""

from __future__ import annotations

import functools
import os
import subprocess
import time
import uuid
from collections.abc import Iterator

import psycopg
import pytest


def _docker(*argumanlar: str) -> str:
    return subprocess.run(["docker", *argumanlar], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture(scope="session")
def pg_sunucu() -> Iterator[str]:
    hazir = os.environ.get("TEST_VERITABANI_URL", "").strip()
    if hazir:
        yield hazir
        return
    ad = f"constat-test-{uuid.uuid4().hex[:8]}"
    sifre = uuid.uuid4().hex
    try:
        _docker("run", "-d", "--rm", "--name", ad, "-e", f"POSTGRES_PASSWORD={sifre}", "-p", "127.0.0.1::5432", "postgres:16-alpine")
    except (FileNotFoundError, subprocess.CalledProcessError) as hata:
        pytest.fail(f"Test veritabanı başlatılamadı: Docker gerekli ya da TEST_VERITABANI_URL verin ({hata})")
    try:
        kapi = _docker("port", ad, "5432/tcp").splitlines()[0].rsplit(":", 1)[1]
        url = f"postgresql://postgres:{sifre}@127.0.0.1:{kapi}/postgres"
        bitis = time.monotonic() + 60
        while True:
            try:
                with psycopg.connect(url, connect_timeout=2) as bag:
                    bag.execute("SELECT 1")
                break
            except psycopg.Error:
                if time.monotonic() > bitis:
                    raise
                time.sleep(0.5)
        yield url
    finally:
        subprocess.run(["docker", "rm", "-f", ad], capture_output=True, text=True)


@pytest.fixture
def bos_veritabani(pg_sunucu: str) -> Iterator[str]:
    """Sunucuda boş veritabanı açar, adresini verir, test bitince siler."""
    ad = f"t_{uuid.uuid4().hex[:12]}"
    with psycopg.connect(pg_sunucu, autocommit=True) as bag:
        bag.execute(f"CREATE DATABASE {ad}")
    yield pg_sunucu.rsplit("/", 1)[0] + "/" + ad
    with psycopg.connect(pg_sunucu, autocommit=True) as bag:
        bag.execute(f"DROP DATABASE IF EXISTS {ad} WITH (FORCE)")


def pytest_sessionstart(session: pytest.Session) -> None:
    """T-40: DERLENMIS_KOD verilmişse uygulama derlenmiş modül olmalı; değilse testler kaynak kodu sınar, yeşil sonuç paketi kanıtlamaz."""
    if not os.environ.get("DERLENMIS_KOD", "").strip():
        return
    import uygulama  # noqa: PLC0415

    if not hasattr(uygulama, "__compiled__"):
        pytest.exit(f"DERLENMIS_KOD verildi ama içe aktarılan uygulama derlenmiş değil ({uygulama.__file__}): testler paketi sınamıyor",
                    returncode=1)


@functools.cache
def _motor_eksigi() -> str | None:
    """Motor hazır değilse nedeni (oturum başına bir kez bakılır)."""
    from uygulama.goruntu import motor  # noqa: PLC0415

    if not motor.kullanilabilir():
        return "görüntü okuma motoru (Tesseract) yok"
    eksik = motor.eksik_modeller()
    return f"görüntü okuma motorunda model eksik: {', '.join(eksik)}" if eksik else None


def pytest_runtest_setup(item: pytest.Item) -> None:
    if item.get_closest_marker("goruntu_motoru") is None or (neden := _motor_eksigi()) is None:
        return
    if os.environ.get("GORUNTU_MOTORU_ZORUNLU", "").strip():
        pytest.fail(f"{neden}; bu ortamda zorunlu (GORUNTU_MOTORU_ZORUNLU): paket motoru eksik taşıyor")
    pytest.skip(f"{neden}; bu test kutuda koşar (AGENTS.md §4)")
