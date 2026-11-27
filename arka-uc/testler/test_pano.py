"""
Bugün panosu (T-54; K-86): bayrak kapalıyken 404; dönem 7 / 30 / 90 dışı 400; kartlar — işlenen fatura (yüklenen e-fatura / e-arşiv)
ve onaylanan fiş (olağan kayıt; ters kayıt sayılmaz) bu ve önceki dönemde, değişim tam sayı yüzde, önceki dönemde yoksa null (K-86 d);
onay bekleyen (ertelenen dahil) ve kontrol gerekli (orta + düşük güven) onay ekranıyla aynı tanım; sıradaki belge onay kuyruğunun ilk
öğesi; son işlemler türleriyle, yeniden eskiye, en çok 8; aynı mükellefe art arda yüklenen faturalar tek satır; başka büronun işi
görünmez; kapalı özelliğin kartı ve işi yok.
Kırılırsa: Bugün'deki rakam öteki ekranlardan farklı olur, eğilim uydurulur (önceki dönem boşken "%100"), başka büronun işi ya da
sayısı görünür, kapalı özellik sızar.
"""

from __future__ import annotations

from datetime import date, datetime, timezone

import psycopg
import pytest
from PIL import Image

from defter_fikstur import ALIS, SATIS, defter_xlsx
from efatura_fikstur import MUKELLEF_VKN, fatura_xml
from ekstre_fikstur import ziraat_gibi_xlsx
from goruntu_fikstur import jpeg_yaz
from mizan_fikstur import mizan_calisma_kitabi
from uygulama.donem.servis import TURKIYE
from uygulama.goruntu import satirlar
from uygulama.goruntu.motor import GoruntuHatasi
from uygulama.pano import hesap, son_islemler
from yardimci import BASLIK, calisan_uygulama

HAM = {**BASLIK, "Content-Type": "application/octet-stream"}
ONAY = {"efatura_okuma": True, "kayit_onerisi": True, "onay_kuyrugu": True, "kayit_donemi": True}
HAREKETLER = [("07.10.2026", "F1", "-15.432,00", "4.568,00", "HAVALE YILDIZ YEM SAN A.S."),
              ("08.10.2026", "F2", "-12,50", "4.555,50", "EFT UCRETI")]
DUZELTME = [  # fatura üreticisinin varsayılan faturası, gider yerine ticari mal (mizan fikstürünün planından)
    {"hesap_kodu": "153.01.001", "hesap_adi": "TİCARİ MAL A", "borc": "12860.00", "alacak": "0.00"},
    {"hesap_kodu": "191.01.020", "hesap_adi": "%20 İND. KDV", "borc": "2572.00", "alacak": "0.00"},
    {"hesap_kodu": "320.01.001", "hesap_adi": "ARI YEM SANAYİ LTD", "borc": "0.00", "alacak": "15432.00"},
]


def _mukellef(istemci, unvan: str = "Örnek Gıda Ltd.") -> str:  # type: ignore[no-untyped-def]
    return istemci.post("/api/mukellefler", json={"unvan": unvan, "vkn": MUKELLEF_VKN}, headers=BASLIK).json()["id"]


def _fatura(istemci, m: str, numara: str) -> str:  # type: ignore[no-untyped-def]
    cevap = istemci.post(f"/api/mukellefler/{m}/belgeler", content=fatura_xml(numara=numara), headers={**HAM, "X-Dosya-Adi": "f.xml"})
    assert cevap.status_code == 200, cevap.text
    return cevap.json()["belgeler"][0]["id"]


def _sql(url: str, sorgu: str, *degerler: object) -> None:
    with psycopg.connect(url) as bag:
        bag.execute(sorgu, degerler)


def _baska_buronun_isi(url: str) -> None:
    """Başka büro, mükellefi ve bugün yüklenmiş faturası: ne sayıda ne son işlemlerde görünmeli."""
    with psycopg.connect(url) as bag:
        buro = bag.execute("INSERT INTO burolar (ad) VALUES ('Başka Büro') RETURNING id").fetchone()[0]
        m = bag.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'Başka Büronun Mükellefi', %s) RETURNING id",
                        (buro, MUKELLEF_VKN)).fetchone()[0]
        bag.execute("INSERT INTO belgeler (buro_id, mukellef_id, tur, yon, ettn, numara, tarih, odenecek, kdv, tutarli, icerik) "
                    "VALUES (%s, %s, 'efatura', 'gelen', 'baska-ettn', 'XYZ2026000000001', '2026-11-01', 10, 0, true, '{}')", (buro, m))


