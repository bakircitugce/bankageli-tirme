"""
Bugün sayfasının ucu (T-34 deneme): bayrak kapalıyken 404 ve oturumda özellik kapalı; açıkken mükellef başına gerçek sayılar — onay
bekleyen öneri (onaylanan düşer), kararı bekleyen banka hareketi, Luca'ya aktarılmayı bekleyen kayıt (onaylanan kayıt), mizanı yok /
eski; işi olmayan sayılır; başka büronun mükellefi görünmez; kapalı türün alanı yok.
Kırılırsa: Bugün sayfası yanlış sayı gösterir (öteki ekranlardaki tanımdan farklı), kapalı özellik sızar ya da başka büro görünür.
"""

from __future__ import annotations

import psycopg

from efatura_fikstur import BASKA_VKN, MUKELLEF_VKN, SATICI_VKN, fatura_xml
from ekstre_fikstur import ziraat_gibi_xlsx
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
AYARLAR = {"bugun_yapilacaklar": True, "mizan_ice_aktarma": True, "efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True,
           "ekstre_okuma": True, "banka_eslestirme": True, "luca_aktarim": True, "kayit_donemi": True}


def _mukellef(istemci, unvan: str, vkn: str, mizan: bool = True) -> str:
    m = istemci.post("/api/mukellefler", json={"unvan": unvan, "vkn": vkn}, headers=BASLIK).json()["id"]
    if mizan:
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
    return m


def test_bayrak_kapaliyken_404(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, onay_kuyrugu=True) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["bugun_yapilacaklar"] is False
        assert istemci.get("/api/bugun").status_code == 404


def test_mukellef_basina_gercek_sayilar(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **AYARLAR) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["bugun_yapilacaklar"] is True
        a = _mukellef(istemci, "Alfa Gıda Ltd.", MUKELLEF_VKN)
        for no in ("ABC2026000000001", "ABC2026000000002"):
            assert istemci.post(f"/api/mukellefler/{a}/belgeler", content=fatura_xml(numara=no), headers={**HAM, "X-Dosya-Adi": "f.xml"}).json()["oneri"] == 1
        ilk = istemci.get("/api/onay/kuyruk", params={"mukellef_id": a}).json()["oneriler"][0]
        assert istemci.post(f"/api/onay/{ilk['id']}/onayla", headers=BASLIK).status_code == 200  # onay 2 → 1, Luca'ya aktarılacak 1
        assert istemci.post(f"/api/mukellefler/{a}/ekstreler", content=ziraat_gibi_xlsx(), headers={**HAM, "X-Dosya-Adi": "e.xlsx"}).status_code == 200
        assert istemci.post(f"/api/mukellefler/{a}/eslestir", headers=BASLIK).status_code == 200
        karar = next(e for e in istemci.get(f"/api/mukellefler/{a}/eslesmeler").json()["eslesmeler"] if e["durum"] == "oneri" and e["tur"] != "yok")
        assert istemci.post(f"/api/mukellefler/{a}/eslesmeler/{karar['id']}/onayla", headers=BASLIK).status_code == 200  # banka 3 → 2
        b = _mukellef(istemci, "Beta İnşaat A.Ş.", BASKA_VKN, mizan=False)
        c = _mukellef(istemci, "Can Yapı Ltd.", SATICI_VKN)
        with psycopg.connect(bos_veritabani) as bag:
            buro_b = bag.execute("INSERT INTO burolar (ad) VALUES ('Başka Büro') RETURNING id").fetchone()[0]
            bag.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'Başka Büronun Mükellefi', %s)", (buro_b, MUKELLEF_VKN))
        sonuc = istemci.get("/api/bugun").json()
        assert sonuc == {"isi_olmayan": 1, "mukellefler": [
            {"id": a, "unvan": "Alfa Gıda Ltd.", "onay": 1, "banka": 2, "aktarim": 1, "mizan": "guncel"},
            {"id": b, "unvan": "Beta İnşaat A.Ş.", "onay": 0, "banka": 0, "aktarim": 0, "mizan": "yok"}]}
        # Luca dosyası hazırlanınca kayıt etkin bir aktarımda: artık "aktarılmayı bekleyen" değil (Luca bölümüyle aynı tanım)
        assert istemci.post(f"/api/mukellefler/{a}/aktarim", json={}, headers=BASLIK).status_code in (200, 201)
        assert istemci.get("/api/bugun").json()["mukellefler"][0]["aktarim"] == 0
        with psycopg.connect(bos_veritabani) as bag:  # Can Yapı'nın mizanı 40 gün önce yüklenmiş olsun: eski
            bag.execute("UPDATE mukellef_duzenleri SET yuklendi = now() - interval '40 days' WHERE mukellef_id = %s", (c,))
        eski = istemci.get("/api/bugun").json()
        assert ([m["unvan"] for m in eski["mukellefler"]], eski["mukellefler"][2]["mizan"], eski["isi_olmayan"]) == (
            ["Alfa Gıda Ltd.", "Beta İnşaat A.Ş.", "Can Yapı Ltd."], "eski", 0)


def test_kapali_turun_alani_yok(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, bugun_yapilacaklar=True, mizan_ice_aktarma=True, onay_kuyrugu=True) as istemci:
        b = _mukellef(istemci, "Beta İnşaat A.Ş.", BASKA_VKN, mizan=False)
        assert istemci.get("/api/bugun").json() == {"isi_olmayan": 0, "mukellefler": [{"id": b, "unvan": "Beta İnşaat A.Ş.", "onay": 0, "mizan": "yok"}]}
