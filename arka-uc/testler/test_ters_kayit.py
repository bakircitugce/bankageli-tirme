"""
Kaydın tarihleri ve ters kayıt (T-17, K-20): onayda fiş tarihi ve KDV dönemi belgeden gelir; belge kapanmış aya düşüyorsa
seçilmeden yazılmaz, seçim kurallara uyar; önceki yıl faturası uyarıyla yazılır. Onaylı kayıt yerinde değişmez (önerisi yeniden
üretilemez — bayraktan bağımsız). Ters kayıt: satırlar ters, aslına bağlı, asıl "ters_cevrildi"; ikinci kez ve tersin tersi
yok; kapanmış KDV döneminde KDV düzeltmesi insana; yeniden onaya giden belge doğru yeni kaydı alır. Bayrak kapalıyken T-17
alanları gövdelerde yok, ters kayıt ucu yok.
Kırılırsa: onaylı kayıt sessizce değişir, beyan edilmiş aya kayıt düşer ya da düzeltmenin izi kaybolur.
"""

from __future__ import annotations

from datetime import date

import psycopg
import pytest

from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.donem import servis
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "fatura.xml"}
MIZAN = {**BASLIK, "Content-Type": "application/octet-stream", "X-Dosya-Adi": "mizan.xlsx"}
BAYRAKLAR = {"efatura_okuma": True, "kayit_onerisi": True, "mizan_ice_aktarma": True, "onay_kuyrugu": True}


def _ortam(istemci) -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": "Örnek Gıda Ltd.", "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]
    assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers=MIZAN).status_code == 200
    return m


@pytest.fixture
def ortam(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, kayit_donemi=True, **BAYRAKLAR) as istemci:
        yield istemci, _ortam(istemci)


def _yukle(istemci, m: str, numara: str, tarih: str) -> tuple[str, str]:
    """(belge, öneri) kimlikleri."""
    sonuc = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara, tarih=tarih), headers=HAM).json()
    belge_id = sonuc["belgeler"][0]["id"]
    oneri = next(o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["belge_id"] == belge_id)
    return belge_id, oneri["id"]


def _onayla(istemci, oneri_id: str, **tarihler: str):
    return istemci.post(f"/api/onay/{oneri_id}/onayla", json=tarihler or None, headers=BASLIK)


def _kayitlar(istemci, belge_id: str) -> list[dict]:
    return [k for k in istemci.get("/api/onay/kayitlar").json()["kayitlar"] if k["belge_id"] == belge_id]


def _kapat(istemci, m: str, ay: str) -> None:
    assert istemci.post(f"/api/mukellefler/{m}/donem/kapat", json={"ay": ay, "bekleyenle": True}, headers=BASLIK).status_code == 200


def test_kayit_tarihleri_varsayilan_ve_kapanmis_ayda_secim(ortam):
    istemci, m = ortam
    _, o1 = _yukle(istemci, m, "ABC2026000000001", "2026-08-10")
    s1 = _onayla(istemci, o1).json()
    assert (s1["fis_tarihi"], s1["kdv_donemi"], s1["uyarilar"]) == ("2026-08-10", "2026-08", []), "varsayılan belgeden"
    b2, o2 = _yukle(istemci, m, "ABC2026000000002", "2026-08-12")
    _kapat(istemci, m, "2026-08")
    oge = next(o for o in istemci.get("/api/onay/kuyruk").json()["oneriler"] if o["id"] == o2)
    assert oge["kapanmis_ay"] == "2026-08", "kuyruk ekranın varsayılanı kurması için kapanmış ayı taşır"
    secimsiz = _onayla(istemci, o2)
    assert (secimsiz.status_code, secimsiz.json()["kod"], secimsiz.json()["secim_gerekli"]) == (409, "donem_kapali", True), "program kaydırmaz, sorar"
    for tarihler, kod, alan in (({"fis_tarihi": "2026-08-12", "kdv_donemi": "2026-09"}, "donem_kapali", "fis_tarihi"),
                                ({"fis_tarihi": "2026-09-01", "kdv_donemi": "2026-08"}, "donem_kapali", "kdv_donemi"),
                                ({"fis_tarihi": "2026-08-11", "kdv_donemi": "2026-09"}, "fis_tarihi_belgeden_once", "fis_tarihi"),
                                ({"fis_tarihi": "2026-09-01", "kdv_donemi": "2026-07"}, "kdv_donemi_belgeden_once", "kdv_donemi"),
                                ({"fis_tarihi": "01.09.2026", "kdv_donemi": "2026-09"}, "gecersiz_istek", "fis_tarihi")):
        cevap = _onayla(istemci, o2, **tarihler)
        assert (cevap.json()["kod"], cevap.json()["alan"]) == (kod, alan), tarihler
    assert _kayitlar(istemci, b2) == [], "reddedilen istek kayıt yazmaz"
    s2 = _onayla(istemci, o2, fis_tarihi="2026-09-03", kdv_donemi="2026-09").json()
    assert (s2["durum"], s2["fis_tarihi"], s2["kdv_donemi"]) == ("onaylandi", "2026-09-03", "2026-09")
    k2 = _kayitlar(istemci, b2)[0]
    assert (k2["fis_tarihi"], k2["kdv_donemi"], k2["tur"], k2["durum"]) == ("2026-09-03", "2026-09", "olagan", "gecerli")


