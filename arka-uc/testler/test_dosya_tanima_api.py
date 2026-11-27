"""
Tek yükleme kutusunun tanıma ucu (T-32 deneme): bayrak kapalıyken 404 ve oturumda özellik kapalı; açıkken dosyanın ne olduğunu söyler
ama HİÇBİR ŞEY KAYDETMEZ (belge, defter, mizan, ekstre yok); her tanıma denetim kaydına (ölçüm); boş gövde 400, bilinmeyen mükellef 404.
Kırılırsa: kapalı özellik ekrana sızar, "yalnız bakıyorum" denen dosya kaydedilir ya da tanımanın isabeti ölçülemez.
"""

from __future__ import annotations

import json
import uuid

import psycopg

from defter_fikstur import ALIS, SATIS, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama


def _baslik(ad: str) -> dict[str, str]:
    return {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": ad}


def _mukellef(istemci) -> str:
    return istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]


def test_bayrak_kapaliyken_404(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["tek_yukleme"] is False
        m = _mukellef(istemci)
        assert istemci.post(f"/api/mukellefler/{m}/dosya-tani", content=mizan_calisma_kitabi(), headers=_baslik("mizan.xlsx")).status_code == 404


def test_tanir_kaydetmez_ve_denetime_yazar(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, tek_yukleme=True, mizan_ice_aktarma=True, efatura_okuma=True, defter_ice_aktarma=True,
                          ekstre_okuma=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["tek_yukleme"] is True
        m = _mukellef(istemci)
        defter = istemci.post(f"/api/mukellefler/{m}/dosya-tani", content=defter_xlsx([ALIS, SATIS]), headers=_baslik("yevmiye.xlsx"))
        assert defter.status_code == 200, defter.text
        assert defter.json() == {"sonuc": "tanindi", "bicim": "xlsx", "tur": "defter", "adaylar": [], "neden": None,
                                 "ozet": {"fis": 2, "tutmayan": 0, "ilk": "2026-09-03", "son": "2026-09-10"}}
        fatura = istemci.post(f"/api/mukellefler/{m}/dosya-tani", content=fatura_xml(), headers=_baslik("fatura.xml")).json()
        assert (fatura["tur"], fatura["ozet"]["gelen"]) == ("efatura", 1)
        mizan = istemci.post(f"/api/mukellefler/{m}/dosya-tani", content=mizan_calisma_kitabi(), headers=_baslik("mizan.xlsx")).json()
        assert mizan["tur"] == "mizan"
        foto = istemci.post(f"/api/mukellefler/{m}/dosya-tani", content=b"\xff\xd8\xff\xe0" + b"\x00" * 64, headers=_baslik("z.jpg")).json()
        assert (foto["sonuc"], foto["neden"]) == ("taninmadi", "kapali"), "Z raporu kapalı: fotoğraf aday olmaz"
        assert istemci.post(f"/api/mukellefler/{m}/dosya-tani", content=b"", headers=_baslik("bos")).json()["kod"] == "dosya_bos"
        assert istemci.post(f"/api/mukellefler/{uuid.uuid4()}/dosya-tani", content=fatura_xml(), headers=_baslik("f.xml")).status_code == 404
        # Ekrana göre durum: tanınan defter, mizan ve fatura hiçbir yere yazılmadı
        assert istemci.get(f"/api/mukellefler/{m}/belgeler").json()["belgeler"] == []
        assert istemci.get(f"/api/mukellefler/{m}/defter/ozet").json()["yukleme_sayisi"] == 0
    with psycopg.connect(bos_veritabani) as bag:
        for tablo in ("belgeler", "defter_yuklemeleri", "mukellef_hesaplari", "ekstreler", "kayit_onerileri"):
            assert bag.execute(f"SELECT count(*) FROM {tablo}").fetchone()[0] == 0, f"{tablo}: tanıma kayıt yazmaz"
        kayitlar = bag.execute("SELECT ayrinti FROM denetim_kaydi WHERE islem = 'dosya_tani' ORDER BY id").fetchall()
        ayrintilar = [k[0] if isinstance(k[0], dict) else json.loads(k[0]) for k in kayitlar]
        assert [(a["dosya"], a["sonuc"], a["tur"]) for a in ayrintilar] == [
            ("yevmiye.xlsx", "tanindi", "defter"), ("fatura.xml", "tanindi", "efatura"), ("mizan.xlsx", "tanindi", "mizan"), ("z.jpg", "taninmadi", None)]
