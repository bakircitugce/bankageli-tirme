"""
Pano, birinci parça (T-53; K-86): onay kuyruğunun her öğesinde belgenin KDV toplamı ve vadesi (faturanın ödeme bilgisinden; yoksa
null) — yalnız PANO açıkken; kapalıyken ne kuyrukta ne erteleme cevabında bu alanlar var (kural 8). Oturumda ozellikler.pano bayrağı
izler (ekran menüdeki bekleyen sayısını ve belge düğmelerini buna göre çizer).
Kırılırsa: onay ekranının özetinde KDV / vade yanlış ya da hep boş görünür; ya da kapalı özelliğin alanı gövdeye sızar.
"""

from __future__ import annotations

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True}
VARSAYILAN_KDV = "2572.00"  # fatura üreticisinin varsayılan kalemleri: 12.360,00 ve 500,00 TL, %20


def _hazirla(istemci) -> dict[str, dict]:  # type: ignore[no-untyped-def]
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    vadeli = fatura_xml(numara="ABC2026000000001", odeme={"kod": "42", "vade": "2026-11-05", "iban": "TR330006100519786457841326"})
    # Ödeme bilgisi var ama vadesi boş (PaymentDueDate boş): okuyucu boş metin yazar — kuyrukta null olmalı (bozmada yakalandı: ödemesiz
    # fatura bu durumu ölçmüyordu, orada ödeme alanı zaten null)
    odemeli_vadesiz = fatura_xml(numara="ABC2026000000003", odeme={"kod": "10", "iban": ""})
    for xml in (vadeli, fatura_xml(numara="ABC2026000000002"), odemeli_vadesiz):
        assert istemci.post(f"/api/mukellefler/{m}/belgeler", content=xml, headers=HAM).json()["oneri"] == 1
    return {o["numara"]: o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"]}


def test_pano_acikken_kuyrukta_kdv_ve_vade_var(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR, pano=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["pano"] is True
        ogeler = _hazirla(istemci)
        vadeli, vadesiz = ogeler["ABC2026000000001"], ogeler["ABC2026000000002"]
        assert (vadeli["kdv"], vadeli["vade"]) == (VARSAYILAN_KDV, "2026-11-05")
        assert (vadesiz["kdv"], vadesiz["vade"]) == (VARSAYILAN_KDV, None), "ödeme bilgisi olmayan faturada vade yok (boş metin değil)"
        assert ogeler["ABC2026000000003"]["vade"] is None, "ödeme bilgisi var, vadesi boş: yine null (ekran \"Yok\" der)"
        ertelenen = istemci.post(f"/api/onay/{vadeli['id']}/ertele", headers=BASLIK).json()
        assert (ertelenen["kdv"], ertelenen["vade"]) == (VARSAYILAN_KDV, "2026-11-05"), "erteleme cevabı da aynı öğe"


def test_pano_kapaliyken_govdede_kdv_ve_vade_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["pano"] is False
        oge = _hazirla(istemci)["ABC2026000000001"]
        assert "kdv" not in oge and "vade" not in oge
        ertelenen = istemci.post(f"/api/onay/{oge['id']}/ertele", headers=BASLIK).json()
        assert "kdv" not in ertelenen and "vade" not in ertelenen