def test_onceki_yil_faturasi_uyarili_yazilir(ortam):
    istemci, m = ortam
    _, o = _yukle(istemci, m, "ABC2025000000009", "2025-12-20")
    s = _onayla(istemci, o, fis_tarihi="2026-01-05", kdv_donemi="2026-01").json()
    assert (s["durum"], s["uyarilar"]) == ("onaylandi", ["onceki_yil_faturasi"]), "681 / 689 ve KDV süresi müşavirin kararı: uyarı, ret değil"


@pytest.mark.parametrize("t17", [True, False])
def test_onayli_kayit_yerinde_degismez(bos_veritabani: str, t17: bool):
    with calisan_uygulama(bos_veritabani, kayit_donemi=t17, **BAYRAKLAR) as istemci:
        m = _ortam(istemci)
        belge_id, oneri_id = _yukle(istemci, m, "ABC2026000000001", "2026-08-10")
        assert _onayla(istemci, oneri_id).status_code == 200
        yeniden = istemci.post(f"/api/mukellefler/{m}/belgeler/{belge_id}/oneri", headers=BASLIK)
        assert (yeniden.status_code, yeniden.json()["kod"]) == (409, "kayit_var"), "🔴 eskiden öneri kuyruğa döner, ikinci onay kaydın üstüne yazardı"
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT count(*), min(karar) FROM kayitlar").fetchone() == (1, "onay")
            assert bag.execute("SELECT durum FROM kayit_onerileri").fetchone()[0] == "onaylandi"


def test_gecerli_kayit_varken_ikinci_kayit_yazilmaz(ortam, bos_veritabani: str):
    """Öneri herhangi bir yoldan yeniden "bekliyor"a düşse de (eski bir yol, elle müdahale) onaylı kayıt varken ikinci kayıt
    yazılmaz: 409 kayit_var, öneri bekliyor kalır. Kırılırsa: aynı belge iki kez deftere girer ya da kullanıcı 500 görür."""
    istemci, m = ortam
    belge_id, oneri_id = _yukle(istemci, m, "ABC2026000000001", "2026-08-10")
    assert _onayla(istemci, oneri_id).status_code == 200
    with psycopg.connect(bos_veritabani) as bag:
        bag.execute("UPDATE kayit_onerileri SET durum = 'bekliyor', karar_veren = '', karar_zamani = NULL WHERE id = %s", (oneri_id,))
    ikinci = _onayla(istemci, oneri_id)
    assert (ikinci.status_code, ikinci.json()["kod"]) == (409, "kayit_var")
    assert len(_kayitlar(istemci, belge_id)) == 1
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT durum FROM kayit_onerileri WHERE id = %s", (oneri_id,)).fetchone()[0] == "bekliyor", "reddedilen karar hiçbir şey yazmaz"


