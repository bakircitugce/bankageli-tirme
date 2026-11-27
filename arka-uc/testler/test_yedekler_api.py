"""
Yedekler uçları (T-12 c; K-24, K-25, K-31): bayrak kapalıyken 404, personel 403; ilk durumda uyarılar (parola yok, ikinci yer yok, yedek yok,
yedekci çalışmıyor); parola iki kez aynı ve güçlü olmalı, kurtarma kodu bir kez döner ve ne parola ne kod veritabanında açık durur, ikinci
belirleme 409; "Şimdi yedek al" yedeği almaz, istek bırakır (bekleyen varken yenisi açılmaz); yedekci turundan sonra son yedek şifreli
görünür, istek kapanır; iki günden eski yedek ve uyuyan yedekci uyarılır; kurtarma koduyla yeni parola — yanlış kod 400 ve sayılır, doğru
kodla eski şifreli yedek bu kurulumda yeni parolayla açılır.
Kırılırsa: müşavir yedeğin alınmadığını ya da açık kaldığını göremez, parola unutulunca yedekler açılamaz ya da personel yedek parolasına dokunur.
"""

from __future__ import annotations

from pathlib import Path

import psycopg
from fastapi.testclient import TestClient

from uygulama.yedek import anahtar, otomatik, sifreleme
from yardimci import BASLIK, calisan_uygulama, giris

PAROLA = "uzun-bir-yedek-parolasi-7"
PERSONEL = {"kullanici_adi": "ayse.y", "ad_soyad": "Ayşe Yılmaz", "sifre": "Ayse-2026-gizli", "rol": "personel"}


def _parola(istemci, parola: str = PAROLA, tekrar: str | None = None):  # type: ignore[no-untyped-def]
    return istemci.post("/api/yedekler/parola", json={"parola": parola, "parola_tekrar": tekrar or parola}, headers=BASLIK)


def test_bayrak_ve_yetki(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["yedekler"] is False
        assert istemci.get("/api/yedekler").status_code == 404
    with calisan_uygulama(bos_veritabani, yedekler=True) as yonetici:
        cevap = yonetici.post("/api/yedekler/parola/yenile", json={"kurtarma_kodu": "x", "yeni_parola": PAROLA, "yeni_parola_tekrar": PAROLA}, headers=BASLIK)
        assert (cevap.status_code, cevap.json()["kod"]) == (409, "yedek_parolasi_yok")
        yonetici.post("/api/kullanicilar", json=PERSONEL, headers=BASLIK)
        with TestClient(yonetici.app) as personel:  # (bu istemcinin kapanışı uygulamayı da kapatır: en sonda)
            assert giris(personel, "ayse.y", PERSONEL["sifre"]).status_code == 200
            assert personel.get("/api/yedekler").status_code == 403
            assert _parola(personel).status_code == 403 and personel.post("/api/yedekler/simdi", headers=BASLIK).status_code == 403


def test_yedekler_akisi(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani, yedekler=True) as istemci:
        ilk = istemci.get("/api/yedekler").json()
        assert (ilk["parola_var"], ilk["son_yedek"], ilk["yedekler"]) == (False, None, [])
        assert ilk["uyarilar"] == ["parola_yok", "ikinci_yer_yok", "yedek_yok", "yedekci_calismiyor"]
        assert _parola(istemci, tekrar="baska-bir-parola-123").json()["kod"] == "parola_tekrar_tutmuyor"
        zayif = _parola(istemci, "kisa-12345").json()  # 10 karakter, harf ve rakam: genel kurala (8) uyar, yedek kuralına (12) uymaz
        assert (zayif["kod"], zayif["neden"]) == ("yedek_parolasi_zayif", "kisa")
        assert _parola(istemci, "yalnizharflerdenoluşan").json()["neden"] == "tek_tur"
        kod = _parola(istemci).json()["kurtarma_kodu"]
        assert len(kod) == 29 and _parola(istemci).json()["kod"] == "yedek_parolasi_var"
        with psycopg.connect(bos_veritabani) as bag:
            ham = str(bag.execute("SELECT kayit::text FROM yedek_anahtari").fetchone()[0])
            assert PAROLA not in ham and kod not in ham and kod.replace("-", "") not in ham, "parola ve kod açık durmaz"
            assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'yedek_parolasi' AND ayrinti::text LIKE %s", (f"%{PAROLA}%",)).fetchone() == (0,)
        istek = istemci.post("/api/yedekler/simdi", headers=BASLIK).json()
        assert istek["yeni"] is True and istemci.post("/api/yedekler/simdi", headers=BASLIK).json() == {"istek_id": istek["istek_id"], "yeni": False}
        assert istemci.get("/api/yedekler").json()["bekleyen_istek"] is not None and list(tmp_path.iterdir()) == [], "uygulama yedeği kendisi almaz"
        ad = otomatik.tur(bos_veritabani, tmp_path, None)  # yedekci (süper hesap) isteği görür
        durum = istemci.get("/api/yedekler").json()
        assert durum["son_yedek"]["dosya"] == ad and ad.endswith(".sifreli") and durum["son_yedek"]["sifreli"] is True
        assert (durum["bekleyen_istek"], durum["parola_var"], durum["uyarilar"]) == (None, True, ["ikinci_yer_yok"])
        with psycopg.connect(bos_veritabani) as bag:
            bag.execute("UPDATE yedek_kayitlari SET alindi = alindi - interval '3 days'")
            bag.execute("UPDATE yedek_calisma SET son_bakis = son_bakis - interval '1 hour'")
        assert istemci.get("/api/yedekler").json()["uyarilar"] == ["ikinci_yer_yok", "eski_yedek", "yedekci_calismiyor"]
        yanlis = istemci.post("/api/yedekler/parola/yenile", json={"kurtarma_kodu": "ABCDE-ABCDE-ABCDE-ABCDE-ABCDE", "yeni_parola": "yeni-parola-2026-x",
                                                                  "yeni_parola_tekrar": "yeni-parola-2026-x"}, headers=BASLIK)
        assert (yanlis.status_code, yanlis.json()["kod"]) == (400, "kurtarma_kodu_yanlis")
        dogru = istemci.post("/api/yedekler/parola/yenile", json={"kurtarma_kodu": kod.lower(), "yeni_parola": "yeni-parola-2026-x",
                                                                 "yeni_parola_tekrar": "yeni-parola-2026-x"}, headers=BASLIK)
        assert dogru.status_code == 200, dogru.text
    with psycopg.connect(bos_veritabani) as bag:
        guncel = anahtar.oku(bag)
        assert bag.execute("SELECT hedef FROM denetim_kaydi WHERE islem = 'yedek_parolasi' ORDER BY id").fetchall() == [
            ("belirlendi",), ("kurtarma_kodu_yanlis",), ("yenilendi",)], "yanlış kod da sayılır"
    sifreleme.coz(tmp_path / ad, tmp_path / "acik.zip", parola="yeni-parola-2026-x", kayit=guncel)
    assert (tmp_path / "acik.zip").stat().st_size > 0, "eski yedek bu kurulumda yeni parolayla açılır"