def test_donem_ve_degisim():
    d = hesap.donem(30, date(2026, 11, 25))
    assert (d.bas, d.bit, d.onceki_bas, d.onceki_bit) == (date(2026, 10, 27), date(2026, 11, 25), date(2026, 9, 27), date(2026, 10, 26))
    y = hesap.donem(7, date(2026, 11, 25))
    assert (y.bas, y.onceki_bas, y.onceki_bit) == (date(2026, 11, 19), date(2026, 11, 12), date(2026, 11, 18)), "bugün dahil 7 gün"
    onceki_bas, bas, son = d.sinirlar()
    assert (onceki_bas, bas, son) == (datetime(2026, 9, 27, tzinfo=TURKIYE), datetime(2026, 10, 27, tzinfo=TURKIYE),
                                      datetime(2026, 11, 26, tzinfo=TURKIYE))
    assert bas.astimezone(timezone.utc) == datetime(2026, 10, 26, 21, tzinfo=timezone.utc), "gün Türkiye gece yarısında başlar"
    assert hesap.degisim(248, 221) == 12
    assert hesap.degisim(5, 5) == 0 and hesap.degisim(1, 2) == -50 and hesap.degisim(2, 3) == -33
    assert hesap.degisim(9, 8) == 13 and hesap.degisim(1, 8) == -88, "yarım sıfırdan uzağa: %12,5 → 13, −%87,5 → −88"
    assert hesap.degisim(3, 0) is None and hesap.degisim(0, 0) is None, "önceki dönemde yoksa değişim uydurulmaz"
    assert hesap.akis(2, 1) == {"sayi": 2, "onceki": 1, "degisim": 100}


def test_bayrak_kapaliyken_404_ve_gecersiz_donem(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, **ONAY) as istemci:
        assert istemci.get("/api/oturum").json()["ozellikler"]["pano"] is False
        assert istemci.get("/api/pano").status_code == 404
    with calisan_uygulama(bos_veritabani, pano=True, **ONAY) as istemci:
        cevap = istemci.get("/api/pano", params={"gun": 14})
        assert (cevap.status_code, cevap.json()["kod"], cevap.json()["alan"]) == (400, "gecersiz_istek", "gun")
        assert istemci.get("/api/pano", params={"gun": "otuz"}).status_code == 422
        assert istemci.get("/api/pano").json()["gun"] == 30, "varsayılan son 30 gün"