def test_ters_kayit_ve_yeniden_onay(ortam, bos_veritabani: str):
    istemci, m = ortam
    belge_id, oneri_id = _yukle(istemci, m, "ABC2026000000001", "2026-08-10")
    assert _onayla(istemci, oneri_id).status_code == 200
    asil = _kayitlar(istemci, belge_id)[0]
    cevap = istemci.post(f"/api/onay/kayitlar/{asil['id']}/ters", json={"gerekce": "Yanlış gider hesabı", "yeniden_onaya": True}, headers=BASLIK)
    assert cevap.status_code == 200, cevap.text
    t = cevap.json()
    assert (t["fis_tarihi"], t["kdv_donemi"], t["kdv_duzeltmesi"]) == (max(servis.bugun(), date(2026, 8, 10)).isoformat(), "2026-08", False)
    kayitlar = {k["id"]: k for k in _kayitlar(istemci, belge_id)}
    asil2, ters = kayitlar[asil["id"]], kayitlar[t["ters_kayit_id"]]
    assert (asil2["durum"], asil2["ters_ceviren"], asil2["satirlar"]) == ("ters_cevrildi", "yonetici", asil["satirlar"]), "aslın satırları değişmez"
    assert (ters["tur"], ters["asil_kayit_id"], ters["gerekce"], ters["aktarim_durumu"]) == ("ters", asil["id"], "Yanlış gider hesabı", "bekliyor")
    assert [(s["hesap_kodu"], s["borc"], s["alacak"]) for s in ters["satirlar"]] == [(s["hesap_kodu"], s["alacak"], s["borc"]) for s in asil["satirlar"]]
    for kimlik in (asil["id"], t["ters_kayit_id"]):
        ikinci = istemci.post(f"/api/onay/kayitlar/{kimlik}/ters", json={"gerekce": "bir daha"}, headers=BASLIK)
        assert (ikinci.status_code, ikinci.json()["kod"]) == (409, "ters_cevrilemez"), "bir kayıt bir kez; tersin tersi yok"
    # Belge yeniden onayda: doğru kayıt aynı belgeye yeni geçerli kayıt olarak bağlanır
    assert t["oneri_id"] in [o["id"] for o in istemci.get("/api/onay/kuyruk").json()["oneriler"]]
    assert _onayla(istemci, t["oneri_id"]).status_code == 200
    son = _kayitlar(istemci, belge_id)
    assert sorted((k["tur"], k["durum"]) for k in son) == [("olagan", "gecerli"), ("olagan", "ters_cevrildi"), ("ters", "gecerli")]
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'kayit_ters'").fetchone()[0] == 1


def test_ters_kayit_kapanmis_donemde(ortam):
    istemci, m = ortam
    belge_id, oneri_id = _yukle(istemci, m, "ABC2026000000001", "2026-08-10")
    assert _onayla(istemci, oneri_id).status_code == 200
    asil = _kayitlar(istemci, belge_id)[0]
    _kapat(istemci, m, "2026-08")
    yol = f"/api/onay/kayitlar/{asil['id']}/ters"
    once = istemci.post(yol, json={"gerekce": "deneme", "fis_tarihi": "2026-08-05"}, headers=BASLIK)
    assert (once.status_code, once.json()["kod"]) == (400, "fis_tarihi_asildan_once")
    kapali = istemci.post(yol, json={"gerekce": "deneme", "fis_tarihi": "2026-08-20"}, headers=BASLIK)
    assert (kapali.status_code, kapali.json()["kod"]) == (409, "donem_kapali")
    t = istemci.post(yol, json={"gerekce": "Ağustos beyanı sonrası fark edildi"}, headers=BASLIK).json()
    assert (t["kdv_donemi"], t["kdv_duzeltmesi"]) == (None, True), "beyan edilmiş dönemin KDV'si kendiliğinden değişmez: insana"
    donem = istemci.get(f"/api/mukellefler/{m}/donem").json()
    assert (donem["ters_kayit"], donem["kdv_duzeltmesi"]) == (1, 1)


def test_bayrak_kapaliyken_alanlar_ve_uc_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        m = _ortam(istemci)
        belge_id, oneri_id = _yukle(istemci, m, "ABC2026000000001", "2026-08-10")
        assert "kapanmis_ay" not in istemci.get("/api/onay/kuyruk").json()["oneriler"][0]
        s = _onayla(istemci, oneri_id).json()
        assert s["durum"] == "onaylandi" and "fis_tarihi" not in s and "uyarilar" not in s
        k = _kayitlar(istemci, belge_id)[0]
        assert not {"fis_tarihi", "kdv_donemi", "tur", "durum", "asil_kayit_id"} & set(k), "kapalı özellik gövdede görünmez"
        assert istemci.post(f"/api/onay/kayitlar/{k['id']}/ters", json={"gerekce": "deneme"}, headers=BASLIK).status_code == 404
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT fis_tarihi, kdv_donemi FROM kayitlar").fetchone() == (None, None), "kapalıyken eskisi gibi"
