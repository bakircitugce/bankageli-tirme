"""
Yedek ve geri yükleme (T-12 b): yedek tek anlık görüntüden alınır (yedek sırasında yazılan satır dosyaya girmez); geri yüklenen
veritabanı kaynakla aynıdır — iki yoldan: içerik özetleri ve geri yüklenen veritabanında açılan uygulamanın cevapları; şifreler ve
diziler de gelir (aynı şifreyle girilir, yeni kayıt yazılır). Bozuk, eksik ya da içindekileri değiştirilmiş arşiv yüklenmez, geride
yarım veritabanı kalmaz, var olan veritabanının üstüne yüklenmez. Eski sürümde alınmış yedek kendi sürümüne yüklenir, sonra ileri göç
eder; daha yeni sürümün ya da başka bir soyun yedeği reddedilir. Bekleyen göç boş şemada geçip dolu veride geçmiyorsa prova bunu
canlıdan önce yakalar; yedek sağlam kalır. Sınırlı hesapla yedek alınmaz (yalıtım satırları saklardı); yarım dosya geçerli yedek adını
taşımaz; var olan yedeğin üstüne yazılmaz. Canlıyı değiştirme ve komutlar: test_yedek_degistir.py.
Kırılırsa: müşavir "yedeğim var" sanır ama dosya geri yüklenemez ya da eksiktir; bozuk göç canlı veriye uygulanır.
"""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path

import psycopg
import pytest

from uygulama import goc
from uygulama.yedek.al import yedek_al
from uygulama.yedek.arsiv import IleriGocHatasi, YedekHatasi, arsivi_denetle, bilgi_oku
from uygulama.yedek.yukle import baska_veritabani, prova, veritabani_sil, yukle
from yardimci import BASLIK, calisan_uygulama, kur, uygulama_adresi
from yedek_fikstur import BAYRAKLAR, SON_SURUM, arsivi_degistir, cevaplar, prova_artigi, veri


@pytest.fixture
def gecici_veritabani(bos_veritabani: str):
    """Geri yükleme hedefleri için adlar; test bitince silinir (hedef aynı sunucuda ayrı veritabanıdır)."""
    adlar: list[str] = []

    def yeni() -> str:
        adlar.append(f"t_geri_{uuid.uuid4().hex[:10]}")
        return adlar[-1]

    yield yeni
    for ad in adlar:
        veritabani_sil(bos_veritabani, ad)


def test_geri_yuklenen_veritabani_kaynakla_ayni_sifreler_ve_diziler_dahil(bos_veritabani: str, tmp_path: Path, gecici_veritabani):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        once = veri(istemci)
    dosya, bilgi = yedek_al(bos_veritabani, tmp_path)
    assert dosya.name.startswith("constat-yedek-") and dosya.suffix == ".zip" and list(tmp_path.glob("*.yarim")) == []
    assert (bilgi.sema_surumu, len(bilgi.gocler), "sema_gocleri" in bilgi.tablolar) == (SON_SURUM, SON_SURUM, False)
    assert (bilgi.tablolar["mukellefler"].satir, bilgi.tablolar["belgeler"].satir, bilgi.tablolar["kayitlar"].satir) == (1, 2, 1)
    assert arsivi_denetle(dosya) == bilgi == bilgi_oku(dosya)
    hedef = gecici_veritabani()
    assert yukle(bos_veritabani, dosya, hedef) == bilgi
    hedef_url = baska_veritabani(bos_veritabani, hedef)
    with psycopg.connect(hedef_url) as bag:
        son, en_buyuk = bag.execute("SELECT (SELECT last_value FROM denetim_kaydi_id_seq), (SELECT max(id) FROM denetim_kaydi)").fetchone()
        assert son >= en_buyuk > 0, "dizi eski değerinde: yeni denetim kaydı eskisinin numarasını almaz"
    with calisan_uygulama(hedef_url, **BAYRAKLAR) as geri:  # aynı kullanıcı adı ve şifreyle girilir: şifre özetleri de geldi
        assert cevaplar(geri, str(once["m"])) == once, "geri yüklenen veritabanında uygulama aynı cevapları verir"
        assert geri.post("/api/mukellefler", json={"unvan": "Yeni Ltd.", "vkn": "1234567890"}, headers=BASLIK).status_code in (201, 400), "yazma çalışır"
    assert prova(bos_veritabani, dosya) == bilgi and prova_artigi(bos_veritabani) == 0, "prova geçici veritabanını bırakmaz"