def test_kartlar_ve_siradaki_belge(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, pano=True, **ONAY) as istemci:
        m = _mukellef(istemci)
        belgeler = [_fatura(istemci, m, f"ABC202600000000{i}") for i in range(1, 5)]
        _sql(bos_veritabani, "UPDATE belgeler SET yuklendi = now() - interval '40 days' WHERE id = %s", belgeler[3])  # önceki 30 gün
        _sql(bos_veritabani, "UPDATE belgeler SET yuklendi = now() - interval '70 days' WHERE id = %s", belgeler[2])  # 30 günün de öncesi
        _baska_buronun_isi(bos_veritabani)
        assert istemci.get("/api/pano").json()["kartlar"]["islenen_fatura"] == {"sayi": 2, "onceki": 1, "degisim": 100}
        assert istemci.get("/api/pano", params={"gun": 7}).json()["kartlar"]["islenen_fatura"] == {"sayi": 2, "onceki": 0, "degisim": None}
        assert istemci.get("/api/pano", params={"gun": 90}).json()["kartlar"]["islenen_fatura"] == {"sayi": 4, "onceki": 0, "degisim": None}

        # Kontrol gerekli = orta + düşük (yüksek "Hazır"); onay ekranının sayılarıyla aynı
        kuyruk = istemci.get("/api/onay/kuyruk").json()["oneriler"]
        _sql(bos_veritabani, "UPDATE kayit_onerileri SET seviye = 'yuksek' WHERE id = %s", kuyruk[1]["id"])
        _sql(bos_veritabani, "UPDATE kayit_onerileri SET seviye = 'dusuk' WHERE id = %s", kuyruk[2]["id"])
        _sql(bos_veritabani, "UPDATE kayit_onerileri SET seviye = 'orta' WHERE id IN (%s, %s)", kuyruk[0]["id"], kuyruk[3]["id"])
        assert istemci.post(f"/api/onay/{kuyruk[0]['id']}/ertele", headers=BASLIK).status_code == 200
        pano = istemci.get("/api/pano").json()
        assert (pano["kartlar"]["onay_bekleyen"], pano["kartlar"]["kontrol_gerekli"]) == (4, 3), "ertelenen de bekliyor; yüksek güven sayılmaz"
        sayilar = istemci.get("/api/onay/sayilar").json()
        assert pano["kartlar"]["kontrol_gerekli"] == sayilar["bekleyen_orta"] + sayilar["bekleyen_dusuk"]

        # Sıradaki belge onay kuyruğunun ilk öğesi (ertelenen sona gider)
        ilk = istemci.get("/api/onay/kuyruk").json()["oneriler"][0]
        s = pano["sonraki"]
        assert s["id"] == ilk["id"] != kuyruk[0]["id"]
        assert (s["numara"], s["kdv"], s["mukellef_unvan"], s["seviye"]) == (ilk["numara"], "2572.00", "Örnek Gıda Ltd.", ilk["seviye"])
        assert s["satirlar"] == ilk["satirlar"] and s["odenecek"] == ilk["odenecek"] and "vade" in s

        # Onaylanan fiş: olağan kayıt; ters kayıt sayılmaz; önceki döneme göre değişim
        assert istemci.post(f"/api/onay/{s['id']}/onayla", headers=BASLIK).status_code == 200
        assert istemci.get("/api/pano").json()["kartlar"]["onaylanan_fis"] == {"sayi": 1, "onceki": 0, "degisim": None}
        _sql(bos_veritabani, "UPDATE kayitlar SET olusturuldu = now() - interval '40 days' WHERE oneri_id = %s", s["id"])
        ikinci = istemci.get("/api/pano").json()["sonraki"]
        assert istemci.post(f"/api/onay/{ikinci['id']}/onayla", headers=BASLIK).status_code == 200
        kayit = next(k for k in istemci.get("/api/onay/kayitlar").json()["kayitlar"] if k["oneri_id"] == ikinci["id"])
        assert istemci.post(f"/api/onay/kayitlar/{kayit['id']}/ters", json={"gerekce": "yanlış hesap", "yeniden_onaya": False},
                            headers=BASLIK).status_code == 200
        assert istemci.get("/api/pano").json()["kartlar"]["onaylanan_fis"] == {"sayi": 1, "onceki": 1, "degisim": 0}, "ters kayıt onay değil"

        for o in istemci.get("/api/onay/kuyruk").json()["oneriler"]:
            assert istemci.post(f"/api/onay/{o['id']}/onayla", headers=BASLIK).status_code == 200
        bos = istemci.get("/api/pano").json()
        assert (bos["sonraki"], bos["kartlar"]["onay_bekleyen"], bos["kartlar"]["kontrol_gerekli"]) == (None, 0, 0)


@pytest.fixture
def motorsuz(monkeypatch: pytest.MonkeyPatch) -> None:
    def oku(resim: object, no: int):  # type: ignore[no-untyped-def]
        raise GoruntuHatasi("motor_yok", "yok")

    monkeypatch.setattr(satirlar, "sayfa_okumasi", oku)  # Z raporu fotoğrafı motorsuz saklanır (alanlar elle)


