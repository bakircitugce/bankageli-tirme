"""
Canlı veritabanını yedekle değiştirme ve yedek komutları (T-12 b): geri yükleme canlının yerine geçer, eski veritabanı silinmez ve
bağlantıya kapanır, açık bağlantılar kesilir, oturumlar silinir, sınırlı uygulama hesabı yeni canlıda yetkilidir, denetim kaydı yazılır.
Değiştirme tutmazsa canlı veritabanı yeniden bağlantıya açılır ve eski hâliyle çalışır, yüklenen veritabanı silinir. Komutlar: al
(provayla; denetim kaydı), liste, dogrula (tam yol ya da yalnız ad), geri-yukle (onaysız yapılmaz); doğrulanmayan dosya yedek adını
taşımaz; göç provası tutmazsa dosya sağlam kalır ama komut başarısız döner (güncelleme durur).
Kırılırsa: geri yükleme canlı veriyi bozar ve dönüş yolu kalmaz; onaysız ya da doğrulanmamış yedekle veri değişir.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

import psycopg
import pytest

from uygulama.yedek import __main__ as komut
from uygulama.yedek import islem
from uygulama.yedek.al import yedek_al
from uygulama.yedek.arsiv import IleriGocHatasi, YedekHatasi
from uygulama.yedek.degistir import geri_yukle
from uygulama.yedek.yukle import baska_veritabani, veritabani_sil
from yardimci import BASLIK, calisan_uygulama, kur, uygulama_adresi
from yedek_fikstur import BAYRAKLAR, cevaplar, prova_artigi, veri


def test_geri_yukleme_canlinin_yerine_gecer_eskiyi_saklar(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        once = veri(istemci)
    dosya, _ = yedek_al(bos_veritabani, tmp_path)
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:  # yedekten sonra girilen
        assert istemci.post("/api/mukellefler", json={"unvan": "Sonradan Ltd.", "vkn": "1234567890"}, headers=BASLIK).status_code == 201
    acik_kalan = psycopg.connect(bos_veritabani, autocommit=True)  # çalışan uygulamanın bağlantısı gibi
    bilgi, eski = geri_yukle(bos_veritabani, dosya, uygulama_adresi(bos_veritabani))
    try:
        with pytest.raises(psycopg.OperationalError):
            acik_kalan.execute("SELECT 1")  # eski canlıya açık bağlantı kesildi
        with psycopg.connect(bos_veritabani) as bag:
            assert bag.execute("SELECT count(*) FROM oturumlar").fetchone()[0] == 0, "herkes yeniden giriş yapar"
            kayit = bag.execute("SELECT kim, hedef, ayrinti->>'eski_veritabani' FROM denetim_kaydi WHERE islem = 'geri_yukleme'").fetchall()
            assert kayit == [("sistem", dosya.name, eski)]
            assert bag.execute("SELECT datallowconn FROM pg_database WHERE datname = %s", (eski,)).fetchone() == (False,), "eski veri duruyor, bağlantıya kapalı"
        with pytest.raises(psycopg.OperationalError):
            psycopg.connect(baska_veritabani(bos_veritabani, eski), connect_timeout=5).close()
        # yetkiler veritabanına özeldir: sınırlı hesap yeni canlıda, kurulum adımı yeniden çalışmadan da okuyabilmeli
        with psycopg.connect(uygulama_adresi(bos_veritabani)) as sinirli:
            assert sinirli.execute("SELECT count(*) FROM kullanicilar").fetchone()[0] == 1, "sınırlı hesap yeni canlıda yetkili"
        with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
            assert cevaplar(istemci, str(once["m"])) == once, "canlı artık yedekteki veri: sonradan girilen yok"
    finally:
        acik_kalan.close()
        veritabani_sil(bos_veritabani, eski)


def test_degistirme_tutmazsa_canli_eski_haliyle_kalir(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        once = veri(istemci)
    dosya, _ = yedek_al(bos_veritabani, tmp_path)
    an = datetime(2026, 11, 19, 2, 0, 0)
    with psycopg.connect(bos_veritabani, autocommit=True) as bag:
        canli = bag.info.dbname
        engel = f"{canli}_eski_{an:%Y%m%d_%H%M%S}"  # eski veritabanının alacağı ad dolu: ad değiştirme tutmaz
        bag.execute(f'CREATE DATABASE "{engel}"')
    try:
        with pytest.raises(YedekHatasi, match="canlı veri eski hâliyle duruyor"):
            geri_yukle(bos_veritabani, dosya, uygulama_adresi(bos_veritabani), simdi=an)
        with psycopg.connect(bos_veritabani) as bag:
            durum = bag.execute("SELECT datname, datallowconn FROM pg_database WHERE datname LIKE %s ORDER BY 1", (canli + "%",)).fetchall()
            assert durum == [(canli, True), (engel, True)], "canlı yeniden bağlantıya açık; yüklenen veritabanı silindi"
            assert bag.execute("SELECT count(*) FROM denetim_kaydi WHERE islem = 'geri_yukleme'").fetchone()[0] == 0
        with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
            assert cevaplar(istemci, str(once["m"])) == once, "canlı veri eski hâliyle çalışıyor"
    finally:
        veritabani_sil(bos_veritabani, engel)


def test_komutlar(bos_veritabani: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]):
    kur(bos_veritabani)
    monkeypatch.setenv("VERITABANI_GOC_URL", bos_veritabani)
    monkeypatch.setenv("VERITABANI_URL", uygulama_adresi(bos_veritabani))
    assert komut.main(["liste", "--klasor", str(tmp_path)]) == 0 and "yedek yok" in capsys.readouterr().out
    assert komut.main(["al", "--klasor", str(tmp_path), "--etiket", "deneme"]) == 0
    (dosya,) = tmp_path.glob("constat-yedek-*-deneme.zip")
    assert "alındı ve geri yüklenerek doğrulandı" in capsys.readouterr().out and prova_artigi(bos_veritabani) == 0
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT hedef, ayrinti->>'dogrulandi' FROM denetim_kaydi WHERE islem = 'yedek_alindi'").fetchall() == [(dosya.name, "true")]
    assert komut.main(["liste", "--klasor", str(tmp_path)]) == 0 and dosya.name in capsys.readouterr().out
    assert komut.main(["dogrula", str(dosya)]) == 0
    assert komut.main(["dogrula", dosya.name, "--klasor", str(tmp_path)]) == 0, "yalnız dosya adı: yedek klasöründe aranır"
    assert komut.main(["geri-yukle", str(dosya)]) == 1, "onaysız geri yükleme yapılmaz"
    assert "hiçbir şey değişmedi" in capsys.readouterr().err
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM pg_database WHERE datname LIKE %s", (f"{bag.info.dbname}\\_%",)).fetchone()[0] == 0
    assert komut.main(["dogrula", "yok.zip", "--klasor", str(tmp_path)]) == 1 and "yedek dosyası bulunamadı: yok.zip" in capsys.readouterr().err

    def tutmayan_prova(url: str, yol: Path) -> None:
        raise YedekHatasi("geri yüklenen veri yedekteki kayıtla tutmuyor: belgeler")

    monkeypatch.setattr(islem, "prova", tutmayan_prova)  # T-12 c: `al` ortak yoldan (islem.al) geçer
    assert komut.main(["al", "--klasor", str(tmp_path), "--etiket", "bozuk"]) == 1
    assert list(tmp_path.glob("*-bozuk.zip")) == [] and len(list(tmp_path.glob("*-bozuk.zip.dogrulanamadi"))) == 1, "doğrulanmayan dosya yedek adını taşımaz"

    def tutmayan_goc(url: str, yol: Path) -> None:
        raise IleriGocHatasi("yedek sağlam ve doğrulandı, ama bu sürümün göçü bu veride uygulanamadı: 0015_x.sql uygulanamadı")

    monkeypatch.setattr(islem, "prova", tutmayan_goc)
    capsys.readouterr()
    assert komut.main(["al", "--klasor", str(tmp_path), "--etiket", "goc"]) == 1, "göç provası tutmazsa güncelleme durur"
    assert len(list(tmp_path.glob("*-goc.zip"))) == 1 and "GÖÇ PROVASI TUTMADI" in capsys.readouterr().err, "dosya sağlam: adı değişmez"
