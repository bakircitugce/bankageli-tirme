"""
Onay sayılarında mükellef süzgeci (T-32 deneme: mükellef sayfasının "Bekleyen işler"i): ?mukellef_id= verilince yalnız o mükellefin
önerileri sayılır (bekleyen, kararlar, kalibrasyon); verilmezse büronun hepsi (Bugün sayfasının eski davranışı). Kuyruk listesi 500'de
kesildiği için mükellefin sayısı listeden çıkarılmaz, buradan gelir.
Kırılırsa: mükellef sayfası başka mükelleflerin bekleyen belgelerini de sayar ya da Bugün sayfasının büro toplamı bozulur.
"""

from __future__ import annotations

import uuid

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}


def _mukellef(istemci, unvan: str, vkn: str) -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": unvan, "vkn": vkn}, headers=BASLIK).json()["id"]
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
    return m


def _karar(sayilar: dict) -> int:
    return sum(int(s["karar"]) for s in sayilar["kalibrasyon"].values())


def test_mukellef_suzgeci(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, efatura_okuma=True, kayit_onerisi=True, mizan_ice_aktarma=True, onay_kuyrugu=True) as istemci:
        a = _mukellef(istemci, "Örnek Gıda Ltd.", MUKELLEF_VKN)
        b = _mukellef(istemci, "Başka Firma A.Ş.", BASKA_VKN)
        for numara in ("ABC2026000000001", "ABC2026000000002"):
            assert istemci.post(f"/api/mukellefler/{a}/belgeler", content=fatura_xml(numara=numara), headers=HAM).json()["oneri"] == 1
        assert istemci.post(f"/api/mukellefler/{b}/belgeler", content=fatura_xml(numara="ABC2026000000003", alici=(BASKA_VKN, "Başka Firma A.Ş.")),
                            headers=HAM).json()["oneri"] == 1
        ilk = istemci.get("/api/onay/kuyruk", params={"mukellef_id": a}).json()["oneriler"][0]
        assert istemci.post(f"/api/onay/{ilk['id']}/onayla", headers=BASLIK).status_code == 200

        buro = istemci.get("/api/onay/sayilar").json()
        sa = istemci.get("/api/onay/sayilar", params={"mukellef_id": a}).json()
        sb = istemci.get("/api/onay/sayilar", params={"mukellef_id": b}).json()
        assert (buro["bekleyen"], buro["onaylanan"], _karar(buro)) == (2, 1, 1), "süzgeçsiz: büronun hepsi"
        assert (sa["bekleyen"], sa["onaylanan"], _karar(sa)) == (1, 1, 1)
        assert (sb["bekleyen"], sb["onaylanan"], _karar(sb)) == (1, 0, 0)
        assert istemci.get("/api/onay/sayilar", params={"mukellef_id": str(uuid.uuid4())}).json()["bekleyen"] == 0
        assert istemci.get("/api/onay/sayilar", params={"mukellef_id": "yanlis"}).status_code in (400, 422), "kimlik biçimi denetlenir"