def test_son_islemler_turleri_sirasi_ve_obekler(bos_veritabani: str, motorsuz: None, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(son_islemler, "SAYI", 30)  # bütün türler görünsün; 8 sınırı ayrı testte
    ayar = {**ONAY, "pano": True, "mizan_ice_aktarma": True, "defter_ice_aktarma": True, "luca_aktarim": True, "ekstre_okuma": True,
            "banka_eslestirme": True, "banka_fisi": True, "z_raporu_okuma": True}
    with calisan_uygulama(bos_veritabani, **ayar) as istemci:
        ad = istemci.get("/api/oturum").json()["ad_soyad"]
        m = _mukellef(istemci)
        assert istemci.post(f"/api/mukellefler/{m}/mizan", content=mizan_calisma_kitabi(), headers={**HAM, "X-Dosya-Adi": "mizan.xlsx"}).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/defter", content=defter_xlsx([ALIS, SATIS]), headers={**HAM, "X-Dosya-Adi": "d.xlsx"}).status_code == 200
        belgeler = [_fatura(istemci, m, f"ABC202600000000{i}") for i in range(1, 4)]
        kuyruk = istemci.get("/api/onay/kuyruk").json()["oneriler"]
        assert istemci.post(f"/api/onay/{kuyruk[0]['id']}/onayla", headers=BASLIK).status_code == 200
        duzelt = istemci.post(f"/api/onay/{kuyruk[1]['id']}/duzelt", json={"satirlar": DUZELTME}, headers=BASLIK)
        assert (duzelt.status_code, duzelt.json().get("karar")) == (200, "duzeltme"), duzelt.text
        asil = next(k for k in istemci.get("/api/onay/kayitlar").json()["kayitlar"] if k["oneri_id"] == kuyruk[0]["id"])
        assert istemci.post(f"/api/onay/kayitlar/{asil['id']}/ters", json={"gerekce": "yanlış", "yeniden_onaya": False}, headers=BASLIK).status_code == 200
        aktarim = istemci.post(f"/api/mukellefler/{m}/aktarim", headers=BASLIK).json()["aktarimlar"][0]
        assert istemci.post(f"/api/mukellefler/{m}/aktarim/{aktarim['id']}/iptal", json={"gerekce": "deneme"}, headers=BASLIK).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/ekstreler", content=ziraat_gibi_xlsx(devir="20.000,00", hareketler=HAREKETLER),
                            headers={**HAM, "X-Dosya-Adi": "e.xlsx"}).status_code == 200
        assert istemci.post(f"/api/mukellefler/{m}/eslestir", headers=BASLIK).status_code == 200
        for e in istemci.get(f"/api/mukellefler/{m}/eslesmeler").json()["eslesmeler"]:
            if e["tur"] != "yok":
                assert istemci.post(f"/api/mukellefler/{m}/eslesmeler/{e['id']}/onayla", headers=BASLIK).status_code == 200
        fis = istemci.post(f"/api/mukellefler/{m}/banka-fisleri", headers=BASLIK).json()
        z = istemci.post(f"/api/mukellefler/{m}/zraporlari", content=jpeg_yaz(Image.new("L", (40, 30), 255)),
                         headers={**HAM, "X-Dosya-Adi": "z.jpg"})
        assert z.status_code == 200, z.text
        _baska_buronun_isi(bos_veritabani)

        liste = istemci.get("/api/pano").json()["son_islemler"]
        zamanlar = [i["zaman"] for i in liste]
        assert zamanlar == sorted(zamanlar, reverse=True), "yeniden eskiye"
        turler = [i["tur"] for i in liste]
        assert sorted(turler) == sorted(["mizan_yukleme", "defter_yukleme", "fatura_yukleme", "kayit_onay", "kayit_duzeltme", "ters_kayit",
                                         "luca_hazir", "luca_iptal", "ekstre_yukleme", "banka_fisi", "z_yukleme"])
        assert {i["mukellef"] for i in liste} == {"Örnek Gıda Ltd."} and {i["mukellef_id"] for i in liste} == {m}, "başka büro görünmez"
        bul = {i["tur"]: i for i in liste}
        assert (bul["fatura_yukleme"]["sayi"], bul["fatura_yukleme"]["kim"]) == (3, ""), "art arda yüklenen faturalar tek satır; yükleyen tutulmuyor"
        onay = bul["kayit_onay"]
        assert (onay["kim"], onay["sayi"]) == (ad, None) and ad
        assert onay["belge"]["numara"] == kuyruk[0]["numara"] and (onay["belge"]["tur"], onay["belge"]["yon"]) == ("efatura", "gelen")
        assert onay["belge"]["karsi_taraf"] and onay["belge"]["tarih"] == kuyruk[0]["tarih"]
        assert (bul["kayit_duzeltme"]["kim"], bul["ters_kayit"]["kim"], bul["luca_hazir"]["kim"], bul["luca_iptal"]["kim"]) == (ad, ad, ad, ad)
        assert bul["luca_hazir"]["sayi"] == aktarim["kayit_sayisi"] == bul["luca_iptal"]["sayi"]
        assert bul["defter_yukleme"]["sayi"] == 2 and bul["mizan_yukleme"]["sayi"] is None
        with psycopg.connect(bos_veritabani) as bag:
            banka = bag.execute("SELECT banka FROM ekstreler WHERE mukellef_id = %s", (m,)).fetchone()[0]
        assert banka and (bul["ekstre_yukleme"]["sayi"], bul["ekstre_yukleme"]["ayrinti"]) == (1, banka)
        assert bul["banka_fisi"]["sayi"] == fis["gun"] >= 1
        assert (bul["z_yukleme"]["sayi"], bul["z_yukleme"]["kim"]) == (1, ad)
        # İşlenen fatura yalnız e-fatura / e-arşiv: banka günü fişleri de belge ama fatura değil
        assert istemci.get("/api/pano").json()["kartlar"]["islenen_fatura"]["sayi"] == len(belgeler) == 3

        # Aynı mükellefe 5 dakikadan uzun arayla yüklenen fatura ayrı satır
        _sql(bos_veritabani, "UPDATE belgeler SET yuklendi = yuklendi - interval '10 minutes' WHERE id = %s", belgeler[0])
        obekler = sorted(i["sayi"] for i in istemci.get("/api/pano").json()["son_islemler"] if i["tur"] == "fatura_yukleme")
        assert obekler == [1, 2]


