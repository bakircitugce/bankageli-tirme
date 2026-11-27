"""
Mizan yokken yeni cari kodu (T-45, K-80; Tuğçe'nin kabul denemesi, 23.11): eskiden mizan yokken her yeni cariye kökün kendisi (320)
öneriliyordu ve ikinci firma onayda "kod başka firmaya verilmiş" (409) hatasına düşüyordu. Artık her karşı taraf, bilinen kodların
üstünden sıralı kendi kodunu alır (hiç bilinen kod yoksa 320.01.001); öneride "mizan yok, kod programda dolu olabilir" uyarısı çıkar.
409 cevabı kodun kime verildiğini ve sıradaki boş kodu söyler (bu karşı tarafın kendi bekleyen kodu dolu sayılmaz).
Kırılırsa: mizansız mükellefte ikinci yeni firma onaylanamaz ya da iki firma tek cariye yazılır; uyarısız kod programda başka bir
cariyle çakışır; müşavir hangi kodu yazacağını bilemez.
"""

from __future__ import annotations

from datetime import date

import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, fatura_xml
from uygulama.kimlik import vkn_kontrol_hanesi
from uygulama.oneri import plan_secici
from uygulama.oneri.cari_kodu import kod_belirsizligi, mizansiz_cari_kodu
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True}
UCUNCU_VKN = "246813579" + vkn_kontrol_hanesi("246813579")
YAMAN, YUNUS = (BASKA_VKN, "Yaman Tarım Ltd."), (UCUNCU_VKN, "Yunus Hırdavat A.Ş.")


@pytest.mark.parametrize(("dolu", "beklenen"), [
    ({}, "120.01.001"),  # hiç bilinen kod yok: en yaygın düzen
    ({"120.01.007": "A", "120.01.002": "B"}, "120.01.008"),  # bilinenlerin en büyüğü + 1 (boşluk yeniden kullanılmaz)
    ({"120.005": "A", "120.007": "B"}, "120.008"),  # düz düzen: cariler doğrudan kökün altında
    ({"120.01.003": "A", "120.01.004": "B", "120.002": "C"}, "120.01.005"),  # en kalabalık üst hesap
    ({"120": "ESKİ HATALI ONAY", "320.01.009": "SATICI"}, "120.01.001"),  # kökün kendisi ve başka kökün kodu sayılmaz
])
def test_mizansiz_kod_bilinenlerin_ustunden_sirali(dolu: dict[str, str], beklenen: str):
    assert mizansiz_cari_kodu("120", dolu) == beklenen


def test_mizan_yokken_cari_secimi_kokun_kendisi_degil_sirali_kod():
    secim = plan_secici.cari_sec(None, "320", "Yıldız Yem San. A.Ş.", {"320.01.001": "YAMAN TARIM LTD."})
    assert (secim.kod, secim.ad, secim.durum, secim.yeni) == ("320.01.002", "YILDIZ YEM SAN. A.Ş.", "yeni", True)
    assert kod_belirsizligi(None, date(2026, 11, 25)) == {"neden": "mizan_yok"}


def _yukle(istemci, m: str, numara: str, **secenekler: object) -> dict:
    sonuc = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih="2026-11-10", **secenekler), headers=HAM).json()
    assert sonuc["eklenen"] == 1 and sonuc["oneri"] == 1, sonuc
    return istemci.get(f"/api/mukellefler/{m}/belgeler/{sonuc['belgeler'][0]['id']}/oneri").json()


def _cari(oneri: dict) -> str:
    return next(x["hesap_kodu"] for x in oneri["satirlar"] if x["hesap_kodu"].startswith("320"))


def _cariyle(oneri: dict, kod: str) -> list[dict[str, object]]:
    return [{"hesap_kodu": kod if x["hesap_kodu"].startswith("320") else x["hesap_kodu"], "hesap_adi": x["hesap_adi"], "borc": x["borc"],
             "alacak": x["alacak"]} for x in oneri["satirlar"]]


def test_mizansiz_mukellefte_iki_yeni_firma_ayri_kodla_onaylanir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]  # mizan yok
        o1, o2 = _yukle(istemci, m, "ABC2026000000001"), _yukle(istemci, m, "ABC2026000000002", satici=YAMAN)
        o3 = _yukle(istemci, m, "ABC2026000000003")  # yine birinci firma
        assert [_cari(o) for o in (o1, o2, o3)] == ["320.01.001", "320.01.002", "320.01.001"], "farklı firma ayrı kod; aynı firma aynı kod"
        uyari = next(n for n in o2["nedenler"] if n["kod"] == "cari_kodu_belirsiz")
        assert uyari["ayrinti"] == {"neden": "mizan_yok", "hesap": "320.01.002"}, uyari
        yeni = next(n for n in o2["nedenler"] if n["kod"] == "cari_yeni")
        assert yeni["ayrinti"]["mizansiz"] is True, yeni  # ekran "mükellefin düzeniyle" demez: düzen yok, sıralı kod
        for o in (o1, o2):  # 🔴 eskiden ikisine de 320 öneriliyordu, ikinci firma 409 cari_kodu_baskasinda alıyordu
            cevap = istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK)
            assert cevap.status_code == 200, cevap.text
        # Üçüncü firma yanlışlıkla birincinin koduna yazılmak istenirse yazılmaz: kimin olduğu ve sıradaki boş kod söylenir
        o4 = _yukle(istemci, m, "ABC2026000000004", satici=YUNUS)
        assert _cari(o4) == "320.01.003"
        cevap = istemci.post(f"/api/onay/{o4['id']}/duzelt", json={"satirlar": _cariyle(o4, "320.01.001")}, headers=BASLIK)
        govde = cevap.json()
        assert (cevap.status_code, govde["kod"], govde["hesap_kodu"], govde["siradaki"]) == (409, "cari_kodu_baskasinda", "320.01.001", "320.01.003"), cevap.text
        assert "YILDIZ" in govde["hesap_adi"], govde
