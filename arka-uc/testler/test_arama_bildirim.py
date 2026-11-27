"""
Üst çubuk (T-55; K-86): genel arama — mükellef (unvan, VKN), fatura (numara, karşı taraf, karşı tarafın VKN'si; önerisi ve durumu),
hesap (kod, ad); Türkçe harflerde büyük-küçük ve noktalı-noktasız fark etmez (Python ve SQL katlaması aynı); "%" ve "_" düz harf; grup
başına en çok 5; başka büronun kaydı yok; kapalı özelliğin grubu yok; bayrak kapalıyken 404, kısa aramada 400. Bildirim zili — onay
bekleyen, mizanı eski / yok, lisans bitiyor, yedek (yalnız yöneticiye, Yedekler sayfasıyla aynı uyarılar); durum düzelince düşer.
Kırılırsa: "gıda" yazan "GIDA"yı bulamaz, "%" her şeyi getirir, başka büronun faturası görünür, kapalı özellik sızar; zil yanlış sayı
gösterir, personele yedek uyarısı gider ya da düzelen durum zilde kalır.
"""

from __future__ import annotations

from datetime import timedelta

import psycopg
import pytest

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from test_lisans_api import ZORUNLU, _anahtar, _bugun, _kaydet
from uygulama.arama import metin
from yardimci import BASLIK, calisan_uygulama, giris

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
ARAMA = {"pano": True, "efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True, "mizan_ice_aktarma": True}


def _mukellef(istemci, unvan: str, vkn: str, mizan: bool = True) -> str:  # type: ignore[no-untyped-def]
    m = istemci.post("/api/mukellefler", json={"unvan": unvan, "vkn": vkn}, headers=BASLIK).json()["id"]
    if mizan:
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    return m


def _fatura(istemci, m: str, numara: str, **secenek: object) -> None:  # type: ignore[no-untyped-def]
    assert istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, **secenek), headers={**HAM, "X-Dosya-Adi": "f.xml"}).status_code == 200


def _ara(istemci, q: str) -> dict:  # type: ignore[no-untyped-def]
    cevap = istemci.get("/api/ara", params={"q": q})
    assert cevap.status_code == 200, cevap.text
    return cevap.json()


def test_katlama_python_ve_sql_ayni(bos_veritabani: str):
    ornekler = ["GIDA", "gıda", "Gida", "İSTANBUL", "istanbul", "IŞIK", "ışık", "ŞEKER", "Çağ", "ÜNLÜ", "Öz", "ABC2026"]
    with psycopg.connect(bos_veritabani) as bag:
        for s in ornekler:
            sql = bag.execute(f"SELECT {metin.katlama_sql('%s::text')}", (s,)).fetchone()[0]
            assert sql == metin.katla(s), s
    assert metin.katla("GIDA") == metin.katla("gıda") == metin.katla("Gida") == "gida"
    assert metin.katla("İSTANBUL") == metin.katla("istanbul") and metin.katla("IŞIK") == metin.katla("ışık") == "isik"
    assert metin.icinde("%5_a\\") == "%\\%5\\_a\\\\%", "LIKE işaretleri kaçırılır"
    assert metin.basinda("320.0") == "320.0%"


def test_bayrak_kapaliyken_404_kisa_aramada_400(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **{**ARAMA, "pano": False}) as istemci:
        assert istemci.get("/api/ara", params={"q": "gida"}).status_code == 404
        assert istemci.get("/api/bildirimler").status_code == 404
    with calisan_uygulama(bos_veritabani, **ARAMA) as istemci:
        kisa = istemci.get("/api/ara", params={"q": " a "})
        assert (kisa.status_code, kisa.json()["kod"], kisa.json()["alan"]) == (400, "gecersiz_istek", "q")
        assert _ara(istemci, "  ab  ")["q"] == "ab", "baştaki ve sondaki boşluk atılır"
        assert len(_ara(istemci, "x" * 80)["q"]) == 60, "uzun arama kırpılır"


