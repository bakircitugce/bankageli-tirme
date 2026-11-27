"""
Yedek testlerinin ortak parçaları (T-12 b): karşılaştırılacak veri (mükellef, mizan, iki fatura, biri onaylı) ve uygulamanın o veriye
verdiği cevaplar; prova artığı sayımı; arşivin içini değiştirip yeni dosya yazan yardımcı (bozuk / kurcalanmış arşiv denemeleri).
"""

from __future__ import annotations

import json
import uuid
import zipfile
from collections.abc import Callable
from pathlib import Path

import psycopg

from efatura_fikstur import fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama import goc
from uygulama.yedek.arsiv import BILGI_DOSYASI
from yardimci import BASLIK

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True, "kayit_donemi": True}
SON_SURUM = goc.goclari_oku()[-1].surum


def veri(istemci) -> dict[str, object]:  # type: ignore[no-untyped-def]
    """Mükellef, mizan, iki fatura, biri onaylı; karşılaştırılacak cevapları döner."""
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": "3850123456"}, headers=BASLIK).json()["id"]
    istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"})
    for no in (1, 2):
        istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=f"ABC202600000000{no}"), headers={**HAM, "X-Dosya-Adi": f"f{no}.xml"})
    oneri = istemci.get("/api/onay/kuyruk").json()["oneriler"][0]
    assert istemci.post(f"/api/onay/{oneri['id']}/onayla", headers=BASLIK).status_code == 200
    return cevaplar(istemci, m)


def cevaplar(istemci, m: str) -> dict[str, object]:  # type: ignore[no-untyped-def]
    return {"mukellefler": istemci.get("/api/mukellefler").json(), "belgeler": istemci.get(f"/api/mukellefler/{m}/belgeler").json(),
            "kayitlar": istemci.get("/api/onay/kayitlar").json(), "hesaplar": istemci.get(f"/api/mukellefler/{m}/hesaplar").json(), "m": m}


def prova_artigi(url: str) -> int:
    with psycopg.connect(url) as bag:
        return bag.execute("SELECT count(*) FROM pg_database WHERE datname LIKE 'constat_prova_%'").fetchone()[0]


def arsivi_degistir(dosya: Path, degisiklik: Callable[[dict[str, bytes], dict], None]) -> Path:
    with zipfile.ZipFile(dosya) as zf:
        icerik = {ad: zf.read(ad) for ad in zf.namelist()}
    bilgi = json.loads(icerik[BILGI_DOSYASI])
    degisiklik(icerik, bilgi)
    icerik[BILGI_DOSYASI] = json.dumps(bilgi).encode("utf-8")
    yeni = dosya.with_name(f"degismis-{uuid.uuid4().hex[:6]}.zip")
    with zipfile.ZipFile(yeni, "w", zipfile.ZIP_DEFLATED) as zf:
        for ad, icerik_baytlari in icerik.items():
            zf.writestr(ad, icerik_baytlari)
    return yeni