def test_en_cok_sekiz_ve_kapali_ozellikler(bos_veritabani: str):
    with calisan_uygulama(bos_veritabani, pano=True, efatura_okuma=True) as istemci:
        m = _mukellef(istemci)
        for i in range(9):
            belge = _fatura(istemci, m, f"ABC20260000001{i:02d}")
            _sql(bos_veritabani, "UPDATE belgeler SET yuklendi = now() - make_interval(hours => %s) WHERE id = %s", 9 - i, belge)
        pano = istemci.get("/api/pano").json()
        assert len(pano["son_islemler"]) == 8 and {i["tur"] for i in pano["son_islemler"]} == {"fatura_yukleme"}
        assert pano["son_islemler"][0]["zaman"] > pano["son_islemler"][-1]["zaman"]
        assert set(pano["kartlar"]) == {"islenen_fatura"} and "sonraki" not in pano, "onay kuyruğu kapalı: kartı ve sıradaki belge yok"
    with calisan_uygulama(bos_veritabani, pano=True) as istemci:
        pano = istemci.get("/api/pano").json()
        assert (pano["kartlar"], pano["son_islemler"], "sonraki" in pano) == ({}, [], False), "kapalı özelliğin işi de yok"


def test_son_islemler_otuz_gunden_eskisini_gostermez(bos_veritabani: str):
    """Öbekler bir gün geriden hesaplanır (30 günün sınırında kesilmesin) ama 30 günden eski yükleme listede yok."""
    with calisan_uygulama(bos_veritabani, pano=True, efatura_okuma=True) as istemci:
        m = _mukellef(istemci)
        yeni, eski = _fatura(istemci, m, "ABC2026000000201"), _fatura(istemci, m, "ABC2026000000202")
        _sql(bos_veritabani, "UPDATE belgeler SET yuklendi = now() - interval '30 days 12 hours' WHERE id = %s", eski)
        liste = istemci.get("/api/pano").json()["son_islemler"]
        assert [(i["tur"], i["sayi"]) for i in liste] == [("fatura_yukleme", 1)] and yeni