def test_yedek_tek_anlik_goruntuden_alinir(bos_veritabani: str, tmp_path: Path, gecici_veritabani):
    kur(bos_veritabani)
    eklendi: list[str] = []

    def araya_gir(tablo: str) -> None:  # ilk tablo yazıldıktan sonra, bürolar yazılmadan önce: başka bağlantı yeni büro ekler
        if not eklendi:
            with psycopg.connect(bos_veritabani) as baska:
                baska.execute("INSERT INTO burolar (ad) VALUES ('Yedek sırasında açılan')")
            eklendi.append(tablo)

    dosya, bilgi = yedek_al(bos_veritabani, tmp_path, ara_adim=araya_gir)
    assert eklendi and eklendi[0] < "burolar", "araya girme bürolardan önce oldu"
    assert bilgi.tablolar["burolar"].satir == 1, "yedek sırasında yazılan satır dosyaya girmez (tek anlık görüntü)"
    hedef = gecici_veritabani()
    yukle(bos_veritabani, dosya, hedef)
    with psycopg.connect(bos_veritabani) as canli, psycopg.connect(baska_veritabani(bos_veritabani, hedef)) as geri:
        assert (canli.execute("SELECT count(*) FROM burolar").fetchone()[0], geri.execute("SELECT count(*) FROM burolar").fetchone()[0]) == (2, 1)


