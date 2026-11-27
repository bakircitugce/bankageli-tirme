"""
Günlük otomatik yedek (T-12 c; K-25): saklama kuralı — son 14 gün hepsi, daha eskiden ayın en yeni yedeği 12 ay, gerisi silinir, adı uymayan
dosyaya dokunulmaz; tur — bugün doğrulanmış yedek yoksa alır, varsa almaz; ertesi gün yine alır; "Şimdi yedek al" isteği aynı gün de alınır
ve kapanır; parola yokken yedek açık kalır ve ikinci yere KOPYALANMAZ, parola belirlenince şifreli yedek ikinci yere kopyalanır (kopya
kaynakla aynı); saklama ikinci yerde de; hata isteğe ve yedekcinin son hatasına yazılır, başarılı turda temizlenir; uygulama hesabı yedek
durumunu yazamaz, yalnız istek bırakır.
Kırılırsa: yedek unutulur ya da her turda yeniden alınır, disk dolar, açık yedek dışarı kopyalanır ya da yedekci sessizce durur.
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta
from pathlib import Path

import psycopg
import pytest

from uygulama.donem.servis import TURKIYE
from uygulama.yedek import anahtar, islem, otomatik, sifreleme
from uygulama.yedek.arsiv import YedekHatasi
from yardimci import kur, uygulama_adresi

BUGUN = date(2026, 11, 21)


def _ad(d: date, saat: str = "030000", uzanti: str = "sifreli") -> str:
    return f"constat-yedek-{d:%Y%m%d}-{saat}.{uzanti}"


def test_saklama_kurali():
    gunluk = [_ad(date(2026, 11, g)) for g in range(8, 22)]  # son 14 gün
    eski_kasim = [_ad(date(2026, 11, 1)), _ad(date(2026, 11, 7))]
    ekim = [_ad(date(2026, 10, 3)), _ad(date(2026, 10, 31), "010101", "zip"), _ad(date(2026, 10, 31), "020202")]
    cok_eski = [_ad(date(2025, 11, 20)), _ad(date(2025, 6, 1))]
    yabanci = ["constat-yedek-20250101-000000.zip.dogrulanamadi", "notlar.txt", "constat-yedek-20250101-000000.sifreli.yarim"]
    silinen = otomatik.silinecekler([*gunluk, *eski_kasim, *ekim, *cok_eski, *yabanci], BUGUN)
    assert silinen == sorted([*eski_kasim, *ekim[:2], *cok_eski]), "kasımın en yenisi günlüklerde; ekimin en yenisi kalır; 366 günden eski gider"
    assert otomatik.yedek_tarihi("constat-yedek-20261121-101010-guncelleme-oncesi.zip") == BUGUN and otomatik.yedek_tarihi("x.zip") is None


def _istek(url: str) -> int:
    with psycopg.connect(url) as bag:
        return int(bag.execute("INSERT INTO yedek_istekleri (isteyen) VALUES ('yonetici') RETURNING id").fetchone()[0])


def _tablo(url: str, sorgu: str) -> list[tuple]:
    with psycopg.connect(url) as bag:
        return bag.execute(sorgu).fetchall()


def test_tur(bos_veritabani: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    kur(bos_veritabani)
    url, klasor, ikinci = bos_veritabani, tmp_path / "yedekler", tmp_path / "ikinci"
    (klasor / "eski").mkdir(parents=True)
    for yer in (klasor, ikinci):
        yer.mkdir(exist_ok=True)
        (yer / _ad(date(2025, 1, 2))).write_bytes(b"eski")
    ilk = otomatik.tur(url, klasor, ikinci)  # gerçek saatle: yedek gerçek saatle adlanır ve kaydedilir
    assert ilk is not None and ilk.endswith(".zip"), "parola yok: yedek açık"
    assert not (ikinci / ilk).exists(), "açık yedek ikinci yere kopyalanmaz"
    assert not (klasor / _ad(date(2025, 1, 2))).exists() and not (ikinci / _ad(date(2025, 1, 2))).exists(), "saklama iki yerde de"
    # 🔴 "Bugün" = yedeğin kaydedildiği gün (Türkiye). Eskiden 21.11.2026 sabit yazılıydı: test yalnız o gün geçiyordu, 22.11'de
    # kırmızı çıktı (kayıt zamanı gerçek saatten gelir). Gece yarısında koşsa da kayıt günüyle tutarlı kalır.
    bugun = _tablo(url, "SELECT (alindi AT TIME ZONE 'Europe/Istanbul')::date FROM yedek_kayitlari ORDER BY id LIMIT 1")[0][0]
    sabah = datetime.combine(bugun, time(9, 0), tzinfo=TURKIYE)
    assert otomatik.tur(url, klasor, ikinci, sabah) is None, "bugün yedek var: yeniden alınmaz"
    istek = _istek(url)
    ikinci_ad = otomatik.tur(url, klasor, ikinci, sabah)
    assert ikinci_ad is not None and _tablo(url, f"SELECT durum, sonuc FROM yedek_istekleri WHERE id = {istek}") == [("alindi", ikinci_ad)]
    kayit, _ = sifreleme.anahtar_olustur("uzun-bir-yedek-parolasi-1")
    with psycopg.connect(url) as bag:
        anahtar.yaz(bag, kayit)
    yarin = otomatik.tur(url, klasor, ikinci, datetime.combine(bugun + timedelta(days=1), time(3, 0), tzinfo=TURKIYE))
    assert yarin is not None and yarin.endswith(".sifreli"), "ertesi gün yine alınır; parola var: şifreli"
    assert (ikinci / yarin).read_bytes() == (klasor / yarin).read_bytes(), "şifreli yedek ikinci yere aynen kopyalanır"
    satirlar = _tablo(url, "SELECT dosya, neden, dogrulandi, sifreli, ikinci_yer FROM yedek_kayitlari ORDER BY id")
    assert [(n, d, s, k) for _, n, d, s, k in satirlar] == [("otomatik", True, False, False), ("istek", True, False, False), ("otomatik", True, True, True)]
    assert _tablo(url, "SELECT son_hata, ikinci_yer FROM yedek_calisma") == [("", True)]

    def bozuk_al(*a, **k):  # type: ignore[no-untyped-def]
        raise YedekHatasi("yedek alınamadı: veritabanı hatası (OperationalError)")

    monkeypatch.setattr(islem, "yedek_al", bozuk_al)
    istek = _istek(url)
    assert otomatik.tur(url, klasor, None, sabah) is None
    assert _tablo(url, f"SELECT durum FROM yedek_istekleri WHERE id = {istek}") == [("hata",)]
    assert _tablo(url, "SELECT son_hata, ikinci_yer FROM yedek_calisma") == [("yedek alınamadı: veritabanı hatası (OperationalError)", False)]
    monkeypatch.undo()
    _istek(url)
    assert otomatik.tur(url, klasor, None, sabah) is not None
    assert _tablo(url, "SELECT son_hata, hata_zamani FROM yedek_calisma") == [("", None)], "başarılı turda son hata temizlenir"


def test_uygulama_hesabi_yalniz_istek_birakir(bos_veritabani: str):
    kur(bos_veritabani)
    with psycopg.connect(uygulama_adresi(bos_veritabani)) as bag:
        bag.execute("INSERT INTO yedek_istekleri (isteyen) VALUES ('yonetici')")
        assert bag.execute("SELECT count(*) FROM yedek_kayitlari").fetchone() == (0,)
    for sorgu in ("INSERT INTO yedek_kayitlari (dosya) VALUES ('x')", "UPDATE yedek_istekleri SET durum = 'alindi'",
                  "INSERT INTO yedek_calisma (id) VALUES (1)"):
        with psycopg.connect(uygulama_adresi(bos_veritabani)) as bag, pytest.raises(psycopg.errors.InsufficientPrivilege):
            bag.execute(sorgu)