def test_mukellef_fatura_hesap_bulunur(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **ARAMA) as istemci:
        m = _mukellef(istemci, "Örnek Gıda Ltd.", MUKELLEF_VKN)
        for i in range(1, 7):
            _fatura(istemci, m, f"ABC202600000000{i}", tarih=f"2026-10-0{i}")
        with psycopg.connect(bos_veritabani) as bag:  # başka büro: adı da faturası da benziyor, görünmemeli
            buro = bag.execute("INSERT INTO burolar (ad) VALUES ('Başka Büro') RETURNING id").fetchone()[0]
            b = bag.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'Gıda Başka A.Ş.', %s) RETURNING id", (buro, BASKA_VKN)).fetchone()[0]
            bag.execute("INSERT INTO belgeler (buro_id, mukellef_id, tur, yon, ettn, numara, tarih, karsi_taraf_unvan, odenecek, kdv, tutarli, icerik) "
                        "VALUES (%s, %s, 'efatura', 'gelen', 'e-baska', 'ABC2026000000099', '2026-11-01', 'Yıldız Yem San. A.Ş.', 10, 0, true, '{}')", (buro, b))
            # Bu büronun banka günü fişi de belge (tur 'banka') ama fatura değil: fatura aramasında çıkmamalı
            bag.execute("INSERT INTO belgeler (buro_id, mukellef_id, tur, yon, ettn, numara, tarih, karsi_taraf_unvan, odenecek, kdv, tutarli, icerik) "
                        "SELECT buro_id, id, 'banka', 'giden', 'BANKA:102.01:2026-10-07', 'ABC2026000000077', '2026-10-07', 'Ziraat', 10, 0, true, '{}' "
                        "FROM mukellefler WHERE id = %s", (m,))

        for q in ("gida", "GIDA", "gıda", "örnek GIDA"):
            assert [x["unvan"] for x in _ara(istemci, q)["mukellefler"]] == ["Örnek Gıda Ltd."], q
        assert [x["id"] for x in _ara(istemci, MUKELLEF_VKN[:5])["mukellefler"]] == [m], "VKN'nin başıyla"

        bul = _ara(istemci, "abc2026000000001")["faturalar"]
        assert [(f["numara"], f["mukellef"], f["karsi_taraf"], f["oneri_durumu"]) for f in bul] == [
            ("ABC2026000000001", "Örnek Gıda Ltd.", "Yıldız Yem San. A.Ş.", "bekliyor")] and bul[0]["oneri_id"]
        assert (bul[0]["odenecek"], bul[0]["para_birimi"], bul[0]["tarih"], bul[0]["yon"], bul[0]["tur"]) == ("15432.00", "TRY", "2026-10-01", "gelen", "efatura")
        yildiz = _ara(istemci, "YILDIZ yem")["faturalar"]
        assert len(yildiz) == 5 and [f["numara"] for f in yildiz] == [f"ABC202600000000{i}" for i in range(6, 1, -1)], "en çok 5, yeniden eskiye"
        assert len(_ara(istemci, SATICI_VKN[:6])["faturalar"]) == 5, "karşı tarafın VKN'sinin başıyla"
        assert istemci.post(f"/api/onay/{bul[0]['oneri_id']}/onayla", headers=BASLIK).status_code == 200
        assert _ara(istemci, "ABC2026000000001")["faturalar"][0]["oneri_durumu"] == "onaylandi"

        hesaplar = _ara(istemci, "320.01")["hesaplar"]
        assert hesaplar and all(h["kod"].startswith("320.01") and h["mukellef_id"] == m for h in hesaplar)
        assert "153.01.001" in [h["kod"] for h in _ara(istemci, "ticari mal")["hesaplar"]], "adla; İ / i farkı yok"

        assert _ara(istemci, "ABC2026000000077")["faturalar"] == [], "banka fişi fatura değil"
        hic = _ara(istemci, "%%")
        assert (hic["mukellefler"], hic["faturalar"], hic["hesaplar"]) == ([], [], []), "% düz harf: her şeyi getirmez"
        assert _ara(istemci, "__")["mukellefler"] == []


