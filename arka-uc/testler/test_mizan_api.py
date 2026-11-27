"""
Mizan adresi: bayrak kapalıyken yok, kaynak başlığı şart, oturum şart, boyut ve biçim hataları kodlu. Kırılırsa: kapalı özellik dışarı
açılır, başka bir sitenin formu dosya yükleyebilir ya da bozuk dosya 500 verir.
"""

from __future__ import annotations

from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}


def test_bayrak_kapaliyken_adres_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        cevap = istemci.post("/api/mizan/cozumle", content=mizan_calisma_kitabi(), headers=HAM)
    assert cevap.status_code == 404 and cevap.json()["kod"] == "bulunamadi"


def test_kaynak_basligi_olmadan_403(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True) as istemci:
        cevap = istemci.post("/api/mizan/cozumle", content=mizan_calisma_kitabi(), headers={"Content-Type": "application/octet-stream"})
    assert cevap.status_code == 403 and cevap.json() == {"kod": "kaynak_yok", "mesaj": "İstek kaynağı tanınmadı"}


def test_mizan_cozumlenir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True) as istemci:
        cevap = istemci.post("/api/mizan/cozumle", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "ornek.xlsx"})
    assert cevap.status_code == 200
    govde = cevap.json()
    assert govde["toplamlar"]["tutuyor"] is True and govde["kayit_sayisi"] > 40 and govde["bulgu_sayilari"]["numaralandirma_kirik"] == 1


def test_bozuk_bos_ve_buyuk_dosya_kodlu_hata(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, mizan_ice_aktarma=True, dosya_en_cok_mb=1) as istemci:
        bozuk = istemci.post("/api/mizan/cozumle", content=b"excel degil", headers=HAM)
        bos = istemci.post("/api/mizan/cozumle", content=b"", headers=HAM)
        buyuk = istemci.post("/api/mizan/cozumle", content=b"0" * (1024 * 1024 + 1), headers=HAM)
    assert bozuk.status_code == 400 and bozuk.json()["kod"] == "mizan_okunamadi"
    assert bos.status_code == 400 and bos.json()["kod"] == "dosya_bos"
    assert buyuk.status_code == 413 and buyuk.json()["kod"] == "cok_buyuk"