def test_bozuk_ya_da_degistirilmis_arsiv_yuklenmez_yarim_veritabani_kalmaz(bos_veritabani: str, tmp_path: Path):
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        veri(istemci)
    dosya, _ = yedek_al(bos_veritabani, tmp_path)
    ad = "tablolar/mukellefler.copy"

    def icerik_boz(icerik: dict[str, bytes], bilgi: dict) -> None:
        icerik[ad] = icerik[ad].replace("Örnek Gıda".encode(), "Ornek Gida".encode())

    def icerik_ve_dosya_ozeti(icerik: dict[str, bytes], bilgi: dict) -> None:  # dosya özeti de düzeltilmiş: içerik özeti yakalar
        import hashlib  # noqa: PLC0415

        icerik_boz(icerik, bilgi)
        bilgi["tablolar"]["mukellefler"].update(dosya_ozeti=hashlib.sha256(icerik[ad]).hexdigest(), bayt=len(icerik[ad]))

    def satir_sayisi(icerik: dict[str, bytes], bilgi: dict) -> None:
        bilgi["tablolar"]["belgeler"]["satir"] += 1

    def tablo_eksik(icerik: dict[str, bytes], bilgi: dict) -> None:
        del icerik["tablolar/belgeler.copy"]

    for degisiklik, beklenen in ((icerik_boz, "arşiv bozuk: mukellefler"), (icerik_ve_dosya_ozeti, "tutmuyor: mukellefler"),
                                 (satir_sayisi, "tutmuyor: belgeler"), (tablo_eksik, "dosyaları içindekilerle tutmuyor")):
        with pytest.raises(YedekHatasi, match=beklenen):
            prova(bos_veritabani, arsivi_degistir(dosya, degisiklik))
    kesik = tmp_path / "kesik.zip"
    kesik.write_bytes(dosya.read_bytes()[: dosya.stat().st_size // 2])
    (tmp_path / "zip-degil.zip").write_bytes(b"bu bir yedek degil")
    for bozuk in (kesik, tmp_path / "zip-degil.zip", tmp_path / "yok.zip"):
        with pytest.raises(YedekHatasi):
            prova(bos_veritabani, bozuk)
    assert prova_artigi(bos_veritabani) == 0, "tutmayan yüklemeden geriye veritabanı kalmaz"
    hedef = f"t_geri_{uuid.uuid4().hex[:10]}"
    with pytest.raises(YedekHatasi, match="tutmuyor: belgeler"):
        yukle(bos_veritabani, arsivi_degistir(dosya, satir_sayisi), hedef)
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM pg_database WHERE datname = %s", (hedef,)).fetchone()[0] == 0, "yarım yüklenen veritabanı silinir"
        canli = bag.info.dbname
    with pytest.raises(YedekHatasi, match="zaten var; üstüne yüklenmez"):
        yukle(bos_veritabani, dosya, canli)
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT count(*) FROM mukellefler").fetchone()[0] == 1, "var olan veritabanına dokunulmaz, silinmez"
    prova(bos_veritabani, dosya)  # asıl dosya hâlâ sağlam


def test_eski_surum_yedegi_yuklenir_ileri_goc_eder_yeni_ya_da_baska_soy_reddedilir(bos_veritabani: str, tmp_path: Path, gecici_veritabani):
    eski_gocler, degismis_gocler = tmp_path / "eski", tmp_path / "degismis"
    shutil.copytree(goc.GOC_DIZINI, eski_gocler)
    shutil.copytree(goc.GOC_DIZINI, degismis_gocler)
    sonuncu = sorted(eski_gocler.glob("*.sql"))[-1]
    sonuncu.unlink()
    (degismis_gocler / "0005_kayit_onerisi.sql").write_text((degismis_gocler / "0005_kayit_onerisi.sql").read_text(encoding="utf-8") + "\n-- değişti\n", encoding="utf-8")
    assert goc.uygula(bos_veritabani, eski_gocler) == SON_SURUM - 1
    with psycopg.connect(bos_veritabani) as bag:
        buro = bag.execute("INSERT INTO burolar (ad) VALUES ('Eski Sürüm Bürosu') RETURNING id").fetchone()[0]
        bag.execute("INSERT INTO mukellefler (buro_id, unvan, vkn) VALUES (%s, 'Eski Ltd', '1111111111')", (buro,))
    dosya, bilgi = yedek_al(bos_veritabani, tmp_path / "yedekler")
    assert bilgi.sema_surumu == SON_SURUM - 1
    hedef = gecici_veritabani()
    yukle(bos_veritabani, dosya, hedef)  # bu kurulumun göçleriyle (bir sürüm ileride)
    with psycopg.connect(baska_veritabani(bos_veritabani, hedef)) as bag:
        assert bag.execute("SELECT max(surum) FROM sema_gocleri").fetchone()[0] == SON_SURUM, "yüklenen veritabanı ileri göç etti"
        assert bag.execute("SELECT unvan FROM mukellefler").fetchall() == [("Eski Ltd",)]
    assert goc.denetle(baska_veritabani(bos_veritabani, hedef)) == SON_SURUM, "uygulama bu veritabanında açılır"

    goc.uygula(bos_veritabani)
    yeni_dosya, _ = yedek_al(bos_veritabani, tmp_path / "yeni")
    with pytest.raises(YedekHatasi, match="daha yeni bir sürümde"):
        yukle(bos_veritabani, yeni_dosya, gecici_veritabani(), eski_gocler)
    with pytest.raises(YedekHatasi, match="0005_kayit_onerisi göçü bu kurulumun göç dosyasıyla aynı değil"):
        yukle(bos_veritabani, yeni_dosya, gecici_veritabani(), degismis_gocler)
    with psycopg.connect(bos_veritabani) as bag:
        kalan = bag.execute("SELECT count(*) FROM pg_database WHERE datname LIKE %s AND datname <> %s", ("t_geri_%", hedef)).fetchone()[0]
        assert kalan == 0, "reddedilen yüklemeden geriye veritabanı kalmaz"


def test_veride_calismayan_goc_provada_yakalanir_canliya_dokunulmaz(bos_veritabani: str, tmp_path: Path):
    assert goc.bekleyenler(bos_veritabani) is None, "şema yokken: ilk kurulum"
    with calisan_uygulama(bos_veritabani, **BAYRAKLAR) as istemci:
        veri(istemci)
    yeni_gocler = tmp_path / "gocler"
    shutil.copytree(goc.GOC_DIZINI, yeni_gocler)
    yeni = f"{SON_SURUM + 1:04d}_zorunlu_sutun.sql"  # boş tabloda geçer, dolu tabloda geçmez: gerçek veride ortaya çıkan türden hata
    (yeni_gocler / yeni).write_text("ALTER TABLE mukellefler ADD COLUMN zorunlu text NOT NULL;", encoding="utf-8")
    assert (goc.bekleyenler(bos_veritabani), goc.bekleyenler(bos_veritabani, yeni_gocler)) == ([], [yeni])
    dosya, _ = yedek_al(bos_veritabani, tmp_path / "yedekler")
    with pytest.raises(IleriGocHatasi, match=f"{yeni} uygulanamadı"):
        prova(bos_veritabani, dosya, yeni_gocler)
    assert prova_artigi(bos_veritabani) == 0
    with psycopg.connect(bos_veritabani) as bag:
        assert bag.execute("SELECT max(surum) FROM sema_gocleri").fetchone()[0] == SON_SURUM, "canlıya göç uygulanmadı"
        assert bag.execute("SELECT count(*) FROM information_schema.columns WHERE table_name = 'mukellefler' AND column_name = 'zorunlu'").fetchone()[0] == 0
    prova(bos_veritabani, dosya)  # yedek sağlam: bu sürümün göçleriyle geri yüklenir


def test_sinirli_hesapla_yedek_alinmaz_yarim_dosya_kalmaz(bos_veritabani: str, tmp_path: Path):
    from datetime import datetime  # noqa: PLC0415

    kur(bos_veritabani)
    an = datetime(2026, 11, 19, 2, 0, 0)
    ilk, _ = yedek_al(bos_veritabani, tmp_path / "ayni", simdi=an)
    with pytest.raises(YedekHatasi, match="zaten var; üstüne yazılmaz"):
        yedek_al(bos_veritabani, tmp_path / "ayni", simdi=an)
    assert [d.name for d in (tmp_path / "ayni").iterdir()] == [ilk.name] == ["constat-yedek-20261119-020000.zip"]
    with pytest.raises(YedekHatasi, match="yalıtımı atlayamıyor"):
        yedek_al(uygulama_adresi(bos_veritabani), tmp_path / "yarim")

    def patla(tablo: str) -> None:
        raise RuntimeError("yedek yarıda kesildi")

    with pytest.raises(RuntimeError):
        yedek_al(bos_veritabani, tmp_path / "yarim", ara_adim=patla)
    assert list((tmp_path / "yarim").iterdir()) == [], "yarım dosya ne geçerli adla ne yarım adla kalır"
