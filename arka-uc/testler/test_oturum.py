"""
Giriş, çerez, korumalı uçlar, çıkış, kilit, pasif kullanıcı, süresi dolan oturum, büro bağlamı oturumdan, denetimde gerçek kişi.
Kırılırsa: oturumsuz istek veri görür, yanlış şifre geçer, kilit çalışmaz ya da bir büronun kişisi başka büroyu görür.
"""

from __future__ import annotations

import psycopg
from fastapi.testclient import TestClient

from uygulama import sifre
from uygulama.ana import uygulama_olustur
from uygulama.ayarlar import Ayarlar
from mizan_fikstur import mizan_calisma_kitabi
from yardimci import BASLIK, YONETICI, YONETICI_SIFRE, calisan_uygulama, giris, kur


def test_giris_cerez_ve_oturum(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, giris_yap=False) as istemci:
        cevap = giris(istemci)
        assert cevap.status_code == 200
        govde = cevap.json()
        assert govde["kullanici_adi"] == YONETICI and govde["rol"] == "yonetici" and govde["buro"]["ad"] == "Varsayılan Büro"
        cerez = cevap.headers["set-cookie"]
        assert "constat_oturum=" in cerez and "HttpOnly" in cerez and "SameSite=lax" in cerez.replace("Lax", "lax")
        assert istemci.get("/api/oturum").json()["ad_soyad"] == "Yönetici"


def test_yanlis_sifre_ve_var_olmayan_kullanici_ayni_cevabi_alir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, giris_yap=False) as istemci:
        yanlis = giris(istemci, YONETICI, "yanlis-sifre-1")
        yok = giris(istemci, "yok.kisi", "yanlis-sifre-1")
    assert yanlis.status_code == yok.status_code == 401
    assert yanlis.json() == yok.json() == {"kod": "giris_hatali", "mesaj": "Kullanıcı adı ya da şifre yanlış"}


def test_oturumsuz_korumali_uclar_401(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, giris_yap=False, mizan_ice_aktarma=True) as istemci:
        assert istemci.get("/api/mukellefler").json()["kod"] == "oturum_yok"
        assert istemci.get("/api/nace", params={"ara": "x"}).json()["kod"] == "oturum_yok"
        assert istemci.post("/api/mizan/cozumle", content=mizan_calisma_kitabi(), headers={**BASLIK, "Content-Type": "application/octet-stream"}).status_code == 401
        assert istemci.get("/api/kullanicilar").status_code == 401
        assert istemci.get("/api/saglik").status_code == 200, "sağlık adresi oturum istemez"