def test_kapali_ozelligin_grubu_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, pano=True) as istemci:
        _mukellef(istemci, "Örnek Gıda Ltd.", MUKELLEF_VKN, mizan=False)
        assert set(_ara(istemci, "gida")) == {"q", "mukellefler"}
        assert istemci.get("/api/bildirimler").json() == {"bildirimler": []}, "onay, mizan, yedek kapalı; lisans zorunlu değil"


def test_bildirimler_onay_ve_mizan(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **ARAMA) as istemci:
        a = _mukellef(istemci, "Alfa Gıda Ltd.", MUKELLEF_VKN)
        _mukellef(istemci, "Beta İnşaat A.Ş.", BASKA_VKN, mizan=False)
        c = _mukellef(istemci, "Can Yapı Ltd.", SATICI_VKN)
        for no in ("ABC2026000000001", "ABC2026000000002"):
            _fatura(istemci, a, no)
        with psycopg.connect(bos_veritabani) as bag:
            bag.execute("UPDATE mukellef_duzenleri SET yuklendi = now() - interval '40 days' WHERE mukellef_id = %s", (c,))
            buro = bag.execute("INSERT INTO burolar (ad) VALUES ('Başka Büro') RETURNING id").fetchone()[0]
            bag.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'Mizansız Başka', %s)", (buro, MUKELLEF_VKN))
        assert istemci.get("/api/bildirimler").json()["bildirimler"] == [
            {"tur": "onay_bekleyen", "sayi": 2}, {"tur": "mizan_eski", "sayi": 1}, {"tur": "mizan_yok", "sayi": 1}]
        for o in istemci.get("/api/onay/kuyruk").json()["oneriler"]:
            assert istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK).status_code == 200
        assert istemci.post(f"/api/mukellefler/{c}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        assert istemci.get("/api/bildirimler").json()["bildirimler"] == [{"tur": "mizan_yok", "sayi": 1}], "düzelen durum düşer"


def test_bildirimler_lisans_ve_yedek(bos_veritabani: str, monkeypatch: pytest.MonkeyPatch):
    with calisan_uygulama(bos_veritabani, pano=True, yedekler=True, **ZORUNLU) as istemci:
        kurulum = istemci.get("/api/lisans").json()["kurulum"]
        assert _kaydet(istemci, _anahtar(kurulum, gun=200)).status_code == 200
        assert [b["tur"] for b in istemci.get("/api/bildirimler").json()["bildirimler"]] == ["yedek"], "bitişi uzak lisans zile düşmez"
        assert _kaydet(istemci, _anahtar(kurulum, gun=10, baslangic=_bugun() - timedelta(days=365))).status_code == 200  # yıllık: eşik 30 gün
        yedek = istemci.get("/api/yedekler").json()["uyarilar"]
        assert yedek, "deneme kurulumunda yedek uyarısı var (parola, ikinci yer, yedek yok)"
        assert istemci.get("/api/bildirimler").json()["bildirimler"] == [{"tur": "lisans_bitiyor", "kalan_gun": 10}, {"tur": "yedek", "uyarilar": yedek}]
        assert istemci.post("/api/kullanicilar", json={"kullanici_adi": "personel1", "ad_soyad": "Deneme Personel", "sifre": "Personel-Sifre-77",
                                                         "rol": "personel"}, headers=BASLIK).status_code in (200, 201)
        assert istemci.post("/api/oturum/cikis", headers=BASLIK).status_code in (200, 204)
        assert giris(istemci, "personel1", "Personel-Sifre-77").status_code == 200
        assert istemci.get("/api/bildirimler").json()["bildirimler"] == [{"tur": "lisans_bitiyor", "kalan_gun": 10}], "yedek yalnız yöneticiye"
