"""
Mizan uçları yevmiye defterini reddeder (T-33): mizan okuyucusu defterin sütun başlığını da kabul ettiği için defter mizan diye
kaydediliyordu (T-32 denemesinde görüldü: 200, 9 hesap, "tutuyor"). Artık 400 mizan_yevmiye_defteri; düzen, hesap planı ve yükleme
denetimi yazılmaz; ret ayrı bağlantıyla denetime yazılır (sayılır). Gerçek mizanlar (iki düzen) ve çözümleme ucu eskisi gibi.
Kırılırsa: yanlışlıkla mizan diye verilen yevmiye defteri mükellefin hesap planını sessizce bozar ya da gerçek mizan reddedilir.
"""

from __future__ import annotations

import psycopg

from defter_fikstur import ALIS, SATIS, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN
from ekstre_fikstur import ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi, mizan_ikinci_duzen
from uygulama.mizan.defter_reddi import yevmiye_defteri_mi
from yardimci import BASLIK, calisan_uygulama

DEFTER = defter_xlsx([ALIS, SATIS])


def _baslik(ad: str) -> dict[str, str]:
    return {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": ad}


def test_yevmiye_defteri_ayirt_edilir():
    assert yevmiye_defteri_mi(DEFTER) is True
    for icerik in (mizan_calisma_kitabi(), mizan_ikinci_duzen(), ziraat_gibi_xlsx(), b"duz metin", bytes(range(256))):
        assert yevmiye_defteri_mi(icerik) is False


def test_mukellef_mizan_ucu_defteri_reddeder_hicbir_sey_yazmaz(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
        cevap = istemci.post(f"/api/mukellefler/{m}/mizan", content=DEFTER, headers=_baslik("yevmiye.xlsx"))
        assert cevap.status_code == 400, cevap.text
        assert cevap.json()["kod"] == "mizan_yevmiye_defteri"
        assert istemci.get(f"/api/mukellefler/{m}/duzen").json()["kod"] == "duzen_yok"
        assert istemci.get(f"/api/mukellefler/{m}").json()["duzen_var"] is False
        # Gerçek mizanlar eskisi gibi: bütün hesaplı düzen ve müşavirin programının ikinci düzeni
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=_baslik("mizan.xlsx")).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_ikinci_duzen(), headers=_baslik("mizan2.xlsx")).status_code == 200
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'mizan_defter_reddi'").fetchone()[0] == 1, "ret sayılır"
        assert bag.execute("SELECT ayrinti->>'dosya' FROM denetim_kaydi WHERE islem = 'mizan_defter_reddi'").fetchone()[0] == "yevmiye.xlsx"
        assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'mizan_yukle'").fetchone()[0] == 2, "yalnız iki gerçek mizan yüklendi"


def test_cozumleme_ucu_de_defteri_reddeder(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True) as istemci:
        cevap = istemci.post("/api/mizan/cozumle", content=DEFTER, headers=_baslik("yevmiye.xlsx"))
        assert (cevap.status_code, cevap.json()["kod"]) == (400, "mizan_yevmiye_defteri")
        assert istemci.post("/api/mizan/cozumle", content=mizan_calisma_kitabi(), headers=_baslik("mizan.xlsx")).status_code == 200
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT hedef FROM denetim_kaydi WHERE islem = 'mizan_defter_reddi'").fetchall() == [("cozumle",)]