def test_cikis_oturumu_bitirir(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.get("/api/oturum").status_code == 200
        assert istemci.post("/api/oturum/cikis", headers=BASLIK).json() == {"cikis": True}
        assert istemci.get("/api/oturum").status_code == 401


def test_ardisik_hatali_giris_kilitler(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, giris_yap=False, kilit_esigi=3, kilit_suresi_dk=15) as istemci:
        for _ in range(2):
            assert giris(istemci, YONETICI, "yanlis-1").json()["kod"] == "giris_hatali"
        kilit = giris(istemci, YONETICI, "yanlis-1")
        assert kilit.status_code == 429 and kilit.json()["kod"] == "hesap_kilitli" and 1 <= kilit.json()["kalan_dk"] <= 15
        dogru = giris(istemci)
        assert dogru.status_code == 429, "kilitliyken doğru şifre de geçmez"
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM giris_denemeleri WHERE basarili = false").fetchone()[0] == 3


def test_basarili_giris_kilit_zincirini_sifirlar(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, giris_yap=False, kilit_esigi=3, kilit_suresi_dk=15) as istemci:
        giris(istemci, YONETICI, "yanlis-1")
        giris(istemci, YONETICI, "yanlis-1")
        assert giris(istemci).status_code == 200
        giris(istemci, YONETICI, "yanlis-1")
        giris(istemci, YONETICI, "yanlis-1")
        assert giris(istemci).status_code == 200, "araya giren başarılı giriş zinciri sıfırlar"


def test_pasif_kullanici_giremez_oturumu_duser(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as yonetici:
        yeni = yonetici.post("/api/kullanicilar", json={"kullanici_adi": "ayse", "ad_soyad": "Ayşe Yılmaz", "sifre": "Ayse-2026-gizli", "rol": "personel"}, headers=BASLIK)
        assert yeni.status_code == 201, yeni.text
        with TestClient(yonetici.app) as ayse:
            assert giris(ayse, "ayse", "Ayse-2026-gizli").status_code == 200
            assert ayse.get("/api/oturum").status_code == 200
            assert yonetici.post(f"/api/kullanicilar/{yeni.json()['id']}/pasif", headers=BASLIK).json()["etkin"] is False
            assert ayse.get("/api/oturum").status_code == 401, "kapatılan kullanıcının açık oturumu düşer"
            assert giris(ayse, "ayse", "Ayse-2026-gizli").json()["kod"] == "giris_hatali"


def test_dogrudan_pasiflestirilen_kullanicinin_oturumu_duser(bos_veritabani: str):
    """Hesap pasif ucundan değil doğrudan veritabanında kapatılsa da açık oturum bir sonraki istekte düşer (oturum sorgusu k.etkin'e bakar)."""
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.get("/api/oturum").status_code == 200
        with psycopg.connect(bos_veritabani, autocommit=True) as bag:
            bag.execute("UPDATE kullanicilar SET etkin = false WHERE kullanici_adi = %s", (YONETICI,))
        assert istemci.get("/api/oturum").json()["kod"] == "oturum_yok"


def test_suresi_dolan_oturum_401(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        with psycopg.connect(bos_veritabani, autocommit=True) as bag:
            bag.execute("UPDATE oturumlar SET biter = now() - interval '1 minute'")
        assert istemci.get("/api/oturum").json()["kod"] == "oturum_yok"


def test_buro_baglami_oturumdan_gelir(bos_veritabani: str):
    """İki büro, iki kullanıcı: her biri yalnız kendi bürosunun mükellefini görür; bağlam istemciden değil oturumdan."""
    kur(bos_veritabani)
    with psycopg.connect(bos_veritabani, autocommit=True) as bag:
        b = bag.execute("INSERT INTO burolar (ad) VALUES ('B Bürosu') RETURNING id").fetchone()[0]
        bag.execute("INSERT INTO kullanicilar (buro_id, kullanici_adi, ad_soyad, sifre_ozeti, rol) VALUES (%s, 'bkisi', 'B Kişi', %s, 'yonetici')",
                    (str(b), sifre.ozetle("B-kisi-2026-x", 4)))
    uyg = uygulama_olustur(Ayarlar(veritabani_url=bos_veritabani, sifre_maliyeti=4))
    with TestClient(uyg) as a, TestClient(uyg) as bk:
        assert giris(a).status_code == 200 and giris(bk, "bkisi", "B-kisi-2026-x").status_code == 200
        assert a.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": "1234567890"}, headers=BASLIK).status_code == 201
        assert bk.post("/api/mukellefler", json={"unvan": "B Ltd", "vkn": "1234567890"}, headers=BASLIK).status_code == 201, "aynı VKN başka büroda serbest"
        assert [m["unvan"] for m in a.get("/api/mukellefler").json()["mukellefler"]] == ["A Ltd"]
        assert [m["unvan"] for m in bk.get("/api/mukellefler").json()["mukellefler"]] == ["B Ltd"]
        assert bk.get("/api/kullanicilar").json()["kullanicilar"][0]["kullanici_adi"] == "bkisi"


def test_denetim_kaydinda_gercek_kisi(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        istemci.post("/api/mukellefler", json={"unvan": "A Ltd", "vkn": "1234567890"}, headers=BASLIK)
    with psycopg.connect(bos_veritabani) as bag:
        kayitlar = bag.execute("SELECT islem, kim FROM denetim_kaydi ORDER BY id").fetchall()
    assert kayitlar == [("giris", YONETICI), ("mukellef_olustur", YONETICI)]
    assert YONETICI_SIFRE not in str(kayitlar)
